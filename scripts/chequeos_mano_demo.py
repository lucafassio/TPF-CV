"""Mediciones experimentales de mano y pelota en la toma trasera."""

import cv2
import numpy as np

import piloto_common as pc
from demo_rodilla import leer_cuadro, puntos_visibles
from evaluar_suelta import UMBRALES, medir_cuadro
from piloto_inferencia import get_tight_hand_box, infer_body


DEDOS = 'dedos-separados'
MEDIO = 'dedo-medio'
APOYO = 'mano-apoyo'
CHEQUEOS = (DEDOS, MEDIO, APOYO)
LADOS = {
    'derecha': (pc.RIGHT_WRIST, pc.RIGHT_ELBOW, pc.RIGHT_HAND_START),
    'izquierda': (pc.LEFT_WRIST, pc.LEFT_ELBOW, pc.LEFT_HAND_START),
}
PUNTAS = np.array([8, 12, 16])


def leer_puntas(imagen, puntos, puntajes, mano, modelo):
    """Rechazar recortes que cambian de mano y puntas que se superponen."""
    muneca, codo, inicio = LADOS[mano]
    brazo = puntos_visibles(puntos, puntajes, imagen.shape, [muneca, codo])
    if not np.isfinite(brazo).all():
        return np.full((3, 2), np.nan)
    caja = get_tight_hand_box(puntos, puntajes, inicio, muneca, imagen.shape, margin=1.15)
    mano_pose, mano_score = modelo(imagen, bboxes=[caja])
    palma, *dedos = puntos_visibles(mano_pose[0], mano_score[0], imagen.shape, [0, *PUNTAS, 5, 9, 13])
    puntas, bases = np.asarray(dedos).reshape(2, 3, 2)
    a, b = brazo
    largo = np.linalg.norm(a - b)
    if not np.isfinite(palma).all() or np.linalg.norm(palma - a) > 0.25 * largo:
        return np.full((3, 2), np.nan)
    largos = np.linalg.norm(puntas - bases, axis=1)
    puntas[(largos < 3) | (largos > 0.65 * largo) | ~np.isfinite(largos)] = np.nan
    # Bajo 6 px, la identidad es ambigua en esta configuración de cámara.
    ambiguas = set()
    for i, j in ((0, 1), (0, 2), (1, 2)):
        eje = bases[j] - bases[i]
        separacion = puntas[j] - puntas[i]
        if np.linalg.norm(separacion) < 6 or eje @ separacion <= 0:
            ambiguas.update((i, j))
    puntas[list(ambiguas)] = np.nan
    return puntas


def pelota_cercana(imagen, puntos, puntajes, mano, modelo):
    """Asociar una única pelota completa y cercana a la muñeca de tiro."""
    muneca, _, _ = LADOS[mano]
    [ancla] = puntos_visibles(puntos, puntajes, imagen.shape, [muneca])
    if not np.isfinite(ancla).all():
        return None
    alto, ancho = imagen.shape[:2]
    prediccion = modelo.predict(imagen, conf=0.05, imgsz=1280, device='cpu', verbose=False)[0]
    cercanas = []
    for caja in prediccion.boxes.data.cpu().tolist():
        x1, y1, x2, y2, confianza, _ = caja
        if not (0 < x1 < x2 < ancho and 0 < y1 < y2 < alto):
            continue
        asociada = medir_cuadro(dict(points=puntos, scores=puntajes, ball=[caja]), mano, 'muneca')
        if asociada and asociada[2] <= UMBRALES['muneca'][0]:
            cercanas.append((confianza, asociada[:2]))
    claras = [pelota for confianza, pelota in cercanas if confianza >= 0.25]
    if claras:
        return claras[0] if len(claras) == 1 else None
    return cercanas[0][1] if len(cercanas) == 1 else None


def palma_apoyo(puntos, puntajes, forma, mano):
    """Aproximar el centro de la palma visible con muñeca y base del medio."""
    lado = 'izquierda' if mano == 'derecha' else 'derecha'
    apoyo, _, inicio = LADOS[lado]
    tiro, _, _ = LADOS[mano]
    a, base, b = puntos_visibles(puntos, puntajes, forma, [apoyo, inicio + 9, tiro])
    if not np.isfinite([a, base, b]).all():
        return None
    palma = (a + base) / 2
    if np.linalg.norm(base - a) < 4 or np.linalg.norm(palma - b) < np.linalg.norm(base - a):
        return None
    return palma


def medir(imagen, puntos, puntajes, mano, modelo_mano, modelo_pelota, chequeos):
    """Devolver índice–medio y medio–anular en px, y dos offsets en radios."""
    distancias = np.full(2, np.nan)
    medio = apoyo = np.nan
    if puntos is None:
        return distancias, medio, apoyo
    puntas = leer_puntas(imagen, puntos, puntajes, mano, modelo_mano) if {DEDOS, MEDIO}.intersection(chequeos) else None
    if DEDOS in chequeos:
        distancias = np.linalg.norm(np.diff(puntas, axis=0), axis=1)
    if modelo_pelota is None or not {MEDIO, APOYO}.intersection(chequeos):
        return distancias, medio, apoyo
    pelota = pelota_cercana(imagen, puntos, puntajes, mano, modelo_pelota)
    if pelota is None:
        return distancias, medio, apoyo
    centro, radio = pelota
    hacia_tiro = 1 if mano == 'derecha' else -1
    if MEDIO in chequeos and np.isfinite(puntas[1]).all():
        medio = hacia_tiro * (puntas[1, 0] - centro[0]) / radio
    if APOYO in chequeos:
        palma = palma_apoyo(puntos, puntajes, imagen.shape, mano)
        if palma is not None:
            apoyo = -hacia_tiro * (palma[0] - centro[0]) / radio
    return distancias, medio, apoyo


def medir_cuadro_trasero(captura, cuadro, modelos, mano, pelota, chequeos, caja_para):
    captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
    imagen = leer_cuadro(captura, cuadro)
    detector, cuerpo, *manos = modelos
    caja = caja_para(cuadro) if caja_para is not None else None
    if caja is not None:
        puntos, puntajes = cuerpo(imagen, bboxes=[caja])
        puntos, puntajes = puntos[0], puntajes[0]
    else:
        _, _, puntos, puntajes = infer_body(imagen, detector, cuerpo)
    return medir(imagen, puntos, puntajes, mano, manos[0] if manos else None, pelota, chequeos)


def resultados(captura, cuadro, total, modelos, carpeta, mano, chequeos, *, caja_para=None, pelota=None):
    if pelota is None and {MEDIO, APOYO}.intersection(chequeos) and (carpeta / 'ebard.pt').is_file():
        try:
            from ultralytics import YOLO
        except ImportError:
            pass
        else:
            pelota = YOLO(str(carpeta / 'ebard.pt'))
    if not 0 < cuadro < total - 1:
        return {clave: ('NA', None, 'Faltan cuadros vecinos al inicio del lanzamiento') for clave in chequeos}
    lecturas = [medir_cuadro_trasero(captura, n, modelos, mano, pelota, chequeos, caja_para)
                for n in range(cuadro - 1, cuadro + 2)]
    dedos, centro, apoyo = (np.asarray(valores) for valores in zip(*lecturas))
    salida = {}
    if DEDOS in chequeos:
        # Las dos distancias pueden tener distinta cobertura.
        valores = [float(col[1]) if np.isfinite(col).all() else None for col in dedos.T]
        if all(valor is None for valor in valores):
            salida[DEDOS] = ('NA', None, 'Las puntas no se distinguen en los tres cuadros')
        else:
            detalle = []
            for par, valor, vecinos in zip(('Índice–medio', 'Medio–anular'), valores, dedos.T):
                lectura = f'{valor:.1f} px (variación {np.ptp(vecinos):.1f})' if valor is not None else 'puntas ambiguas'
                detalle.append(f'{par} {lectura}')
            detalle.append(f'Cuadro {cuadro}')
            salida[DEDOS] = ('prueba', None, '\n'.join(detalle))
    for clave, valores, motivo in (
        (MEDIO, centro, 'La punta del medio o la pelota quedan ambiguas'),
        (APOYO, apoyo, 'La palma de apoyo o la pelota quedan ambiguas'),
    ):
        if clave in chequeos:
            if np.isfinite(valores).all():
                salida[clave] = ('prueba', float(valores[1]), f'Cuadro {cuadro}\nVariación vecina {np.ptp(valores):.2f} radios')
            else:
                falta = 'Falta E-BARD o la instalación de ultralytics'
                salida[clave] = ('NA', None, motivo if pelota is not None else falta)
    return salida
