"""Leer profundidad relativa en las articulaciones de una reconstrucción RTMW."""

import argparse
import csv
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import cv2
import numpy as np

from piloto_common import load_body_file


MODELO = 'depth-anything/Depth-Anything-V2-Small-hf'
TRONCO = [5, 6, 11, 12]


def pixeles_validos(mapa, puntos):
    alto, ancho = mapa.shape
    mascara = np.isfinite(puntos).all(axis=1) & (puntos >= 0).all(axis=1)
    indices = np.flatnonzero(mascara & (puntos < [ancho, alto]).all(axis=1))
    x, y = np.floor(puntos[indices] + 0.5).astype(int).T
    dentro = (x < ancho) & (y < alto)
    return indices[dentro], x[dentro], y[dentro]


def muestrear_profundidad(mapa, puntos, puntajes=None, confianza=0.5):
    """Muestrear (x, y) al píxel más cercano; devolver NaN para lecturas inválidas."""
    indices, x, y = pixeles_validos(mapa, puntos)
    resultado = np.full(len(puntos), np.nan)
    lectura = mapa[y, x]
    validos = np.isfinite(lectura)
    if puntajes is not None:
        validos &= np.isfinite(puntajes[indices]) & (puntajes[indices] >= confianza)
    resultado[indices[validos]] = lectura[validos]
    return resultado


class DepthAnything:
    def __init__(self, modelo, dispositivo, hilos, lado):
        import torch
        from transformers import AutoImageProcessor, AutoModelForDepthEstimation

        torch.set_num_threads(hilos)
        self.torch = torch
        self.dispositivo = dispositivo
        self.procesador = AutoImageProcessor.from_pretrained(modelo, use_fast=False)
        self.modelo = AutoModelForDepthEstimation.from_pretrained(
            modelo, use_safetensors=True,
        ).to(dispositivo).eval()
        if self.modelo.config.depth_estimation_type != 'relative':
            raise ValueError('Se necesita un modelo de profundidad relativa')
        self.tamano = dict(height=lado, width=lado) if lado is not None else self.procesador.size

    def __call__(self, imagen):
        rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)
        entradas = self.procesador(images=rgb, size=self.tamano, return_tensors='pt')
        with self.torch.inference_mode():
            salida = self.modelo(**entradas.to(self.dispositivo))
            procesada = self.procesador.post_process_depth_estimation(
                salida, target_sizes=[imagen.shape[:2]],
            )
        return procesada[0]['predicted_depth'].cpu().numpy()


def leer_pose_nba(path):
    datos = json.loads(path.read_text(encoding='utf-8-sig'))
    tiempos = np.asarray(datos['tiempos'], dtype=float)
    articulaciones = np.asarray(datos['indices'], dtype=int)
    if len(np.unique(articulaciones)) != len(articulaciones) or not set(TRONCO) <= set(articulaciones):
        raise ValueError(f'Índices de articulaciones inválidos en {path.name}')
    puntos = np.full((len(tiempos), len(articulaciones), 2), np.nan)
    if len(datos['poses']) != len(tiempos):
        raise ValueError(f'Cantidad de tiempos y poses diferente en {path.name}')
    for indice, pose in enumerate(datos['poses']):
        if pose is not None:
            coordenadas = np.full((len(pose), 2), np.nan)
            for columna, par in enumerate(pose):
                if par is not None:
                    coordenadas[columna] = par
            puntos[indice] = coordenadas
    return dict(
        frames=np.arange(len(tiempos)), times=tiempos, points=puntos,
        scores=np.where(np.isfinite(puntos).all(axis=-1), 1.0, np.nan),
        joints=articulaciones,
    )


def leer_pose(path):
    if path.suffix.lower() == '.json':
        return leer_pose_nba(path)
    datos = load_body_file(path)
    return dict(datos, joints=np.arange(datos['points'].shape[1]))


def contraste_y_bordes(mapa, puntos, lectura):
    """Usar un salto local de profundidad como señal para inspección visual."""
    muestra = mapa[::8, ::8]
    percentiles = np.percentile(muestra[np.isfinite(muestra)], [10, 90])
    alcance = float(np.diff(percentiles)[0])
    bordes = np.zeros(len(puntos), dtype=bool)
    indices, xs, ys = pixeles_validos(mapa, puntos)
    for indice, x, y in zip(indices, xs, ys):
        if np.isfinite(lectura[indice]) and alcance > 0:
            parche = mapa[max(0, y - 3):y + 4, max(0, x - 3):x + 4]
            validos = parche[np.isfinite(parche)]
            bordes[indice] = np.ptp(validos) > 0.15 * alcance
    return percentiles[0], alcance, bordes


def imagen_revision(imagen, mapa, puntos, lectura, bordes, cuadro, destino):
    """Guardar lado a lado el cuadro y el mapa con los mismos puntos."""
    validos = mapa[np.isfinite(mapa)]
    minimo, maximo = np.percentile(validos, [10, 90])
    normalizado = np.nan_to_num((mapa - minimo) / max(maximo - minimo, 1e-6))
    gris = np.round(np.clip(normalizado, 0, 1) * 255).astype('uint8')
    color = cv2.applyColorMap(gris, cv2.COLORMAP_TURBO)
    imagen = imagen.copy()
    for punto, borde in zip(puntos[np.isfinite(lectura)], bordes[np.isfinite(lectura)]):
        pixel = tuple(np.floor(punto + 0.5).astype(int))
        marca = (0, 30, 255) if borde else (245, 245, 245)
        for panel in (imagen, color):
            cv2.circle(panel, pixel, 3, (20, 20, 20), -1)
            cv2.circle(panel, pixel, 2, marca, -1)
    combinado = np.concatenate((imagen, color), axis=1)
    escala = min(1, 1120 / combinado.shape[1], 720 / combinado.shape[0])
    combinado = cv2.resize(combinado, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)
    cv2.putText(combinado, f'Cuadro {cuadro}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 255), 2, cv2.LINE_AA)
    destino.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(destino / f'{cuadro:05d}.jpg'), combinado):
        raise OSError(f'No se pudo guardar la revisión del cuadro {cuadro}')


def extraer(video, pose, predecir, confianza, paso, evidencia=None, cuadros_revision=()):
    datos = leer_pose(pose)
    frames, times = datos['frames'], datos['times']
    if not len(frames) or frames[0] < 0 or not np.isfinite(times).all() or np.any(np.diff(times) <= 0):
        raise ValueError(f'Cuadros o tiempos inválidos en {pose.name}')
    seleccion = (frames % paso == 0) | np.isin(frames, list(cuadros_revision))
    datos = {clave: valor if clave == 'joints' else valor[seleccion] for clave, valor in datos.items()}
    frames, times, puntos, puntajes = (datos[k] for k in ('frames', 'times', 'points', 'scores'))
    if not len(frames):
        raise ValueError(f'El paso no seleccionó cuadros en {pose.name}')
    aceptados = np.isfinite(puntos).all(axis=-1) & np.isfinite(puntajes) & (puntajes >= confianza)
    profundidad = np.full(puntajes.shape, np.nan)
    bordes = np.zeros(puntajes.shape, dtype=bool)
    piso, contraste = np.full((2, len(frames)), np.nan)

    cap = cv2.VideoCapture(str(video))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not cap.isOpened() or not np.isfinite(fps) or fps <= 0:
            raise ValueError(f'No se pudo abrir {video.name}')
        if np.any(np.abs(times - frames / fps) > 0.75 / fps):
            raise ValueError(f'Los tiempos de {pose.name} no coinciden con el video {video.name}')
        cuad = -1
        for indice, objetivo in enumerate(frames):
            while cuad < objetivo:
                if not cap.grab():
                    raise ValueError(f'Falta el cuadro {objetivo} en {video.name}')
                cuad += 1
            if not aceptados[indice].any():
                continue
            ok, imagen = cap.retrieve()
            if not ok:
                raise ValueError(f'No se pudo decodificar el cuadro {objetivo} en {video.name}')
            mapa = np.asarray(predecir(imagen))
            if mapa.shape != imagen.shape[:2]:
                raise ValueError('El mapa de profundidad debe tener el tamaño del cuadro')
            lectura = muestrear_profundidad(mapa, puntos[indice], puntajes[indice], confianza)
            profundidad[indice] = lectura
            if np.isfinite(mapa[::8, ::8]).any():
                piso[indice], contraste[indice], bordes[indice] = contraste_y_bordes(
                    mapa, puntos[indice], lectura,
                )
                if evidencia is not None and objetivo in cuadros_revision:
                    imagen_revision(imagen, mapa, puntos[indice], lectura, bordes[indice],
                                    objetivo, evidencia)
    finally:
        cap.release()

    indices = [list(datos['joints']).index(j) for j in TRONCO]
    ancla = profundidad[:, indices].mean(axis=1)
    nivel_relativo = np.full(len(ancla), np.nan)
    np.divide(ancla - piso, contraste, out=nivel_relativo, where=contraste > 0)
    saltos = np.r_[False, (np.abs(np.diff(nivel_relativo)) > 0.15) & (np.diff(times) <= 0.30)]
    return dict(
        datos, points=np.where(aceptados[..., None], puntos, np.nan),
        depth=profundidad, edge=bordes, scale=contraste, scale_jump=saltos, step=paso,
    )


def guardar(path, datos):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix='.npz', delete=False) as archivo:
        temporal = Path(archivo.name)
    try:
        np.savez_compressed(temporal, **datos)
        temporal.replace(path)
    finally:
        temporal.unlink(missing_ok=True)


def resumen(datos):
    depth = datos['depth']
    cuerpo = datos['joints'] < 17
    manos = datos['joints'] >= 91
    return dict(
        cuadros=len(depth), cuadros_con_lectura=int(np.isfinite(depth).any(axis=1).sum()),
        lecturas_cuerpo=int(np.isfinite(depth[:, cuerpo]).sum()),
        base_cuerpo=depth[:, cuerpo].size,
        lecturas_mano=int(np.isfinite(depth[:, manos]).sum()),
        base_mano=depth[:, manos].size,
        alertas_borde_cuerpo=int(datos['edge'][:, cuerpo].sum()),
        alertas_borde_mano=int(datos['edge'][:, manos].sum()),
        cuadros_con_salto=int(datos['scale_jump'].sum()),
    )


def procesar_nba(args, predecir):
    revisiones = {}
    if args.revision is not None:
        exportado = json.loads(args.revision.read_text(encoding='utf-8-sig'))
        revisiones = {item['clip']: item for item in exportado['revisiones']}
    videos = sorted(args.videos.glob('*.mp4'))
    if not videos:
        raise ValueError('No se encontraron recortes NBA')
    filas = []
    for video in videos:
        detalle = revisiones.get(video.stem, {})
        revision = detalle.get('revision', {})
        cuadros = set(revision.get('cuadros_inspeccionados', []))
        cuadros.update(evento['cuadro'] for evento in detalle.get('eventos', {}).values()
                       if evento and evento.get('cuadro') is not None)
        evidencia = args.out / 'revision' / video.stem if args.evidencia else None
        datos = extraer(video, args.poses / f'{video.stem}.json', predecir,
                       args.confianza, args.paso, evidencia, cuadros)
        guardar(args.out / 'lecturas' / f'{video.stem}.npz', datos)
        fila = dict(clip=video.stem, vista=detalle.get('vista', ''),
                    revision=revision.get('estado', ''),
                    fallos_reconstruccion=' / '.join(revision.get('fallos', [])),
                    observacion=revision.get('nota', ''), motivo=revision.get('motivo', ''),
                    **resumen(datos))
        filas.append(fila)
        print(f"{video.stem}: {fila['cuadros_con_lectura']}/{fila['cuadros']} cuadros", flush=True)
    with (args.out / 'cobertura.csv').open('w', encoding='utf-8-sig', newline='') as archivo:
        salida = csv.DictWriter(archivo, fieldnames=filas[0])
        salida.writeheader()
        salida.writerows(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    comandos = parser.add_subparsers(dest='comando', required=True)
    video = comandos.add_parser('video', help='leer un video de una sola cámara')
    video.add_argument('--video', type=Path, required=True)
    video.add_argument('--pose', type=Path, required=True)
    video.add_argument('--revision-cuadros', nargs='*', type=int, default=[])
    nba = comandos.add_parser('nba', help='leer los recortes con reconstrucciones de la revisión NBA')
    nba.add_argument('--videos', type=Path, required=True)
    nba.add_argument('--poses', type=Path, required=True)
    nba.add_argument('--revision', type=Path, help='JSON exportado desde la revisión visual')
    for comando in (video, nba):
        comando.add_argument('--out', type=Path, required=True)
        comando.add_argument('--modelo', default=MODELO, help='identificador o directorio local')
        comando.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
        comando.add_argument('--hilos', type=int, default=4)
        comando.add_argument('--lado', type=int, help='tamaño objetivo del procesador en píxeles')
        comando.add_argument('--paso', type=int, default=1, help='decodificar una lectura cada N cuadros')
        comando.add_argument('--confianza', type=float, default=0.5)
        comando.add_argument('--evidencia', action='store_true')
    args = parser.parse_args()
    if args.paso < 1 or args.hilos < 1 or (args.lado is not None and args.lado < 28):
        parser.error('indicar paso e hilos positivos y un lado de al menos 28 píxeles')
    if not 0 <= args.confianza <= 1:
        parser.error('indicar confianza entre 0 y 1')
    modelo = DepthAnything(args.modelo, args.dispositivo, args.hilos, args.lado)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.comando == 'nba':
        procesar_nba(args, modelo)
    else:
        evidencia = args.out / 'revision' if args.evidencia else None
        datos = extraer(args.video, args.pose, modelo, args.confianza, args.paso,
                       evidencia, args.revision_cuadros)
        guardar(args.out / 'lecturas.npz', datos)
        print(json.dumps(resumen(datos), indent=2))
    configuracion = dict(modelo=MODELO if args.modelo == MODELO else Path(args.modelo).name,
                         lado=modelo.tamano, dispositivo=args.dispositivo,
                         confianza=args.confianza, paso=args.paso)
    (args.out / 'configuracion.json').write_text(
        json.dumps(configuracion, indent=2) + '\n', encoding='utf-8',
    )


if __name__ == '__main__':
    main()
