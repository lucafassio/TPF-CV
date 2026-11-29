"""Auditar el seguimiento de la muñeca en un tiro de perfil."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from piloto_common import LEFT_ELBOW, LEFT_HIP, LEFT_SHOULDER, LEFT_WRIST
from piloto_common import RIGHT_ELBOW, RIGHT_HIP, RIGHT_SHOULDER, RIGHT_WRIST, read_jsonl
from piloto_inferencia import RTMPose, YOLOX, get_model_path, infer_body
from piloto_inferencia import limit_threads, load_expected_hashes


LADOS = {
    'izquierda': (LEFT_WRIST, LEFT_ELBOW, LEFT_SHOULDER, LEFT_HIP, RIGHT_WRIST),
    'derecha': (RIGHT_WRIST, RIGHT_ELBOW, RIGHT_SHOULDER, RIGHT_HIP, LEFT_WRIST),
}
ESCALAS = (1.0, 0.8, 1.2, 0.72, 0.88)
CENTRADOS = {'muneca': 0.0, 'adelantado': 0.20}
PALMA = [5, 9, 17]
TAMANO_VISTA = 172


def estimar_mano(imagen, modelo, centro, codo, lado):
    mitad = lado / 2
    caja = [*(centro - mitad), *(centro + mitad)]
    puntos, confianza = modelo(imagen, bboxes=[caja])
    puntos, confianza = puntos[0], confianza[0]
    palma = puntos[PALMA].mean(axis=0)
    antebrazo = codo - puntos[0]
    mano = palma - puntos[0]
    norma = np.linalg.norm(antebrazo) * np.linalg.norm(mano)
    angulo = np.degrees(np.arctan2(abs(np.linalg.det([antebrazo, mano])),
                                 np.dot(antebrazo, mano))) if norma else None
    return dict(puntos=puntos.tolist(), confianza=confianza.tolist(), palma=palma.tolist(),
                angulo=float(angulo) if angulo is not None else None)


def evaluar(captura, modelos, pose_guardada, mano, contacto, hilos, centrado='muneca'):
    cv2.setNumThreads(2)
    limit_threads(hilos)
    load_expected_hashes()
    modelo = RTMPose(str(get_model_path('rtmpose_hand', modelos)), model_input_size=(256, 256),
                     backend='onnxruntime', device='cpu')
    fps = captura.get(cv2.CAP_PROP_FPS)
    total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
    if not fps > 0 or not 0 <= contacto < total:
        raise ValueError('El video o el cuadro de contacto no es válido')
    primero = max(0, contacto - round(0.75 * fps))
    ultimo = min(total - 1, contacto + 2)
    if not captura.set(cv2.CAP_PROP_POS_FRAMES, primero):
        raise ValueError(f'No se pudo buscar el cuadro {primero}')
    detector = pose = None
    indice_m, indice_c, hombro, cadera, otra = LADOS[mano]
    for cuadro in range(primero, ultimo + 1):
        ok, imagen = captura.read()
        if not ok:
            raise ValueError(f'No se pudo leer el cuadro {cuadro}')
        if cuadro in pose_guardada:
            fila = pose_guardada[cuadro]
            puntos, confianza = fila.get('points'), fila.get('scores')
        else:
            if detector is None:
                detector = YOLOX(str(get_model_path('yolox', modelos)), model_input_size=(640, 640),
                                 backend='onnxruntime', device='cpu')
                pose = RTMPose(str(get_model_path('rtmw', modelos)), model_input_size=(192, 256),
                               backend='onnxruntime', device='cpu')
            _, _, puntos, confianza = infer_body(imagen, detector, pose)
        resultado = dict(cuadro=cuadro, relativo=cuadro - contacto, ms=(cuadro - contacto) * 1000 / fps)
        if puntos is not None:
            puntos = np.asarray(puntos)
            muneca, codo = puntos[[indice_m, indice_c]]
            antebrazo = np.linalg.norm(muneca - codo)
            tronco = np.linalg.norm(puntos[hombro] - puntos[cadera])
            lado = max(1.6 * max(antebrazo, 0.5 * tronco), 60)
            resultado.update(muneca=muneca.tolist(), codo=codo.tolist(), otra=puntos[otra].tolist(),
                             confianza_cuerpo=[float(confianza[i]) for i in (indice_m, indice_c, otra)],
                             antebrazo=float(antebrazo), lado=float(lado))
            centro = muneca if centrado == 'muneca' else muneca + CENTRADOS[centrado] * (muneca - codo)
            if np.isfinite(lado) and np.all(np.isfinite(centro)):
                if centrado != 'muneca':
                    resultado.update(centro_recorte=centro.tolist(), centrado=centrado)
                resultado['manos'] = [estimar_mano(imagen, modelo, centro, codo, lado * escala)
                                      for escala in ESCALAS]
        yield imagen, resultado


def dibujar(imagen, fila):
    alto, ancho = imagen.shape[:2]
    centro = np.asarray(fila.get('centro_recorte', fila.get('muneca', [ancho / 2, alto / 2])))
    lado = max(1.65 * fila.get('lado', 145), 145)
    escala = TAMANO_VISTA / lado
    origen = centro - lado / 2
    matriz = np.array([[escala, 0, -origen[0] * escala], [0, escala, -origen[1] * escala]])
    vista = cv2.warpAffine(imagen, matriz, (TAMANO_VISTA, TAMANO_VISTA), flags=cv2.INTER_CUBIC)
    overlay = vista.copy()
    if 'manos' in fila:
        mano = fila['manos'][0]
        puntos = np.round((np.asarray(mano['puntos']) - origen) * escala).astype(int)
        for base in (1, 5, 9, 13, 17):
            color = (255, 190, 60)
            dedos = [puntos[0], *puntos[base:base + 4]]
            cv2.polylines(overlay, [np.asarray(dedos)], False, color, 1, cv2.LINE_AA)
        codo = tuple(np.round((np.asarray(fila['codo']) - origen) * escala).astype(int))
        palma = tuple(np.round((np.asarray(mano['palma']) - origen) * escala).astype(int))
        cv2.line(overlay, codo, puntos[0], (60, 230, 250), 2, cv2.LINE_AA)
        cv2.line(overlay, puntos[0], palma, (60, 230, 250), 2, cv2.LINE_AA)
        cv2.circle(overlay, tuple(puntos[0]), 3, (70, 250, 90), -1, cv2.LINE_AA)
        cv2.circle(overlay, (TAMANO_VISTA // 2,) * 2, 4, (255, 110, 240), 1, cv2.LINE_AA)
    pie = np.zeros((23, TAMANO_VISTA, 3), dtype=np.uint8)
    angulo = fila['manos'][0]['angulo'] if 'manos' in fila else None
    lectura = '' if angulo is None else f' / {angulo:.0f} deg'
    cv2.putText(pie, f"{fila['cuadro']} ({fila['relativo']:+d}){lectura}", (4, 16),
                cv2.FONT_HERSHEY_SIMPLEX, 0.44, (255, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([vista, overlay, pie])


def guardar_mosaicos(recortes, carpeta, nombre):
    for grupo in range(0, len(recortes), 21):
        mosaico = recortes[grupo:grupo + 21]
        filas = []
        for indice in range(0, len(mosaico), 7):
            franja = mosaico[indice:indice + 7]
            franja += [np.zeros_like(mosaico[0])] * (7 - len(franja))
            filas.append(np.hstack(franja))
        destino = carpeta / f'{nombre}-{grupo // 21 + 1}.jpg'
        if not cv2.imwrite(str(destino), np.vstack(filas), [cv2.IMWRITE_JPEG_QUALITY, 94]):
            raise OSError(f'No se pudo escribir {destino}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--mano', choices=LADOS, required=True)
    parser.add_argument('--contacto', type=int, required=True, help='Último cuadro visible de contacto')
    parser.add_argument('--modelos', type=Path, required=True)
    parser.add_argument('--pose-guardada', type=Path)
    parser.add_argument('--centrado', choices=CENTRADOS, default='muneca',
                        help='adelantado desplaza el centro un 20 %% del vector del codo a la muñeca')
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--hilos', type=int, default=4)
    args = parser.parse_args()
    cache = read_jsonl(args.pose_guardada) if args.pose_guardada else {}
    args.salida.mkdir(parents=True, exist_ok=True)
    captura = cv2.VideoCapture(str(args.video))
    recortes_base = []
    recortes_chicos = []
    try:
        with (args.salida / 'cuadros.jsonl').open('w', encoding='utf-8') as salida:
            for imagen, fila in evaluar(captura, args.modelos, cache, args.mano, args.contacto, args.hilos,
                                        centrado=args.centrado):
                salida.write(json.dumps(fila, allow_nan=False) + '\n')
                recortes_base.append(dibujar(imagen, fila))
                relativo = fila['relativo']
                if -17 <= relativo <= -11 or -8 <= relativo <= -2:
                    estrecho = {'manos': [fila['manos'][1]]} if 'manos' in fila else {}
                    recortes_chicos.append(dibujar(imagen, {**fila, **estrecho}))
    finally:
        captura.release()
    guardar_mosaicos(recortes_base, args.salida, 'vista')
    guardar_mosaicos(recortes_chicos, args.salida, 'recorte-80')


if __name__ == '__main__':
    main()
