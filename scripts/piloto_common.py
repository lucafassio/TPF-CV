'''Rutas, indices de puntos y lectura de los resultados guardados del piloto.'''
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VIDEOS_DIR = ROOT / 'videos'
MODELS_DIR = ROOT / 'data' / 'modelos'
PILOT_DIR = ROOT / 'data' / 'piloto'

# indices de COCO-WholeBody, que es lo que devuelve rtmw
NOSE, LEFT_EYE, RIGHT_EYE = 0, 1, 2
LEFT_EAR, RIGHT_EAR = 3, 4
LEFT_SHOULDER, RIGHT_SHOULDER = 5, 6
LEFT_ELBOW, RIGHT_ELBOW = 7, 8
LEFT_WRIST, RIGHT_WRIST = 9, 10
LEFT_HIP, RIGHT_HIP = 11, 12
LEFT_KNEE, RIGHT_KNEE = 13, 14
LEFT_ANKLE, RIGHT_ANKLE = 15, 16
LEFT_BIG_TOE, LEFT_SMALL_TOE, LEFT_HEEL = 17, 18, 19
RIGHT_BIG_TOE, RIGHT_SMALL_TOE, RIGHT_HEEL = 20, 21, 22
LEFT_HAND_START, RIGHT_HAND_START, HAND_POINTS = 91, 112, 21


def read_jsonl(path):
    '''
    Lee un archivo de resultados y deja la ultima version de cada cuadro.
        Args:
            path (Path): archivo jsonl con una fila por cuadro.
        Returns:
            rows (dict): filas por numero de cuadro, vacio si el archivo no existe.
    '''
    rows = {}
    if not path.exists():
        return rows

    with path.open(encoding='utf-8') as source:

        for line in source:
            # una corrida cortada puede dejar la ultima linea incompleta
            if not line.endswith('\n'):
                continue
            row = json.loads(line)
            rows[row['frame']] = row
    return rows


def load_body(view):
    '''
    Carga las poses de cuerpo guardadas de una vista como arrays ordenados por cuadro.
        Args:
            view (str): nombre del video sin extension.
        Returns:
            body (dict): frames, times, boxes, points y scores; cuadros sin persona quedan en NaN.
    '''
    return load_body_file(PILOT_DIR / view / 'cuerpo.jsonl')


def load_body_file(path):
    """Read the stored detections from a caller-supplied JSONL path."""
    rows = read_jsonl(path)
    frames = sorted(rows)
    points = np.full((len(frames), 133, 2), np.nan)
    scores = np.full((len(frames), 133), np.nan)
    boxes = np.full((len(frames), 4), np.nan)

    for i, frame in zip(range(len(frames)), frames):
        row = rows[frame]
        if row['box'] is None:
            continue
        points[i] = row['points']
        scores[i] = row['scores']
        boxes[i] = row['box']

    times = np.array([rows[frame]['time_s'] for frame in frames])
    return {'frames': np.array(frames), 'times': times, 'boxes': boxes, 'points': points, 'scores': scores}


def load_view(view, crop_name='base', stride=1):
    '''
    Carga cuerpo y mano de una vista dejando solo los cuadros que tienen ambos.
        Args:
            view (str): nombre del video sin extension.
            crop_name (str): nombre del recorte con el que se corrio el modelo de mano.
            stride (int): se conserva uno de cada stride cuadros, util si la corrida sigue en curso.
        Returns:
            body (dict): poses de cuerpo alineadas.
            hands (dict): puntos de mano alineados.
    '''
    body, hands = load_body(view), load_hands(view, crop_name)
    common = np.intersect1d(body['frames'], hands['frames'])
    common = common[common % stride == 0]
    keep_body = np.isin(body['frames'], common)
    keep_hands = np.isin(hands['frames'], common)
    body = {key: values[keep_body] for key, values in body.items()}
    hands = {'frames': common, 'left': {key: values[keep_hands] for key, values in hands['left'].items()}, 'right': {key: values[keep_hands] for key, values in hands['right'].items()}}
    return body, hands


def load_hands(view, crop_name='base'):
    '''
    Carga los puntos del modelo de mano guardados de una vista, alineados por cuadro.
        Args:
            view (str): nombre del video sin extension.
            crop_name (str): nombre del recorte con el que se corrio el modelo de mano.
        Returns:
            hands (dict): frames y, para cada lado, boxes, points y scores.
    '''
    rows = read_jsonl(PILOT_DIR / view / f'mano_{crop_name}.jsonl')
    frames = sorted(rows)
    hands = {'frames': np.array(frames)}

    for side in ['left', 'right']:
        points = np.full((len(frames), HAND_POINTS, 2), np.nan)
        scores = np.full((len(frames), HAND_POINTS), np.nan)
        boxes = np.full((len(frames), 4), np.nan)

        for i, frame in zip(range(len(frames)), frames):
            hand = rows[frame][side]
            if hand is None:
                continue
            points[i] = hand['points']
            scores[i] = hand['scores']
            boxes[i] = hand['box']
        hands[side] = {'points': points, 'scores': scores, 'boxes': boxes}
    return hands
