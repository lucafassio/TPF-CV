'''Estimación cuadro a cuadro del tirador y eventos para la revisión de BARD.'''
import cv2
import numpy as np
from rtmlib import RTMPose, YOLOX

import piloto_common as pc
from bard_recorte import ARMS, RULES, TOP, find_shot, get_raised_arm
from piloto_chequeos import find_shots
from piloto_inferencia import get_model_path, limit_threads, load_expected_hashes
from spl_common import angle

CONFIANZA = 0.3
INDICES = [*range(23), *range(pc.LEFT_HAND_START, pc.RIGHT_HAND_START + pc.HAND_POINTS)]
LADOS = [(*ARMS[0], pc.RIGHT_HIP, pc.RIGHT_KNEE, pc.RIGHT_ANKLE),
         (*ARMS[1], pc.LEFT_HIP, pc.LEFT_KNEE, pc.LEFT_ANKLE)]
SIN_EVENTOS = dict(inicio_concentrico=None, inicio_lanzamiento=None, liberacion=None)


class Cuerpo:
    def __init__(self, hilos, modelos):
        if modelos is None:
            load_expected_hashes()
            detector, esqueleto = (get_model_path(nombre) for nombre in ('yolox', 'rtmw'))
        else:
            detector, esqueleto = (modelos / nombre / 'end2end.onnx' for nombre in ('yolox', 'rtmw'))
        limit_threads(hilos)
        self.detector = YOLOX(str(detector), model_input_size=(640, 640), backend='onnxruntime', device='cpu')
        self.pose = RTMPose(str(esqueleto), model_input_size=(192, 256), backend='onnxruntime', device='cpu')


def muestrear(capture, fps, buscar_ancla, modelo):
    paso = max(1, round(fps / 8))
    tiempos, cajas, levantados, levantados_sin_pies = [], {}, [], []
    while capture.grab():
        cuadro = len(tiempos)
        tiempos.append(capture.get(cv2.CAP_PROP_POS_MSEC) / 1000)
        if cuadro % paso:
            continue
        ok, imagen = capture.retrieve()
        if not ok:
            raise ValueError(f'No se pudo recuperar el cuadro {cuadro}.')
        cajas_cuadro = np.asarray(modelo.detector(imagen)).reshape(-1, 4)
        cajas[cuadro] = cajas_cuadro
        if buscar_ancla and len(cajas_cuadro):
            alto = cajas_cuadro[:, 3] - cajas_cuadro[:, 1]
            grandes = cajas_cuadro[np.argsort(-alto)[:TOP]]
            puntos, confianzas = modelo.pose(imagen, bboxes=[ampliar(caja) for caja in grandes])
            for caja, puntos_persona, confianza in zip(grandes, puntos, confianzas):
                subida = get_raised_arm(puntos_persona, confianza, caja, imagen.shape[0])
                x = float((caja[0] + caja[2]) / (2 * imagen.shape[1]))
                if subida > 0.15:
                    levantados.append((cuadro, x, subida, caja))
                subida_visible = brazo_arriba(puntos_persona, confianza, caja)
                if subida_visible > 0.12:
                    levantados_sin_pies.append((cuadro, x, subida_visible, caja))
    return tiempos, cajas, levantados, levantados_sin_pies, paso


def brazo_arriba(puntos, scores, caja):
    '''Búsqueda auxiliar si faltan los pies o el tirador ocupa gran parte del recorte.'''
    alto = max(caja[3] - caja[1], 1)
    if scores[pc.NOSE] < CONFIANZA or alto < 1.5 * (caja[2] - caja[0]):
        return 0.0
    caderas = [i for i in (pc.LEFT_HIP, pc.RIGHT_HIP) if scores[i] >= CONFIANZA]
    if not caderas or np.mean(puntos[caderas, 1]) - puntos[pc.NOSE, 1] < 0.26 * alto:
        return 0.0
    alturas = [(puntos[pc.NOSE, 1] - puntos[muneca, 1]) / alto
               for muneca, codo, hombro in ARMS
               if min(scores[[muneca, codo, hombro]]) >= CONFIANZA
               and puntos[codo, 1] <= puntos[hombro, 1] + 0.08 * alto]
    return max(alturas, default=0.0)


def ampliar(caja):
    x0, y0, x1, y1 = caja
    # La caja de persona suele cortar muñeca y dedos al subir el brazo.
    return [x0, max(0, y0 - 0.35 * (y1 - y0)), x1, y1]


def seguir(cajas, ancla, total, paso):
    '''Asocia detecciones cercanas al tirador a partir del ancla. Interpola cajas, no puntos.'''
    centro = min(max(ancla[0], 0), total - 1)
    origen = np.asarray(ancla[1], dtype=float)
    elegidas = {centro: origen}
    for cuadros in (sorted(c for c in cajas if c >= centro), sorted((c for c in cajas if c < centro), reverse=True)):
        previa = origen
        for cuadro in cuadros:
            candidatas = cajas[cuadro]
            if not len(candidatas):
                continue
            alto = max(previa[3] - previa[1], 1)
            # El pie cambia menos que el centro de la caja cuando suben los brazos.
            dx = (candidatas[:, 0] + candidatas[:, 2] - previa[0] - previa[2]) / (2 * alto)
            dy = (candidatas[:, 3] - previa[3]) / alto
            alturas = (candidatas[:, 3] - candidatas[:, 1]) / alto
            costo = np.hypot(dx, dy) + 0.25 * np.abs(1 - alturas)
            mejor = int(np.argmin(costo))
            if costo[mejor] <= 0.35 and 0.65 <= alturas[mejor] <= 1.55:
                previa = candidatas[mejor]
                elegidas[cuadro] = previa

    cuadros = sorted(elegidas)
    for izquierda, derecha in zip(cuadros, cuadros[1:]):
        hueco = derecha - izquierda
        if hueco <= 2 * paso:
            for cuadro in range(izquierda + 1, derecha):
                avance = (cuadro - izquierda) / hueco
                elegidas[cuadro] = (1 - avance) * elegidas[izquierda] + avance * elegidas[derecha]
    for cuadro in range(cuadros[-1] + 1, min(total, cuadros[-1] + paso)):
        elegidas[cuadro] = elegidas[cuadros[-1]]
    return elegidas


def estimar_eventos(puntos, tiempos, ancla, fps):
    '''Reusa la detección del piloto. La liberación se aproxima con la apertura del codo.'''
    cerca = slice(max(0, ancla - round(0.2 * fps)), min(len(puntos), ancla + round(0.45 * fps) + 1))
    alturas = [puntos[cerca, hombro, 1] - puntos[cerca, muneca, 1] for muneca, _, hombro, *_ in LADOS]
    alturas = [np.median(h[np.isfinite(h)]) if np.isfinite(h).any() else -np.inf for h in alturas]
    if max(alturas) <= 0:
        return SIN_EVENTOS.copy()
    muneca, codo, hombro, cadera, rodilla, tobillo = LADOS[int(np.argmax(alturas))]
    series = {
        'rodilla': angle(puntos[:, cadera] - puntos[:, rodilla], puntos[:, tobillo] - puntos[:, rodilla]),
        'codo': angle(puntos[:, hombro] - puntos[:, codo], puntos[:, muneca] - puntos[:, codo]),
        'muneca_y': -puntos[:, muneca, 1],
        'cuerpo_inclinado': puntos[:, hombro, 0] - puntos[:, cadera, 0],
    }
    # La regla del piloto necesita una ventana continua. Los huecos breves solo se rellenan para eventos.
    for valores in series.values():
        validos = np.flatnonzero(np.isfinite(valores))
        for inicio, fin in zip(validos, validos[1:]):
            if 1 < fin - inicio <= max(2, round(fps * 0.10)):
                valores[inicio:fin] = np.linspace(valores[inicio], valores[fin], fin - inicio + 1)[:-1]
    valido = np.logical_and.reduce([np.isfinite(valores) for valores in series.values()])
    bordes = np.flatnonzero(np.diff(np.r_[False, valido, False]))
    tiros = []
    for inicio, fin in zip(bordes[::2], bordes[1::2]):
        if fin - inicio >= max(5, round(0.4 * fps)):
            señales = {key: valores[inicio:fin] for key, valores in series.items()}
            ventana = (ancla - inicio - round(0.2 * fps), ancla - inicio + round(0.55 * fps))
            tiros.extend({key: inicio + valor for key, valor in tiro.items()}
                         for tiro in find_shots(señales, np.asarray(tiempos[inicio:fin]), ventana))
    cercanos = [tiro for tiro in tiros if abs(tiro['liberacion_reemplazo'] - ancla) <= fps * 0.7]
    if not cercanos:
        return SIN_EVENTOS.copy()
    tiro = min(cercanos, key=lambda t: abs(t['liberacion_reemplazo'] - ancla))
    subida, lanzamiento, liberacion = (int(tiro[key]) for key in (
        'inicio_concentrico', 'inicio_lanzamiento', 'liberacion_reemplazo'))
    return dict(inicio_concentrico=subida if subida < lanzamiento else None,
                inicio_lanzamiento=lanzamiento if lanzamiento < liberacion else None,
                liberacion=liberacion)


def reconstruir(video, ancla, modelo):
    capture = cv2.VideoCapture(str(video))
    try:
        fps = capture.get(cv2.CAP_PROP_FPS)
        ancho = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        alto = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if not capture.isOpened() or fps <= 0 or min(ancho, alto) <= 0:
            raise ValueError(f'No se pudo abrir {video.name} como video.')
        tiempos, cajas, levantados, levantados_sin_pies, paso = muestrear(capture, fps, ancla is None, modelo)
    finally:
        capture.release()

    total = len(tiempos)
    if not total:
        raise ValueError(f'No se pudieron leer cuadros de {video.name}.')
    if not np.all(np.diff(tiempos) > 0):
        tiempos = [cuadro / fps for cuadro in range(total)]
    tiempos = (np.asarray(tiempos) - tiempos[0]).round(6).tolist()
    if ancla is None:
        tiro = find_shot(levantados, fps, RULES) or find_shot(levantados_sin_pies, fps, RULES)
        ancla = (tiro['first'], tiro['box']) if tiro else None
    poses = [None] * total
    eventos = SIN_EVENTOS.copy()
    if ancla is not None:
        track = seguir(cajas, ancla, total, paso)
        cuerpo = np.full((total, 23, 2), np.nan)
        capture = cv2.VideoCapture(str(video))
        try:
            for cuadro in range(total):
                if not capture.grab():
                    raise ValueError(f'No se pudo leer {video.name} en el cuadro {cuadro}.')
                if cuadro not in track:
                    continue
                ok, imagen = capture.retrieve()
                if not ok:
                    raise ValueError(f'No se pudo decodificar {video.name} en el cuadro {cuadro}.')
                puntos, scores = modelo.pose(imagen, bboxes=[ampliar(track[cuadro])])
                puntos = puntos[0, INDICES]
                x, y = puntos.T
                validos = (scores[0, INDICES] >= CONFIANZA) & (0 <= x) & (x < ancho) & (0 <= y) & (y < alto)
                cuerpo[cuadro] = np.where(validos[:23, None], puntos[:23], np.nan)
                if validos.any():
                    poses[cuadro] = [p.tolist() if valido else None for p, valido in zip(puntos.round(2), validos)]
        finally:
            capture.release()
        eventos = estimar_eventos(cuerpo, tiempos, ancla[0], fps)
    return {
        'ancho': ancho, 'alto': alto, 'cuadros': total, 'fps': fps,
        'cuadros_con_esqueleto': sum(p is not None for p in poses), 'eventos': eventos,
    }, {'tiempos': tiempos, 'poses': poses, 'indices': INDICES}
