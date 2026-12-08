"""Extrae RTMW en los originales de perfil, un punto por cuadro de video."""

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

from analisis_auto import ESCANEO_HZ, interpolar_cajas
from demo_perfil import leer_pose
from demo_rodilla import cargar_modelos


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips', type=Path)
    parser.add_argument('marcas', type=Path)
    parser.add_argument('modelos', type=Path)
    parser.add_argument('salida', type=Path)
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cuda')
    parser.add_argument('--cajas-referencia', type=Path,
                        help='Reusar cajas de una extracción densa e interpolarlas como el demo')
    parser.add_argument('--tiro', help='Procesar un único tiro del registro')
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(1)
    if args.dispositivo == 'cuda':
        import onnxruntime as ort

        ort.set_default_logger_severity(3)
    modelos = cargar_modelos(args.modelos, 3, args.dispositivo)
    detector = modelos[0]
    tomas = {'T3': ('20261124_140137.mp4', 444), 'T6': ('20261124_141752.mp4', 492)}
    with args.marcas.open(encoding='utf-8', newline='') as archivo:
        marcas = list(csv.DictReader(archivo))

    for marca in marcas:
        tiro = marca['tiro']
        if args.tiro and tiro != args.tiro:
            continue
        ruta = args.salida / f'{tiro}.npz'
        if ruta.exists():
            continue
        referencia = args.cajas_referencia / ruta.name if args.cajas_referencia else None
        if referencia is not None and not referencia.exists():
            continue
        nombre, centro = tomas[tiro.split('-')[0]]
        captura = cv2.VideoCapture(str(args.clips / nombre))
        fps = captura.get(cv2.CAP_PROP_FPS)
        if not 59 <= fps <= 61:
            raise ValueError(f'{nombre}: se esperaba el original de perfil de 60 fps')
        primero = max(0, int(marca['ultimo_contacto_desde']) - 52)
        ultimo = int(marca['ultimo_contacto_hasta']) + 29
        cuadros = range(primero, ultimo + 1)
        cajas = []
        reusadas = []

        def caja_tirador(cuadro):
            # leer_pose ya recuperó este cuadro. La segunda recuperación reutiliza su imagen.
            ok, imagen = captura.retrieve()
            if not ok:
                raise ValueError(f'{tiro}: no se pudo recuperar el cuadro {cuadro}')
            candidatas = np.asarray(detector(imagen)).reshape(-1, 4)
            centros = (candidatas[:, 0] + candidatas[:, 2]) / 2
            alturas = candidatas[:, 3] - candidatas[:, 1]
            validas = (np.abs(centros - centro) < 145) & (candidatas[:, 3] > 1210) & (alturas > 230)
            indices = np.flatnonzero(validas)
            if not indices.size:
                toleradas = (np.abs(centros - centro) < 215) & (candidatas[:, 3] > 1130) & (alturas > 230)
                indices = np.flatnonzero(toleradas)
            if not indices.size:
                if not cajas or all(c in reusadas for c in range(cuadro - 3, cuadro)):
                    raise ValueError(f'{tiro}: YOLOX no encontró al tirador en el cuadro {cuadro}')
                # Usar la última caja en huecos de hasta tres cuadros. RTMW procesa el cuadro actual.
                caja = cajas[-1]
                reusadas.append(cuadro)
            else:
                indice = indices[np.argmin(np.abs(centros[indices] - centro))]
                caja = candidatas[indice]
            cajas.append(caja)
            return caja

        if referencia is not None:
            with np.load(referencia) as muestras:
                anclas = muestras['cuadros']
                incluir = anclas % max(1, round(fps / ESCANEO_HZ)) == 0
                if 'cajas_reusadas' in muestras:
                    incluir &= ~np.isin(anclas, muestras['cajas_reusadas'])
                interpolar = interpolar_cajas(anclas[incluir], muestras['cajas'][incluir])

            def caja_interpolada(cuadro):
                caja = interpolar(cuadro)
                if caja is None:
                    raise ValueError(f'{tiro}: faltan cajas para interpolar')
                cajas.append(caja)
                return caja

        try:
            tiempos, poses, _ = leer_pose(captura, primero, ultimo, cuadros, (), modelos, 'derecha',
                                          caja_para=caja_tirador if referencia is None else caja_interpolada)
        finally:
            captura.release()
        if len(tiempos) != len(cuadros) or not np.all(np.diff(tiempos) > 0):
            raise ValueError(f'{tiro}: falta un cuadro o sus tiempos no crecen')
        np.savez_compressed(ruta, cuadros=np.asarray(cuadros), tiempos=tiempos,
                            poses=poses, cajas=np.asarray(cajas), cajas_reusadas=reusadas, fps=fps)
        print(tiro, len(cuadros), f'cajas reusadas en {reusadas}' if reusadas else '', flush=True)


if __name__ == '__main__':
    main()
