"""Mide la estabilidad de tres avisos sobre los cuadros originales de la grabación."""

import argparse
import csv
from itertools import product
from math import ceil
from pathlib import Path

import cv2
import numpy as np

import demo_perfil as demo


REGISTRO = Path(__file__).resolve().parents[1] / 'docs' / 'grabacion'
CHEQUEOS = {'perfil': ('rodilla', 'llegada-coordinada'), 'atras': ('codo-cuerpo',)}
CADENCIA_BASE = {'rodilla': 15, 'llegada-coordinada': 30, 'codo-cuerpo': 15}
# Cuadros de perfil revisados para la prueba de llegada, documentada en demo-rodilla.md.
MARCAS_REVISADAS = {
    'T1-01': 371, 'T2-02': 598, 'T3-02': 562, 'T6-06': 2332,
    'T6-07': 2900, 'T6-08': 3410, 'T6-09': 3927, 'T6-10': 4479,
}
CADENCIAS = (15, 30)
DESPLAZAMIENTOS = (-2, -1, 0, 1, 2)


def leer_csv(archivo):
    with archivo.open(encoding='utf-8-sig', newline='') as entrada:
        return list(csv.DictReader(entrada))


def cuadros_de_analisis(chequeo, marca, salto, fps, total):
    """Reproduce las ventanas y la grilla de cada chequeo para la cadencia pedida."""
    if chequeo == 'llegada-coordinada':
        previos = ceil(demo.LLEGADA_PREVIA_S * fps / salto)
        posteriores = ceil(demo.LLEGADA_SEGUIMIENTO_S * fps / salto)
        primero = marca - min(previos, marca // salto) * salto
        ultimo = min(total - 1, marca + posteriores * salto)
    else:
        previo = demo.BUSQUEDA_INICIO_S
        if chequeo == 'rodilla':
            previo += demo.ANTES_DEL_INICIO_S
        primero = max(0, ceil(((marca / fps - previo) * fps) / salto - 1) * salto)
        seguimiento = demo.FOLLOW_S if chequeo == 'rodilla' else 0
        fin_estimado = (marca / fps + seguimiento) * fps
        ultimo = min(total - 1, ceil(fin_estimado / salto) * salto)
    return range(primero, ultimo + 1, salto)


def medir(chequeo, cuadros, tiempos, poses, marca, fps, mano):
    suelta = marca / fps
    paso = cuadros.step / fps
    if chequeo == 'rodilla':
        antes = np.flatnonzero(tiempos <= suelta)
        indice, valor, veredicto, motivo = demo.evaluar_rodilla(
            tiempos[antes], poses[antes][:, demo.PUNTOS[mano]], suelta, paso,
        )
        estado = {'sin veredicto': 'NA', 'dentro del rango': 'ok'}.get(veredicto, 'corregir')
        return int(antes[indice]) if indice is not None else None, None, estado, valor, motivo or veredicto

    if chequeo == 'llegada-coordinada':
        posicion = cuadros.index(marca)
        indice, _ = demo.cuadro_rodilla_extendida(tiempos, poses, posicion, mano, paso)
        estado, valor, detalle = demo.medir_llegada(tiempos, poses, posicion, mano, paso)
        return indice, None, estado, valor, detalle

    inicio, (estado, valor, detalle) = demo.medir_codo_cuerpo(tiempos, poses, suelta, mano, paso)
    permitidos = np.flatnonzero(
        (tiempos >= suelta - demo.BUSQUEDA_INICIO_S - 1e-8) & (tiempos <= suelta + 1e-8),
    )
    indice = int(permitidos[np.argmin(abs(tiempos[permitidos] - inicio))]) if inicio is not None else None
    return indice, inicio, estado, valor, detalle


def evaluar_tiro(captura, tiro, vista, nombre_video, modelos):
    columna_suelta = 'suelta_perfil_s' if vista == 'perfil' else 'suelta_trasera_s'
    tiempo_registro = float(tiro[columna_suelta])
    fps, centro = demo.datos_video(captura, tiempo_registro)
    total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
    mano = 'izquierda' if tiro['tirador'] == 'P1' else 'derecha'
    revisada = vista == 'perfil' and tiro['id'] in MARCAS_REVISADAS
    if revisada:
        centro = MARCAS_REVISADAS[tiro['id']]
    if centro + min(DESPLAZAMIENTOS) < 0 or centro + max(DESPLAZAMIENTOS) >= total:
        raise ValueError(f'Faltan cuadros originales alrededor de la suelta de {tiro["id"]} ({vista})')

    planes = {}
    for chequeo, cadencia, delta in product(CHEQUEOS[vista], CADENCIAS, DESPLAZAMIENTOS):
        salto = max(1, round(fps / cadencia))
        planes[chequeo, cadencia, delta] = cuadros_de_analisis(chequeo, centro + delta, salto, fps, total)
    cuadros_suelta = {centro + delta for delta in DESPLAZAMIENTOS}
    cuadros_union = sorted(cuadros_suelta.union(*planes.values()))
    tiempos, poses, _ = demo.leer_pose(
        captura, cuadros_union[0], cuadros_union[-1], set(cuadros_union), (), modelos, mano, vista=vista,
    )
    for (chequeo, cadencia, delta), cuadros in planes.items():
        marca = centro + delta
        indices = np.searchsorted(cuadros_union, cuadros)
        indice, evento, estado, valor, detalle = medir(chequeo, cuadros, tiempos[indices], poses[indices],
                                                       marca, fps, mano)
        cuadro_medido = cuadros[indice] if indice is not None else None
        yield {
            'tiro': tiro['id'], 'tanda': tiro['tanda'], 'tirador': tiro['tirador'], 'consigna': tiro['consigna'],
            'vista': vista, 'video': nombre_video, 'mano': mano, 'chequeo': chequeo,
            'es_base': int(delta == 0 and cadencia == CADENCIA_BASE[chequeo]),
            'fps_original': round(fps, 6), 'fps_objetivo': cadencia, 'salto': cuadros.step,
            'fps_nominal_analisis': round(fps / cuadros.step, 6),
            'origen_marca': 'cuadro_revisado' if revisada else 'registro_aproximado',
            'suelta_registro_s': tiempo_registro, 'cuadro_suelta_base': centro,
            'desplazamiento_cuadros': delta, 'cuadro_suelta': marca,
            'suelta_argumento_s': round(marca / fps, 9),
            'suelta_video_s': round(float(tiempos[np.searchsorted(cuadros_union, marca)]), 9),
            'cuadro_medido': cuadro_medido,
            'medicion_video_s': round(float(tiempos[indices[indice]]), 9) if indice is not None else None,
            'inicio_interpolado_s': round(float(evento), 9) if evento is not None else None,
            'valor': round(float(valor), 6) if valor is not None else None,
            'unidad': 'ms' if chequeo == 'llegada-coordinada' else 'grados',
            'estado': estado, 'veredicto': detalle if estado != 'NA' else 'sin veredicto',
            'motivo_abstencion': detalle if estado == 'NA' else '',
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--perfil', required=True, type=Path, nargs='+', help='carpetas de originales de perfil')
    parser.add_argument('--atras', required=True, type=Path, nargs='+', help='carpetas de originales desde atrás')
    parser.add_argument('--modelos', required=True, type=Path, help='carpeta de pesos del demo')
    parser.add_argument('--salida', required=True, type=Path, help='archivo CSV de resultados')
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
    parser.add_argument('--hilos', type=int, default=6)
    parser.add_argument('--tiros', nargs='+', help='procesar solo estos IDs para una comprobación')
    args = parser.parse_args()

    tandas = leer_csv(REGISTRO / 'tandas.csv')
    tiros = leer_csv(REGISTRO / 'tiros.csv')
    if args.tiros:
        desconocidos = set(args.tiros) - {tiro['id'] for tiro in tiros}
        if desconocidos:
            parser.error(f'IDs ausentes en el registro: {", ".join(sorted(desconocidos))}')
        tiros = [tiro for tiro in tiros if tiro['id'] in args.tiros]
    modelos = demo.cargar_modelos(args.modelos, args.hilos, args.dispositivo)
    filas = []
    for vista, directorios, columna in (
        ('perfil', args.perfil, 'archivo_perfil'), ('atras', args.atras, 'archivo_trasera'),
    ):
        for tanda in tandas:
            seleccion = [tiro for tiro in tiros if tiro['tanda'] == tanda['tanda']]
            if not seleccion:
                continue
            nombre_video = tanda[columna]
            candidatos = (directorio / nombre_video for directorio in directorios)
            video = next((ruta for ruta in candidatos if ruta.is_file()), None)
            if video is None:
                raise FileNotFoundError(f'Falta el original {nombre_video} ({vista})')
            captura = cv2.VideoCapture(str(video))
            try:
                if not captura.isOpened():
                    raise OSError(f'No se pudo abrir {nombre_video} ({vista})')
                for tiro in seleccion:
                    filas.extend(evaluar_tiro(captura, tiro, vista, nombre_video, modelos))
                    print(f'{vista} {tiro["id"]}', flush=True)
            finally:
                captura.release()

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open('w', encoding='utf-8', newline='') as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator='\n')
        escritor.writeheader()
        escritor.writerows(filas)
    print(f'{len(filas)} corridas guardadas')


if __name__ == '__main__':
    main()
