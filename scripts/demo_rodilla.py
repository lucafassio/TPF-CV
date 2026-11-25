"""Medir la flexión de rodilla en el video de un solo tiro libre."""

import argparse
from functools import partial
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np

import piloto_common as pc
from piloto_chequeos import CHECK_RULES, find_onset
from spl_common import angle


PUNTOS = {
    'derecha': [pc.RIGHT_WRIST, pc.RIGHT_HIP, pc.RIGHT_KNEE, pc.RIGHT_ANKLE],
    'izquierda': [pc.LEFT_WRIST, pc.LEFT_HIP, pc.LEFT_KNEE, pc.LEFT_ANKLE],
}
REGLA = next(regla for regla in CHECK_RULES if regla['key'] == 'pierde_fuerza')
CONFIANZA = 0.5
BUSQUEDA_INICIO_S = 1.15
ANTES_DEL_INICIO_S = 0.5
MARGEN_LIMITE = 5
ENTORNO_FONDO_S = 0.10


def puntos_visibles(puntos, puntajes, forma, indices):
    """Dejar en NaN los puntos fuera de cuadro o con baja confianza."""
    visibles = np.full((len(indices), 2), np.nan)
    if puntos is not None:
        seleccion = puntos[indices]
        alto, ancho = forma[:2]
        validos = ((puntajes[indices] >= CONFIANZA) & np.isfinite(seleccion).all(axis=1)
                   & (seleccion >= 0).all(axis=1) & (seleccion < [ancho, alto]).all(axis=1))
        visibles[validos] = seleccion[validos]
    return visibles


def clasificar(angulos):
    return np.select(
        [angulos < REGLA['low'], angulos > REGLA['high']],
        ['baja mucho', 'flexiona poco'], default='dentro del rango',
    )


def evaluar(tiempos, puntos, suelta, paso):
    """Devolver índice del cuadro medido, ángulo, veredicto y motivo si falta evidencia."""
    sin_datos = (None, None, 'sin veredicto')
    if len(tiempos) < 5 or np.any(np.diff(tiempos) <= 0):
        return *sin_datos, 'Faltan cuadros previos a la suelta'

    antes = tiempos >= suelta - BUSQUEDA_INICIO_S
    if antes.sum() < 5 or suelta - tiempos[-1] > paso * 1.05:
        return *sin_datos, 'Faltan cuadros previos a la suelta'

    muneca, cadera, rodilla, tobillo = np.moveaxis(puntos, 1, 0)
    inicio = find_onset(-muneca[antes, 1], tiempos[antes], 0, antes.sum() - 1)
    if not np.isfinite(inicio):
        return *sin_datos, 'No se pudo ubicar el inicio del empuje'

    desde = inicio - ANTES_DEL_INICIO_S
    ventana = np.flatnonzero(tiempos >= desde)
    if tiempos[0] - desde > paso * 1.05 or len(ventana) < 3:
        return *sin_datos, 'El recorte no cubre la carga del tiro'

    with np.errstate(invalid='ignore', divide='ignore'):
        angulos = angle(cadera[ventana] - rodilla[ventana], tobillo[ventana] - rodilla[ventana])
    if not np.isfinite(angulos).all() or np.any(np.diff(tiempos[ventana]) > 1.5 * paso):
        return *sin_datos, 'No se ven la cadera, la rodilla y el tobillo durante la carga'

    fondo = int(np.argmin(angulos))
    indice = int(ventana[fondo])
    grados = float(angulos[fondo])
    entorno = np.abs(tiempos[ventana] - tiempos[indice]) <= ENTORNO_FONDO_S
    veredictos = clasificar(angulos)
    veredicto = str(veredictos[fondo])
    distancia = min(abs(grados - REGLA['low']), abs(grados - REGLA['high']))
    if distancia <= MARGEN_LIMITE and np.any(veredictos[entorno] != veredicto):
        return indice, grados, 'sin veredicto', 'La lectura cambia al cruzar el limite del rango'
    return indice, grados, veredicto, ''


def dibujar(imagen, pierna, grados, veredicto, motivo):
    escala = max(0.45, min(imagen.shape[1] / 950, imagen.shape[0] / 540))
    grosor = max(1, round(2 * escala))
    color = (100, 220, 132) if veredicto == 'dentro del rango' else (55, 212, 255)
    if pierna is not None:
        cadera, rodilla, tobillo = np.rint(pierna).astype(int)
        cv2.line(imagen, cadera, rodilla, color, 2 * grosor, cv2.LINE_AA)
        cv2.line(imagen, rodilla, tobillo, color, 2 * grosor, cv2.LINE_AA)
        cv2.circle(imagen, rodilla, max(4, round(7 * escala)), color, -1, cv2.LINE_AA)

    lineas = [f'Flexion de rodilla: {veredicto}']
    if grados is not None:
        lineas.append(f'{grados:.1f} grados | rango {REGLA["low"]} a {REGLA["high"]}')
    if motivo:
        lineas.append(motivo)
    fuente = cv2.FONT_HERSHEY_SIMPLEX
    ancho = max(cv2.getTextSize(linea, fuente, escala, grosor)[0][0] for linea in lineas)
    escala *= min(1, (imagen.shape[1] - 12) / max(1, ancho))
    margen = max(3, round(12 * escala))
    alto = max(8, round(31 * escala))
    cv2.rectangle(imagen, (0, 0), (imagen.shape[1], alto * len(lineas) + 2 * margen), (24, 24, 24), -1)
    for numero, linea in enumerate(lineas, start=1):
        cv2.putText(imagen, linea, (margen, numero * alto), fuente, escala,
                    color if numero == 1 else (245, 245, 245), grosor, cv2.LINE_AA)


def cronometrar(tiempos, etapa, operacion, *args, **kwargs):
    inicio = perf_counter()
    resultado = operacion(*args, **kwargs)
    tiempos[etapa] += perf_counter() - inicio
    return resultado


def cargar_modelos(modelos, hilos, dispositivo):
    from piloto_inferencia import RTMPose, YOLOX, get_model_path, limit_threads, load_expected_hashes, ort

    if dispositivo == 'cuda':
        if 'CUDAExecutionProvider' not in ort.get_available_providers():
            raise ValueError('CUDA requiere onnxruntime-gpu y un entorno NVIDIA compatible')
        ort.preload_dlls()

    load_expected_hashes()
    limit_threads(hilos)
    detector = YOLOX(str(get_model_path('yolox', modelos)), model_input_size=(640, 640),
                     backend='onnxruntime', device=dispositivo)
    pose = RTMPose(str(get_model_path('rtmw', modelos)), model_input_size=(192, 256),
                   backend='onnxruntime', device=dispositivo)
    if dispositivo == 'cuda':
        for modelo in (detector, pose):
            if modelo.session.get_providers()[0] != 'CUDAExecutionProvider':
                raise ValueError('ONNX Runtime no pudo iniciar CUDA. Revisá las bibliotecas CUDA y cuDNN.')
            modelo.session.disable_fallback()
    return detector, pose


def analizar(video, suelta, mano, vista, modelos, hilos, *, dispositivo='cpu', tiempos_etapas=None):
    from piloto_inferencia import (
        infer_body, iterate_frames,
    )

    if tiempos_etapas is None:
        tiempos_etapas = dict.fromkeys(('carga', 'deteccion', 'pose'), 0.0)
    captura = cv2.VideoCapture(str(video))
    fps = captura.get(cv2.CAP_PROP_FPS)
    total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
    captura.release()
    if not np.isfinite(fps) or fps <= 0 or total < 1:
        raise ValueError('No se pudo leer el video')
    if not 0 <= suelta < total / fps:
        raise ValueError('La marca de suelta debe estar dentro del video')

    cuadro_suelta = min(round(suelta * fps), total - 1)
    cuadro, segundos, grados, pierna = cuadro_suelta, suelta, None, None
    veredicto, motivo = 'sin veredicto', 'Hace falta el perfil del lado de la mano de tiro'
    if vista == 'perfil':
        detector, pose = cronometrar(tiempos_etapas, 'carga', cargar_modelos, modelos, hilos, dispositivo)
        detectar = partial(cronometrar, tiempos_etapas, 'deteccion', detector)
        estimar = partial(cronometrar, tiempos_etapas, 'pose', pose)
        salto = max(1, round(fps / 15))
        muestras = set(range(0, cuadro_suelta + 1, salto))
        inicio_ventana = suelta - BUSQUEDA_INICIO_S - ANTES_DEL_INICIO_S
        muestras = {i for i in muestras if i / fps >= inicio_ventana - salto / fps}
        cuadros, tiempos, puntos = [], [], []
        for numero, tiempo, imagen in iterate_frames(video, muestras):
            if tiempo <= suelta:
                _, _, pose_2d, puntajes = infer_body(imagen, detectar, estimar)
                cuadros.append(numero)
                tiempos.append(tiempo)
                puntos.append(puntos_visibles(pose_2d, puntajes, imagen.shape, PUNTOS[mano]))
        indice, grados, veredicto, motivo = evaluar(
            np.asarray(tiempos), np.asarray(puntos), suelta, salto / fps,
        )
        if indice is not None:
            cuadro, segundos, pierna = cuadros[indice], tiempos[indice], puntos[indice][1:]

    for _, _, imagen in iterate_frames(video, {cuadro}):
        dibujar(imagen, pierna, grados, veredicto, motivo)
        return imagen, cuadro, segundos, grados, veredicto, motivo
    raise ValueError(f'No se pudo leer el cuadro {cuadro}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path, help='recorte con un solo tiro')
    parser.add_argument('--suelta', type=float, required=True, help='segundos desde el inicio del recorte')
    parser.add_argument('--mano', choices=PUNTOS, required=True, help='mano de tiro')
    parser.add_argument('--vista', choices=('perfil', 'otra'), required=True,
                        help='usar perfil solo si se filmó del lado de la mano de tiro')
    parser.add_argument('--salida', type=Path, required=True, help='imagen PNG del resultado')
    parser.add_argument('--modelos', type=Path, default=pc.MODELS_DIR, help='carpeta de pesos ONNX')
    parser.add_argument('--hilos', type=int, default=6, help='hilos de CPU')
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu', help='motor de inferencia')
    parser.add_argument('--tiempos', action='store_true', help='mostrar cuánto tardó cada etapa')
    args = parser.parse_args()
    if args.salida.suffix.lower() != '.png' or args.salida.resolve() == args.video.resolve():
        parser.error('La salida debe ser un archivo PNG distinto del video')
    if args.hilos < 1:
        parser.error('La cantidad de hilos debe ser positiva')

    tiempos = dict.fromkeys(('carga', 'deteccion', 'pose'), 0.0)
    inicio = perf_counter()
    try:
        imagen, cuadro, segundos, grados, veredicto, motivo = analizar(
            args.video, args.suelta, args.mano, args.vista, args.modelos, args.hilos,
            dispositivo=args.dispositivo, tiempos_etapas=tiempos,
        )
        inicio_salida = perf_counter()
        ok, png = cv2.imencode('.png', imagen)
        if not ok:
            raise ValueError('No se pudo producir la imagen PNG')
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_bytes(png.tobytes())
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))

    fin = perf_counter()
    if grados is not None:
        print(f'{veredicto} ({grados:.1f}°, cuadro {cuadro}, {segundos:.3f} s)')
    else:
        print(veredicto)
    if motivo:
        print(motivo)
    print(f'Imagen: {args.salida}')
    print(f'Tiempo total: {fin - inicio:.2f} s')
    if args.tiempos:
        resto = inicio_salida - inicio - sum(tiempos.values())
        print(f'Modelos: {tiempos["carga"]:.2f} s | YOLOX: {tiempos["deteccion"]:.2f} s | '
              f'RTMW: {tiempos["pose"]:.2f} s | Lectura, chequeo y dibujo: {resto:.2f} s | '
              f'Guardar PNG: {fin - inicio_salida:.2f} s')


if __name__ == '__main__':
    main()
