"""Aviso de llegada para sueltas de RF-DETR en una vista de perfil."""

from functools import cache
import json
from math import ceil
from pathlib import Path

import numpy as np

import piloto_common as pc
from demo_rodilla import PUNTOS
from piloto_chequeos import MARGINS, middle, smooth
from spl_common import angle


ANTES_S = 1.0
DESPUES_S = 0.5
REJILLA = np.arange(-30, 16) / 30
MARGEN = MARGINS['llegada_coordinada_ms']


def canales(poses, mano):
    muneca, cadera, rodilla, tobillo = np.moveaxis(poses[:, PUNTOS[mano]], 1, 0)
    apertura = smooth(angle(cadera - rodilla, tobillo - rodilla), 3)
    tobillos = middle(poses, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
    pelvis = middle(poses, pc.LEFT_HIP, pc.RIGHT_HIP)
    talla = np.linalg.norm(poses[:, pc.NOSE] - tobillos, axis=1)
    validas = talla[np.isfinite(talla)]
    escala = np.median(validas) if validas.size else 0
    if escala <= 0:
        return apertura, np.full(len(poses), np.nan), np.full(len(poses), np.nan)
    return apertura, smooth(-100 * pelvis[:, 1] / escala, 3), smooth(-100 * muneca[:, 1] / escala, 3)


def curva(tiempos, poses, indice_suelta, mano):
    relativo = tiempos - tiempos[indice_suelta]
    for borde, valor in ((0, REJILLA[0]), (-1, REJILLA[-1])):
        if abs(relativo[borde] - valor) < 0.001:
            relativo[borde] = valor
    filas = []
    for indice, valores in enumerate(canales(poses, mano)):
        validos = np.isfinite(relativo) & np.isfinite(valores)
        t, v = relativo[validos], valores[validos]
        if len(t) < 2 or t[0] > REJILLA[0] or t[-1] < REJILLA[-1]:
            return None
        derecha = np.clip(np.searchsorted(t, REJILLA), 1, len(t) - 1)
        exacto = np.isclose(t[np.minimum(np.searchsorted(t, REJILLA), len(t) - 1)], REJILLA,
                            rtol=0, atol=1e-12)
        if np.any(((t[derecha] - t[derecha - 1]) > 0.1 + 1e-12) & ~exacto):
            return None
        fila = np.interp(REJILLA, t, v)
        filas.append(fila if indice == 0 else fila - fila[30])
    return np.asarray(filas)


@cache
def coeficientes():
    ruta = Path(__file__).with_name('llegada_modelada.json')
    datos = json.loads(ruta.read_text(encoding='utf-8'))
    return np.asarray(datos['pesos'], float), float(datos['intercepto_ms'])


def medir_pelvis(tiempos, poses, indice_suelta, mano):
    _, altura, _ = canales(poses, mano)
    if not np.isfinite(altura).all():
        return None
    fondo = int(np.argmin(altura[:indice_suelta + 1]))
    nivel = altura[fondo:].max()
    if nivel - altura[fondo] < 4:
        return None
    for indice in range(fondo + 1, len(altura)):
        ultimo = np.searchsorted(tiempos, tiempos[indice] + 0.06 - 1e-8)
        if ultimo < len(altura) and np.all(altura[indice:ultimo + 1] >= nivel - 1.5):
            return 1000 * (tiempos[indice] - tiempos[indice_suelta])
    return None


def decidir(lineal, pelvis):
    if lineal is None or pelvis is None:
        return 'NA', None, 'No se distinguen las dos referencias del final del empuje'
    if (lineal > MARGEN and pelvis < -MARGEN) or (lineal < -MARGEN and pelvis > MARGEN):
        return 'NA', None, 'La rodilla y la pelvis indican un orden distinto respecto de la suelta'
    if lineal > MARGEN:
        return 'corregir', lineal, 'La pelota sale antes de que termines de extender la rodilla'
    if pelvis < -MARGEN:
        return 'corregir', pelvis, 'La pelota sale después de que terminás de subir la pelvis'
    return 'ok', None, 'La suelta y el final del empuje llegan coordinados'


def medir(tiempos, poses, indice_suelta, mano, paso, antes_pelvis, despues_pelvis):
    x = curva(tiempos, poses, indice_suelta, mano)
    lineal = None
    if x is not None:
        pesos, intercepto = coeficientes()
        lineal = float(x.ravel() @ pesos + intercepto)
    primero = max(0, indice_suelta - ceil(antes_pelvis / paso))
    ultimo = indice_suelta + ceil(despues_pelvis / paso) + 1
    pelvis = medir_pelvis(tiempos[primero:ultimo], poses[primero:ultimo], indice_suelta - primero, mano)
    return decidir(lineal, pelvis)
