"""Estimar la suelta con detecciones de RF-DETR y puntos de la mano de tiro."""

from functools import partial
from itertools import islice
from math import ceil
from pathlib import Path

import cv2
import numpy as np

from evaluar_suelta import medir_cuadro
from piloto_common import LEFT_SHOULDER, LEFT_WRIST, RIGHT_SHOULDER, RIGHT_WRIST


def seguir_vuelo(medidas, primero, paso):
    inicio, radio, distancia = medidas[primero]
    tramo = [(primero, inicio, radio, distancia)]
    for i in range(primero + 1, min(len(medidas), primero + ceil(8 * paso))):
        anterior, centro, radio_anterior, lejos = tramo[-1]
        delta = (i - anterior) / paso
        if delta > 3.5:
            break
        if medidas[i] is None:
            continue
        siguiente, tamaño, separacion = medidas[i]
        desplazamiento = (siguiente - centro) / radio_anterior
        if (desplazamiento[1] >= -0.07 * delta or np.linalg.norm(desplazamiento) > 1.5 * delta
                or not 0.62 <= tamaño / radio_anterior <= 1.6 or separacion < lejos - 0.2):
            continue
        tramo.append((i, siguiente, tamaño, separacion))
    return tramo


def muñeca_asciende(filas, indice, mano, radio, paso):
    muñeca, hombro = ((RIGHT_WRIST, RIGHT_SHOULDER) if mano == 'derecha' else (LEFT_WRIST, LEFT_SHOULDER))
    antes = max(0, int(indice - 5 * paso))
    if indice == antes or any('points' not in filas[i] for i in (antes, indice)):
        return False
    arriba = filas[indice]['points'][muñeca][1]
    return (filas[antes]['scores'][muñeca] >= 0.5 and filas[indice]['scores'][muñeca] >= 0.5
            and filas[antes]['points'][muñeca][1] - arriba >= 0.8 * radio
            and filas[indice]['points'][hombro][1] - arriba >= 0.55 * radio)


def estimar_suelta(filas, mano):
    """Devolver el cuadro de una separación respaldada por el vuelo y la mano."""
    if len(filas) < 8:
        return None
    intervalo_ms = float(np.median(np.diff([f['ms'] for f in filas])))
    if not 8 <= intervalo_ms <= 42:
        return None
    paso = round(16.667 / intervalo_ms, 1)
    medidas = [medir_cuadro(fila, mano, 'mano') for fila in filas]
    resultados = []
    for i, medida in enumerate(medidas):
        if medida is None or not 1.35 <= medida[2] <= 4.2:
            continue
        tramo = seguir_vuelo(medidas, i, paso)
        if len(tramo) < 3 or tramo[-1][3] - tramo[0][3] < 1.1:
            continue
        tiempos = np.array([x[0] for x in tramo[:4]])
        distancias = np.array([x[3] for x in tramo[:4]])
        pendiente, ordenada = np.polyfit((tiempos - i) / paso, distancias, 1)
        if pendiente < 0.22:
            continue
        indice = i + int(np.floor((1.2 - ordenada) * paso / pendiente))
        if not max(0, i - 4 * paso) <= indice < i:
            continue
        anterior = max(0, indice - ceil(4 * paso))
        cerca = [j for j in range(anterior, i) if medidas[j] is not None and medidas[j][2] <= 1.2]
        tiene_contacto = bool(cerca and abs(cerca[-1] - indice) <= max(1, paso))
        if tiene_contacto:
            indice = cerca[-1]
        if muñeca_asciende(filas, indice, mano, medida[1], paso):
            resultados.append((indice, (tiene_contacto, -i, len(tramo))))

    indices = [i for i, _ in resultados]
    if not indices or max(indices) - min(indices) > 10 * paso:
        return None
    indice, _ = max(resultados, key=lambda resultado: resultado[1])
    return filas[indice]['frame']


def estimar_desde_video(modelo, tamaño_lote, captura, mano, caja_para, cuerpo, total):
    captura.set(cv2.CAP_PROP_POS_FRAMES, 0)
    indices = iter(range(total))
    filas = []
    while lote := list(islice(indices, tamaño_lote)):
        imagenes, observaciones = [], []
        for cuadro in lote:
            ok, imagen = captura.read()
            if not ok:
                return None
            imagenes.append(cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB))
            fila = {'frame': cuadro, 'ms': captura.get(cv2.CAP_PROP_POS_MSEC)}
            caja = caja_para(cuadro)
            if caja is not None:
                puntos, puntajes = cuerpo(imagen, bboxes=[caja])
                fila.update(points=puntos[0], scores=puntajes[0])
            observaciones.append(fila)
        detecciones = modelo.predict(imagenes, threshold=0.07)
        if len(imagenes) == 1 and not isinstance(detecciones, list):
            detecciones = [detecciones]
        if len(detecciones) != len(observaciones):
            raise ValueError('RF-DETR no devolvió una detección por cuadro')
        for fila, det in zip(observaciones, detecciones):
            fila['ball'] = [[*caja, confianza, 0]
                            for caja, confianza, clase in zip(det.xyxy, det.confidence, det.class_id)
                            if clase == 0]
        filas.extend(observaciones)
    return estimar_suelta(filas, mano)


def crear_estimador(pesos, dispositivo):
    if dispositivo != 'cuda':
        raise ValueError('La opción --rfdetr-suelta requiere --dispositivo cuda')
    pesos = Path(pesos)
    if not pesos.is_file():
        raise ValueError(f'No se encontró el archivo de pesos RF-DETR: {pesos}')
    try:
        import torch
        from rfdetr import RFDETRSmall
    except ImportError as error:
        raise ValueError('Instalá rfdetr==1.13.0 para activar la suelta con RF-DETR') from error
    if not torch.cuda.is_available():
        raise ValueError('RF-DETR requiere PyTorch con CUDA y una GPU NVIDIA disponible')
    modelo = RFDETRSmall(pretrain_weights=str(pesos), device=dispositivo)
    if not modelo.class_names or modelo.class_names[0] != 'ball':
        raise ValueError('El checkpoint de RF-DETR tiene que tener la clase ball en la posición 0')
    return partial(estimar_desde_video, modelo, 12)
