'''Recorta cada clip de tiro libre de BARD al tramo que contiene el tiro.

Que se busca: en cada clip, el tramo de una sola camara que muestra el tiro entero, de la fase
preparatoria al brazo extendido. Un clip puede dar cero, uno o varios recortes (uno por tramo).
Se descarta con motivo el tramo donde el tiro empezo antes del corte de camara, el de camara
cenital o sin el tirador de cuerpo entero, y el de camara en movimiento antes de soltar.

Tres pasos por clip, cada uno guardado aparte:
    analisis: cortes de camara, personas y esqueleto en los cuadros muestreados (lo lento, una vez)
    decision: las reglas sobre el analisis guardado (segundos; se rehace al cambiar una regla)
    exportar: mp4 y hoja de cuadros de cada recorte (solo si la decision cambio)
Varios clips se analizan en paralelo, cada proceso con pocos hilos. Un clip que falla queda con
su error en data/bard/estado/ y no frena al resto; al volver a correr solo se hace lo que falta.

Uso:
    .venv\\Scripts\\python.exe scripts\\bard_recorte.py                     analiza lo pendiente, decide y exporta
    .venv\\Scripts\\python.exe scripts\\bard_recorte.py --rehacer <clip>    vuelve a analizar solo ese clip
    .venv\\Scripts\\python.exe scripts\\bard_recorte.py --solo-decidir      aplica las reglas sin correr modelos
    .venv\\Scripts\\python.exe scripts\\bard_recorte.py --medir             compara procesos e hilos
'''
import argparse
import csv
import json
import os
import subprocess
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np

from piloto_common import LEFT_ANKLE, LEFT_ELBOW, LEFT_SHOULDER, LEFT_WRIST, MODELS_DIR, NOSE, RIGHT_ANKLE, RIGHT_ELBOW, RIGHT_SHOULDER, RIGHT_WRIST, ROOT

BARD_DIR = ROOT / 'data' / 'bard'
CLIPS_DIR = BARD_DIR / 'clips'
ANALYSIS_DIR = BARD_DIR / 'analisis'
STATE_DIR = BARD_DIR / 'estado'
OUT_DIR = BARD_DIR / 'recortes'
ARMS = ((RIGHT_WRIST, RIGHT_ELBOW, RIGHT_SHOULDER), (LEFT_WRIST, LEFT_ELBOW, LEFT_SHOULDER))
# esqueleto de cuerpo liviano: alcanza con nariz, brazos y tobillos, y es tres veces mas rapido que rtmw
POSE_MODEL = {
    'url': 'https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/rtmpose-m_simcc-body7_pt-body7_420e-256x192-e48f03d0_20230504.zip',
    'sha256': '5c0a4bf67953e6d2ac43ce15e77dc9d5d354ae18430a47d2c5963a7bc5683e3c',
}
STRIDE = 8
TOP = 12
RULES = {
    'before_s': 1.5,       # antes del primer cuadro con el brazo arriba (armado)
    'after_s': 0.8,        # despues del armado: cubre la liberacion y el brazo extendido
    'min_before_s': 0.8,   # minimo antes del armado para no perder la fase concentrica
    'min_samples': 3,      # cuadros muestreados con el brazo arriba
    'max_raised_s': 1.8,   # mas que esto es un esqueleto mal puesto, no un tiro
    'join_gap_s': 0.7,     # hueco tolerado al seguir a una persona con el brazo arriba
    'motion_limit': 6,     # cambio medio de gris por cuadro que ya es camara moviendose
}

_models = {}


def clip_name(video_path):
    return f'{video_path.parent.name}_{video_path.stem}'


def write_atomic(path, write):
    '''
    Escribe a un temporal y lo renombra: una corrida cortada nunca deja un archivo a medias.
        Args:
            path (Path): destino.
            write (callable): recibe la ruta temporal y escribe ahi.
    '''
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    write(tmp)
    os.replace(tmp, path)


def read_state(name):
    path = STATE_DIR / f'{name}.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}


def save_state(name, state):
    write_atomic(STATE_DIR / f'{name}.json', lambda tmp: tmp.write_text(json.dumps(state, indent=1), encoding='utf-8'))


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


def load_models(threads):
    '''
    Crea detector y esqueleto una vez por proceso, con los hilos pedidos.
    '''
    if not _models:
        from rtmlib import RTMPose, YOLOX
        from piloto_inferencia import MODELS, get_model_path, limit_threads
        MODELS['rtmpose_body'] = POSE_MODEL
        get_model_path('rtmpose_body')
        limit_threads(threads)
        _models['detector'] = YOLOX(str(MODELS_DIR / 'yolox' / 'end2end.onnx'), model_input_size=(640, 640), backend='onnxruntime', device='cpu')
        _models['pose'] = RTMPose(str(MODELS_DIR / 'rtmpose_body' / 'end2end.onnx'), model_input_size=(192, 256), backend='onnxruntime', device='cpu')
    return _models['detector'], _models['pose']


def analyze_clip(video_path, threads):
    '''
    Corre cortes, detector y esqueleto sobre un clip y guarda todo lo que necesitan las reglas.
        Args:
            video_path (Path): clip.
            threads (int): hilos de onnx de este proceso.
        Returns:
            seconds (float): lo que tardo.
    '''
    started = time.time()
    detector, pose = load_models(threads)
    segments, fps, changes = find_cuts(video_path)
    capture = cv2.VideoCapture(str(video_path))
    height = capture.get(cv2.CAP_PROP_FRAME_HEIGHT)
    width = capture.get(cv2.CAP_PROP_FRAME_WIDTH)
    sample_frame, sample_big = [], []
    person_sample, person_box, person_points, person_scores = [], [], [], []
    wanted = {start + step for start, end in segments for step in range(0, end - start, STRIDE)}

    frame = 0
    while True:
        ok, image = capture.read()
        if not ok:
            break
        if frame in wanted:
            boxes = np.array([box for box in detector(image)]).reshape(-1, 4)
            heights = boxes[:, 3] - boxes[:, 1]
            sample = len(sample_frame)
            sample_frame.append(frame)
            # solo para el motivo de descarte: un arbitro pegado a la camara llena el cuadro
            # aunque el plano sea abierto, asi que el esqueleto se corre igual
            sample_big.append(bool(len(boxes)) and heights.max() > 0.6 * height)
            if len(boxes):
                # el tirador esta en cancha: las personas mas altas en imagen; el publico queda afuera
                boxes = boxes[np.argsort(-heights)[:TOP]]
                points, scores = pose(image, bboxes=boxes)
                person_sample += [sample] * len(boxes)
                person_box.append(boxes)
                person_points.append(points)
                person_scores.append(scores)
        frame += 1
    capture.release()

    data = {
        'fps': fps, 'width': width, 'height': height, 'segments': np.array(segments).reshape(-1, 2), 'changes': changes,
        'sample_frame': np.array(sample_frame, dtype=int), 'sample_big': np.array(sample_big, dtype=bool),
        'person_sample': np.array(person_sample, dtype=int),
        'person_box': np.concatenate(person_box) if person_box else np.zeros((0, 4)),
        'person_points': np.concatenate(person_points).astype(np.float32) if person_points else np.zeros((0, 17, 2), np.float32),
        'person_scores': np.concatenate(person_scores).astype(np.float32) if person_scores else np.zeros((0, 17), np.float32),
    }
    def write(tmp):
        with open(tmp, 'wb') as target:
            np.savez_compressed(target, **data)
    write_atomic(ANALYSIS_DIR / f'{clip_name(video_path)}.npz', write)
    return time.time() - started


def get_raised_arm(points, scores, box, frame_height):
    '''
    Mide cuanto levanta una persona el brazo mas alto por encima de la nariz.
        Args:
            points (np.ndarray): puntos de la persona.
            scores (np.ndarray): confianza de cada punto.
            box (np.ndarray): caja de la persona.
            frame_height (float): alto del cuadro en pixeles.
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


def find_shot(raised, fps, rules):
    '''
    Arma la secuencia de brazo arriba de cada persona y se queda con la primera que dura lo justo.
        Args:
            raised (list): (cuadro, centro x, altura del brazo, caja) por persona con el brazo arriba.
            fps (float): cuadros por segundo del clip.
            rules (dict): umbrales de RULES.
        Returns:
            shot (dict): primer cuadro arriba (armado), caja del tirador y cuadros; None si no hay tiro.
    '''
    tracks = []
    for frame, center, height, box in sorted(raised, key=lambda item: item[0]):
        # misma persona: cerca en x y sin un hueco largo desde su ultimo cuadro; el hueco tolera
        # cuadros sueltos donde el esqueleto no ve el brazo, para no partir a alguien en dos
        track = next((t for t in tracks if abs(t[-1][1] - center) < 0.05 and frame - t[-1][0] <= rules['join_gap_s'] * fps), None)
        if track is None:
            tracks.append([(frame, center, height, box)])
        elif track[-1][0] != frame:
            track.append((frame, center, height, box))

    # del armado al final del seguimiento no pasa de poco mas de un segundo; un esqueleto mal
    # puesto puede dejar a alguien con el brazo arriba todo el tramo
    tracks = [t for t in tracks if len(t) >= rules['min_samples'] and t[-1][0] - t[0][0] <= rules['max_raised_s'] * fps]
    if not tracks:
        return None
    # el tirador levanta el brazo antes que los que van al rebote
    track = min(tracks, key=lambda t: t[0][0])
    peak = max(track, key=lambda item: item[2])
    return {'first': int(track[0][0]), 'box': [float(v) for v in peak[3]], 'samples': len(track)}


def decide_clip(name, rules=RULES):
    '''
    Aplica las reglas sobre el analisis guardado de un clip.
        Args:
            name (str): nombre del clip.
            rules (dict): umbrales.
        Returns:
            rows (list): una fila por tramo, recortado o descartado con motivo.
    '''
    data = np.load(ANALYSIS_DIR / f'{name}.npz')
    fps, frame_height = float(data['fps']), float(data['height'])
    rows = []

    for segment in data['segments']:
        segment = (int(segment[0]), int(segment[1]))
        row = {'clip': name, 'tramo_inicio_s': round(segment[0] / fps, 2), 'tramo_fin_s': round(segment[1] / fps, 2)}
        in_segment = (data['sample_frame'] >= segment[0]) & (data['sample_frame'] < segment[1])
        raised = []
        for person in np.flatnonzero(in_segment[data['person_sample']]):
            box = data['person_box'][person]
            height = get_raised_arm(data['person_points'][person], data['person_scores'][person], box, frame_height)
            if height > 0.15:
                frame = int(data['sample_frame'][data['person_sample'][person]])
                raised.append((frame, (box[0] + box[2]) / 2 / float(data['width']), height, box))

        shot = find_shot(raised, fps, rules)
        if shot is None:
            close_up = data['sample_big'][in_segment].mean() > 0.5 if in_segment.any() else False
            rows.append({**row, 'estado': 'descartado', 'motivo': 'primer plano' if close_up else 'sin tiro a la vista'})
            continue

        start = max(segment[0], shot['first'] - round(rules['before_s'] * fps))
        end = min(segment[1], shot['first'] + round(rules['after_s'] * fps))
        row.update({'armado_s': round(shot['first'] / fps, 2), 'inicio_s': round(start / fps, 2), 'fin_s': round(end / fps, 2)})
        if shot['first'] - segment[0] < rules['min_before_s'] * fps:
            rows.append({**row, 'estado': 'descartado', 'motivo': 'tiro empezado antes del tramo'})
            continue
        # hasta soltar la pelota la camara principal queda quieta; la aerea suele moverse.
        # despues de soltar, que la camara siga la pelota no molesta
        if np.mean(data['changes'][start:shot['first'] + round(0.3 * fps)] > rules['motion_limit']) > 0.05:
            rows.append({**row, 'estado': 'descartado', 'motivo': 'camara en movimiento'})
            continue

        number = sum(r['estado'] == 'recortado' for r in rows) + 1
        rows.append({**row, 'estado': 'recortado', 'motivo': 'final cortado' if shot['first'] + rules['after_s'] * fps > segment[1] else '',
                     'tirador_px': int(shot['box'][3] - shot['box'][1]), 'archivo': f'{name}_{number}.mp4',
                     'cuadros': [start, end], 'caja': shot['box'], 'armado': shot['first']})
    return rows


def write_clip(video_path, start, end, fps, out_path):
    '''
    Corta el tramo con ffmpeg en h264 para que se vea en cualquier navegador.
    '''
    command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-ss', f'{start / fps:.3f}', '-i', str(video_path),
               '-frames:v', str(end - start), '-an', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-f', 'mp4', str(out_path)]
    subprocess.run(command, check=True)


def write_sheet(video_path, start, end, fps, box, first, out_path, count=8):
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
        x0, y0, x1, y1 = np.array(box).astype(int)
        cv2.rectangle(image, (x0, y0), (x1, y1), (0, 255, 255), 2)
        image = cv2.resize(image, (480, 270))
        cv2.putText(image, f'{(frame - first) / fps:+.2f}s', (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        tiles.append(image)
    capture.release()
    rows = [np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4) if len(tiles[i:i + 4]) == 4]
    if rows:
        encoded = cv2.imencode('.jpg', np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])[1]
        write_atomic(out_path, lambda tmp: tmp.write_bytes(encoded.tobytes()))


def export_clip(video_path, rows, state):
    '''
    Escribe mp4 y hoja de los recortes nuevos o cambiados; borra los que dejaron de existir.
    '''
    fps = cv2.VideoCapture(str(video_path)).get(cv2.CAP_PROP_FPS)
    exported = state.get('exportado', {})
    wanted = {row['archivo']: row for row in rows if row['estado'] == 'recortado'}

    for file_name in set(exported) - set(wanted):
        for suffix in ('.mp4', '.jpg'):
            (OUT_DIR / file_name).with_suffix(suffix).unlink(missing_ok=True)
        del exported[file_name]

    for file_name, row in wanted.items():
        mp4 = OUT_DIR / file_name
        if exported.get(file_name) == row['cuadros'] and mp4.exists():
            continue
        start, end = row['cuadros']
        write_atomic(mp4, lambda tmp: write_clip(video_path, start, end, fps, tmp))
        write_sheet(video_path, start, end, fps, row['caja'], row['armado'], mp4.with_suffix('.jpg'))
        exported[file_name] = row['cuadros']
    state['exportado'] = exported


def analyze_worker(video_path, threads):
    '''
    Corre en un proceso aparte: analiza un clip y devuelve el error en vez de cortar todo.
    '''
    try:
        return clip_name(video_path), analyze_clip(video_path, threads), None
    except Exception:
        return clip_name(video_path), None, traceback.format_exc()


def write_list(names):
    '''
    Arma lista.csv de cero desde el estado de cada clip, asi nunca quedan filas viejas o repetidas.
    '''
    fields = ['clip', 'tramo_inicio_s', 'tramo_fin_s', 'armado_s', 'inicio_s', 'fin_s', 'estado', 'motivo', 'tirador_px', 'archivo']
    rows = []
    for name in names:
        state = read_state(name)
        if 'error' in state:
            rows.append({'clip': name, 'estado': 'error', 'motivo': state['error'].strip().splitlines()[-1]})
        rows += [{key: row.get(key, '') for key in fields} for row in state.get('decision', [])]

    def write(tmp):
        with open(tmp, 'w', encoding='utf-8', newline='') as target:
            writer = csv.DictWriter(target, fieldnames=fields, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
    write_atomic(OUT_DIR / 'lista.csv', write)
    return rows


def measure(clips, configs, frames=30):
    '''
    Compara combinaciones de procesos por hilos corriendo el analisis sobre los mismos clips.
    '''
    for workers, threads in configs:
        started = time.time()
        with ProcessPoolExecutor(workers) as pool:
            list(pool.map(bench_worker, [(clip, threads, frames) for clip in clips[:workers]]))
        seconds = time.time() - started
        print(f'{workers} procesos x {threads} hilos: {workers * frames / seconds:.2f} cuadros/s', flush=True)


def bench_worker(job):
    '''
    Corre detector y esqueleto sobre los primeros cuadros muestreados de un clip.
    '''
    video_path, threads, frames = job
    detector, pose = load_models(threads)
    capture = cv2.VideoCapture(str(video_path))
    for _ in range(frames):
        for _ in range(STRIDE):
            ok, image = capture.read()
        boxes = np.array([box for box in detector(image)]).reshape(-1, 4)
        boxes = boxes[np.argsort(-(boxes[:, 3] - boxes[:, 1]))[:TOP]]
        if len(boxes):
            pose(image, bboxes=boxes)


def interleave_games(clips):
    '''
    Ordena los clips alternando partidos, para que cortar antes de procesar todos no deje
    afuera estadios enteros: cada estadio tiene su camara en otro lugar.
    '''
    games = {}
    for clip in clips:
        games.setdefault(clip.parent.name, []).append(clip)
    queues = [games[game] for game in sorted(games)]
    ordered = []
    while any(queues):
        ordered += [queue.pop(0) for queue in queues if queue]
    return ordered


def decide_and_export(clip):
    '''
    Decide y exporta un clip ya analizado; deja el error en su estado si algo falla.
        Returns:
            kept (int): recortes del clip.
    '''
    name = clip_name(clip)
    state = read_state(name)
    try:
        state['decision'] = decide_clip(name)
        export_clip(clip, state['decision'], state)
        state.pop('error', None)
    except Exception:
        state['error'] = traceback.format_exc()
    save_state(name, state)
    return sum(row['estado'] == 'recortado' for row in state.get('decision', []))


def main():
    '''
    Analiza en paralelo lo que falta hasta llegar al objetivo de recortes; un clip que falla no
    frena al resto y al volver a correr solo se hace lo pendiente.
    '''
    parser = argparse.ArgumentParser()
    # medido en esta notebook: 3 procesos de 4 hilos rinde apenas mas que uno solo de 6;
    # la cpu se topea por consumo, asi que mas procesos no suman
    parser.add_argument('--workers', type=int, default=3)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--objetivo', type=int, default=50, help='recortes buscados; deja de analizar al llegar')
    parser.add_argument('--rehacer', nargs='+', default=[], help='clips a volver a analizar, por nombre')
    parser.add_argument('--solo-decidir', action='store_true', help='no corre modelos: solo reglas y exportar')
    parser.add_argument('--medir', action='store_true')
    args = parser.parse_args()

    clips = interleave_games(sorted(CLIPS_DIR.glob('*/*.mp4')))
    if args.medir:
        measure(clips, [(1, 6), (2, 6), (3, 4), (4, 4), (5, 3), (7, 2)])
        return

    for name in args.rehacer:
        (ANALYSIS_DIR / f'{name}.npz').unlink(missing_ok=True)
    analyzed = [clip for clip in clips if (ANALYSIS_DIR / f'{clip_name(clip)}.npz').exists()]
    kept = sum(decide_and_export(clip) for clip in analyzed)
    pending = [] if args.solo_decidir else [clip for clip in clips if clip not in analyzed]
    print(f'{len(clips)} clips, {len(analyzed)} ya analizados con {kept} recortes, {len(pending)} sin analizar', flush=True)

    with ProcessPoolExecutor(args.workers) as pool:
        running = {}
        while (pending or running) and (kept < args.objetivo or running):
            # se larga un clip nuevo solo mientras falten recortes
            while pending and len(running) < args.workers and kept < args.objetivo:
                clip = pending.pop(0)
                running[pool.submit(analyze_worker, clip, args.threads)] = clip
            job = next(as_completed(running))
            clip = running.pop(job)
            name, seconds, error = job.result()
            if error:
                state = read_state(name)
                state['error'] = error
                save_state(name, state)
                print(f'{name}: error: {error.strip().splitlines()[-1]}', flush=True)
                continue
            new = decide_and_export(clip)
            kept += new
            print(f'{name}: {seconds:.0f} s, {new} recortes, {kept}/{args.objetivo}', flush=True)

    rows = write_list([clip_name(clip) for clip in clips])
    errors = sum(row['estado'] == 'error' for row in rows)
    print(f'{kept} recortes, {errors} clips con error; detalle en {OUT_DIR / "lista.csv"}', flush=True)


if __name__ == '__main__':
    main()
