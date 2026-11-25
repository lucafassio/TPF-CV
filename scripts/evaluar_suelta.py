"""Probar E-BARD y RTMW alrededor del tiempo aproximado de un tiro."""

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

from piloto_common import LEFT_HAND_START, LEFT_WRIST, RIGHT_HAND_START, RIGHT_WRIST


# Distancias al centro de la pelota, en radios de la caja detectada.
UMBRALES = {"mano": (1.25, 1.65), "muneca": (2.25, 2.75)}
PUNTAS = [4, 8, 12, 16, 20]


def medir_cuadro(fila, mano, referencia):
    """Asociar la pelota más cercana a la muñeca y medir su distancia."""
    if "points" not in fila:
        return None
    muneca, inicio_mano = ((RIGHT_WRIST, RIGHT_HAND_START) if mano == "derecha"
                            else (LEFT_WRIST, LEFT_HAND_START))
    puntos = np.asarray(fila["points"])
    puntajes = np.asarray(fila["scores"])
    if puntajes[muneca] < 0.5:
        return None
    ancla = puntos[muneca]
    if referencia == "mano":
        indices = inicio_mano + np.asarray(PUNTAS)
        puntas = puntos[indices[puntajes[indices] >= 0.3]]
        if len(puntas) < 2:
            return None
    else:
        puntas = puntos[[muneca]]

    candidatos = []
    for x1, y1, x2, y2, _, clase in fila["ball"]:
        if clase != 0:
            continue
        centro = np.array([(x1 + x2) / 2, (y1 + y2) / 2])
        radio = (x2 - x1 + y2 - y1) / 4
        if radio > 0:
            candidatos.append((np.linalg.norm(centro - ancla), centro, radio))
    if not candidatos:
        return None
    _, centro, radio = min(candidatos, key=lambda caja: caja[0])
    distancia = np.linalg.norm(puntas - centro, axis=1).min() / radio
    return centro, radio, distancia


def estimar(filas, mano, referencia):
    """Buscar una transición estable cerca de la mano hacia una pelota que se aleja."""
    cerca, lejos = UMBRALES[referencia]
    medidas = [medir_cuadro(fila, mano, referencia) for fila in filas]
    candidatos = []
    for i in range(1, len(filas) - 2):
        for j in range(i + 1, min(i + 3, len(filas) - 1)):
            tramo = medidas[i - 1:j + 2]
            if any(medida is None for medida in tramo):
                continue
            cuadros = [fila["frame"] for fila in filas[i - 1:j + 2]]
            if cuadros[-1] - cuadros[0] != len(cuadros) - 1:
                continue
            centros, radios, distancias = zip(*tramo)
            if (max(distancias[:2]) > cerca or min(distancias[-2:]) < lejos
                    or any(not cerca < d < lejos for d in distancias[2:-2])):
                continue
            y = np.asarray(centros)[:, 1]
            salto = np.linalg.norm(np.diff(centros, axis=0), axis=1)
            if (y[1] - y[-1] < radios[1] or np.any(np.diff(y[1:]) >= 0)
                    or np.any(salto > 3 * np.asarray(radios[:-1]))):
                continue
            candidatos.append(filas[i])
    return candidatos[0] if len(candidatos) == 1 else None


def inferir(video, centro, modelos, hilos):
    """Ejecutar los modelos a los fps del video durante 450 ms a cada lado."""
    import torch
    from ultralytics import YOLO

    from piloto_inferencia import (
        RTMPose, YOLOX, get_model_path, infer_body, limit_threads, load_expected_hashes,
    )

    torch.set_num_threads(hilos)
    cv2.setNumThreads(2)
    limit_threads(hilos)
    load_expected_hashes()
    detector = YOLOX(str(get_model_path("yolox", modelos)), model_input_size=(640, 640),
                     backend="onnxruntime", device="cpu")
    pose = RTMPose(str(get_model_path("rtmw", modelos)), model_input_size=(192, 256),
                   backend="onnxruntime", device="cpu")
    pelota = YOLO(str(modelos / "ebard.pt"))
    captura = cv2.VideoCapture(str(video))
    try:
        fps = captura.get(cv2.CAP_PROP_FPS)
        total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
        if not fps > 0 or not 0 <= centro < total / fps:
            raise ValueError("El video o el tiempo aproximado de suelta no es válido")
        # El margen de búsqueda del decodificador cubre la diferencia de redondeo
        # y pequeños desfases entre el índice y la marca de tiempo del contenedor.
        primero = max(0, round((centro - 0.55) * fps))
        ultimo = min(total, round((centro + 0.55) * fps) + 1)
        captura.set(cv2.CAP_PROP_POS_FRAMES, primero)
        for cuadro in range(primero, ultimo):
            ok, imagen = captura.read()
            if not ok:
                raise ValueError(f"No se pudo leer el cuadro {cuadro}")
            ms = captura.get(cv2.CAP_PROP_POS_MSEC)
            if abs(ms - centro * 1000) > 450:
                continue
            prediccion = pelota.predict(imagen, conf=0.25, imgsz=1280, device="cpu",
                                         verbose=False)[0]
            _, caja, puntos, puntajes = infer_body(imagen, detector, pose)
            fila = dict(frame=cuadro, ms=ms, ball=prediccion.boxes.data.cpu().tolist())
            if caja is not None:
                fila.update(points=puntos.tolist(), scores=puntajes.tolist())
            yield fila
    finally:
        captura.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--centro", type=float, required=True, help="Tiempo aproximado en segundos")
    parser.add_argument("--mano", choices=("derecha", "izquierda"), required=True)
    parser.add_argument("--modelos", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--hilos", type=int, default=4)
    args = parser.parse_args()
    filas = list(inferir(args.video, args.centro, args.modelos, args.hilos))
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("w", encoding="utf-8") as salida:
        for fila in filas:
            salida.write(json.dumps(fila) + "\n")
    for referencia in UMBRALES:
        estimada = estimar(filas, args.mano, referencia)
        print(f"{referencia}: cuadro {estimada['frame']} ({estimada['ms']:.1f} ms)"
              if estimada else f"{referencia}: sin estimación")


if __name__ == "__main__":
    main()
