"""Comparar los avisos sensibles a la suelta con tres marcas: habitual, RF-DETR y visual.

Cada toma se recorta sin pérdida del original, se sigue al tirador una sola vez y se
calculan las tres marcas sobre el mismo seguimiento. Los chequeos corren con la vista
física de la toma, la misma pose y las mismas reglas; solo cambia la marca.

    python scripts/validar_avisos_suelta.py muestra.csv --videos videos --salida carpeta \
        --rfdetr data/modelos/rfdetr_ball_rim_v1.pth

La muestra tiene las columnas toma, vista, video, inicio, fin, referencia y tapar
(rango ``a-b`` de cuadros del original donde se quitan las detecciones de pelota, opcional).
"""

import argparse
import csv
import json
import subprocess
from pathlib import Path
from time import perf_counter

import cv2
import numpy as np

import analisis_auto as aa
import piloto_common as pc
import suelta_rfdetr

CHEQUEOS = {'perfil': ('codo-estirado', 'liberacion-frente', 'brazo-final', 'llegada-coordinada'),
            'atras': ('brazo-aro',)}
_ESTADO = {'cuadro': -1, 'tapar': None}


class Captura:
    """Envoltorio que recuerda el cuadro leído, para quitar pelotas en la prueba de oclusión."""

    def __init__(self, ruta):
        self._captura = cv2.VideoCapture(str(ruta))
        self._siguiente = 0

    def set(self, propiedad, valor):
        if propiedad == cv2.CAP_PROP_POS_FRAMES:
            self._siguiente = int(valor)
        return self._captura.set(propiedad, valor)

    def read(self):
        _ESTADO['cuadro'] = self._siguiente
        self._siguiente += 1
        return self._captura.read()

    def __getattr__(self, nombre):
        return getattr(self._captura, nombre)


def _tapado(cuadro):
    return _ESTADO['tapar'] is not None and _ESTADO['tapar'][0] <= cuadro <= _ESTADO['tapar'][1]


_pelotas_original = aa._pelotas
_estimar_original = suelta_rfdetr.estimar_suelta


def _pelotas(modelo, imagen):
    return [] if _tapado(_ESTADO['cuadro']) else _pelotas_original(modelo, imagen)


def _estimar_suelta(filas, mano):
    for fila in filas:
        if _tapado(fila['frame']):
            fila['ball'] = []
    return _estimar_original(filas, mano)


aa._pelotas = _pelotas
suelta_rfdetr.estimar_suelta = _estimar_suelta


def recortar(original, inicio, fin, destino):
    """Copiar los cuadros inicio..fin del original, sin pérdida, a la cadencia del original."""
    if destino.is_file():
        return
    import imageio_ffmpeg

    captura = cv2.VideoCapture(str(original))
    fps = captura.get(cv2.CAP_PROP_FPS)
    ancho, alto = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH)), int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_suffix('.tmp.mp4')
    proceso = subprocess.Popen(
        [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
         '-s', f'{ancho}x{alto}', '-r', f'{fps:.5f}', '-i', '-', '-c:v', 'libx264rgb', '-qp', '0',
         '-g', '1', '-preset', 'veryfast', str(temporal)], stdin=subprocess.PIPE)
    for cuadro in range(fin + 1):
        ok, imagen = captura.read()
        if not ok:
            raise ValueError(f'{original} termina antes del cuadro {cuadro}')
        if cuadro >= inicio:
            if imagen.shape[:2] != (alto, ancho):
                raise ValueError('El original cambia de tamaño')
            proceso.stdin.write(imagen.tobytes())
    proceso.stdin.close()
    if proceso.wait() != 0:
        raise ValueError('ffmpeg no pudo escribir el recorte')
    captura.release()
    temporal.replace(destino)


def verificar_recorte(original, inicio, fin, recorte):
    """Leer ambos videos en orden y exigir los mismos cuadros, pixel a pixel."""
    fuente, copia = cv2.VideoCapture(str(original)), cv2.VideoCapture(str(recorte))
    try:
        for cuadro in range(fin + 1):
            ok, imagen = fuente.read()
            if not ok:
                raise ValueError(f'{original} termina antes del cuadro {cuadro}')
            if cuadro < inicio:
                continue
            ok, copiado = copia.read()
            if not ok or not np.array_equal(imagen, copiado):
                raise ValueError(f'El recorte {recorte} no coincide con el original en el cuadro {cuadro}')
        if copia.read()[0]:
            raise ValueError(f'El recorte {recorte} tiene cuadros de más')
    finally:
        fuente.release()
        copia.release()


def marcas(video, mano, modelos, dispositivo, estimador, tapar):
    """Seguir al tirador una vez y devolver las marcas habitual y RF-DETR, con su origen."""
    from demo_rodilla import cargar_modelos, puntos_visibles

    detector, cuerpo, *_ = cargar_modelos(modelos, 6, dispositivo, incluir_mano=False)
    pelota = aa._cargar_pelota(modelos, dispositivo)
    _ESTADO['tapar'] = tapar
    captura = Captura(video)
    try:
        fps = captura.get(cv2.CAP_PROP_FPS)
        total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
        salto = max(1, round(fps / aa.ESCANEO_HZ))
        cuadros = list(range(0, total, salto))
        personas, pelotas_crudas, tiempos = [], [], []
        for cuadro in cuadros:
            captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
            ok, imagen = captura.read()
            if not ok:
                break
            tiempos.append(cuadro / fps)
            personas.append(np.asarray(detector(imagen)).reshape(-1, 4))
            pelotas_crudas.append(aa._pelotas(pelota, imagen))
        cuadros = cuadros[:len(tiempos)]
        mejores = [max(lista, key=lambda b: b[4])[:4] if lista else None for lista in pelotas_crudas]
        seguidas = aa.seguir_tirador(personas, mejores)
        caja_para = aa.interpolar_cajas(cuadros, seguidas)

        def pose_en(imagen, caja):
            puntos, puntajes = cuerpo(imagen, bboxes=[caja])
            return puntos_visibles(puntos[0], puntajes[0], imagen.shape, list(range(17)))

        poses, pelotas = [], []
        muneca = 10 if mano == 'derecha' else 9
        for cuadro, caja, pelotas_cuadro in zip(cuadros, seguidas, pelotas_crudas):
            if caja is None:
                poses.append(np.full((17, 2), np.nan))
                pelotas.append(None)
                continue
            captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
            ok, imagen = captura.read()
            poses.append(pose_en(imagen, caja_para(cuadro)) if ok else np.full((17, 2), np.nan))
            pelotas.append(aa._centro_radio(aa._pelota_mas_cercana(pelotas_cuadro, caja)))
        poses = np.asarray(poses)

        salida = {'fps': fps, 'total': total, 'caja_para': caja_para}
        inicio = perf_counter()
        try:
            codos = [aa._angulo_codo(p, mano) for p in poses]
            suelta, metodo = aa.detectar_suelta(tiempos, poses[:, muneca], pelotas, codos)
            suelta, metodo = aa._refinar_suelta(captura, fps, total, suelta, metodo, mano, pelota, caja_para,
                                                pose_en)
            salida['habitual'] = (round(suelta * fps), metodo)
        except ValueError as error:
            salida['habitual'] = (None, f'error: {error}')
        salida['habitual_s'] = perf_counter() - inicio
        inicio = perf_counter()
        cuadro = estimador(captura, mano, caja_para, cuerpo, total) if estimador else None
        salida['rfdetr_s'] = perf_counter() - inicio
        salida['rfdetr'] = ((cuadro, 'pelota-rfdetr') if cuadro is not None
                            else (*salida['habitual'][:1], salida['habitual'][1]))
        salida['respaldo'] = cuadro is None
        salida['vista_auto'] = aa.clasificar_vista(poses)
    finally:
        captura.release()
        _ESTADO['tapar'] = None
    return salida


def chequear(video, mano, cuadro, fps, vista, modelos, dispositivo, caja_para):
    from demo_perfil import analizar

    registro = {}
    _, resultados = analizar(Path(video), mano, cuadro / fps, CHEQUEOS[vista], modelos, 6, dispositivo,
                             vista=vista, registro=registro, caja_para=caja_para)
    return resultados


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('muestra', type=Path)
    parser.add_argument('--videos', type=Path, required=True)
    parser.add_argument('--recortes', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--rfdetr', type=Path, required=True)
    parser.add_argument('--modelos', type=Path, default=pc.MODELS_DIR)
    parser.add_argument('--mano', default='derecha')
    parser.add_argument('--solo', nargs='*')
    args = parser.parse_args()

    estimador = suelta_rfdetr.crear_estimador(args.rfdetr, 'cuda')
    args.salida.mkdir(parents=True, exist_ok=True)
    with open(args.muestra, encoding='utf-8', newline='') as archivo:
        tomas = list(csv.DictReader(archivo))
    for toma in tomas:
        if args.solo and toma['toma'] not in args.solo:
            continue
        destino = args.salida / f"{toma['toma']}.json"
        if destino.is_file():
            continue
        inicio, fin = int(toma['inicio']), int(toma['fin'])
        original = next(args.videos.rglob(toma['video']))
        recorte = args.recortes / f"{toma['toma'].replace('-tapada', '')}.mp4"
        if not recorte.is_file():
            recortar(original, inicio, fin, recorte)
            verificar_recorte(original, inicio, fin, recorte)
        tapar = None
        if toma.get('tapar'):
            a, b = (int(v) - inicio for v in toma['tapar'].split('-'))
            tapar = (a, b)
        print(toma['toma'], flush=True)
        datos = marcas(recorte, args.mano, args.modelos, 'cuda', estimador, tapar)
        fps = datos['fps']
        referencia = int(toma['referencia']) - inicio if toma['referencia'] else None
        resultado = {'toma': toma['toma'], 'vista': toma['vista'], 'inicio': inicio, 'fps': fps,
                     'vista_auto': datos['vista_auto'], 'respaldo': datos['respaldo'], 'tapar': toma.get('tapar', ''),
                     'tiempo_habitual_s': round(datos['habitual_s'], 2),
                     'tiempo_rfdetr_s': round(datos['rfdetr_s'], 2), 'modos': {}}
        modos = {'habitual': datos['habitual'], 'rfdetr': datos['rfdetr']}
        if referencia is not None:
            modos['visual'] = (referencia, 'visual')
        for modo, (cuadro, metodo) in modos.items():
            entrada = {'metodo': metodo, 'cuadro_original': None if cuadro is None else cuadro + inicio,
                       'error_cuadros': None if cuadro is None or referencia is None else cuadro - referencia,
                       'chequeos': {}}
            if cuadro is not None:
                resultados = chequear(recorte, args.mano, cuadro, fps, toma['vista'], args.modelos, 'cuda',
                                      datos['caja_para'])
                for clave, (estado, valor, detalle) in resultados.items():
                    valor = None if valor is None or not np.isfinite(float(valor)) else round(float(valor), 2)
                    entrada['chequeos'][clave] = {'estado': estado, 'valor': valor, 'detalle': detalle or ''}
            resultado['modos'][modo] = entrada
        destino.write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
