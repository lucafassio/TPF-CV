"""Mide ángulos y llegada a la suelta con la misma pose 2D en SPL y video."""

import argparse
import csv
from collections import defaultdict
import json
from math import ceil
from pathlib import Path
import sys

import numpy as np


CARPETA = Path(__file__).resolve().parent
REPO = CARPETA.parents[2]
sys.path[:0] = [str(REPO / 'scripts'), str(CARPETA.parent / 'llegada-regla-simple')]

from comparar import ingreso_sostenido
import demo_perfil as demo
from spl_common import Camera, angle, cameras, load, mirror


PUNTOS = (
    'NOSE', 'LEFT_EYE', 'RIGHT_EYE', 'LEFT_EAR', 'RIGHT_EAR',
    'LEFT_SHOULDER', 'RIGHT_SHOULDER', 'LEFT_ELBOW', 'RIGHT_ELBOW',
    'LEFT_WRIST', 'RIGHT_WRIST', 'LEFT_HIP', 'RIGHT_HIP',
    'LEFT_KNEE', 'RIGHT_KNEE', 'LEFT_ANKLE', 'RIGHT_ANKLE',
)
BASE = 'perfil'
MEDIDAS = ('rodilla_deg', 'codo_final_deg', 'pico_ms', 'meseta_ms', 'pelvis_ms')
HISTORICO = 'llegada_historica_desde_suelta_ms'


def leer_csv(ruta):
    with ruta.open(encoding='utf-8-sig', newline='') as archivo:
        return list(csv.DictReader(archivo))


def guardar_csv(ruta, filas):
    with ruta.open('w', encoding='utf-8', newline='') as archivo:
        tabla = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator='\n')
        tabla.writeheader()
        tabla.writerows(filas)


def giro(camara, grados):
    a = np.radians(grados)
    rotacion = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    objetivo = camara.c + camara.dist * camara.l
    direccion = rotacion @ camara.l
    return Camera(objetivo - camara.dist * direccion, direccion, camara.dist)


def vistas(puntos, signo):
    perfil, atras = cameras(puntos, signo)
    cerca, _ = cameras(puntos, signo, 10)
    lejos, _ = cameras(puntos, signo, 25)
    return {BASE: perfil, '10 pies': cerca, '25 pies': lejos,
            'giro -15°': giro(perfil, -15), 'giro +15°': giro(perfil, 15), 'atrás': atras}


def curva_articular(poses, articulacion):
    proximal, centro, distal = np.moveaxis(poses[:, articulacion], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        return angle(proximal - centro, distal - centro)


def medir(tiempos, poses, suelta, mano, paso):
    resultado = dict.fromkeys(MEDIDAS)
    alcance = tiempos - tiempos[suelta]
    antes = alcance <= 0
    despues = (alcance >= 0) & (alcance <= .2 + 1e-8)
    rodilla = curva_articular(poses, demo.PUNTOS[mano][1:])
    codo = curva_articular(poses[despues], demo.ARTICULACIONES[mano][0])
    if alcance[0] <= -demo.LLEGADA_PREVIA_S + .5 * paso and np.isfinite(rodilla[antes]).all():
        resultado['rodilla_deg'] = float(demo.smooth(rodilla[antes], 3).min())
    if alcance[despues][-1] >= .2 - paso - 1e-8 and np.isfinite(codo).all():
        resultado['codo_final_deg'] = float(demo.smooth(codo, 3).max())
    if alcance[0] > -demo.LLEGADA_PREVIA_S + .5 * paso or alcance[-1] < demo.LLEGADA_SEGUIMIENTO_S - .5 * paso:
        return resultado
    if np.any((np.diff(tiempos) <= 0) | (np.diff(tiempos) > 1.5 * paso)):
        return resultado

    pico, _ = demo.cuadro_rodilla_extendida(tiempos, poses, suelta, mano, paso)
    eventos = {'pico_ms': pico}
    if np.isfinite(rodilla).all():
        rodilla = demo.smooth(rodilla, 3)
        eventos['meseta_ms'], _ = ingreso_sostenido(
            rodilla, tiempos, int(np.argmin(rodilla[antes])), 6, demo.MIN_APERTURA_RODILLA,
        )
    pc = demo.pc
    tobillos = demo.middle(poses, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
    pelvis = demo.middle(poses, pc.LEFT_HIP, pc.RIGHT_HIP)
    talla = np.linalg.norm(poses[:, pc.NOSE] - tobillos, axis=1)
    tallas = talla[np.isfinite(talla)]
    if tallas.size and np.median(tallas) > 0 and np.isfinite(pelvis[:, 1]).all():
        altura = demo.smooth(-100 * pelvis[:, 1] / np.median(tallas), 3)
        eventos['pelvis_ms'], _ = ingreso_sostenido(altura, tiempos, int(np.argmin(altura[antes])), 1.5, 4)
    for medida, evento in eventos.items():
        if evento is not None:
            resultado[medida] = float(1000 * alcance[evento])
    return resultado


def condiciones(tiempos, poses, fps_origen, suelta, mano, identidad, cadencias=(30, 60)):
    for cadencia in cadencias:
        if cadencia > round(fps_origen):
            continue
        salto = round(fps_origen / cadencia)
        paso = salto / fps_origen
        antes = ceil(demo.LLEGADA_PREVIA_S / paso)
        despues = ceil(demo.LLEGADA_SEGUIMIENTO_S / paso)
        ventana = suelta + salto * np.arange(-antes, despues + 1)
        indices = ventana[(ventana >= 0) & (ventana < len(tiempos))]
        yield (identidad | {'fps_analisis': cadencia}
               | medir(tiempos[indices], poses[indices], int(np.searchsorted(indices, suelta)), mano, paso))


def tiros_spl(spl, historico):
    referencias = {(f['session'], f['participant'], f['trial']): f for f in leer_csv(historico)}
    encontrados = set()
    for ruta in sorted(spl.glob('*/*/*.json')):
        meta, tiempos, pelota, puntos = load(ruta)
        clave = meta['session'], meta['participant_id'], meta['trial_id']
        marca = referencias[clave]
        encontrados.add(clave)
        if marca['zurdo'] == 'True':
            puntos, _ = mirror(puntos, pelota)
        signo = 1 if np.nanmedian(puntos['LEFT_HIP'][:, 0]) > 0 else -1
        pose = np.stack([puntos[punto] for punto in PUNTOS], axis=1)
        fps = int(marca['fps'])
        desfase = float(marca['e2']) - float(marca['lanz_ms'])
        for nombre, camara in vistas(puntos, signo).items():
            imagen = camara.project(pose) * [1, -1]
            identidad = {'fuente': 'SPL', 'sesion': clave[0], 'tirador': clave[1], 'tiro': clave[2],
                         'fps_origen': fps, 'vista': nombre, 'gesto_visual': '',
                         'suelta': 'dedo' if marca['rel_por_dedo'] == 'True' else 'palma desplazada',
                         HISTORICO: desfase if nombre == BASE else None}
            yield from condiciones(tiempos, imagen, fps, int(marca['rel']), 'derecha', identidad)
    if encontrados != set(referencias):
        raise ValueError(f'SPL incompleto: {len(encontrados)} de {len(referencias)} tiros')


def tiros_propios(reserva, ajuste_marcas, ajuste_poses):
    for marcas, poses, tandas in (
        (reserva / 'marcas.csv', reserva / 'poses', ('T1', 'T2')),
        (ajuste_marcas, ajuste_poses, ('T3',)),
    ):
        for marca in leer_csv(marcas):
            tiro = marca['tiro']
            tanda = tiro.split('-')[0]
            if tanda not in tandas or marca['consigna'] != 'Tiro normal':
                continue
            with np.load(poses / f'{tiro}.npz') as cache:
                suelta = int(np.flatnonzero(cache['cuadros'] == int(marca['ultimo_contacto_desde']))[0])
                identidad = {'fuente': 'Propios', 'sesion': tanda, 'tirador': marca['tirador'], 'tiro': tiro,
                             'fps_origen': round(float(cache['fps'])), 'vista': BASE,
                             'gesto_visual': marca['gesto_observado'], 'suelta': 'contacto visual', HISTORICO: None}
                mano = 'izquierda' if tanda == 'T1' else 'derecha'
                yield from condiciones(cache['tiempos'], cache['poses'], float(cache['fps']), suelta, mano, identidad)


def piloto_nba(revision):
    partido = 'nyk-vs-orl-0022401227'
    for jugada in (75, 92):
        tiro = f'{partido}_{jugada}_1'
        datos = json.loads((revision / f'{tiro}.json').read_text(encoding='utf-8'))
        tiempos = np.asarray(datos['tiempos'])
        columnas = [datos['indices'].index(i) for i in range(len(PUNTOS))]
        poses = np.full((len(tiempos), len(PUNTOS), 2), np.nan)
        for i, cuadro in enumerate(datos['poses']):
            if cuadro is not None:
                for j, columna in enumerate(columnas):
                    if cuadro[columna] is not None:
                        poses[i, j] = cuadro[columna]
        # Las imágenes vienen de a pares. 89/90 es el último contacto claro y 91/92 es dudoso.
        for suelta in (89, 91):
            identidad = {'fuente': 'BARD', 'sesion': partido, 'tirador': 'NYK 11', 'tiro': tiro,
                         'vista': 'lateral oblicua elevada', 'cuadro_suelta': suelta, 'fps_archivo': 60}
            yield from condiciones(tiempos, poses, 60, suelta, 'izquierda', identidad, cadencias=(30,))


def redondear(x):
    return round(float(x), 2)


def resumir(filas):
    campos = ('fuente', 'sesion', 'tirador', 'fps_origen', 'fps_analisis', 'vista')
    grupos = defaultdict(list)
    for fila in filas:
        grupos[tuple(fila[c] for c in campos)].append(fila)
    for grupo, muestras in sorted(grupos.items()):
        grupo = dict(zip(campos, grupo))
        for medida in (*MEDIDAS, HISTORICO):
            if medida == HISTORICO and (grupo['fuente'] != 'SPL' or grupo['fps_origen'] != grupo['fps_analisis']):
                continue
            numeros = [f[medida] for f in muestras if f[medida] is not None]
            q1, mediana, q3 = np.percentile(numeros, [25, 50, 75]) if numeros else (None,) * 3
            yield grupo | {'medida': medida, 'n': len(numeros), 'total': len(muestras),
                           'p25': q1, 'mediana': mediana, 'p75': q3, 'iqr': q3 - q1 if numeros else None}


def sensibilidad(filas):
    grupos = defaultdict(dict)
    campos = ('fuente', 'sesion', 'tirador', 'tiro')
    for fila in filas:
        grupos[tuple(fila[c] for c in campos)][fila['vista'], fila['fps_analisis']] = fila
    pares = defaultdict(list)
    for muestras in grupos.values():
        nominal60 = muestras.get((BASE, 60))
        nominal30 = muestras.get((BASE, 30))
        if nominal60 is not None and nominal30 is not None:
            pares[nominal60['fuente'], '30 vs 60 fps'].append((nominal60, nominal30))
        for (vista, fps), fila in muestras.items():
            if vista != BASE and fps == fila['fps_origen']:
                pares[fila['fuente'], vista].append((muestras[BASE, fps], fila))
    for (fuente, cambio), casos in sorted(pares.items()):
        for medida in MEDIDAS:
            difs = [abs(a[medida] - b[medida]) for a, b in casos
                    if a[medida] is not None and b[medida] is not None]
            p50, p90 = np.percentile(difs, [50, 90]) if difs else (None, None)
            yield {'fuente': fuente, 'cambio': cambio, 'medida': medida, 'pares': len(difs),
                   'total': len(casos), 'p50_abs': p50, 'p90_abs': p90}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spl', type=Path, required=True, help='Carpeta basketball/freethrow/data de SPL')
    parser.add_argument('--historico', type=Path, default=REPO / 'docs/spl/chequeos_por_tiro.csv')
    parser.add_argument('--reserva', type=Path, required=True, help='Marcas y poses de las tandas 1 y 2')
    parser.add_argument('--ajuste-marcas', type=Path, required=True, help='Marcas visuales de la tanda 3')
    parser.add_argument('--ajuste-poses', type=Path, required=True, help='Poses interpoladas de la tanda 3')
    parser.add_argument('--bard-revision', type=Path, help='Poses exportadas por revision_bard_pose.py')
    parser.add_argument('--salida', type=Path, default=CARPETA)
    args = parser.parse_args()
    filas = [*tiros_spl(args.spl, args.historico),
             *tiros_propios(args.reserva, args.ajuste_marcas, args.ajuste_poses)]
    perfiles = [f for f in filas if f['vista'] == BASE]
    if len({f['tiro'] for f in perfiles if f['fuente'] == 'Propios'}) != 30:
        raise ValueError('Se requieren los 30 tiros propios de consigna habitual')
    args.salida.mkdir(parents=True, exist_ok=True)
    tablas = [('por-tiro.csv', perfiles), ('por-tirador.csv', resumir(perfiles)),
              ('sensibilidad.csv', sensibilidad(filas))]
    if args.bard_revision is not None:
        tablas.append(('piloto-nba.csv', piloto_nba(args.bard_revision)))
    for archivo, datos in tablas:
        guardar_csv(args.salida / archivo, [{k: redondear(v) if isinstance(v, (float, np.floating)) else v
                                            for k, v in fila.items()} for fila in datos])


if __name__ == '__main__':
    main()
