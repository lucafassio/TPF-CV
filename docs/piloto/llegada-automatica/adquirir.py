"""Extract comparable clips and replay the published automatic release and arrival check."""
import argparse
import csv
from functools import cache
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import cv2
import imageio_ffmpeg
import numpy as np
import torch

CARPETA = Path(__file__).resolve().parent
REPO = Path(os.environ.get('TPF_CV_REPO', CARPETA.parents[2]))
PILOTO = REPO / 'docs/piloto'
sys.path.insert(0, str(REPO / 'scripts'))

import analisis_auto as auto
import demo_perfil as demo
import demo_rodilla as rodilla
from suelta_rfdetr import crear_estimador


def leer_csv(ruta):
    with ruta.open(encoding='utf-8-sig', newline='') as entrada:
        return list(csv.DictReader(entrada))


def leer_cuadro(video, cuadro):
    cap = cv2.VideoCapture(str(video))
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
        ok, imagen = cap.read()
        if not ok:
            raise ValueError(f'Cuadro {cuadro} ilegible en {video.name}')
        return imagen, cap.get(cv2.CAP_PROP_POS_MSEC) / 1000, cap.get(cv2.CAP_PROP_FRAME_COUNT)
    finally:
        cap.release()


def extremos_secuenciales(video, cuadros):
    """Read by decoded frame index without seeking on videos with variable timestamps."""
    cap = cv2.VideoCapture(str(video))
    resultado = []
    try:
        for cuadro in range(cuadros[-1] + 1):
            if not cap.grab():
                raise ValueError(f'Cuadro {cuadro} ilegible en {video.name}')
            if cuadro in cuadros:
                ok, imagen = cap.retrieve()
                if not ok:
                    raise ValueError(f'Cuadro {cuadro} ilegible en {video.name}')
                resultado.append(imagen)
    finally:
        cap.release()
    return resultado


def preparar(video, clip, desde, hasta):
    primera, pts, total = leer_cuadro(video, desde)
    hasta = min(hasta, int(total) - 1)
    ultima = leer_cuadro(video, hasta)[0]

    def coincide(ruta):
        for referencia, cuadro in ((primera, 0), (ultima, hasta - desde)):
            try:
                imagen, _, cantidad = leer_cuadro(ruta, cuadro)
            except ValueError:
                return False
            if int(cantidad) != hasta - desde + 1 or np.abs(referencia.astype(np.int16) - imagen).mean() >= 2:
                return False
        return True

    if clip.exists() and coincide(clip):
        return
    temporal = clip.with_suffix(f'.{os.getpid()}.tmp.mp4')

    def recortar(entrada, filtro):
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-nostdin', '-v', 'error', '-y', *entrada,
                        '-i', str(video), '-map', '0:v:0', *filtro, '-c:v', 'libx264', '-threads', '2',
                        '-preset', 'ultrafast', '-crf', '0', '-g', '6', '-an', '-fps_mode', 'passthrough',
                        str(temporal)], check=True)

    if not clip.exists():
        recortar(['-ss', f'{max(0, pts - 0.0002):.7f}'], ['-frames:v', str(hasta - desde + 1)])
        if coincide(temporal):
            temporal.replace(clip)
            return
    recortar([], ['-vf', f'trim=start_frame={desde}:end_frame={hasta + 1},setpts=PTS-STARTPTS'])
    originales = extremos_secuenciales(video, (desde, hasta))
    recortados = extremos_secuenciales(temporal, (0, hasta - desde))
    if all(np.abs(original.astype(np.int16) - recortado).mean() < 2
           for original, recortado in zip(originales, recortados)):
        temporal.replace(clip)
        return
    raise ValueError(f'El recorte {clip.name} no coincide con los cuadros originales')


class CacheInferencia:
    def __init__(self):
        self.resultados = {}

    def llamar(self, nombre, funcion, imagen, cajas=None):
        muestra = np.ascontiguousarray(imagen[::23, ::29])
        clave = (nombre, hashlib.blake2b(muestra, digest_size=16).digest(),
                 None if cajas is None else np.asarray(cajas).tobytes())
        if clave not in self.resultados:
            self.resultados[clave] = funcion(imagen) if cajas is None else funcion(imagen, bboxes=cajas)
        return self.resultados[clave]


def medir(clip, mano, visual, estimador, inferencia, modelos, automatico):
    analizar = demo.analizar
    resultados = {}
    poses_por_vista = {}

    def analizar_llegada(video, mano, suelta, chequeos, modelos, hilos, dispositivo, *, vista, registro,
                         caja_para, llegada_con_rfdetr=False):
        cap = cv2.VideoCapture(str(video))
        try:
            fps = cap.get(cv2.CAP_PROP_FPS)
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            salto = max(1, round(fps / 30))
            cuadro = round(suelta * fps)
            if not 0 <= cuadro < total:
                raise ValueError('Suelta automática fuera del clip')
            resultados.update(fps=fps, cuadro=cuadro, evaluaciones={})
            if 'llegada-coordinada' not in chequeos:
                return None, {}
            if vista not in poses_por_vista:
                modelo = rodilla.cargar_modelos(modelos, hilos, dispositivo, incluir_mano=False)
                poses_por_vista[vista] = demo.leer_pose(cap, 0, total - 1, range(total), (), modelo, mano,
                                                      vista=vista, caja_para=caja_para)[:2]
            tiempos, poses = poses_por_vista[vista]
            for cambio in (-1, 0, 1):
                ancla = cuadro + cambio
                if not 0 <= ancla < total:
                    continue
                def ventana(antes, despues):
                    previo = min(ancla // salto, int(np.ceil(antes * fps / salto)))
                    primero = ancla - previo * salto
                    ultimo = min(total - 1, ancla + int(np.ceil(despues * fps / salto)) * salto)
                    seleccion = slice(primero, ultimo + 1, salto)
                    return tiempos[seleccion], poses[seleccion], previo

                t_vigente, p_vigente, indice = ventana(demo.LLEGADA_PREVIA_S, demo.LLEGADA_SEGUIMIENTO_S)
                vigente = demo.medir_llegada(t_vigente, p_vigente, indice, mano, salto / fps)
                t_lineal, p_lineal, _ = ventana(1, 0.5)
                resultados['evaluaciones'][cambio] = {
                    'vigente': vigente, 'tiempos': t_lineal.tolist(),
                    'poses': np.where(np.isfinite(p_lineal), p_lineal, None).tolist(), 'ancla': ancla,
                    'pelvis_tiempos': t_vigente.tolist(),
                    'pelvis_poses': np.where(np.isfinite(p_vigente), p_vigente, None).tolist(),
                    'pelvis_indice': indice, 'paso': salto / fps,
                }
            return None, {'llegada-coordinada': resultados['evaluaciones'][0]['vigente']}
        finally:
            cap.release()

    def ejecutar(origen, **opciones):
        resultados.clear()
        try:
            respuesta = auto.analizar_video(clip, mano, modelos=modelos, hilos=3, dispositivo='cuda', **opciones)
        except ValueError as error:
            return {'origen': origen, 'error': str(error)}
        return dict(resultados, origen=origen, metodo=respuesta['metodo_suelta'], vista=respuesta['vista'])

    inferencia.resultados.clear()
    demo.analizar = analizar_llegada
    try:
        if not automatico:
            return [ejecutar('visual', cuadro_suelta=visual)]
        principal = ejecutar('rfdetr_activado', estimador_suelta=estimador)
        respaldo = (ejecutar('respaldo', estimador_suelta=None) if principal.get('metodo') == 'pelota-rfdetr'
                    else dict(principal, origen='respaldo'))
        manual = ejecutar('visual', cuadro_suelta=visual)
        return [principal, respaldo, manual]
    finally:
        demo.analizar = analizar


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--videos', type=Path, required=True)
    parser.add_argument('--modelos', type=Path, default=REPO / 'data/modelos')
    parser.add_argument('--datos', type=Path, default=REPO / 'data/llegada-automatica')
    parser.add_argument('--grupo', type=int, default=0)
    parser.add_argument('--grupos', type=int, default=1)
    parser.add_argument('--solo', help='Procesa únicamente este tiro')
    args = parser.parse_args()
    cv2.setNumThreads(1)
    torch.set_num_threads(3)
    inferencia = CacheInferencia()
    cargar = cache(rodilla.cargar_modelos)
    cargar_pelota = cache(auto._cargar_pelota)
    pelotas = auto._pelotas

    @cache
    def cargar_con_cache(*args, **kwargs):
        detector, cuerpo, *otros = cargar(*args, **kwargs)
        return (lambda imagen: inferencia.llamar('detector', detector, imagen),
                lambda imagen, bboxes=None: inferencia.llamar('pose', cuerpo, imagen, bboxes), *otros)

    rodilla.cargar_modelos = demo.cargar_modelos = cargar_con_cache
    auto._cargar_pelota = cargar_pelota
    auto._pelotas = lambda modelo, imagen: inferencia.llamar('pelota', lambda im: pelotas(modelo, im), imagen)
    estimador = crear_estimador(args.modelos / 'rfdetr_ball_rim_v1.pth', 'cuda')
    clips = args.datos / 'clips'
    clips.mkdir(parents=True, exist_ok=True)
    resultados = args.datos / 'adquisicion'
    resultados.mkdir(parents=True, exist_ok=True)
    tandas = {r['tanda']: r['archivo_perfil'] for r in leer_csv(REPO / 'docs/grabacion/tandas.csv')}
    marcas = (leer_csv(PILOTO / 'coordinacion-visual/por-tiro.csv')
              + leer_csv(PILOTO / 'llegada-pelvis-reserva/marcas.csv'))
    marcas = marcas[args.grupo::args.grupos]
    if args.solo:
        marcas = [m for m in marcas if m['tiro'] == args.solo]
        if not marcas:
            parser.error(f'No hay marca para {args.solo} en este grupo')
    fallidos = []
    for marca in marcas:
        tiro = marca['tiro']
        destino = resultados / f'{tiro}.json'
        if destino.exists():
            continue
        reloj = perf_counter()
        visual = int(marca['ultimo_contacto_desde'])
        desde, hasta = max(0, visual - 99), visual + 48
        mano = marca.get('mano') or 'derecha'
        clip = clips / f'{tiro}.mp4'
        try:
            preparar(args.videos / tandas[tiro[1]], clip, desde, hasta)
        except (ValueError, subprocess.CalledProcessError) as error:
            print(f'{tiro}: {error}', file=sys.stderr, flush=True)
            fallidos.append(tiro)
            continue
        confirmado = marca['gesto_observado'] in ('Habitual', 'Temprana confirmada', 'Tardía confirmada')
        automatico = confirmado or marca['tirador'] == 'P1'
        medidas = medir(clip, mano, visual - desde, estimador, inferencia, args.modelos, automatico)
        temporal = destino.with_suffix(f'.{os.getpid()}.tmp')
        temporal.write_text(json.dumps(dict(marca=marca, clip_desde=desde, mano=mano, medidas=medidas),
                                       ensure_ascii=False, allow_nan=False), encoding='utf-8')
        temporal.replace(destino)
        print(tiro, [(m['origen'], m.get('metodo'), m.get('cuadro'), m.get('error')) for m in medidas],
              round(perf_counter() - reloj, 1), flush=True)
    if fallidos:
        raise SystemExit(f'Tiros sin recorte verificado: {", ".join(fallidos)}')


if __name__ == '__main__':
    main()
