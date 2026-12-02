'''Calcula los chequeos sobre los puntos guardados del piloto, mide su ruido y arma imagenes para revisar a ojo.'''
import argparse
import json

import cv2
import numpy as np

import piloto_common as pc
from spl_common import angle, signed

PROFILE_VIEW = 'test1_perfil'
BACK_VIEW = 'test1_trasera'
FOLLOW_S = 0.2
ONSET_SMOOTH_S = 0.1
ONSET_SEARCH_S = 0.6
OUT_DIR = pc.PILOT_DIR / 'revision'

# tiro derecho: la mano de tiro es la derecha y el perfil se filma de ese lado, mirando a +x
FINGERS = [[0, 1, 2, 3, 4], [0, 5, 6, 7, 8], [0, 9, 10, 11, 12], [0, 13, 14, 15, 16], [0, 17, 18, 19, 20]]
BODY_LINES = [(pc.RIGHT_SHOULDER, pc.RIGHT_ELBOW), (pc.RIGHT_ELBOW, pc.RIGHT_WRIST), (pc.LEFT_SHOULDER, pc.LEFT_ELBOW), (pc.LEFT_ELBOW, pc.LEFT_WRIST), (pc.RIGHT_SHOULDER, pc.RIGHT_HIP), (pc.LEFT_SHOULDER, pc.LEFT_HIP), (pc.RIGHT_SHOULDER, pc.LEFT_SHOULDER), (pc.RIGHT_HIP, pc.LEFT_HIP), (pc.RIGHT_HIP, pc.RIGHT_KNEE), (pc.RIGHT_KNEE, pc.RIGHT_ANKLE), (pc.LEFT_HIP, pc.LEFT_KNEE), (pc.LEFT_KNEE, pc.LEFT_ANKLE), (pc.RIGHT_ANKLE, pc.RIGHT_HEEL), (pc.RIGHT_HEEL, pc.RIGHT_BIG_TOE), (pc.LEFT_ANKLE, pc.LEFT_HEEL), (pc.LEFT_HEEL, pc.LEFT_BIG_TOE), (pc.NOSE, pc.LEFT_EYE), (pc.NOSE, pc.RIGHT_EYE)]

# medio ancho del rango aceptable de cada chequeo, para comparar con el ruido
SOURCE_SERIES = {'hombro_90': 'axila', 'codo_armado': 'codo', 'brazo_final': 'brazo_horizontal', 'pierde_fuerza': 'rodilla', 'codo_estirado': 'codo'}
MARGINS = {'llegada_coordinada_ms': 100, 'arranque_coordinado_ms': 200, 'hombro_90': 10, 'codo_armado': 17.5, 'tronco_quebrado': 5, 'cuerpo_inclinado': 6.25, 'brazo_final': 7.5, 'pierde_fuerza': 20, 'codo_estirado': 10, 'frente': None, 'pie_adelantado': 1.35, 'antebrazo': 12.5, 'codo_cuerpo': 7.5, 'brazo_aro': 7.5, 'apertura_pies': 10}


# puntos medios agregados despues de los 133 del modelo: el video dibuja con ellos el eje del cuerpo que se mide
MID_SHOULDER, MID_HIP, MID_ANKLE = 133, 134, 135

# orden y rangos de docs/tecnica-objetivo/tabla.md; low y high son los limites aceptados
CHECK_RULES = [
    {'key': 'llegada_coordinada_ms', 'name': 'Llegada coordinada', 'na': 'sin pelota no hay liberacion'},
    {'key': 'arranque_coordinado_ms', 'name': 'Arranque coordinado', 'unit': 'ms', 'high': 200, 'high_weight': 'fundamental', 'high_text': 'piernas, tronco y brazo arrancan separados', 'view': 'perfil', 'event': 'inicio_concentrico'},
    {'key': 'hombro_90', 'name': 'Hombro a 90', 'unit': 'grados', 'low': 80, 'high': 100, 'low_weight': 'normal', 'high_weight': 'normal', 'low_text': 'brazo bajo respecto del cuerpo', 'high_text': 'brazo alto respecto del cuerpo', 'view': 'perfil', 'event': 'inicio_lanzamiento'},
    {'key': 'codo_armado', 'name': 'Codo en el armado', 'unit': 'grados', 'low': 55, 'high': 95, 'low_weight': 'leve', 'high_weight': 'fundamental', 'low_text': 'codo muy cerrado', 'high_text': 'codo muy abierto', 'view': 'perfil', 'event': 'inicio_lanzamiento'},
    {'key': 'antebrazo', 'name': 'Antebrazo alineado', 'unit': 'grados', 'low': -25, 'high': 3, 'low_weight': 'leve', 'high_weight': 'fundamental', 'low_text': 'antebrazo hacia adentro', 'high_text': 'antebrazo hacia afuera', 'view': 'atras', 'event': 'inicio_lanzamiento'},
    {'key': 'codo_cuerpo', 'name': 'Codo cerca del cuerpo', 'unit': 'grados', 'low': -5, 'high': 10, 'low_weight': 'normal', 'high_weight': 'leve', 'low_text': 'codo muy adentro', 'high_text': 'codo abierto', 'view': 'atras', 'event': 'inicio_concentrico'},
    {'key': 'dedo_medio', 'name': 'Dedo medio sobre el diametro', 'na': 'hace falta la pelota'},
    {'key': 'tronco_quebrado', 'name': 'Tronco quebrado', 'unit': 'grados', 'low': -5, 'high': 5, 'low_weight': 'normal', 'high_weight': 'normal', 'low_text': 'tronco hacia atras', 'high_text': 'tronco hacia adelante', 'view': 'perfil', 'event': 'rodilla_maxima'},
    {'key': 'cuerpo_inclinado', 'name': 'Cuerpo inclinado entero', 'unit': 'grados', 'low': -5, 'high': 7.5, 'low_weight': 'normal', 'high_weight': 'normal', 'low_text': 'cuerpo hacia atras', 'high_text': 'cuerpo hacia adelante', 'view': 'perfil', 'event': 'inclinacion_maxima'},
    {'key': 'brazo_final', 'name': 'Brazo final', 'unit': 'grados', 'low': 45, 'high': 60, 'low_weight': 'normal', 'high_weight': 'leve', 'low_text': 'brazo bajo', 'high_text': 'brazo muy alto', 'view': 'perfil', 'event': 'brazo_extendido'},
    {'key': 'brazo_aro', 'name': 'Brazo derecho al aro', 'unit': 'grados', 'low': -5, 'high': 10, 'low_weight': 'fundamental', 'high_weight': 'fundamental', 'low_text': 'brazo termina hacia adentro', 'high_text': 'brazo termina hacia afuera', 'view': 'atras', 'event': 'brazo_extendido'},
    {'key': 'pierde_fuerza', 'name': 'Pierde fuerza / baja mucho', 'unit': 'grados', 'low': 100, 'high': 140, 'low_weight': 'leve', 'high_weight': 'leve', 'low_text': 'baja mucho', 'high_text': 'pierde fuerza', 'view': 'perfil', 'event': 'fondo'},
    {'key': 'codo_estirado', 'name': 'Codo estirado', 'unit': 'grados', 'low': 160, 'low_weight': 'normal', 'low_text': 'brazo corto', 'view': 'perfil', 'event': 'brazo_extendido'},
    {'key': 'frente', 'name': 'Liberacion sobre la frente', 'na': 'sin pelota no hay liberacion'},
    {'key': 'apertura_pies', 'name': 'Apertura de pies', 'unit': 'grados', 'low': -5, 'high': 15, 'low_weight': 'leve', 'high_weight': 'leve', 'low_text': 'puntas hacia adentro', 'high_text': 'pies muy abiertos', 'view': 'atras', 'event': 'fondo'},
    {'key': 'pie_adelantado', 'name': 'Pie adelantado', 'unit': '% largo', 'low': 3.9, 'high': 6.6, 'low_weight': 'leve', 'high_weight': 'leve', 'low_text': 'pie de tiro poco adelantado', 'high_text': 'pie de tiro muy adelantado', 'view': 'perfil', 'event': 'fondo'},
    {'key': 'mano_firme', 'name': 'Mano firme', 'na': 'falta fijar numeros con modelo de mano'},
    {'key': 'dedos_separados', 'name': 'Dedos separados', 'na': 'falta fijar numeros con modelo de mano'},
    {'key': 'mano_apoyo', 'name': 'Mano y brazo de apoyo', 'na': 'sin definir, hace falta la pelota'},
]


def judge_check(rule, measure):
    '''
    Compara el numero de un tiro con el rango aceptado de su chequeo.
        Args:
            rule (dict): regla del chequeo en CHECK_RULES.
            measure (dict): valores del tiro por chequeo.
        Returns:
            verdict (dict): estado ok, corregir o NA, valor y texto de la correccion.
    '''
    if 'na' in rule:
        return {'state': 'NA', 'value': None, 'text': rule['na'], 'weight': None}
    value = float(measure[rule['key']])
    if not np.isfinite(value):
        return {'state': 'NA', 'value': None, 'text': 'medicion fallida', 'weight': None}
    if 'low' in rule and value < rule['low']:
        return {'state': 'corregir', 'value': round(value, 1), 'text': rule['low_text'], 'weight': rule['low_weight']}
    if 'high' in rule and value > rule['high']:
        return {'state': 'corregir', 'value': round(value, 1), 'text': rule['high_text'], 'weight': rule['high_weight']}
    return {'state': 'ok', 'value': round(value, 1), 'text': '', 'weight': None}


def to_up(points):
    '''
    Da vuelta el eje y para usar las mismas formulas que sobre SPL, con v hacia arriba.
        Args:
            points (np.ndarray): puntos en coordenadas de imagen.
        Returns:
            flipped (np.ndarray): puntos con y invertida.
    '''
    flipped = points.copy()
    flipped[..., 1] = -flipped[..., 1]
    return flipped


def middle(points, a, b):
    '''
    Calcula el punto medio entre dos puntos de cada cuadro.
        Args:
            points (np.ndarray): puntos por cuadro.
            a (int): indice del primer punto.
            b (int): indice del segundo punto.
        Returns:
            midpoint (np.ndarray): punto medio por cuadro.
    '''
    return (points[:, a] + points[:, b]) / 2


def forehead_height(points):
    """Estimar la altura de la frente y el largo nariz–tobillos, con y hacia arriba."""
    ankles = middle(points, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
    length = np.linalg.norm(points[:, pc.NOSE] - ankles, axis=1)
    eyes = middle(points, pc.LEFT_EYE, pc.RIGHT_EYE)
    return eyes[:, 1] + 0.046 * length, length


def smooth(values, window):
    '''
    Suaviza una serie con media movil solo para ubicar eventos, nunca para medir.
        Args:
            values (np.ndarray): serie por cuadro.
            window (int): cuadros de la ventana.
        Returns:
            smoothed (np.ndarray): serie suavizada del mismo largo.
    '''
    return np.convolve(np.pad(values, window // 2, mode='edge'), np.ones(window) / window, 'valid')[:len(values)]


def axilla_angle(torso, upper_arm):
    """Ángulo del brazo superior respecto del tronco apuntando hacia abajo."""
    return 180 - angle(torso, upper_arm)


def arm_elevation(arm, *, either_direction=False):
    """Inclinación hombro-muñeca con el eje vertical positivo hacia arriba."""
    horizontal = np.abs(arm[..., 0]) if either_direction else arm[..., 0]
    return np.degrees(np.arctan2(arm[..., 1], horizontal))


def profile_leg_trunk_angles(points, side):
    """Ángulos de rodilla de tiro y tronco vistos de perfil."""
    if side == 'izquierda':
        hip, knee, ankle = pc.LEFT_HIP, pc.LEFT_KNEE, pc.LEFT_ANKLE
    else:
        hip, knee, ankle = pc.RIGHT_HIP, pc.RIGHT_KNEE, pc.RIGHT_ANKLE
    hips = middle(points, pc.LEFT_HIP, pc.RIGHT_HIP)
    knees = middle(points, pc.LEFT_KNEE, pc.RIGHT_KNEE)
    torso = middle(points, pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER) - hips
    with np.errstate(invalid='ignore', divide='ignore'):
        return {
            'rodilla': angle(points[:, hip] - points[:, knee], points[:, ankle] - points[:, knee]),
            'tronco': angle(torso, knees - hips),
        }


def profile_posture_series(points, side, forward=1):
    """Medir la postura de perfil con y hacia arriba y signo positivo hacia el aro."""
    shoulder = middle(points, pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER)
    hip = middle(points, pc.LEFT_HIP, pc.RIGHT_HIP)
    ankle = middle(points, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
    torso, legs, body = shoulder - hip, hip - ankle, shoulder - ankle
    length = np.linalg.norm(points[:, pc.NOSE] - ankle, axis=1)
    lead, other = (pc.LEFT_ANKLE, pc.RIGHT_ANKLE) if side == 'izquierda' else (pc.RIGHT_ANKLE, pc.LEFT_ANKLE)
    advance = 100 * forward * (points[:, lead, 0] - points[:, other, 0])
    return {
        'tronco_quebrado': np.where((torso[:, 1] > 0) & (legs[:, 1] > 0), -forward * signed(legs, torso), np.nan),
        'cuerpo_inclinado': np.where(body[:, 1] > 0, -forward * signed(np.array([0, 1]), body), np.nan),
        'pie_adelantado': np.divide(advance, length, out=np.full_like(length, np.nan), where=length > 0),
    }


def build_profile_series(body, hands):
    '''
    Calcula por cuadro cada numero medible desde perfil.
        Args:
            body (dict): poses de cuerpo de la vista.
            hands (dict): puntos del modelo de mano de la vista.
        Returns:
            series (dict): serie por nombre de chequeo o senal.
    '''
    p = to_up(body['points'])
    shoulder, hip = middle(p, pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER), middle(p, pc.LEFT_HIP, pc.RIGHT_HIP)
    axis = shoulder - hip
    r_shoulder, r_elbow, r_wrist = p[:, pc.RIGHT_SHOULDER], p[:, pc.RIGHT_ELBOW], p[:, pc.RIGHT_WRIST]
    forehead, nose_ankle = forehead_height(p)
    series = {
        **profile_leg_trunk_angles(p, 'derecha'),
        **profile_posture_series(p, 'derecha'),
        'codo': angle(r_shoulder - r_elbow, r_wrist - r_elbow),
        'axila': axilla_angle(axis, r_elbow - r_shoulder),
        'brazo_horizontal': arm_elevation(r_wrist - r_shoulder),
        'frente': (r_wrist[:, 1] - forehead) / nose_ankle,
        'muneca_y': r_wrist[:, 1],
        'muneca_relativa': (r_wrist[:, 1] - r_shoulder[:, 1]) / np.linalg.norm(axis, axis=1),
    }
    series.update(build_hand_series(p, hands, 'right'))
    return series


def build_back_series(body, hands):
    '''
    Calcula por cuadro cada numero medible desde atras; positivo es hacia afuera de la mano de tiro.
        Args:
            body (dict): poses de cuerpo de la vista.
            hands (dict): puntos del modelo de mano de la vista.
        Returns:
            series (dict): serie por nombre de chequeo o senal.
    '''
    p = to_up(body['points'])
    shoulder, hip, ankle = middle(p, pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER), middle(p, pc.LEFT_HIP, pc.RIGHT_HIP), middle(p, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
    axis = shoulder - hip
    r_shoulder, r_elbow, r_wrist = p[:, pc.RIGHT_SHOULDER], p[:, pc.RIGHT_ELBOW], p[:, pc.RIGHT_WRIST]
    nose_ankle = np.linalg.norm(p[:, pc.NOSE] - ankle, axis=1)
    vertical = np.tile([0, 1.0], (len(p), 1))
    # cada pie medido contra el frente de la imagen, positivo con la punta hacia afuera
    right_foot = -signed(vertical, p[:, pc.RIGHT_BIG_TOE] - p[:, pc.RIGHT_HEEL])
    left_foot = signed(vertical, p[:, pc.LEFT_BIG_TOE] - p[:, pc.LEFT_HEEL])
    series = {
        'codo_cuerpo': signed(-axis, r_elbow - r_shoulder),
        'antebrazo': -signed(axis, r_wrist - r_elbow),
        'brazo_aro': -signed(axis, r_wrist - r_shoulder),
        'apertura_pies': (right_foot + left_foot) / 2,
        'pie_der': right_foot,
        'pie_izq': left_foot,
        'largo_pie_der': np.linalg.norm(p[:, pc.RIGHT_BIG_TOE] - p[:, pc.RIGHT_HEEL], axis=1),
        'muneca_relativa': (r_wrist[:, 1] - r_shoulder[:, 1]) / np.linalg.norm(axis, axis=1),
    }
    series.update(build_hand_series(p, hands, 'right'))
    return series


def build_hand_series(p, hands, side):
    '''
    Calcula las senales de mano fina con el modelo de mano.
        Args:
            p (np.ndarray): puntos del cuerpo con y hacia arriba.
            hands (dict): puntos del modelo de mano de la vista.
            side (str): lado de la mano de tiro.
        Returns:
            series (dict): tamano en pixeles, angulo dorsal y separacion de dedos por cuadro.
    '''
    hand = to_up(hands[side]['points'])
    wrist = p[:, pc.RIGHT_WRIST if side == 'right' else pc.LEFT_WRIST]
    elbow = p[:, pc.RIGHT_ELBOW if side == 'right' else pc.LEFT_ELBOW]
    knuckles = (hand[:, 5] + hand[:, 17]) / 2

    # si la muneca del modelo de mano se aleja de la del cuerpo, el modelo salto a otra cosa
    forearm_length = np.linalg.norm(wrist - elbow, axis=1)
    wrist_matches = np.linalg.norm(hand[:, 0] - wrist, axis=1) < 0.35 * forearm_length
    scores = hands[side]['scores']
    scored = wrist_matches & ~np.isnan(scores).all(axis=1)
    mean_score = np.full(len(hand), np.nan)
    mean_score[scored] = np.nanmean(scores[scored], axis=1)
    signals = {
        'mano_px': np.linalg.norm(hand[:, 12] - hand[:, 0], axis=1),
        'mano_score': mean_score,
        'mano_firme': 180 - signed(wrist - elbow, knuckles - wrist),
        'dedos_separados': angle(hand[:, 8] - hand[:, 5], hand[:, 20] - hand[:, 17]),
    }

    for name in signals:
        signals[name] = np.where(wrist_matches, signals[name], np.nan)
    signals['mano_coincide'] = wrist_matches
    return signals


def estimate_jitter(values, times):
    '''
    Estima el ruido cuadro a cuadro con la segunda diferencia, que casi no ve el movimiento real a 60 fps.
        Args:
            values (np.ndarray): serie por cuadro.
            times (np.ndarray): tiempos en segundos.
        Returns:
            jitter (float): desvio robusto del ruido.
    '''
    consecutive = np.isclose(np.diff(times), np.median(np.diff(times)), atol=0.005)
    second = values[2:] - 2 * values[1:-1] + values[:-2]
    second = second[consecutive[1:] & consecutive[:-1]]
    return float(1.4826 * np.nanmedian(np.abs(second - np.nanmedian(second))) / np.sqrt(6))


def find_rise_start(values, low, high, fps):
    '''
    Encuentra el arranque de la ultima subida de una serie, igual que sobre SPL.
        Args:
            values (np.ndarray): serie por cuadro.
            low (int): primer cuadro de la ventana.
            high (int): ultimo cuadro de la ventana.
            fps (float): cuadros por segundo reales.
        Returns:
            start (int): cuadro de arranque.
    '''
    speed = np.gradient(smooth(values, max(3, int(0.08 * fps) | 1)))
    start = low + int(np.nanargmax(speed[low:high + 1]))
    threshold = 0.1 * speed[start]

    while start > low and speed[start - 1] >= threshold:
        start -= 1
    return start


def find_shots(series, times, release_window=None):
    '''
    Ubica los eventos de cada tiro desde perfil; sin pelota, la liberacion es solo un reemplazo.
        Args:
            series (dict): series de perfil.
            times (np.ndarray): tiempos en segundos.
            release_window (tuple, optional): rango de cuadros donde buscar la liberación de un recorte ya ubicado.
        Returns:
            shots (list): diccionarios con el cuadro de cada evento.
    '''
    fps = 1 / np.median(np.diff(times))
    knee = smooth(series['rodilla'], max(3, int(0.08 * fps) | 1))
    elbow = smooth(series['codo'], max(3, int(0.08 * fps) | 1))
    low_knee = knee < 145
    edges = np.flatnonzero(np.diff(np.r_[False, low_knee, False]))
    shots = []

    for start, end in zip(edges[::2], edges[1::2]):
        bottom = start + int(np.nanargmin(knee[start:end]))
        low = max(bottom, release_window[0]) if release_window else bottom
        high = release_window[1] if release_window else bottom + int(1.2 * fps)
        limit = min(high, len(knee) - 2)
        if low > limit:
            continue
        elbow_speed = np.gradient(elbow)
        # la mayor velocidad de apertura del codo reemplaza a la liberacion mientras no haya pelota
        release = low + int(np.nanargmax(elbow_speed[low:limit + 1]))
        if release_window and elbow_speed[release] <= 0:
            continue
        concentric = find_rise_start(series['muneca_y'], max(bottom - int(0.6 * fps), 0), release, fps)
        launch = find_rise_start(series['codo'], concentric, release, fps)
        follow = min(release + int(FOLLOW_S * fps), len(knee) - 1)
        extended = release + int(np.nanargmax(series['codo'][release:follow + 1]))
        leaning = series['cuerpo_inclinado'][concentric:release + 1]
        most_leaned = concentric + int(np.nanargmax(np.abs(leaning)))
        knee_top = bottom + int(np.nanargmax(knee[bottom:follow + 1]))
        shots.append({'fondo': bottom, 'inicio_concentrico': concentric, 'inicio_lanzamiento': launch, 'liberacion_reemplazo': release, 'brazo_extendido': extended, 'rodilla_maxima': knee_top, 'inclinacion_maxima': most_leaned, 'fin_seguimiento': follow})
    return shots


def onset_speed(values, times):
    # La ventana se expresa en tiempo para adaptarse a la cadencia de muestreo.
    window = max(3, int(round(ONSET_SMOOTH_S / np.median(np.diff(times)))) | 1)
    return np.gradient(smooth(values, window), times)


def find_onset(values, times, low, high):
    '''
    Encuentra cuando arranca la subida mas rapida, yendo hacia atras hasta el 20% de su velocidad.
        Args:
            values (np.ndarray): serie por cuadro.
            times (np.ndarray): tiempos en segundos.
            low (int): primer cuadro de la ventana.
            high (int): ultimo cuadro de la ventana.
        Returns:
            onset_s (float): tiempo de arranque, o NaN si la serie nunca sube o el arranque queda antes de la ventana.
    '''
    speed = onset_speed(values, times)
    if not np.isfinite(speed[low:high + 1]).any() or np.nanmax(speed[low:high + 1]) <= 0:
        return np.nan
    index = low + int(np.nanargmax(speed[low:high + 1]))
    threshold = 0.2 * speed[index]

    while index > low and speed[index - 1] >= threshold:
        index -= 1
    if index == low:
        return np.nan

    # el cruce se interpola para no quedar atado al paso entre cuadros
    fraction = (threshold - speed[index - 1]) / (speed[index] - speed[index - 1])
    return times[index - 1] + fraction * (times[index] - times[index - 1])


def measure_shot(shot, profile, back, profile_times, back_times, offset_s):
    '''
    Calcula un numero por chequeo para un tiro.
        Args:
            shot (dict): cuadros de cada evento en perfil.
            profile (dict): series de perfil.
            back (dict): series de atras.
            profile_times (np.ndarray): tiempos de perfil.
            back_times (np.ndarray): tiempos de atras.
            offset_s (float): segundos que hay que restar a perfil para llegar a atras.
        Returns:
            values (dict): valor por chequeo.
    '''
    def to_back(event):
        return int(np.argmin(np.abs(back_times - (profile_times[shot[event]] - offset_s))))

    return {
        **measure_profile_shot(shot, profile, profile_times),
        'antebrazo': back['antebrazo'][to_back('inicio_lanzamiento')],
        'codo_cuerpo': back['codo_cuerpo'][to_back('inicio_concentrico')],
        'brazo_aro': back['brazo_aro'][to_back('brazo_extendido')],
        'apertura_pies': back['apertura_pies'][to_back('fondo')],
    }


def measure_profile_shot(shot, profile, profile_times):
    '''Calcula los chequeos que se pueden medir desde perfil.'''
    launch, release, extended = shot['inicio_lanzamiento'], shot['liberacion_reemplazo'], shot['brazo_extendido']
    follow, bottom = shot['fin_seguimiento'], shot['fondo']
    fps = 1 / np.median(np.diff(profile_times))

    # se busca desde antes del fondo: el brazo puede arrancar antes de que empiece la subida
    search_start = max(bottom - int(ONSET_SEARCH_S * fps), 0)
    starts = [find_onset(profile[name], profile_times, search_start, release) for name in ['rodilla', 'tronco', 'axila']]
    return {
        'llegada_coordinada_ms': 1000 * (profile_times[shot['rodilla_maxima']] - profile_times[release]),
        'arranque_coordinado_ms': 1000 * (max(starts) - min(starts)),
        'hombro_90': profile['axila'][launch],
        'codo_armado': profile['codo'][launch],
        'tronco_quebrado': profile['tronco_quebrado'][shot['rodilla_maxima']],
        'cuerpo_inclinado': profile['cuerpo_inclinado'][shot['inclinacion_maxima']],
        'brazo_final': profile['brazo_horizontal'][extended],
        'pierde_fuerza': profile['rodilla'][bottom],
        'codo_estirado': np.nanmax(profile['codo'][release:follow + 1]),
        'frente': profile['frente'][release],
        'pie_adelantado': profile['pie_adelantado'][bottom],
    }


def find_view_offset(profile, back, profile_times, back_times):
    '''
    Mide el desfase entre vistas con la altura de la muneca sobre el hombro, que no depende de la camara.
        Args:
            profile (dict): series de perfil.
            back (dict): series de atras.
            profile_times (np.ndarray): tiempos de perfil.
            back_times (np.ndarray): tiempos de atras.
        Returns:
            offset_s (float): segundos a restar en perfil para llegar a atras.
            correlation (float): correlacion en ese desfase.
    '''
    grid = np.arange(0, min(profile_times[-1], back_times[-1]), 1 / 60)
    a = np.interp(grid, profile_times, np.nan_to_num(profile['muneca_relativa'], nan=np.nanmedian(profile['muneca_relativa'])))
    b = np.interp(grid, back_times, np.nan_to_num(back['muneca_relativa'], nan=np.nanmedian(back['muneca_relativa'])))
    a, b = (a - a.mean()) / a.std(), (b - b.mean()) / b.std()
    lags = np.arange(-120, 121)
    scores = []

    for lag in lags:
        x, y = a[max(lag, 0):], b[max(-lag, 0):]
        size = min(len(x), len(y))
        scores.append(float(np.dot(x[:size], y[:size]) / size))
    best = int(np.argmax(scores))
    return lags[best] / 60, scores[best]


def summarize_points(body):
    '''
    Resume confianza por grupo de puntos y estabilidad de largos de segmentos.
        Args:
            body (dict): poses de cuerpo de la vista.
        Returns:
            summary (dict): porcentaje con score >= 0.3 y coeficiente de variacion por segmento.
    '''
    groups = {'cuerpo': range(0, 17), 'pies': range(17, 23), 'mano_izq_rtmw': range(91, 112), 'mano_der_rtmw': range(112, 133)}
    summary = {'score_mayor_03_pct': {}, 'cv_largos_pct': {}}

    for name, indices in groups.items():
        summary['score_mayor_03_pct'][name] = round(float(100 * np.nanmean(body['scores'][:, list(indices)] >= 0.3)), 1)
    points = body['points']
    segments = {'brazo_der': (pc.RIGHT_SHOULDER, pc.RIGHT_ELBOW), 'antebrazo_der': (pc.RIGHT_ELBOW, pc.RIGHT_WRIST), 'muslo_der': (pc.RIGHT_HIP, pc.RIGHT_KNEE), 'pierna_der': (pc.RIGHT_KNEE, pc.RIGHT_ANKLE)}

    for name, (a, b) in segments.items():
        lengths = np.linalg.norm(points[:, a] - points[:, b], axis=1)
        summary['cv_largos_pct'][name] = round(float(100 * np.nanstd(lengths) / np.nanmean(lengths)), 1)
    return summary


def compare_hand_models(body, hands):
    '''
    Compara la mano de rtmw con la del modelo de mano, en proporcion al tamano de la mano.
        Args:
            body (dict): poses de cuerpo de la vista.
            hands (dict): puntos del modelo de mano de la vista.
        Returns:
            comparison (dict): diferencia mediana y tamano mediano por lado.
    '''
    comparison = {}
    starts = {'left': pc.LEFT_HAND_START, 'right': pc.RIGHT_HAND_START}

    for side, start in starts.items():
        rtmw = body['points'][:, start:start + pc.HAND_POINTS]
        hand = hands[side]['points']
        size = np.linalg.norm(hand[:, 12] - hand[:, 0], axis=1)
        distance = np.nanmean(np.linalg.norm(rtmw - hand, axis=2), axis=1)
        comparison[side] = {'tamano_px_mediana': round(float(np.nanmedian(size)), 1), 'tamano_px_p5_p95': np.round(np.nanpercentile(size, [5, 95]), 1).tolist(), 'diferencia_entre_modelos_pct_mano': round(float(100 * np.nanmedian(distance / size)), 1), 'score_medio': round(float(np.nanmean(hands[side]['scores'])), 3)}
    return comparison


def draw_body(image, points, scores):
    '''
    Dibuja el esqueleto; los puntos con score bajo quedan en rojo para detectarlos a ojo.
        Args:
            image (np.ndarray): cuadro.
            points (np.ndarray): puntos del cuadro.
            scores (np.ndarray): confianza de cada punto.
        Returns:
            canvas (np.ndarray): copia con el dibujo.
    '''
    canvas = image.copy()

    for a, b in BODY_LINES:
        cv2.line(canvas, tuple(points[a].astype(int)), tuple(points[b].astype(int)), (255, 200, 0), 1, cv2.LINE_AA)

    for index in sorted({point for line in BODY_LINES for point in line}):
        color = (0, 255, 0) if scores[index] >= 0.3 else (0, 0, 255)
        cv2.circle(canvas, tuple(points[index].astype(int)), 2, color, -1, cv2.LINE_AA)
    return canvas


def draw_hand_crop(image, hand_points, rtmw_points, box, size=300):
    '''
    Agranda el recorte de la mano y dibuja el modelo de mano en verde y rtmw en naranja.
        Args:
            image (np.ndarray): cuadro.
            hand_points (np.ndarray): 21 puntos del modelo de mano.
            rtmw_points (np.ndarray): 21 puntos de rtmw.
            box (np.ndarray): recorte en coordenadas del cuadro.
            size (int): lado de salida en pixeles.
        Returns:
            crop (np.ndarray): recorte agrandado con los puntos.
    '''
    x1, y1, x2, y2 = box.astype(int)
    crop = cv2.resize(image[y1:y2, x1:x2], (size, size), interpolation=cv2.INTER_CUBIC)
    scale = np.array([size / max(x2 - x1, 1), size / max(y2 - y1, 1)])
    origin = np.array([x1, y1])

    for points, color in [(rtmw_points, (0, 150, 255)), (hand_points, (0, 255, 0))]:
        scaled = ((points - origin) * scale).astype(int)

        for finger in FINGERS:

            for a, b in zip(finger[:-1], finger[1:]):
                cv2.line(crop, tuple(scaled[a]), tuple(scaled[b]), color, 1, cv2.LINE_AA)
    return crop


def read_frame(capture, frame):
    '''
    Lee un cuadro puntual del video.
        Args:
            capture (cv2.VideoCapture): video abierto.
            frame (int): numero de cuadro.
        Returns:
            image (np.ndarray): imagen del cuadro.
    '''
    capture.set(cv2.CAP_PROP_POS_FRAMES, frame)
    ok, image = capture.read()
    if not ok:
        raise ValueError(f'no se pudo leer el cuadro {frame}')
    return image


def write_review_sheets(view, body, hands, indices_by_shot, crop_name):
    '''
    Guarda hojas de contacto con esqueleto y con manos para revisar los puntos a ojo.
        Args:
            view (str): nombre de la vista.
            body (dict): poses de cuerpo.
            hands (dict): puntos del modelo de mano.
            indices_by_shot (list): por tiro, indices de los eventos a mostrar.
            crop_name (str): nombre del recorte, para no pisar la hoja de otro recorte.
    '''
    capture = cv2.VideoCapture(str(pc.VIDEOS_DIR / f'{view}.mp4'))
    body_rows, hand_rows = [], []

    for shot_number, indices in zip(range(1, len(indices_by_shot) + 1), indices_by_shot):
        body_row, hand_row = [], []

        for event, index in indices.items():
            image = read_frame(capture, int(body['frames'][index]))
            if not np.isfinite(body['points'][index]).all():
                continue
            canvas = draw_body(image, body['points'][index], body['scores'][index])
            label = f'{shot_number} {event[:12]} {body["times"][index]:.2f}s'
            cv2.putText(canvas, label, (5, 22), 0, 0.55, (0, 255, 255), 2)
            body_row.append(canvas)

            for side, start in [('right', pc.RIGHT_HAND_START), ('left', pc.LEFT_HAND_START)]:
                crop = draw_hand_crop(image, hands[side]['points'][index], body['points'][index, start:start + pc.HAND_POINTS], hands[side]['boxes'][index])
                cv2.putText(crop, f'{shot_number} {event[:12]} {side}', (5, 20), 0, 0.5, (0, 255, 255), 1)
                hand_row.append(crop)
        body_rows.append(np.hstack(body_row))
        hand_rows.append(np.hstack(hand_row))
    capture.release()
    cv2.imwrite(str(OUT_DIR / f'{view}_cuerpo.jpg'), np.vstack(body_rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
    cv2.imwrite(str(OUT_DIR / f'{view}_mano_{crop_name}.jpg'), np.vstack(hand_rows), [cv2.IMWRITE_JPEG_QUALITY, 85])


def analyze(crop_name, stride):
    '''
    Corre el analisis completo desde lo guardado, sin dibujar ni escribir nada.
        Args:
            crop_name (str): nombre del recorte de mano.
            stride (int): se conserva uno de cada stride cuadros.
        Returns:
            analysis (dict): poses, series, eventos, valores y veredictos por tiro.
    '''
    profile_body, profile_hands = pc.load_view(PROFILE_VIEW, crop_name, stride)
    back_body, back_hands = pc.load_view(BACK_VIEW, crop_name, stride)
    profile_times, back_times = profile_body['times'], back_body['times']
    profile = build_profile_series(profile_body, profile_hands)
    back = build_back_series(back_body, back_hands)
    offset_s, correlation = find_view_offset(profile, back, profile_times, back_times)
    shots = find_shots(profile, profile_times)
    measures = [measure_shot(shot, profile, back, profile_times, back_times, offset_s) for shot in shots]
    verdicts = [{rule['key']: judge_check(rule, measure) for rule in CHECK_RULES} for measure in measures]
    return {'profile_body': profile_body, 'profile_hands': profile_hands, 'back_body': back_body, 'back_hands': back_hands, 'profile': profile, 'back': back, 'profile_times': profile_times, 'back_times': back_times, 'offset_s': offset_s, 'correlation': correlation, 'shots': shots, 'measures': measures, 'verdicts': verdicts}


def main():
    '''
    Escribe el resumen y las hojas de revision en data/piloto/revision.
    '''
    parser = argparse.ArgumentParser()
    parser.add_argument('--stride', type=int, default=1)
    parser.add_argument('--crop-name', default='ajustado')
    args = parser.parse_args()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    analysis = analyze(args.crop_name, args.stride)
    profile_body, profile_hands, back_body, back_hands = analysis['profile_body'], analysis['profile_hands'], analysis['back_body'], analysis['back_hands']
    profile, back, profile_times, back_times = analysis['profile'], analysis['back'], analysis['profile_times'], analysis['back_times']
    offset_s, correlation, shots, measures = analysis['offset_s'], analysis['correlation'], analysis['shots'], analysis['measures']
    table = {}

    for name in measures[0]:
        values = np.array([measure[name] for measure in measures], float)
        series_name = SOURCE_SERIES.get(name, name)
        source = profile if series_name in profile else back
        times = profile_times if series_name in profile else back_times
        jitter = estimate_jitter(source[series_name], times) if series_name in source else None
        margin = MARGINS.get(name)
        table[name] = {'por_tiro': np.round(values, 1).tolist(), 'mediana': round(float(np.nanmedian(values)), 1), 'entre_tiros_std': round(float(np.nanstd(values)), 2), 'ruido_cuadro': None if jitter is None else round(jitter, 2), 'medio_margen': margin}

    hand_signals = {}

    for name, source, times, shift in [('perfil', profile, profile_times, 0), ('atras', back, back_times, offset_s)]:
        # solo cuenta el gesto: en reposo la mano queda tapada o quieta y no dice nada del tiro
        inside_shots = np.zeros(len(times), bool)

        for shot in shots:
            inside_shots |= (times >= profile_times[shot['inicio_concentrico']] - shift) & (times <= profile_times[shot['fin_seguimiento']] - shift)
        hand_signals[name] = {'muneca_coincide_pct_toda': round(float(100 * np.mean(source['mano_coincide'])), 1), 'muneca_coincide_pct_gesto': round(float(100 * np.mean(source['mano_coincide'][inside_shots])), 1)}

        for signal in ['mano_firme', 'dedos_separados', 'mano_px', 'mano_score']:
            hand_signals[name][signal] = {'mediana_gesto': round(float(np.nanmedian(source[signal][inside_shots])), 1), 'ruido_cuadro': round(estimate_jitter(source[signal], times), 2)}

    summary = {
        'cuadros': {'perfil': len(profile_times), 'atras': len(back_times)},
        'desfase_vistas_s': round(float(offset_s), 3),
        'correlacion_desfase': round(float(correlation), 3),
        'eventos_perfil_s': [{event: round(float(profile_times[frame]), 2) for event, frame in shot.items()} for shot in shots],
        'chequeos': table,
        'veredictos_por_tiro': analysis['verdicts'],
        'senales_mano': hand_signals,
        'puntos': {'perfil': summarize_points(profile_body), 'atras': summarize_points(back_body)},
        'modelos_mano': {'perfil': compare_hand_models(profile_body, profile_hands), 'atras': compare_hand_models(back_body, back_hands)},
    }
    (OUT_DIR / f'resumen_{args.crop_name}.json').write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))

    events = ['fondo', 'inicio_lanzamiento', 'liberacion_reemplazo', 'brazo_extendido']
    profile_indices = [{event: shot[event] for event in events} for shot in shots]
    back_indices = [{event: int(np.argmin(np.abs(back_times - (profile_times[shot[event]] - offset_s)))) for event in events} for shot in shots]
    write_review_sheets(PROFILE_VIEW, profile_body, profile_hands, profile_indices, args.crop_name)
    write_review_sheets(BACK_VIEW, back_body, back_hands, back_indices, args.crop_name)


if __name__ == '__main__':
    main()
