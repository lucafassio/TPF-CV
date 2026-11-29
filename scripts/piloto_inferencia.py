'''Corre persona, cuerpo y mano sobre los videos del piloto y guarda cada cuadro para no repetir inferencia.'''
import argparse
import hashlib
import io
import json
import tempfile
import zipfile
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import requests
from rtmlib import RTMPose, YOLOX

from piloto_common import HAND_POINTS, LEFT_ELBOW, LEFT_HAND_START, LEFT_HIP, LEFT_SHOULDER, LEFT_WRIST, MODELS_DIR, PILOT_DIR, RIGHT_ELBOW, RIGHT_HAND_START, RIGHT_HIP, RIGHT_SHOULDER, RIGHT_WRIST, ROOT, VIDEOS_DIR, read_jsonl

# yolox y rtmw son los mismos pesos medidos en docs/baselines
MODELS = {
    'yolox': {
        'url': 'https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/yolox_m_8xb8-300e_humanart-c2c7a14a.zip',
        'sha256': None,
    },
    'rtmw': {
        'url': 'https://download.openmmlab.com/mmpose/v1/projects/rtmw/onnx_sdk/rtmw-dw-x-l_simcc-cocktail14_270e-256x192_20231122.zip',
        'sha256': None,
    },
    'rtmpose_hand': {
        'url': 'https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/rtmpose-m_simcc-hand5_pt-aic-coco_210e-256x256-74fb594_20230320.zip',
        'sha256': '39e858936bca0f94c09847d4e70b68a51d6c0adac61f36b457fcadb54621cd29',
    },
}


def load_expected_hashes():
    '''
    Completa los hashes esperados de los modelos que ya estan medidos en docs/baselines.
    '''
    environment = json.loads((ROOT / 'docs' / 'baselines' / 'environment.json').read_text())
    MODELS['yolox']['sha256'] = environment['model_sha256']['yolox/end2end.onnx']
    MODELS['rtmw']['sha256'] = environment['model_sha256']['rtmw/end2end.onnx']


def get_model_path(name, models_dir=None):
    '''
    Devuelve la ruta local del modelo y lo descarga solo si todavia no esta.
        Args:
            name (str): clave del modelo en MODELS.
            models_dir (Path): carpeta local de pesos.
        Returns:
            path (Path): ruta al onnx verificado.
    '''
    model = MODELS[name]
    path = (MODELS_DIR if models_dir is None else models_dir) / name / 'end2end.onnx'
    content = None
    if not path.exists():
        print(f'descargando {name}', flush=True)
        response = requests.get(model['url'], timeout=600)
        response.raise_for_status()

        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            onnx_name = next(entry for entry in archive.namelist() if entry.endswith('.onnx'))
            content = archive.read(onnx_name)

    digest = hashlib.sha256(path.read_bytes() if content is None else content).hexdigest()
    if model['sha256'] is None:
        print(f'{name} sha256 sin fijar: {digest}', flush=True)
    elif digest != model['sha256']:
        raise ValueError(f'el modelo {name} no coincide con el hash esperado')
    if content is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporal = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        pendiente = Path(temporal.name)
        try:
            with temporal:
                temporal.write(content)
            pendiente.replace(path)
        finally:
            pendiente.unlink(missing_ok=True)
    return path


def limit_threads(threads, directml=False):
    '''
    Fija los hilos de cada sesion de onnx para que los tiempos sean comparables.
        Args:
            threads (int): hilos por sesion.
    '''
    original_session = ort.InferenceSession

    def session(*args, **kwargs):
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        if directml:
            options.enable_mem_pattern = False
            kwargs['providers'] = ['DmlExecutionProvider', 'CPUExecutionProvider']
        kwargs['sess_options'] = options
        return original_session(*args, **kwargs)
    ort.InferenceSession = session


def get_pending_frames(frames_done, frame_total, stride):
    '''
    Calcula que cuadros faltan procesar en esta pasada.
        Args:
            frames_done (set): cuadros ya guardados.
            frame_total (int): cantidad de cuadros del video.
            stride (int): se procesa uno de cada stride cuadros.
        Returns:
            pending (set): cuadros a procesar.
    '''
    return set(range(0, frame_total, stride)) - frames_done


def iterate_frames(video_path, pending):
    '''
    Recorre el video en orden y entrega solo los cuadros pendientes, sin decodificar el resto.
        Args:
            video_path (Path): video de entrada.
            pending (set): cuadros a entregar.
        Returns:
            generator: tuplas de cuadro, tiempo en segundos e imagen.
    '''
    capture = cv2.VideoCapture(str(video_path))
    frame = 0

    try:
        while pending and capture.grab():
            if frame in pending:
                # el tiempo sale del contenedor para no asumir fps iguales entre vistas
                time_s = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
                ok, image = capture.retrieve()
                if not ok:
                    raise ValueError(f'no se pudo decodificar el cuadro {frame} de {video_path.name}')
                pending = pending - {frame}
                yield frame, time_s, image
            frame += 1
    finally:
        capture.release()


def infer_body(image, detector, pose):
    '''Localiza al tirador y devuelve su pose COCO-WholeBody.'''
    boxes = np.asarray(detector(image)).reshape(-1, 4)
    if not len(boxes):
        return boxes, None, None, None

    # En el piloto y en los recortes de un tiro, el tirador es la persona más grande.
    areas = (boxes[:, 2] - boxes[:, 0]) * (boxes[:, 3] - boxes[:, 1])
    box = boxes[int(np.argmax(areas))]
    points, scores = pose(image, bboxes=[box])
    return boxes, box, points[0], scores[0]


def run_body(video_path, out_dir, stride, detector, pose, ventanas=None):
    '''
    Guarda personas detectadas y pose de cuerpo; retoma lo que falte si ya hubo una corrida.
        Args:
            video_path (Path): video de entrada.
            out_dir (Path): carpeta de resultados de la vista.
            stride (int): se procesa uno de cada stride cuadros.
            detector (YOLOX): detector de personas.
            pose (RTMPose): modelo de cuerpo.
    '''
    out_path = out_dir / 'cuerpo.jsonl'
    capture = cv2.VideoCapture(str(video_path))
    frame_total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = capture.get(cv2.CAP_PROP_FPS)
    capture.release()
    if frame_total <= 0 or not np.isfinite(fps) or fps <= 0:
        raise ValueError(f'No se pudo leer la cadencia o duración de {video_path.name}')
    pending = get_pending_frames(set(read_jsonl(out_path)), frame_total, stride)
    if ventanas is not None:
        pending = {cuadro for cuadro in pending
                   if any(inicio <= cuadro / fps <= fin for inicio, fin in ventanas)}
    print(f'{video_path.stem} cuerpo: faltan {len(pending)} cuadros', flush=True)

    with out_path.open('a', encoding='utf-8') as out:

        for frame, time_s, image in iterate_frames(video_path, pending):
            person_boxes, box, points, scores = infer_body(image, detector, pose)
            row = {'frame': frame, 'time_s': round(time_s, 4), 'person_boxes': np.round(person_boxes, 1).tolist(), 'box': None, 'points': None, 'scores': None}

            if box is not None:
                row['box'] = np.round(box, 1).tolist()
                row['points'] = np.round(points, 2).tolist()
                row['scores'] = np.round(scores, 3).tolist()
            out.write(json.dumps(row) + '\n')
            out.flush()

            if frame % 100 == 0:
                print(f'{video_path.stem} cuerpo cuadro {frame}', flush=True)


def get_hand_box(points, wrist, elbow, shoulder, hip, image_shape):
    '''
    Arma un recorte cuadrado de la mano desde la muneca, siguiendo la direccion del antebrazo.
        Args:
            points (np.ndarray): puntos del cuerpo en el cuadro.
            wrist (int): indice de la muneca.
            elbow (int): indice del codo.
            shoulder (int): indice del hombro del mismo lado.
            hip (int): indice de la cadera del mismo lado.
            image_shape (tuple): forma de la imagen.
        Returns:
            box (np.ndarray): caja x1, y1, x2, y2 recortada al cuadro.
    '''
    forearm = points[wrist] - points[elbow]
    forearm_length = np.linalg.norm(forearm)
    trunk_length = np.linalg.norm(points[shoulder] - points[hip])

    # cuando el antebrazo apunta a la camara se ve corto: el tronco evita un recorte chico
    side = 1.4 * max(forearm_length, 0.5 * trunk_length)
    direction = forearm / forearm_length if forearm_length > 0 else np.zeros(2)
    center = points[wrist] + 0.35 * forearm_length * direction
    height, width = image_shape[:2]
    return np.array([max(center[0] - side / 2, 0), max(center[1] - side / 2, 0), min(center[0] + side / 2, width), min(center[1] + side / 2, height)])


def get_tight_hand_box(points, scores, hand_start, wrist, image_shape, margin=1.0):
    '''
    Arma un recorte ajustado desde los puntos de mano de rtmw, para que no entre la otra mano.
        Args:
            points (np.ndarray): puntos del cuerpo en el cuadro.
            scores (np.ndarray): confianza de cada punto.
            hand_start (int): indice del primer punto de esa mano en rtmw.
            wrist (int): indice de la muneca, para centrar si rtmw no ve la mano.
            image_shape (tuple): forma de la imagen.
            margin (float): factor de ampliacion de la caja ajustada.
        Returns:
            box (np.ndarray): caja x1, y1, x2, y2 con margen para la inferencia.
    '''
    hand_points = points[hand_start:hand_start + HAND_POINTS]
    visible = hand_points[scores[hand_start:hand_start + HAND_POINTS] >= 0.3]
    if len(visible) < 5:
        visible = points[[wrist]]
    low, high = visible.min(axis=0), visible.max(axis=0)
    center = (low + high) / 2

    # el piso evita recortes de pocos pixeles cuando rtmw colapsa la mano en un punto
    side = max(1.3 * float(np.max(high - low)), 40)
    height, width = image_shape[:2]
    box = np.array([max(center[0] - side / 2, 0), max(center[1] - side / 2, 0),
                    min(center[0] + side / 2, width), min(center[1] + side / 2, height)])
    if margin != 1.0:
        # Se amplía la caja ya ajustada. El preprocesado rellena fuera del cuadro.
        extension = (box[2:] - box[:2]) * (margin - 1) / 2
        box += np.concatenate((-extension, extension))
    return box


def run_hands(video_path, out_dir, hand_model, crop_name):
    '''
    Guarda los 21 puntos de cada mano para todos los cuadros con cuerpo ya calculado.
        Args:
            video_path (Path): video de entrada.
            out_dir (Path): carpeta de resultados de la vista.
            hand_model (RTMPose): modelo de mano.
            crop_name (str): nombre del recorte, para no pisar corridas de otro recorte.
    '''
    out_path = out_dir / f'mano_{crop_name}.jsonl'
    body_rows = read_jsonl(out_dir / 'cuerpo.jsonl')
    pending = set(body_rows) - set(read_jsonl(out_path))
    print(f'{video_path.stem} mano: faltan {len(pending)} cuadros', flush=True)
    sides = {'left': (LEFT_WRIST, LEFT_ELBOW, LEFT_SHOULDER, LEFT_HIP, LEFT_HAND_START), 'right': (RIGHT_WRIST, RIGHT_ELBOW, RIGHT_SHOULDER, RIGHT_HIP, RIGHT_HAND_START)}
    tight_margins = {'ajustado': 1.0, 'ajustado-margen-15': 1.15}

    with out_path.open('a', encoding='utf-8') as out:

        for frame, time_s, image in iterate_frames(video_path, pending):
            body_row = body_rows[frame]
            row = {'frame': frame, 'left': None, 'right': None}

            if body_row['points'] is not None:
                points = np.array(body_row['points'])
                scores = np.array(body_row['scores'])

                for side, (wrist, elbow, shoulder, hip, hand_start) in sides.items():
                    if crop_name in tight_margins:
                        box = get_tight_hand_box(points, scores, hand_start, wrist, image.shape,
                                                 margin=tight_margins[crop_name])
                    else:
                        box = get_hand_box(points, wrist, elbow, shoulder, hip, image.shape)
                    hand_points, hand_scores = hand_model(image, bboxes=[box])
                    row[side] = {'box': np.round(box, 1).tolist(), 'points': np.round(hand_points[0], 2).tolist(), 'scores': np.round(hand_scores[0], 3).tolist()}
            out.write(json.dumps(row) + '\n')
            out.flush()

            if frame % 100 == 0:
                print(f'{video_path.stem} mano cuadro {frame}', flush=True)


def main():
    '''
    Procesa los videos pedidos; lo ya guardado no se vuelve a calcular.
    '''
    parser = argparse.ArgumentParser()
    parser.add_argument('--views', nargs='+', default=None)
    parser.add_argument('--stride', type=int, default=1)
    # en cpu hibrida, con 16 hilos cada cuadro tarda seis veces mas que con 6
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--crop-name', default='base', help='base, ajustado o ajustado-margen-15')
    parser.add_argument('--only-models', action='store_true')
    etapas = parser.add_mutually_exclusive_group()
    etapas.add_argument('--only-hands', action='store_true')
    etapas.add_argument('--only-body', action='store_true', help='guardar solo cuerpo.jsonl')
    args = parser.parse_args()

    load_expected_hashes()
    yolox_path = get_model_path('yolox')
    rtmw_path = get_model_path('rtmw')
    hand_path = None if args.only_body else get_model_path('rtmpose_hand')
    if args.only_models:
        return

    limit_threads(args.threads)
    detector = YOLOX(str(yolox_path), model_input_size=(640, 640), backend='onnxruntime', device='cpu')
    pose = RTMPose(str(rtmw_path), model_input_size=(192, 256), backend='onnxruntime', device='cpu')
    hand_model = None
    if hand_path is not None:
        hand_model = RTMPose(str(hand_path), model_input_size=(256, 256), backend='onnxruntime', device='cpu')
    views = args.views or sorted(path.stem for path in VIDEOS_DIR.glob('*.mp4'))

    for view in views:
        out_dir = PILOT_DIR / view
        out_dir.mkdir(parents=True, exist_ok=True)
        video_path = VIDEOS_DIR / f'{view}.mp4'
        if not args.only_hands:
            run_body(video_path, out_dir, args.stride, detector, pose)
        if hand_model is not None:
            run_hands(video_path, out_dir, hand_model, args.crop_name)


if __name__ == '__main__':
    main()
