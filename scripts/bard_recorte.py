'''Recorta cada clip de tiro libre de BARD al tramo que contiene el tiro.

Busca cortes de plano, descarta primeros planos y, dentro de cada tramo abierto, ubica al
tirador como la primera persona que levanta el brazo de tiro por encima de la cabeza. El
recorte se ancla en el primer cuadro con el brazo arriba (armado) y va de la fase
preparatoria al brazo extendido, sin salir del tramo. El brazo mas alto no sirve de ancla:
muchos tiradores sostienen el seguimiento un segundo despues de soltar.

Uso: .venv\\Scripts\\python.exe scripts\\bard_recorte.py
Salida en data/bard/recortes/: un mp4 y una hoja de cuadros por tiro, y lista.csv.
'''
import argparse
import csv
import subprocess
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from rtmlib import RTMPose, YOLOX

from piloto_common import LEFT_ANKLE, LEFT_ELBOW, LEFT_SHOULDER, LEFT_WRIST, MODELS_DIR, NOSE, RIGHT_ANKLE, RIGHT_ELBOW, RIGHT_SHOULDER, RIGHT_WRIST, ROOT
from piloto_inferencia import limit_threads

BARD_DIR = ROOT / 'data' / 'bard'
OUT_DIR = BARD_DIR / 'recortes'
ARMS = ((RIGHT_WRIST, RIGHT_ELBOW, RIGHT_SHOULDER), (LEFT_WRIST, LEFT_ELBOW, LEFT_SHOULDER))


def find_cuts(video_path):
    '''
    Encuentra los cortes de plano comparando cada cuadro con el anterior.
        Args:
            video_path (Path): clip a revisar.
        Returns:
            segments (list): tramos (primer cuadro, cuadro siguiente al ultimo) sin cortes.
            fps (float): cuadros por segundo del clip.
            changes (np.ndarray): cambio medio de gris de cada cuadro respecto del anterior.
    '''
    capture = cv2.VideoCapture(str(video_path))
    fps = capture.get(cv2.CAP_PROP_FPS)
    previous = None
    cuts = [0]
    changes = [0.0]
    frame = 0

    while True:
        ok, image = capture.read()
        if not ok:
            break
        small = cv2.resize(image, (160, 90))
        hist = cv2.calcHist([cv2.cvtColor(small, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(float)

        if previous is not None:
            color_change = 1 - cv2.compareHist(previous[0], hist, cv2.HISTCMP_CORREL)
            light_change = np.abs(gray - previous[1]).mean()
            changes.append(light_change)
            # un corte cambia de golpe los colores o la imagen entera; un paneo no
            if (color_change > 0.3 or light_change > 40) and frame - cuts[-1] > fps * 0.2:
                cuts.append(frame)
        previous = (hist, gray)
        frame += 1
    capture.release()

    cuts.append(frame)
    segments = [(start, end) for start, end in zip(cuts[:-1], cuts[1:]) if end - start > fps * 0.5]
    return segments, fps, np.array(changes)


def get_raised_arm(points, scores, box, frame_height):
    '''
    Mide cuanto levanta una persona el brazo mas alto por encima de la nariz.
        Args:
            points (np.ndarray): puntos de la persona.
            scores (np.ndarray): confianza de cada punto.
            box (np.ndarray): caja de la persona.
            frame_height (int): alto del cuadro en pixeles.
        Returns:
            height (float): muneca sobre la nariz en proporcion al largo nariz-tobillo, 0 si no levanta.
    '''
    # el tirador tiene que verse entero: con tobillos y sin llenar el cuadro como en un primer plano
    if scores[NOSE] < 0.3 or max(scores[LEFT_ANKLE], scores[RIGHT_ANKLE]) < 0.3:
        return 0.0
    body = max(points[LEFT_ANKLE, 1], points[RIGHT_ANKLE, 1]) - points[NOSE, 1]
    if body > 0.6 * frame_height:
        return 0.0
    # parado y visto de costado: descarta caidos, agachados y la camara cenital. Se mide desde
    # la nariz porque con los brazos arriba la caja crece hacia arriba
    if body < 0.6 * (box[3] - points[NOSE, 1]) or box[3] - box[1] < 1.6 * (box[2] - box[0]):
        return 0.0

    height = 0.0
    for wrist, elbow, shoulder in ARMS:
        if scores[wrist] < 0.3 or points[elbow, 1] > points[shoulder, 1]:
            continue
        height = max(height, (points[NOSE, 1] - points[wrist, 1]) / body)
    return height


def scan_segment(video_path, segment, stride, top, detector, pose):
    '''
    Recorre un tramo y guarda a las personas con el brazo levantado en cada cuadro muestreado.
        Args:
            video_path (Path): clip.
            segment (tuple): primer cuadro y cuadro siguiente al ultimo.
            stride (int): se mira uno de cada stride cuadros.
            top (int): personas mas altas en imagen a las que se les corre el esqueleto.
            detector (YOLOX): detector de personas.
            pose (RTMPose): modelo de esqueleto.
        Returns:
            raised (list): (cuadro, centro x, altura del brazo, caja) por persona con el brazo arriba.
            close_up (bool): True si en la mayoria de los cuadros alguien llena el cuadro.
    '''
    capture = cv2.VideoCapture(str(video_path))
    capture.set(cv2.CAP_PROP_POS_FRAMES, segment[0])
    raised = []
    close_frames = 0
    seen = 0

    for frame in range(segment[0], segment[1]):
        ok, image = capture.read()
        if not ok:
            break
        if (frame - segment[0]) % stride:
            continue
        seen += 1
        boxes = np.array([box for box in detector(image)]).reshape(-1, 4)
        if not len(boxes):
            continue
        heights = boxes[:, 3] - boxes[:, 1]
        # solo para el motivo de descarte: el esqueleto se corre igual, porque un arbitro
        # pegado a la camara llena el cuadro aunque el plano sea abierto
        close_frames += heights.max() > 0.6 * image.shape[0]

        # el tirador esta en cancha: las personas mas altas en imagen; el publico queda afuera
        boxes = boxes[np.argsort(-heights)[:top]]
        points, scores = pose(image, bboxes=boxes)
        for person in range(len(boxes)):
            height = get_raised_arm(points[person], scores[person], boxes[person], image.shape[0])
            if height > 0.15:
                center = (boxes[person, 0] + boxes[person, 2]) / 2 / image.shape[1]
                raised.append((frame, center, height, boxes[person]))
    capture.release()
    return raised, close_frames > seen / 2


def find_shot(raised, fps, min_samples=3, max_seconds=1.8):
    '''
    Arma la secuencia de brazo arriba de cada persona y se queda con la primera que dura lo suficiente.
        Args:
            raised (list): salida de scan_segment.
            fps (float): cuadros por segundo del clip.
            min_samples (int): cuadros muestreados minimos con el brazo arriba.
            max_seconds (float): duracion maxima con el brazo arriba; del armado al final del
                seguimiento no pasa de poco mas de un segundo, y un esqueleto mal puesto puede
                dejar a alguien con el brazo arriba todo el tramo.
        Returns:
            shot (dict): cuadro de brazo mas alto, primer cuadro arriba, caja y cantidad de cuadros; None si no hay tiro.
    '''
    tracks = []
    for frame, center, height, box in sorted(raised, key=lambda item: item[0]):
        # misma persona: cerca en x y sin un hueco largo desde su ultimo cuadro; el hueco tolera
        # cuadros sueltos donde el esqueleto no ve el brazo, para no partir a alguien en dos
        track = next((t for t in tracks if abs(t[-1][1] - center) < 0.05 and frame - t[-1][0] <= 0.7 * fps), None)
        if track is None:
            tracks.append([(frame, center, height, box)])
        elif track[-1][0] != frame:
            track.append((frame, center, height, box))

    tracks = [t for t in tracks if len(t) >= min_samples and t[-1][0] - t[0][0] <= max_seconds * fps]
    if not tracks:
        return None
    # el tirador levanta el brazo antes que los que van al rebote
    track = min(tracks, key=lambda t: t[0][0])
    peak = max(track, key=lambda item: item[2])
    return {'peak': peak[0], 'first': track[0][0], 'box': peak[3], 'samples': len(track)}


def write_clip(video_path, start, end, fps, out_path):
    '''
    Corta el tramo con ffmpeg en h264 para que se vea en cualquier navegador.
    '''
    command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-ss', f'{start / fps:.3f}', '-i', str(video_path),
               '-frames:v', str(end - start), '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', str(out_path)]
    subprocess.run(command, check=True)


def write_sheet(video_path, start, end, fps, box, peak, out_path, count=8):
    '''
    Arma una hoja de cuadros del recorte con la caja del tirador, para revisarlo a ojo.
    '''
    capture = cv2.VideoCapture(str(video_path))
    tiles = []
    for frame in np.linspace(start, end - 1, count).astype(int):
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(frame))
        ok, image = capture.read()
        if not ok:
            continue
        x0, y0, x1, y1 = box.astype(int)
        cv2.rectangle(image, (x0, y0), (x1, y1), (0, 255, 255), 2)
        image = cv2.resize(image, (480, 270))
        label = f'{(frame - peak) / fps:+.2f}s'
        cv2.putText(image, label, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        tiles.append(image)
    capture.release()
    rows = [np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4) if len(tiles[i:i + 4]) == 4]
    if rows:
        cv2.imwrite(str(out_path), np.vstack(rows))


def main():
    '''
    Recorta los clips pedidos; los que ya figuran en lista.csv no se vuelven a procesar.
    '''
    parser = argparse.ArgumentParser()
    parser.add_argument('--clips', nargs='+', default=None, help='clips puntuales; por defecto todos los de data/bard/clips')
    parser.add_argument('--stride', type=int, default=6)
    parser.add_argument('--top', type=int, default=12)
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--before', type=float, default=1.5, help='segundos antes del primer cuadro con el brazo arriba')
    parser.add_argument('--after', type=float, default=0.8, help='segundos despues del primer cuadro con el brazo arriba')
    parser.add_argument('--min-before', type=float, default=0.8, help='minimo antes del brazo arriba para no perder la fase concentrica')
    args = parser.parse_args()

    clips = [Path(clip) for clip in args.clips] if args.clips else sorted((BARD_DIR / 'clips').glob('*/*.mp4'))
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    list_path = OUT_DIR / 'lista.csv'
    fields = ['clip', 'tramo_inicio_s', 'tramo_fin_s', 'brazo_arriba_s', 'inicio_s', 'fin_s', 'estado', 'motivo', 'tirador_px', 'archivo']
    done = set()
    if list_path.exists():
        with list_path.open(encoding='utf-8') as source:
            done = {row['clip'] for row in csv.DictReader(source)}

    limit_threads(args.threads)
    detector = YOLOX(str(MODELS_DIR / 'yolox' / 'end2end.onnx'), model_input_size=(640, 640), backend='onnxruntime', device='cpu')
    pose = RTMPose(str(MODELS_DIR / 'rtmw' / 'end2end.onnx'), model_input_size=(192, 256), backend='onnxruntime', device='cpu')

    with list_path.open('a', encoding='utf-8', newline='') as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        if not done:
            writer.writeheader()

        for video_path in clips:
            name = f'{video_path.parent.name}_{video_path.stem}'
            if name in done:
                continue
            started = time.time()
            segments, fps, changes = find_cuts(video_path)
            rows = []

            for segment in segments:
                row = {'clip': name, 'tramo_inicio_s': f'{segment[0] / fps:.2f}', 'tramo_fin_s': f'{segment[1] / fps:.2f}'}
                raised, close_up = scan_segment(video_path, segment, args.stride, args.top, detector, pose)
                shot = find_shot(raised, fps)
                if shot is None:
                    rows.append({**row, 'estado': 'descartado', 'motivo': 'primer plano' if close_up else 'sin tiro a la vista'})
                    continue

                start = max(segment[0], shot['first'] - round(args.before * fps))
                end = min(segment[1], shot['first'] + round(args.after * fps))
                row.update({'brazo_arriba_s': f'{shot["first"] / fps:.2f}', 'inicio_s': f'{start / fps:.2f}', 'fin_s': f'{end / fps:.2f}'})
                if shot['first'] - segment[0] < args.min_before * fps:
                    rows.append({**row, 'estado': 'descartado', 'motivo': 'tiro empezado antes del tramo'})
                    continue

                # hasta soltar la pelota la camara principal queda quieta; la aerea suele moverse.
                # despues de soltar, que la camara siga la pelota no molesta
                if np.mean(changes[start:shot['first'] + round(0.3 * fps)] > 6) > 0.05:
                    rows.append({**row, 'estado': 'descartado', 'motivo': 'camara en movimiento'})
                    continue

                file_name = f'{name}_{len([r for r in rows if r["estado"] == "recortado"]) + 1}'
                write_clip(video_path, start, end, fps, OUT_DIR / f'{file_name}.mp4')
                write_sheet(video_path, start, end, fps, shot['box'], shot['first'], OUT_DIR / f'{file_name}.jpg')
                motivo = 'final cortado' if shot['first'] + args.after * fps > segment[1] else ''
                row['tirador_px'] = int(shot['box'][3] - shot['box'][1])
                rows.append({**row, 'estado': 'recortado', 'motivo': motivo, 'archivo': f'{file_name}.mp4'})

            for row in rows:
                writer.writerow(row)
            target.flush()
            kept = sum(row['estado'] == 'recortado' for row in rows)
            print(f'{name}: {len(segments)} tramos, {kept} recortes, {time.time() - started:.0f} s', flush=True)


if __name__ == '__main__':
    main()
