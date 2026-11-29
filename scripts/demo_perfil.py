"""Dar varias devoluciones después de un tiro filmado con una cámara de perfil."""

import argparse
from math import ceil
from pathlib import Path
from time import perf_counter
from unicodedata import normalize

import cv2
import numpy as np

import mano_firme as mf
import piloto_common as pc
from demo_rodilla import (
    ANTES_DEL_INICIO_S, BUSQUEDA_INICIO_S, PUNTOS, cargar_modelos, datos_video,
    evaluar as evaluar_rodilla, leer_cuadro, puntos_visibles,
)
from evaluar_grabacion_monocular import eventos_perfil
from evaluar_muneca import LADOS
from piloto_chequeos import CHECK_RULES, FOLLOW_S, judge_check
from piloto_inferencia import infer_body
from prueba_una_camara import medir as medir_codos


NOMBRES = {
    'rodilla': 'Flexión de rodilla',
    'muneca': 'Muñeca en la carga',
    'codo-armado': 'Codo en el armado',
    'codo-estirado': 'Codo estirado',
}
REGLAS = {regla['key']: regla for regla in CHECK_RULES}


def leer_pose(captura, primero, ultimo, cuadros_cuerpo, cuadros_mano, modelos, mano):
    detector, cuerpo, *manos = modelos
    tiempos, poses, lecturas = [], [], []
    anterior = None
    indices_brazo = list(LADOS[mano][:4])
    captura.set(cv2.CAP_PROP_POS_FRAMES, primero)
    for cuadro in range(primero, ultimo + 1):
        if not captura.grab() or round(captura.get(cv2.CAP_PROP_POS_FRAMES)) != cuadro + 1:
            raise ValueError(f'No se pudo leer el cuadro {cuadro}')
        if cuadro not in cuadros_cuerpo and cuadro not in cuadros_mano:
            continue
        ok, imagen = captura.retrieve()
        if not ok:
            raise ValueError(f'No se pudo decodificar el cuadro {cuadro}')
        _, _, puntos, puntajes = infer_body(imagen, detector, cuerpo)
        if cuadro in cuadros_cuerpo:
            tiempos.append(captura.get(cv2.CAP_PROP_POS_MSEC) / 1000)
            poses.append(puntos_visibles(puntos, puntajes, imagen.shape, list(range(17))))
        if cuadro in cuadros_mano:
            brazo = puntos_visibles(puntos, puntajes, imagen.shape, indices_brazo)
            actual = mf.medir(imagen, manos[0], brazo, mano) if mf.en_carga(brazo) else None
            lectura = mf.Lectura(cuadro, actual[0], actual[1]) if actual and mf.continua(actual, anterior) else None
            lecturas.append(lectura)
            anterior = actual
    return np.asarray(tiempos), np.asarray(poses).reshape(-1, 17, 2), lecturas


def analizar(video, mano, suelta, chequeos, modelos, hilos, dispositivo):
    captura = cv2.VideoCapture(str(video))
    try:
        fps, cuadro_suelta = datos_video(captura, suelta)
        total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
        salto = max(1, round(fps / 15))
        inicio = max(0, ceil((suelta - BUSQUEDA_INICIO_S - ANTES_DEL_INICIO_S) * fps / salto - 1) * salto)
        fin = min(total - 1, ceil((suelta + FOLLOW_S) * fps / salto) * salto)
        primero_mano = cuadro_suelta - round(mf.VENTANA_CARGA[0] * fps)
        ultimo_mano = cuadro_suelta - round(mf.VENTANA_CARGA[1] * fps)
        cuadros_mano = range(0)
        if 'muneca' in chequeos and primero_mano >= 0 and ultimo_mano - primero_mano >= 3:
            cuadros_mano = range(primero_mano, ultimo_mano + 1)
        cuadros_cuerpo = range(0) if chequeos == ('muneca',) else range(inicio, fin + 1, salto)
        tiempos, poses, lecturas_mano = np.empty(0), np.empty((0, 17, 2)), []
        if cuadros_cuerpo or cuadros_mano:
            activos = [cuadros for cuadros in (cuadros_cuerpo, cuadros_mano) if cuadros]
            cargados = cargar_modelos(modelos, hilos, dispositivo, incluir_mano=bool(cuadros_mano))
            tiempos, poses, lecturas_mano = leer_pose(
                captura, min(c[0] for c in activos), max(c[-1] for c in activos),
                cuadros_cuerpo, cuadros_mano, cargados, mano,
            )

        resultados = {}
        if 'rodilla' in chequeos:
            antes = tiempos <= suelta
            _, grados, veredicto, motivo = evaluar_rodilla(tiempos[antes], poses[antes][:, PUNTOS[mano]], suelta, salto / fps)
            estado = 'NA' if veredicto == 'sin veredicto' else 'ok' if veredicto == 'dentro del rango' else 'corregir'
            resultados['rodilla'] = (estado, grados, motivo or veredicto.capitalize())
        if 'muneca' in chequeos:
            marca, veredicto, motivo = mf.seleccionar(lecturas_mano, fps)
            estado = 'NA' if veredicto == mf.SIN_VEREDICTO else 'corregir' if veredicto == mf.AVISO else 'ok'
            detalle = mf.INDICACION if estado == 'corregir' else motivo or veredicto
            resultados['muneca'] = (estado, marca.grados if marca else None, detalle)
        if any(chequeo.startswith('codo-') for chequeo in chequeos):
            eventos = eventos_perfil(tiempos, poses, suelta, mano)
            medidas = medir_codos(tiempos, poses, eventos, mano, 'perfil')
            for chequeo in (clave for clave in chequeos if clave.startswith('codo-')):
                regla = REGLAS[chequeo.replace('-', '_')]
                resultado = judge_check(regla, medidas)
                detalle = resultado['text'].capitalize() or 'Dentro del rango'
                if resultado['state'] == 'NA':
                    detalle = ('Faltan cuadros claros después de la suelta' if chequeo == 'codo-estirado'
                               else 'No se pudo medir el inicio del lanzamiento')
                resultados[chequeo] = (resultado['state'], resultado['value'], detalle)

        captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro_suelta)
        return leer_cuadro(captura, cuadro_suelta), {clave: resultados[clave] for clave in chequeos}
    finally:
        captura.release()


def dibujar(imagen, resultados):
    alto, ancho = imagen.shape[:2]
    escala_foto = min(710 / alto, 600 / ancho)
    foto = cv2.resize(imagen, (round(ancho * escala_foto), round(alto * escala_foto)), interpolation=cv2.INTER_AREA)
    panel = np.full((750, 690, 3), (23, 26, 30), dtype=np.uint8)
    texto, tenue = (247, 244, 238), (188, 185, 177)
    colores = {'ok': (127, 214, 131), 'corregir': (98, 193, 255), 'NA': (177, 172, 164)}

    def escribir(linea, x, y, escala, color, grosor=1):
        letra = normalize('NFKD', linea).encode('ascii', 'ignore').decode('ascii')
        cv2.putText(panel, letra, (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, color, grosor, cv2.LINE_AA)

    escribir('Tiro libre', 38, 75, 1.65, texto, 3)
    escribir('Una camara de perfil', 40, 115, 0.65, tenue)
    for numero, (chequeo, (estado, valor, detalle)) in enumerate(resultados.items()):
        base = 175 + numero * 124
        cv2.line(panel, (39, base - 22), (650, base - 22), (57, 61, 64), 1, cv2.LINE_AA)
        escribir(NOMBRES[chequeo], 40, base + 11, 0.78, texto, 2)
        estado_texto = {'ok': 'En rango', 'corregir': 'Corregir', 'NA': 'Sin veredicto'}[estado]
        grados = '' if valor is None else f'  |  {valor:.1f} grados'
        escribir(f'{estado_texto}{grados}', 40, base + 45, 0.68, colores[estado], 2)
        if estado != 'ok':
            escribir(detalle, 40, base + 76, 0.61, tenue)

    margen = (750 - foto.shape[0]) // 2
    foto = cv2.copyMakeBorder(foto, margen, 750 - foto.shape[0] - margen, 20, 20, cv2.BORDER_CONSTANT,
                              value=(23, 26, 30))
    return np.hstack((foto, panel))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path, help='video fijo de perfil del lado de la mano de tiro')
    parser.add_argument('--suelta', type=float, required=True, help='segundo de la suelta desde el inicio del video')
    parser.add_argument('--mano', choices=PUNTOS, required=True)
    parser.add_argument('--chequeos', choices=NOMBRES, nargs='+', default=list(NOMBRES))
    parser.add_argument('--salida', type=Path, required=True, help='PNG con las devoluciones del tiro')
    parser.add_argument('--modelos', type=Path, default=pc.MODELS_DIR)
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
    parser.add_argument('--hilos', type=int, default=6)
    args = parser.parse_args()
    if args.hilos < 1 or args.salida.suffix.lower() != '.png' or args.video.resolve() == args.salida.resolve():
        parser.error('Usá al menos un hilo y una salida PNG distinta del video')
    inicio = perf_counter()
    try:
        imagen, resultados = analizar(args.video, args.mano, args.suelta, tuple(dict.fromkeys(args.chequeos)),
                                      args.modelos, args.hilos, args.dispositivo)
        ok, png = cv2.imencode('.png', dibujar(imagen, resultados))
        if not ok:
            raise ValueError('No se pudo producir la imagen PNG')
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_bytes(png.tobytes())
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))
    for clave, (estado, valor, detalle) in resultados.items():
        grados = f' ({valor:.1f}°)' if valor is not None else ''
        prefijo = 'Sin veredicto. ' if estado == 'NA' else ''
        print(f'{NOMBRES[clave]} — {prefijo}{detalle}{grados}')
    print(f'Imagen: {args.salida}')
    print(f'Tiempo total: {perf_counter() - inicio:.2f} s')


if __name__ == '__main__':
    main()
