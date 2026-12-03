"""Chequeo de la postura de carga de la muñeca en un tiro de perfil."""

import math
from dataclasses import dataclass

import numpy as np


VENTANA_CARGA = (0.55, 0.25)
LIMITE_ABIERTA = 12
LIMITE_CARGADA = 20
COBERTURA_MINIMA = 0.75
DURACION_MINIMA = 0.10
DESACUERDO_MAXIMO = 0.25
SALTO_MAXIMO = 0.50
AVISO = 'Muñeca abierta en la carga'
INDICACION = 'Cargá un poco más la muñeca antes de soltar'
SIN_AVISO = 'Carga dentro del criterio'
SIN_VEREDICTO = 'Sin veredicto'


@dataclass(frozen=True)
class Lectura:
    cuadro: int
    puntos: np.ndarray
    grados: float


def desviacion_de_carga(puntos, mano):
    """Desviación respecto de la alineación, positiva hacia la carga."""
    codo, muneca, medio = puntos
    antebrazo = muneca - codo
    palma = medio - muneca
    cruz = antebrazo[0] * palma[1] - antebrazo[1] * palma[0]
    grados = math.degrees(math.atan2(cruz, np.dot(antebrazo, palma)))
    return grados if mano == 'izquierda' else -grados


def en_carga(pose):
    muneca, codo, hombro, _ = pose
    if not np.isfinite(pose).all() or muneca[1] >= hombro[1]:
        return False
    brazo, antebrazo = hombro - codo, muneca - codo
    norma = np.linalg.norm(brazo) * np.linalg.norm(antebrazo)
    return norma > 0 and np.dot(brazo, antebrazo) / norma > math.cos(math.radians(145))


def medir(imagen, modelo, pose, mano):
    from evaluar_muneca import CENTRADOS, estimar_mano

    muneca, codo, hombro, cadera = pose
    antebrazo = np.linalg.norm(muneca - codo)
    tronco = np.linalg.norm(hombro - cadera)
    centro = muneca + CENTRADOS['adelantado'] * (muneca - codo)
    lado = 0.8 * max(1.6 * max(antebrazo, 0.5 * tronco), 60)
    estimacion = estimar_mano(imagen, modelo, centro, codo, lado)
    mano_2d = np.asarray(estimacion['puntos'])[[0, 9]]
    alto, ancho = imagen.shape[:2]
    if (not np.isfinite(mano_2d).all() or not np.all(np.asarray(estimacion['confianza'])[[0, 9]] > 0)
            or np.any(mano_2d < 0) or np.any(mano_2d >= (ancho, alto))):
        return None
    muneca_mano, medio = mano_2d
    if (np.linalg.norm(muneca_mano - muneca) > DESACUERDO_MAXIMO * antebrazo
            or np.linalg.norm(medio - muneca_mano) < 12):
        return None
    puntos = np.array([codo, muneca_mano, medio])
    return puntos, desviacion_de_carga(puntos, mano), antebrazo


def continua(actual, anterior):
    if anterior is None:
        return True
    puntos, _, largo = actual
    puntos_anteriores, _, largo_anterior = anterior
    salto = np.linalg.norm(puntos[1:] - puntos_anteriores[1:], axis=1).max()
    return salto <= SALTO_MAXIMO * (largo + largo_anterior) / 2


def medir_cambio(lecturas, fps, cuadro_suelta):
    """Estimar el giro proyectado desde la carga hasta 50 ms antes de soltar."""
    ultimo_carga = cuadro_suelta - round(VENTANA_CARGA[1] * fps)
    fin = cuadro_suelta - max(1, round(0.05 * fps))
    carga, despues = [], []
    esperado_carga = round(VENTANA_CARGA[0] * fps) - round(VENTANA_CARGA[1] * fps) + 1
    for lectura in lecturas:
        if lectura is not None:
            if lectura.cuadro <= ultimo_carga:
                carga.append(lectura.grados)
            elif lectura.cuadro <= fin:
                despues.append(lectura)
    if len(carga) < COBERTURA_MINIMA * esperado_carga:
        return 'NA', None, 'Faltan cuadros claros de la muñeca en la carga'
    if len(despues) < max(3, COBERTURA_MINIMA * (fin - ultimo_carga)):
        return 'NA', None, 'Faltan cuadros claros de la muñeca después de la carga'
    base = float(np.median(carga))
    series = []
    for a, b, c in zip(despues, despues[1:], despues[2:]):
        if c.cuadro - a.cuadro == 2:
            giros = (base - np.array([a.grados, b.grados, c.grados]) + 180) % 360 - 180
            series.append((float(np.median(giros)), b.cuadro, float(np.ptp(giros))))
    if not series:
        return 'NA', None, 'La muñeca no se distingue en cuadros consecutivos'
    giro, cuadro, variacion = max(series, key=lambda fila: fila[0])
    return 'prueba', giro, (f'Carga {base:+.1f} grados · cuadro {cuadro}\n'
                           f'Variación vecina {variacion:.1f} grados')


def seleccionar(lecturas, fps):
    """Devolver una marca representativa y el aviso de la ventana de carga."""
    validas = [lectura for lectura in lecturas if lectura is not None]
    if not validas or len(validas) < COBERTURA_MINIMA * len(lecturas):
        return None, SIN_VEREDICTO, 'Faltan cuadros claros de la mano en la carga'

    mediana = float(np.median([lectura.grados for lectura in validas]))
    if mediana <= LIMITE_ABIERTA:
        minimo, maximo, veredicto = -math.inf, LIMITE_ABIERTA, AVISO
    elif mediana >= LIMITE_CARGADA:
        minimo, maximo, veredicto = LIMITE_CARGADA, math.inf, SIN_AVISO
    else:
        marca = min(validas, key=lambda lectura: abs(lectura.grados - mediana))
        return marca, SIN_VEREDICTO, 'La medida queda cerca del límite de apertura'

    consecutivas = 0
    for lectura in lecturas:
        consecutivas = (consecutivas + 1 if lectura is not None and minimo <= lectura.grados <= maximo else 0)
        if (consecutivas - 1) / fps >= DURACION_MINIMA:
            compatibles = [lectura for lectura in validas if minimo <= lectura.grados <= maximo]
            marca = min(compatibles, key=lambda lectura: abs(lectura.grados - mediana))
            return marca, veredicto, ''
    marca = min(validas, key=lambda lectura: abs(lectura.grados - mediana))
    return marca, SIN_VEREDICTO, 'La postura no se sostiene en cuadros consecutivos'
