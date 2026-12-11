"""Dar devoluciones después de un tiro filmado de perfil o desde atrás."""

import argparse
from math import ceil
from pathlib import Path
from time import perf_counter
from unicodedata import normalize

import cv2
import numpy as np

import chequeos_mano_demo as mano_trasera
import llegada_modelada
import mano_firme as mf
import piloto_common as pc
from demo_rodilla import (
    ANTES_DEL_INICIO_S, BUSQUEDA_INICIO_S, PUNTOS, cargar_modelos, datos_video,
    evaluar as evaluar_rodilla, leer_cuadro, puntos_visibles,
)
from evaluar_grabacion_monocular import eventos_perfil
from evaluar_muneca import LADOS
from piloto_chequeos import (
    CHECK_RULES, FOLLOW_S, MARGINS, ONSET_SEARCH_S, arm_elevation, axilla_angle, find_onset,
    forehead_height, judge_check, middle, onset_speed, profile_leg_trunk_angles, profile_posture_series,
    smooth, to_up,
)
from piloto_inferencia import infer_body
from prueba_una_camara import ARTICULACIONES, angulo_codo_cuerpo, angulo_lateral, medir as medir_codos
from spl_common import angle


NOMBRES = {
    'rodilla': 'Flexión de rodilla',
    'muneca': 'Mano firme',
    'codo-armado': 'Codo en el armado',
    'codo-estirado': 'Codo estirado',
    'hombro-90': 'Hombro a 90 grados',
    'brazo-final': 'Altura del brazo al terminar',
    'arranque-coordinado': 'Arranque coordinado',
    'llegada-coordinada': 'Llegada coordinada',
    'liberacion-frente': 'Altura de liberación',
    'tronco-quebrado': 'Quiebre del tronco',
    'cuerpo-inclinado': 'Inclinación del cuerpo',
    'pie-adelantado': 'Pie adelantado',
    'codo-cuerpo': 'Codo cerca del cuerpo',
    'antebrazo': 'Antebrazo alineado',
    'brazo-aro': 'Brazo derecho al aro',
    'apertura-pies': 'Apertura de pies',
    'dedos-separados': 'Dedos separados',
    'dedo-medio': 'Dedo medio sobre la pelota',
    'mano-apoyo': 'Mano y brazo de apoyo',
}
CHEQUEOS_TRASEROS = ('codo-cuerpo', 'antebrazo', 'brazo-aro')
CHEQUEOS_POSTURA = ('tronco-quebrado', 'cuerpo-inclinado', 'pie-adelantado')
SOLO_ATRAS = (*CHEQUEOS_TRASEROS, 'apertura-pies', *mano_trasera.CHEQUEOS)
CHEQUEOS_POR_VISTA = {'perfil': tuple(clave for clave in NOMBRES if clave not in SOLO_ATRAS),
                     'atras': SOLO_ATRAS}
REGLAS = {regla['key']: regla for regla in CHECK_RULES}
CORRECCIONES_BRAZO = {
    'hombro-90': ('Subi el brazo antes del latigazo', 'Baja el brazo antes del latigazo'),
    'brazo-final': ('Terminá con el brazo un poco más alto', 'Terminá con el brazo un poco más bajo'),
}
CORRECCIONES_POSTURA = {
    'cuerpo-inclinado': ('Cuerpo muy inclinado para atras', 'Cuerpo muy inclinado para adelante'),
}
FRACCION_VELOCIDAD_LANZAMIENTO = 0.3
MIN_APERTURA_LANZAMIENTO = 15
MIN_SUBIDA_CODO = 0.25  # Como fracción de la longitud del torso.
MIN_BRAZO_VISIBLE = 0.40  # Fracción de su longitud aparente en cuadros claros.
MARGEN_BORDE_TRASERO = 0.01  # Fracción del ancho de la imagen.
BUSQUEDA_LANZAMIENTO_TRASERO_S = 0.45
CIERRE_LANZAMIENTO_TRASERO_S = 0.17
SALTO_MUNECA_TRASERA = 0.25  # Fracción del torso entre dos cuadros a 30 Hz.
APERTURA_INICIAL_VISIBLE_TRASERA = (25, 135)  # Codo proyectado al inicio, antes de la extensión.
LLEGADA_PREVIA_S = 0.75
LLEGADA_SEGUIMIENTO_S = 0.40
MIN_APERTURA_RODILLA = 10
TOLERANCIA_PICO_RODILLA = 3
MIN_SEPARACION_TOBILLOS = 0.035  # Separación proyectada como fracción del largo nariz–tobillos.
MIN_SUBIDA_ARRANQUE = 5  # Grados de apertura para distinguir el movimiento del ruido de pose.
ANGULOS_ARRANQUE = {'rodilla': 'Rodilla', 'tronco': 'Tronco', 'brazo': 'Brazo'}


def leer_pose(captura, primero, ultimo, cuadros_cuerpo, cuadros_mano, modelos, mano, *, vista='perfil',
              caja_para=None, fin_carga=None):
    """`caja_para(cuadro)` puede dar la caja del tirador ya seguido; si no, se toma la persona mas grande."""
    detector, cuerpo, *manos = modelos
    tiempos, poses, lecturas = [], [], []
    anterior = None
    indices_brazo = list(LADOS[mano][:4])
    _, codo, _ = ARTICULACIONES[mano][0]
    captura.set(cv2.CAP_PROP_POS_FRAMES, primero)
    for cuadro in range(primero, ultimo + 1):
        if not captura.grab() or round(captura.get(cv2.CAP_PROP_POS_FRAMES)) != cuadro + 1:
            raise ValueError(f'No se pudo leer el cuadro {cuadro}')
        if cuadro not in cuadros_cuerpo and cuadro not in cuadros_mano:
            continue
        ok, imagen = captura.retrieve()
        if not ok:
            raise ValueError(f'No se pudo decodificar el cuadro {cuadro}')
        caja = caja_para(cuadro) if caja_para else None
        if caja is not None:
            puntos, puntajes = cuerpo(imagen, bboxes=[caja])
            puntos, puntajes = puntos[0], puntajes[0]
        else:
            _, caja, puntos, puntajes = infer_body(imagen, detector, cuerpo)
        if cuadro in cuadros_cuerpo:
            tiempos.append(captura.get(cv2.CAP_PROP_POS_MSEC) / 1000)
            pose = puntos_visibles(puntos, puntajes, imagen.shape, list(range(17)))
            if vista == 'atras' and caja is not None:
                ancho = imagen.shape[1]
                distancia = ancho - caja[2] if mano == 'derecha' else caja[0]
                # RTMW puede ubicar el codo dentro de la imagen aunque esté recortado.
                if distancia < MARGEN_BORDE_TRASERO * ancho:
                    pose[codo] = np.nan
            poses.append(pose)
        if cuadro in cuadros_mano:
            brazo = puntos_visibles(puntos, puntajes, imagen.shape, indices_brazo)
            visible = np.isfinite(brazo).all()
            if fin_carga is not None and cuadro <= fin_carga:
                visible = mf.en_carga(brazo)
            actual = mf.medir(imagen, manos[0], brazo, mano) if visible else None
            lectura = mf.Lectura(cuadro, actual[0], actual[1]) if actual and mf.continua(actual, anterior) else None
            lecturas.append(lectura)
            anterior = actual
    return np.asarray(tiempos), np.asarray(poses).reshape(-1, 17, 2), lecturas


def medir_hombro(tiempos, poses, eventos, mano, paso):
    """Devolver el índice y la apertura de la axila en el inicio del lanzamiento."""
    suelta = eventos['liberacion']
    antes = np.flatnonzero((tiempos >= suelta - BUSQUEDA_INICIO_S) & (tiempos <= suelta))
    if len(antes) < 5 or suelta - tiempos[antes[-1]] > 1.05 * paso:
        return None, None, 'Faltan cuadros previos a la suelta'
    brazo = ARTICULACIONES[mano][0]
    t = tiempos[antes]
    intervalos = np.diff(t)
    hombro, codo, muneca = np.moveaxis(poses[antes][:, brazo], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        apertura = angle(hombro - codo, muneca - codo)
    if not np.isfinite(apertura).all() or np.any((intervalos <= 0) | (intervalos > 1.5 * paso)):
        return None, None, 'Faltan cuadros claros del brazo antes de soltar'

    sin_inicio = (None, None, 'No se distingue el inicio del lanzamiento')
    concentrico = eventos['inicio_concentrico']
    if concentrico is None:
        return sin_inicio
    desde = int(np.searchsorted(t, concentrico, side='right')) - 1
    if not 0 <= desde < len(t) - 1:
        return sin_inicio

    # La pendiente por intervalo evita adelantar el cuadro al suavizar la apertura.
    aumento = apertura[desde:]
    velocidad = np.diff(aumento) / intervalos[desde:]
    apertura_rapida = (velocidad > 0) & (velocidad >= FRACCION_VELOCIDAD_LANZAMIENTO * velocidad.max())
    bordes = np.flatnonzero(np.diff(np.r_[False, apertura_rapida, False]))
    arranques = [i for i, j in zip(bordes[::2], bordes[1::2])
                 if aumento[j] - aumento[i] >= MIN_APERTURA_LANZAMIENTO]
    if len(arranques) != 1 or arranques[0] == 0:
        return sin_inicio

    indice = int(antes[desde + arranques[0]])
    pose = to_up(poses[indice:indice + 1])
    eje = middle(pose, pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER) - middle(pose, pc.LEFT_HIP, pc.RIGHT_HIP)
    hombro, codo, _ = brazo
    with np.errstate(invalid='ignore', divide='ignore'):
        grados = axilla_angle(eje, pose[:, codo] - pose[:, hombro])[0]
    if not np.isfinite(grados):
        return None, None, 'Faltan puntos claros del hombro o del tronco'
    return indice, float(grados), ''


def medir_brazo_final(tiempos, poses, suelta, mano, paso):
    """Devolver el índice y la altura del brazo en su máxima extensión."""
    indice, motivo = cuadro_brazo_extendido(tiempos, poses, suelta, mano, paso)
    if indice is None:
        return None, None, motivo
    hombro, _, muneca = ARTICULACIONES[mano][0]
    brazo = to_up(poses[indice, muneca] - poses[indice, hombro])
    if not np.any(brazo):
        return None, None, 'No se distingue la altura del brazo'
    return indice, float(arm_elevation(brazo, either_direction=True)), ''


def cuadro_brazo_extendido(tiempos, poses, suelta, mano, paso):
    """Buscar la máxima apertura visible del codo dentro del seguimiento."""
    fin = suelta + FOLLOW_S
    ventana = np.flatnonzero((tiempos >= suelta - 1e-8) & (tiempos <= fin + 1e-8))
    if (len(ventana) < 2 or tiempos[-1] < fin - 1e-8
            or tiempos[ventana[0]] - suelta > 1.05 * paso
            or fin - tiempos[ventana[-1]] > 1.05 * paso):
        return None, 'El recorte no cubre 200 ms de seguimiento'

    hombro, codo, muneca = np.moveaxis(poses[ventana][:, ARTICULACIONES[mano][0]], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        extension = angle(hombro - codo, muneca - codo)
    intervalos = np.diff(tiempos[ventana])
    if not np.isfinite(extension).all() or np.any((intervalos <= 0) | (intervalos > 1.5 * paso)):
        return None, 'Faltan cuadros claros del brazo después de soltar'

    return int(ventana[np.argmax(extension)]), ''


def cuadro_rodilla_extendida(tiempos, poses, indice_suelta, mano, paso):
    """Ubicar la máxima extensión visible de la rodilla de tiro."""
    suelta = tiempos[indice_suelta]
    if indice_suelta < 3 or tiempos[-1] - suelta < FOLLOW_S - 0.5 * paso:
        return None, 'El recorte no cubre la extensión de rodilla'

    cadera, rodilla, tobillo = np.moveaxis(poses[:, PUNTOS[mano][1:]], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        apertura = angle(cadera - rodilla, tobillo - rodilla)
    intervalos = np.diff(tiempos)
    if not np.isfinite(apertura).all() or np.any((intervalos <= 0) | (intervalos > 1.5 * paso)):
        return None, 'Faltan cuadros claros de la pierna de tiro'

    apertura = smooth(apertura, 3)
    fondo = int(np.argmin(apertura[:indice_suelta + 1]))
    pico = apertura[fondo:].max()
    if pico - apertura[fondo] < MIN_APERTURA_RODILLA:
        return None, 'No se distingue una extensión clara de rodilla'

    # Dos máximos que difieren por pocos grados pueden ser la misma extensión sostenida.
    centro = apertura[1:-1]
    picos = np.flatnonzero((centro >= apertura[:-2]) & (centro >= apertura[2:])
                           & (centro >= pico - TOLERANCIA_PICO_RODILLA)) + 1
    picos = picos[(picos > fondo) & (picos < len(tiempos) - 2)]
    if not len(picos):
        return None, 'La rodilla sigue extendiéndose al final'
    return int(picos[0]), ''


def medir_llegada(tiempos, poses, indice_suelta, mano, paso):
    """Medir los milisegundos de la suelta a la máxima extensión de rodilla."""
    maximo, motivo = cuadro_rodilla_extendida(tiempos, poses, indice_suelta, mano, paso)
    if maximo is None:
        return 'NA', None, motivo
    desfase = 1000 * (tiempos[maximo] - tiempos[indice_suelta])
    margen = MARGINS['llegada_coordinada_ms']
    if abs(desfase) <= margen + 1e-8:
        return 'ok', desfase, 'La rodilla y la suelta llegan coordinadas'
    orden = 'después' if desfase > 0 else 'antes'
    return 'corregir', desfase, f'La rodilla termina de extenderse {orden} de soltar'


def sentido_perfil(poses):
    """Inferir el sentido del aro en un perfil fijo a partir de la nariz y las orejas."""
    cara = poses[:, pc.NOSE, None] - poses[:, [pc.LEFT_EAR, pc.RIGHT_EAR]]
    visibles = np.isfinite(cara).all(axis=2)
    cuentan = visibles.sum(axis=1)
    eje = np.where(visibles[..., None], cara, 0).sum(axis=1)
    x = eje[:, 0]
    claros = (abs(x) > 2 * cuentan) & (abs(x) > 0.5 * np.linalg.norm(eje, axis=1))
    votos = np.sign(x[claros])
    if len(votos) < 3 or abs(votos.mean()) < 0.5:
        return None
    return int(np.sign(votos.sum()))


def fondo_rodilla(angulos):
    """Buscar la máxima flexión suavizada cuando la carga queda dentro de la ventana."""
    if len(angulos) < 3 or not np.isfinite(angulos).all():
        return None
    fondo = int(np.argmin(smooth(angulos, 3)))
    return fondo if 0 < fondo < len(angulos) - 1 else None


def cuadro_inclinacion(tiempos, poses, valores, mano, paso):
    """Elegir la inclinación de mayor magnitud entre el inicio del empuje y la suelta."""
    intervalos = np.diff(tiempos)
    if np.any((intervalos <= 0) | (intervalos > 1.5 * paso)):
        return None, 'Faltan cuadros para ubicar el empuje y la suelta'
    inicio = eventos_perfil(tiempos, poses, tiempos[-1], mano)['inicio_concentrico']
    if inicio is None:
        return None, 'No se distingue el inicio del empuje'
    primero = int(np.searchsorted(tiempos, inicio))
    if len(tiempos) - primero < 2:
        return None, 'Faltan cuadros entre el empuje y la suelta'
    if not np.isfinite(valores[primero:]).all():
        return None, 'Faltan hombros o tobillos entre el empuje y la suelta'
    return primero + int(np.argmax(abs(valores[primero:]))), ''


def evaluar_postura(cuadros, tiempos, poses, indice_suelta, mano, paso, chequeos):
    """Juzgar cada postura en su propio cuadro usando una sola serie de poses."""
    suelta = tiempos[indice_suelta]
    desde = np.searchsorted(tiempos, suelta - BUSQUEDA_INICIO_S - 1e-8)
    antes = slice(desde, indice_suelta + 1)
    sentido = sentido_perfil(poses[antes])
    if sentido is None:
        return dict.fromkeys(chequeos, ('NA', None, 'No se distingue hacia dónde mira el tirador'))

    series = profile_posture_series(to_up(poses), mano, sentido)
    mediciones = {}
    if 'tronco-quebrado' in chequeos:
        primero = max(0, indice_suelta - ceil(LLEGADA_PREVIA_S / paso))
        indice, motivo = cuadro_rodilla_extendida(
            tiempos[primero:], poses[primero:], indice_suelta - primero, mano, paso,
        )
        if indice is not None:
            indice += primero
        mediciones['tronco-quebrado'] = (indice, motivo or 'Faltan referencias claras de tronco o tobillos')
    if 'cuerpo-inclinado' in chequeos:
        valores = series['cuerpo_inclinado'][antes]
        indice, motivo = cuadro_inclinacion(tiempos[antes], poses[antes], valores, mano, paso)
        mediciones['cuerpo-inclinado'] = (None if indice is None else desde + indice, motivo)
    if 'pie-adelantado' in chequeos:
        angulos = profile_leg_trunk_angles(poses[antes], mano)['rodilla']
        indice = fondo_rodilla(angulos)
        motivo = 'No se distingue el fondo de la carga'
        intervalos = np.diff(tiempos[antes])
        if indice is not None and np.all((intervalos > 0) & (intervalos <= 1.5 * paso)):
            indice += desde
            motivo = 'Faltan referencias claras de nariz o tobillos'
            pose = poses[indice:indice + 1]
            largo = np.linalg.norm(pose[0, pc.NOSE] - middle(pose, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)[0])
            separacion = np.linalg.norm(pose[0, pc.RIGHT_ANKLE] - pose[0, pc.LEFT_ANKLE])
            if largo > 0 and separacion <= MIN_SEPARACION_TOBILLOS * largo:
                series['pie_adelantado'][indice] = np.nan
                motivo = 'Los tobillos se superponen o quedan demasiado cerca'
        else:
            indice = None
        mediciones['pie-adelantado'] = (indice, motivo)

    resultados = {}
    for chequeo, (indice, motivo) in mediciones.items():
        clave = chequeo.replace('-', '_')
        valor = series[clave][indice] if indice is not None else np.nan
        cuadro = f'\nCuadro {cuadros[indice]} ({tiempos[indice]:.3f} s)' if indice is not None else ''
        if not np.isfinite(valor):
            resultados[chequeo] = ('NA', None, motivo + cuadro)
            continue
        regla = REGLAS[clave]
        if chequeo in CORRECCIONES_POSTURA:
            bajo, alto = CORRECCIONES_POSTURA[chequeo]
            regla = dict(regla, low_text=bajo, high_text=alto)
        juicio = judge_check(regla, {clave: valor})
        detalle = juicio['text'].capitalize() or 'Dentro del rango'
        resultados[chequeo] = (juicio['state'], juicio['value'], detalle + cuadro)
    return resultados


def angulos_arranque(poses, mano):
    hombro, codo, _ = ARTICULACIONES[mano][0]
    brazo = to_up(poses[:, codo] - poses[:, hombro])
    elevacion = arm_elevation(brazo, either_direction=True)
    elevacion[~np.any(brazo, axis=1)] = np.nan
    # La inclinación del tronco no debe contar como elevación del brazo.
    return dict(profile_leg_trunk_angles(poses, mano), brazo=elevacion)


def medir_arranque(tiempos, series, suelta, paso):
    """Estimar los tres arranques con la ventana del piloto y la suelta marcada."""
    limite_fondo = suelta - BUSQUEDA_INICIO_S
    desde = np.searchsorted(tiempos, limite_fondo - 1e-8)
    sin_fondo = {}, 'No se distingue el fondo de la carga'
    intervalos = np.diff(tiempos)
    if (len(tiempos) - desde < 5 or suelta - tiempos[-1] > 1.05 * paso
            or np.any((intervalos <= 0) | (intervalos > 1.5 * paso))):
        return {}, 'Faltan cuadros previos a la suelta'

    rodilla = series['rodilla'][desde:]
    fondo = fondo_rodilla(rodilla)
    if fondo is None:
        return sin_fondo
    inicio = tiempos[desde + fondo] - ONSET_SEARCH_S
    if tiempos[0] - inicio > 1.05 * paso:
        return {}, 'El recorte no cubre el inicio de la carga'

    # Queda un cuadro anterior al límite cuando la grilla no cae exactamente ahí.
    primero = max(0, np.searchsorted(tiempos, inicio, side='right') - 1)
    t = tiempos[primero:]
    arranques = {}
    faltan = []
    for clave, nombre in ANGULOS_ARRANQUE.items():
        valores = series[clave][primero:]
        arranque = np.nan
        if np.isfinite(valores).all():
            arranque = find_onset(valores, t, 0, len(t) - 1)
        if np.isfinite(arranque) and arranque >= inicio - 1e-8:
            apertura = np.interp(arranque, t, valores)
            umbral = apertura + MIN_SUBIDA_ARRANQUE
            subidas = np.flatnonzero((t > arranque) & (valores >= umbral))
            if len(subidas):
                if clave != 'brazo':
                    # La pendiente suavizada se adelanta a la apertura visible de rodilla y tronco.
                    cuadro = subidas[0]
                    arranque = np.interp(umbral, valores[cuadro - 1:cuadro + 1], t[cuadro - 1:cuadro + 1])
                arranques[clave] = arranque
                continue
        faltan.append(nombre.lower())
    motivo = 'No se distingue el arranque de ' + ', '.join(faltan) if faltan else ''
    return arranques, motivo


def evaluar_arranque(tiempos, poses, mano, paso):
    """Comparar el desfase con el margen provisional y controlar su sensibilidad a la cadencia."""
    suelta = tiempos[-1]
    series = angulos_arranque(poses, mano)
    arranques, motivo = medir_arranque(tiempos, series, suelta, paso)
    instantes = '  |  '.join(f'{ANGULOS_ARRANQUE[clave]} {t:.3f} s' for clave, t in arranques.items())
    if motivo:
        return 'NA', None, '\n'.join(filter(None, (motivo, instantes)))

    desfase = float(1000 * (max(arranques.values()) - min(arranques.values())))
    margen = MARGINS['arranque_coordinado_ms']
    supera = desfase > margen + 1e-8
    detalle = f'Sobre {margen} ms' if supera else f'Hasta {margen} ms'
    orden = sorted(arranques, key=arranques.get)
    cambios = False
    for fase in (0, 1):
        muestra = slice(fase, None, 2)
        alternativo, motivo = medir_arranque(tiempos[muestra], {k: v[muestra] for k, v in series.items()},
                                             suelta, 2 * paso)
        if motivo:
            cambios = True
            break
        otro_desfase = 1000 * (max(alternativo.values()) - min(alternativo.values()))
        if (sorted(alternativo, key=alternativo.get) != orden or (otro_desfase > margen + 1e-8) != supera
                or abs(otro_desfase - desfase) > paso * 1000):
            cambios = True
            break
    if cambios:
        detalle += '. Cambia con la cadencia'
    return 'prueba', desfase, detalle + '\n' + instantes


def medir_liberacion(pose, mano):
    """Comparar la muñeca de tiro con la frente en el cuadro marcado."""
    puntos = to_up(pose[None])
    frente, largo = forehead_height(puntos)
    muneca_y = puntos[0, PUNTOS[mano][0], 1]
    if not np.isfinite([frente[0], largo[0], muneca_y]).all() or largo[0] <= 0 or frente[0] > 0:
        return 'NA', None, 'Faltan referencias visibles de frente o muñeca'

    diferencia = float(100 * (muneca_y - frente[0]) / largo[0])
    if diferencia > 0:
        return 'ok', diferencia, 'La muñeca supera la frente estimada'
    return 'corregir', diferencia, 'La muñeca no supera la frente estimada'


def medir_codo_cuerpo(tiempos, poses, suelta, mano, paso):
    """Devolver el inicio estimado y la devolución de codo para la vista trasera."""
    antes = (tiempos >= suelta - BUSQUEDA_INICIO_S - 1e-8) & (tiempos <= suelta + 1e-8)
    t, pose = tiempos[antes], poses[antes]
    intervalos = np.diff(t)
    if (len(t) < 5 or t[0] - (suelta - BUSQUEDA_INICIO_S) > 1.05 * paso
            or suelta - t[-1] > 1.05 * paso or np.any((intervalos <= 0) | (intervalos > 1.5 * paso))):
        return None, ('NA', None, 'Faltan cuadros previos a la suelta')

    hombro, codo, _ = ARTICULACIONES[mano][0]
    altura = -pose[:, codo, 1]
    visible = np.isfinite(altura)
    if not (visible[0] and visible[-1]) or np.count_nonzero(~visible) > 2:
        return None, ('NA', None, 'Faltan cuadros claros del codo antes de soltar')

    # Se rellenan huecos cortos para detectar el evento. El ángulo usa la pose original.
    altura = np.interp(t, t[visible], altura[visible])
    inicio = find_onset(altura, t, 0, len(t) - 1)
    inicio_ambiguo = (None, ('NA', None, 'No se distingue el inicio del empuje'))
    if not np.isfinite(inicio):
        return inicio_ambiguo
    indice = int(np.argmin(abs(t - inicio)))
    if not 0 < indice < len(t) - 2:
        return inicio_ambiguo

    eje = middle(pose, pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER) - middle(pose, pc.LEFT_HIP, pc.RIGHT_HIP)
    torso = np.linalg.norm(eje, axis=1)
    torso_claro = np.isfinite(torso) & (torso > 0)
    if not torso_claro.any():
        return inicio, ('NA', None, 'No se ven bien los hombros y la cadera')
    if altura[indice:].max() - altura[indice] < MIN_SUBIDA_CODO * np.median(torso[torso_claro]):
        return inicio_ambiguo

    velocidad = onset_speed(altura, t)
    pico = velocidad.max()
    subidas = np.flatnonzero(np.diff(np.r_[False, velocidad >= 0.2 * pico, False]))
    fuertes = sum(velocidad[i:j].max() >= 0.6 * pico for i, j in zip(subidas[::2], subidas[1::2]))
    if fuertes > 1:
        return inicio_ambiguo

    # El inicio interpolado cae entre dos cuadros. Ambos deben sostener la devolución.
    despues = int(np.searchsorted(t, inicio))
    entorno = [despues] if t[despues] == inicio else [despues - 1, despues]
    if not torso_claro[entorno].all():
        return inicio, ('NA', None, 'No se ven bien los hombros y la cadera')

    brazo = pose[:, codo] - pose[:, hombro]
    longitud = np.linalg.norm(brazo, axis=1)
    proporcion = np.divide(longitud, torso, out=np.full_like(torso, np.nan), where=torso_claro)
    referencia = proporcion[np.isfinite(proporcion) & (proporcion > 0)]
    if (not len(referencia) or not np.isfinite(proporcion[entorno]).all()
            or np.any(proporcion[entorno] < MIN_BRAZO_VISIBLE * np.percentile(referencia, 90))):
        return inicio, ('NA', None, 'Se ve muy poco del brazo al inicio del empuje')

    angulos = angulo_codo_cuerpo(eje, brazo, mano)
    regla = REGLAS['codo_cuerpo']
    resultado = judge_check(regla, {'codo_cuerpo': angulos[indice]})
    otro = entorno[-1] if indice == entorno[0] else entorno[0]
    if judge_check(regla, {'codo_cuerpo': angulos[otro]})['text'] != resultado['text']:
        return inicio, ('NA', None, 'El ángulo cruza un límite cerca del inicio')
    detalle = resultado['text'].capitalize() or 'Dentro del rango'
    return inicio, (resultado['state'], resultado['value'], detalle)


def cuadro_lanzamiento_trasero(tiempos, poses, suelta, mano, paso):
    """Ubicar el cuadro anterior a la apertura rápida del codo de tiro."""
    desde = suelta - BUSQUEDA_LANZAMIENTO_TRASERO_S
    ventana = np.flatnonzero((tiempos >= desde - 1e-8) & (tiempos <= suelta + 1e-8))
    t = tiempos[ventana]
    intervalos = np.diff(t)
    if (len(t) < 5 or t[0] - desde > 1.05 * paso or suelta - t[-1] > 1.05 * paso
            or np.any((intervalos <= 0) | (intervalos > 1.5 * paso))):
        return None, 'Faltan cuadros previos al lanzamiento'

    hombro, codo, muneca = np.moveaxis(poses[ventana][:, ARTICULACIONES[mano][0]], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        apertura = angle(hombro - codo, muneca - codo)
    velocidad = np.diff(apertura) / intervalos
    velocidad_final = velocidad[t[1:] >= suelta - CIERRE_LANZAMIENTO_TRASERO_S]
    velocidad_final = velocidad_final[np.isfinite(velocidad_final)]
    if not len(velocidad_final):
        return None, 'Faltan cuadros claros del brazo antes de soltar'

    rapida = (velocidad > 0) & (velocidad >= FRACCION_VELOCIDAD_LANZAMIENTO * velocidad_final.max())
    bordes = np.flatnonzero(np.diff(np.r_[False, rapida, False]))
    arranques = [(i, j) for i, j in zip(bordes[::2], bordes[1::2])
                 if (t[j] >= suelta - CIERRE_LANZAMIENTO_TRASERO_S
                     and apertura[j] - apertura[i] >= MIN_APERTURA_LANZAMIENTO)]
    if len(arranques) != 1:
        return None, 'No se distingue el inicio del lanzamiento'
    inicio, fin = arranques[0]
    if inicio == 0 or fin - inicio < 2 or not np.isfinite(apertura[inicio - 1:]).all():
        return None, 'No se distingue el inicio del lanzamiento'
    return int(ventana[inicio]), ''


def medir_alineacion_trasera(tiempos, poses, suelta, mano, paso, chequeo):
    """Devolver el índice, el ángulo lateral y el motivo si no se puede medir."""
    if chequeo == 'antebrazo':
        indice, motivo = cuadro_lanzamiento_trasero(tiempos, poses, suelta, mano, paso)
    else:
        indice, motivo = cuadro_brazo_extendido(tiempos, poses, suelta, mano, paso)
    if indice is None:
        return None, None, motivo

    hombro, codo, muneca = ARTICULACIONES[mano][0]
    cuerpo = poses[indice, [pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER, pc.RIGHT_HIP, pc.LEFT_HIP]]
    if not np.isfinite(cuerpo).all():
        return indice, None, 'Faltan puntos claros del tronco'
    if cuerpo[0, 0] >= cuerpo[1, 0] or cuerpo[3, 0] >= cuerpo[2, 0]:
        return indice, None, 'La reconstrucción del cuerpo cambia de lado'
    eje = cuerpo[:2].mean(axis=0) - cuerpo[2:].mean(axis=0)
    torso = np.linalg.norm(eje)
    mu = poses[indice, muneca]
    if cv2.pointPolygonTest(cuerpo.astype(np.float32), tuple(map(float, mu)), False) >= 0:
        return indice, None, 'La muñeca se superpone al tronco'

    # Las orejas delimitan la cabeza que puede ocultar la muñeca en la vista trasera.
    orejas = poses[indice, [pc.LEFT_EAR, pc.RIGHT_EAR]]
    if np.isfinite(orejas).all() and np.all(
        (orejas.min(axis=0) - [0.10 * torso, 0.20 * torso] <= mu)
        & (mu <= orejas.max(axis=0) + [0.10 * torso, 0.14 * torso])
    ):
        return indice, None, 'La muñeca se superpone a la cabeza'

    cerca = poses[max(0, indice - 1):indice + 2]
    muneca_relativa = cerca[:, muneca] - cerca[:, hombro]
    if np.any(np.linalg.norm(np.diff(muneca_relativa, axis=0), axis=1) > SALTO_MUNECA_TRASERA * torso):
        return indice, None, 'La reconstrucción de la muñeca salta cerca del cuadro medido'

    brazo = mu - poses[indice, hombro]
    if chequeo == 'antebrazo':
        brazo = mu - poses[indice, codo]
        with np.errstate(invalid='ignore', divide='ignore'):
            apertura = angle(poses[indice, hombro] - poses[indice, codo], brazo)
        minimo, maximo = APERTURA_INICIAL_VISIBLE_TRASERA
        if not minimo <= apertura <= maximo:
            return indice, None, 'El codo no se distingue en el inicio del lanzamiento'
    grados = angulo_lateral(eje, brazo, mano)
    if not np.isfinite(grados):
        return indice, None, 'No se distingue la dirección del brazo'
    return indice, float(grados), ''


def analizar(video, mano, suelta, chequeos, modelos, hilos, dispositivo, *, vista='perfil', registro=None,
             caja_para=None, llegada_con_rfdetr=False):
    """Si `registro` es un dict, se completa con los tiempos y las poses leidas, para dibujarlas."""
    solicitados = tuple(chequeos)
    if any(clave not in NOMBRES for clave in solicitados):
        raise ValueError('Chequeo desconocido')
    aplicables = CHEQUEOS_POR_VISTA[vista]
    chequeos = tuple(clave for clave in solicitados if clave in aplicables)
    mano_activa = tuple(clave for clave in chequeos if clave in mano_trasera.CHEQUEOS)
    captura = cv2.VideoCapture(str(video))
    try:
        fps, cuadro_suelta = datos_video(captura, suelta)
        total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
        salto = max(1, round(fps / 15))
        previo = BUSQUEDA_INICIO_S + (ANTES_DEL_INICIO_S if vista == 'perfil' else 0)
        inicio = max(0, ceil((suelta - previo) * fps / salto - 1) * salto)
        fin_estimado = (suelta + (FOLLOW_S if vista == 'perfil' else 0)) * fps
        if 'brazo-final' in chequeos:
            # Redondear hacia un cuadro posterior aunque la marca esté en la grilla de muestreo.
            fin_estimado += 1
        fin = min(total - 1, ceil(fin_estimado / salto) * salto)
        primero_mano = cuadro_suelta - round(mf.VENTANA_CARGA[0] * fps)
        ultimo_mano = cuadro_suelta - max(1, round(0.05 * fps))
        cuadros_mano = range(0)
        if 'muneca' in chequeos and primero_mano >= 0 and ultimo_mano - primero_mano >= 3:
            cuadros_mano = range(primero_mano, ultimo_mano + 1)
        cuadros_base = range(0)
        if any(clave not in ('muneca', 'arranque-coordinado', 'llegada-coordinada', 'liberacion-frente',
                             'antebrazo', 'brazo-aro', 'apertura-pies', *mano_trasera.CHEQUEOS, *CHEQUEOS_POSTURA)
               for clave in chequeos):
            cuadros_base = range(inicio, fin + 1, salto)
            if 'brazo-final' in chequeos and cuadros_base[-1] < fin:
                cuadros_base = (*cuadros_base, fin)

        cuadros_llegada = range(0)
        salto_30 = max(1, round(fps / 30))
        alineaciones = [c for c in chequeos if c in ('antebrazo', 'brazo-aro')]
        cuadros_alineacion = ()
        if alineaciones or mano_activa:
            buscar_inicio = 'antebrazo' in chequeos or mano_activa
            previos = ceil(BUSQUEDA_LANZAMIENTO_TRASERO_S * fps / salto_30) + 1 if buscar_inicio else 1
            posteriores = ceil(FOLLOW_S * fps / salto_30) + 1 if 'brazo-aro' in chequeos else 1
            primero = cuadro_suelta - min(previos, cuadro_suelta // salto_30) * salto_30
            ultimo = min(total - 1, cuadro_suelta + posteriores * salto_30)
            cuadros_alineacion = tuple(range(primero, ultimo + 1, salto_30))
            if cuadros_alineacion[-1] < ultimo:
                cuadros_alineacion = (*cuadros_alineacion, ultimo)
        if 'llegada-coordinada' in chequeos:
            previa = llegada_modelada.ANTES_S if llegada_con_rfdetr else LLEGADA_PREVIA_S
            seguimiento = llegada_modelada.DESPUES_S if llegada_con_rfdetr else LLEGADA_SEGUIMIENTO_S
            previos = ceil(previa * fps / salto_30)
            posteriores = ceil(seguimiento * fps / salto_30)
            primero = cuadro_suelta - min(previos, cuadro_suelta // salto_30) * salto_30
            ultimo = min(total - 1, cuadro_suelta + posteriores * salto_30)
            cuadros_llegada = range(primero, ultimo + 1, salto_30)
        cuadros_arranque = range(0)
        if 'arranque-coordinado' in chequeos:
            previos = ceil((BUSQUEDA_INICIO_S + ONSET_SEARCH_S) * fps / salto_30)
            primero = cuadro_suelta - min(previos, cuadro_suelta // salto_30) * salto_30
            cuadros_arranque = range(primero, cuadro_suelta + 1, salto_30)
        cuadros_liberacion = (cuadro_suelta,) if 'liberacion-frente' in chequeos else ()
        postura = [clave for clave in chequeos if clave in CHEQUEOS_POSTURA]
        cuadros_postura = range(0)
        if postura:
            previos = ceil(BUSQUEDA_INICIO_S * fps / salto_30)
            posteriores = ceil(LLEGADA_SEGUIMIENTO_S * fps / salto_30) if 'tronco-quebrado' in postura else 0
            primero = cuadro_suelta - min(previos, cuadro_suelta // salto_30) * salto_30
            ultimo = min(total - 1, cuadro_suelta + posteriores * salto_30)
            cuadros_postura = range(primero, ultimo + 1, salto_30)
        cuadros_cuerpo = sorted(set(cuadros_base).union(
            cuadros_arranque, cuadros_llegada, cuadros_liberacion, cuadros_alineacion, cuadros_postura,
        ))
        tiempos, poses, lecturas_mano = np.empty(0), np.empty((0, 17, 2)), []
        if cuadros_cuerpo or cuadros_mano:
            activos = [cuadros for cuadros in (cuadros_cuerpo, cuadros_mano) if cuadros]
            incluir_mano = bool(cuadros_mano or set(mano_activa).intersection((mano_trasera.DEDOS, mano_trasera.MEDIO)))
            cargados = cargar_modelos(modelos, hilos, dispositivo, incluir_mano=incluir_mano)
            opciones = {'vista': vista}
            if caja_para is not None:
                opciones['caja_para'] = caja_para
            if cuadros_mano:
                opciones['fin_carga'] = cuadro_suelta - round(mf.VENTANA_CARGA[1] * fps)
            tiempos, poses, lecturas_mano = leer_pose(
                captura, min(c[0] for c in activos), max(c[-1] for c in activos),
                cuadros_cuerpo, cuadros_mano, cargados, mano, **opciones,
            )
        if registro is not None:
            registro.update(tiempos=tiempos.copy(), poses=poses.copy())

        vista_requerida = 'Requiere una vista desde atrás' if vista == 'perfil' else 'Requiere una vista de perfil'
        resultados = {clave: ('NA', None, vista_requerida) for clave in solicitados if clave not in aplicables}
        if 'apertura-pies' in chequeos:
            resultados['apertura-pies'] = ('NA', None, 'Falta una vista que permita verificar talón y punta de ambos pies')
        if mano_activa:
            indices = np.searchsorted(cuadros_cuerpo, cuadros_alineacion)
            indice, motivo = cuadro_lanzamiento_trasero(tiempos[indices], poses[indices], suelta, mano, salto_30 / fps)
            if indice is None:
                resultados.update({clave: ('NA', None, motivo) for clave in mano_activa})
            else:
                resultados.update(mano_trasera.resultados(
                    captura, cuadros_alineacion[indice], total, cargados, Path(modelos), mano, mano_activa,
                    caja_para=caja_para,
                ))
        if alineaciones:
            indices = np.searchsorted(cuadros_cuerpo, cuadros_alineacion)
            for chequeo in alineaciones:
                _, grados, motivo = medir_alineacion_trasera(
                    tiempos[indices], poses[indices], suelta, mano, salto_30 / fps, chequeo,
                )
                resultados[chequeo] = juzgar_brazo(chequeo, grados, motivo)
        if 'arranque-coordinado' in chequeos:
            indices = np.searchsorted(cuadros_cuerpo, cuadros_arranque)
            resultados['arranque-coordinado'] = evaluar_arranque(
                tiempos[indices], poses[indices], mano, salto_30 / fps,
            )
        if 'llegada-coordinada' in chequeos:
            indices = np.searchsorted(cuadros_cuerpo, cuadros_llegada)
            argumentos = tiempos[indices], poses[indices], cuadros_llegada.index(cuadro_suelta), mano, salto_30 / fps
            if llegada_con_rfdetr:
                resultados['llegada-coordinada'] = llegada_modelada.medir(
                    *argumentos, LLEGADA_PREVIA_S, LLEGADA_SEGUIMIENTO_S,
                )
            else:
                resultados['llegada-coordinada'] = medir_llegada(*argumentos)
        if 'liberacion-frente' in chequeos:
            indice = np.searchsorted(cuadros_cuerpo, cuadro_suelta)
            resultados['liberacion-frente'] = medir_liberacion(poses[indice], mano)
        if postura:
            indices = np.searchsorted(cuadros_cuerpo, cuadros_postura)
            resultados.update(evaluar_postura(cuadros_postura, tiempos[indices], poses[indices],
                                               cuadros_postura.index(cuadro_suelta), mano, salto_30 / fps, postura))

        indices = np.searchsorted(cuadros_cuerpo, cuadros_base)
        tiempos, poses = tiempos[indices], poses[indices]
        if 'rodilla' in chequeos:
            antes = tiempos <= suelta
            _, grados, veredicto, motivo = evaluar_rodilla(tiempos[antes], poses[antes][:, PUNTOS[mano]], suelta, salto / fps)
            estado = 'NA' if veredicto == 'sin veredicto' else 'ok' if veredicto == 'dentro del rango' else 'corregir'
            resultados['rodilla'] = (estado, grados, motivo or veredicto.capitalize())
        if 'muneca' in chequeos:
            resultados['muneca'] = mf.medir_cambio(lecturas_mano, fps, cuadro_suelta)
        codos = [clave for clave in chequeos if clave in ('codo-armado', 'codo-estirado')]
        if codos or 'hombro-90' in chequeos:
            eventos = eventos_perfil(tiempos, poses, suelta, mano)
        if codos:
            medidas = medir_codos(tiempos, poses, eventos, mano, 'perfil')
            for chequeo in codos:
                regla = REGLAS[chequeo.replace('-', '_')]
                resultado = judge_check(regla, medidas)
                detalle = resultado['text'].capitalize() or 'Dentro del rango'
                if resultado['state'] == 'NA':
                    detalle = ('Faltan cuadros claros después de la suelta' if chequeo == 'codo-estirado'
                               else 'No se pudo medir el inicio del lanzamiento')
                resultados[chequeo] = (resultado['state'], resultado['value'], detalle)
        if 'hombro-90' in chequeos:
            _, grados, motivo = medir_hombro(tiempos, poses, eventos, mano, salto / fps)
            resultados['hombro-90'] = juzgar_brazo('hombro-90', grados, motivo)
        if 'brazo-final' in chequeos:
            _, grados, motivo = medir_brazo_final(tiempos, poses, suelta, mano, salto / fps)
            resultados['brazo-final'] = juzgar_brazo('brazo-final', grados, motivo)
        if 'codo-cuerpo' in chequeos:
            _, resultados['codo-cuerpo'] = medir_codo_cuerpo(tiempos, poses, suelta, mano, salto / fps)

        captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro_suelta)
        imagen = leer_cuadro(captura, cuadro_suelta)
        if registro is not None:
            registro.setdefault('tiempos', np.empty(0))
            registro.setdefault('poses', np.empty((0, 17, 2)))
            registro.update(alto=imagen.shape[0], ancho=imagen.shape[1])
        return imagen, {clave: resultados[clave] for clave in solicitados}
    finally:
        captura.release()


def juzgar_brazo(chequeo, grados, motivo):
    if grados is None:
        return 'NA', None, motivo
    clave = chequeo.replace('-', '_')
    regla = REGLAS[clave]
    if chequeo in CORRECCIONES_BRAZO:
        bajo, alto = CORRECCIONES_BRAZO[chequeo]
        regla = dict(regla, low_text=bajo, high_text=alto)
    resultado = judge_check(regla, {clave: grados})
    detalle = resultado['text'] or 'Dentro del rango'
    if chequeo in CHEQUEOS_TRASEROS:
        detalle = detalle.capitalize()
    return resultado['state'], resultado['value'], detalle


def formatear_medida(chequeo, valor, *, en_panel=False):
    if valor is None:
        return ''
    if chequeo == 'llegada-coordinada':
        return f'{valor:+.1f} ms'
    if chequeo == 'arranque-coordinado':
        return f'{valor:.1f} ms'
    if chequeo in ('liberacion-frente', 'pie-adelantado'):
        return f'{valor:+.1f} % del largo'
    if chequeo in (mano_trasera.MEDIO, mano_trasera.APOYO):
        return f'{valor:+.2f} radios'
    if chequeo in ('muneca', 'antebrazo', 'brazo-aro', 'tronco-quebrado', 'cuerpo-inclinado'):
        return f'{valor:+.1f} grados' if en_panel else f'{valor:+.1f}°'
    return f'{valor:.1f} grados' if en_panel else f'{valor:.1f}°'


def dibujar(imagen, resultados, vista='perfil'):
    alto, ancho = imagen.shape[:2]
    escala_foto = min(710 / alto, 600 / ancho)
    foto = cv2.resize(imagen, (round(ancho * escala_foto), round(alto * escala_foto)), interpolation=cv2.INTER_AREA)
    columnas = 2 if len(resultados) > 10 else 1
    filas = ceil(len(resultados) / columnas)
    ancho_columna = 690
    alto_fila = 146
    alto_panel = max(750, 160 + filas * alto_fila)
    panel = np.full((alto_panel, ancho_columna * columnas, 3), (23, 26, 30), dtype=np.uint8)
    texto, tenue = (247, 244, 238), (188, 185, 177)
    colores = {'ok': (127, 214, 131), 'corregir': (98, 193, 255), 'NA': (177, 172, 164),
               'prueba': (224, 200, 152)}

    def escribir(linea, x, y, escala, color, grosor=1):
        letra = normalize('NFKD', linea.replace('–', '-').replace('·', '/')).encode('ascii', 'ignore').decode('ascii')
        ancho = cv2.getTextSize(letra, cv2.FONT_HERSHEY_SIMPLEX, escala, grosor)[0][0]
        escala *= min(1, 610 / max(ancho, 1))
        cv2.putText(panel, letra, (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor, cv2.LINE_AA)

    escribir('Tiro libre', 38, 75, 1.65, texto, 3)
    escribir('Una cámara de perfil' if vista == 'perfil' else 'Una cámara desde atrás', 40, 115, 0.65, tenue)
    ordenados = sorted(resultados.items(), key=lambda par: par[0] not in CHEQUEOS_POR_VISTA[vista])
    for numero, (chequeo, (estado, valor, detalle)) in enumerate(ordenados):
        columna, fila = divmod(numero, filas)
        x = columna * ancho_columna
        base = 175 + fila * alto_fila
        cv2.line(panel, (x + 39, base - 22), (x + 650, base - 22), (57, 61, 64), 1, cv2.LINE_AA)
        escribir(NOMBRES[chequeo], x + 40, base + 11, 0.78, texto, 2)
        estado_texto = {'ok': 'En rango', 'corregir': 'Corregir', 'NA': 'Sin veredicto',
                        'prueba': 'Resultado de prueba' if chequeo == 'arranque-coordinado' else 'Medición experimental'}[estado]
        medida = formatear_medida(chequeo, valor, en_panel=True)
        if medida:
            estado_texto += f'  |  {medida}'
        escribir(estado_texto, x + 40, base + 45, 0.68, colores[estado], 2)
        if estado != 'ok' or chequeo in ('llegada-coordinada', 'liberacion-frente', *CHEQUEOS_POSTURA):
            lineas = detalle.splitlines()
            if estado == 'ok' and chequeo in CHEQUEOS_POSTURA:
                lineas = lineas[1:]  # El encabezado ya muestra que está en rango.
            interlineado = 20 if chequeo in (*CHEQUEOS_POSTURA, mano_trasera.DEDOS) else 24
            for i, linea in enumerate(lineas):
                escribir(linea, x + 40, base + 76 + i * interlineado, 0.61, tenue)

    margen = (alto_panel - foto.shape[0]) // 2
    foto = cv2.copyMakeBorder(foto, margen, alto_panel - foto.shape[0] - margen, 20, 20, cv2.BORDER_CONSTANT,
                              value=(23, 26, 30))
    return np.hstack((foto, panel))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path, help='video de una cámara fija')
    parser.add_argument('--suelta', type=float, required=True, help='segundo de la suelta desde el inicio del video')
    parser.add_argument('--mano', choices=PUNTOS, required=True)
    parser.add_argument('--vista', choices=CHEQUEOS_POR_VISTA, default='perfil')
    parser.add_argument('--chequeos', choices=NOMBRES, nargs='+',
                        help='por defecto se informa el catálogo completo de 19 chequeos para esta vista')
    parser.add_argument('--salida', type=Path, required=True, help='PNG con las devoluciones del tiro')
    parser.add_argument('--modelos', type=Path, default=pc.MODELS_DIR)
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
    parser.add_argument('--hilos', type=int, default=6)
    args = parser.parse_args()
    if args.hilos < 1 or args.salida.suffix.lower() != '.png' or args.video.resolve() == args.salida.resolve():
        parser.error('Usá al menos un hilo y una salida PNG distinta del video')
    if args.chequeos:
        chequeos = tuple(dict.fromkeys(args.chequeos))
    else:
        chequeos = tuple(NOMBRES)
    inicio = perf_counter()
    try:
        imagen, resultados = analizar(args.video, args.mano, args.suelta, chequeos,
                                      args.modelos, args.hilos, args.dispositivo, vista=args.vista)
        ok, png = cv2.imencode('.png', dibujar(imagen, resultados, args.vista))
        if not ok:
            raise ValueError('No se pudo producir la imagen PNG')
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_bytes(png.tobytes())
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))
    for clave, (estado, valor, detalle) in resultados.items():
        medida = formatear_medida(clave, valor)
        prefijo = {'NA': 'Sin veredicto. ', 'prueba': 'Resultado de prueba. '}.get(estado, '')
        if estado == 'prueba' and clave != 'arranque-coordinado':
            prefijo = 'Medición experimental. '
        if estado == 'corregir' and (clave in CORRECCIONES_BRAZO
                                     or clave in CHEQUEOS_TRASEROS
                                     or clave in CHEQUEOS_POSTURA
                                     or clave in ('llegada-coordinada', 'liberacion-frente')):
            prefijo = 'Corregir. '
        sufijo = f' ({medida})' if medida else ''
        resumen, *instantes = detalle.splitlines() or ['']
        print(f'{NOMBRES[clave]} — {prefijo}{resumen}{sufijo}')
        for linea in instantes:
            print(f'  {linea}')
    print(f'Imagen: {args.salida}')
    print(f'Tiempo total: {perf_counter() - inicio:.2f} s')


if __name__ == '__main__':
    main()
