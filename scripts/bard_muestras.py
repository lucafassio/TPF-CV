"""Baja una muestra de tiros libres de BARD y arma una hoja de cuadros por clip.

BARD: clips NBA 2024-25 en Hugging Face (GabrieleGiudici/BARD, CC BY 4.0 para las
anotaciones; el video es material de la NBA). Todo queda en data/bard/ (gitignored).

Uso: .venv\\Scripts\\python.exe scripts\\bard_muestras.py --n 20
"""

import argparse
import ast
import csv
import random
import urllib.request
from pathlib import Path

import cv2
import numpy as np

BASE = "https://huggingface.co/datasets/GabrieleGiudici/BARD/resolve/main/"
RAIZ = Path(__file__).resolve().parent.parent / "data" / "bard"


def bajar(url_rel, destino):
    if destino.exists():
        return destino
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(destino.suffix + ".part")
    urllib.request.urlretrieve(BASE + url_rel, tmp)
    tmp.rename(destino)
    return destino


def clips_tiro_libre():
    """Clips cuyas acciones son todas 'Free Throw'."""
    indice = bajar("dataset_paths.csv", RAIZ / "dataset_paths.csv")
    clips = []
    with open(indice, encoding="utf-8") as f:
        for fila in csv.DictReader(f, delimiter=";"):
            acciones = ast.literal_eval(fila["actions"])
            if acciones and all(a.get("action") == "Free Throw" for a in acciones):
                clips.append(fila["urls"])
    return clips


def hoja_de_cuadros(video, salida, n_cuadros=12, columnas=4):
    cap = cv2.VideoCapture(str(video))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 0
    cuadros = []
    for i in np.linspace(0, max(total - 1, 0), n_cuadros).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, img = cap.read()
        if not ok:
            continue
        img = cv2.resize(img, (480, 270))
        cv2.putText(img, f"{i / fps:.2f}s" if fps else str(i), (8, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cuadros.append(img)
    cap.release()
    if not cuadros:
        return None
    while len(cuadros) % columnas:
        cuadros.append(np.zeros_like(cuadros[0]))
    filas = [np.hstack(cuadros[i:i + columnas]) for i in range(0, len(cuadros), columnas)]
    cv2.imwrite(str(salida), np.vstack(filas))
    return total, fps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20, help="clips a bajar")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    clips = clips_tiro_libre()
    print(f"clips con solo tiros libres: {len(clips)}")

    # una muestra repartida entre partidos, para ver estadios y camaras distintas
    random.seed(args.seed)
    por_partido = {}
    for c in clips:
        por_partido.setdefault(c.split("/")[0], []).append(c)
    partidos = list(por_partido)
    random.shuffle(partidos)
    elegidos = []
    while len(elegidos) < min(args.n, len(clips)):
        for p in partidos:
            if por_partido[p] and len(elegidos) < args.n:
                elegidos.append(por_partido[p].pop(random.randrange(len(por_partido[p]))))

    muestras = RAIZ / "muestras"
    muestras.mkdir(parents=True, exist_ok=True)
    for k, rel in enumerate(elegidos, 1):
        video = bajar(rel, RAIZ / "clips" / rel)
        nombre = rel.replace("/", "_").replace(".mp4", ".jpg")
        info = hoja_de_cuadros(video, muestras / nombre)
        print(f"[{k}/{len(elegidos)}] {rel}  cuadros={info[0] if info else '?'}  fps={info[1]:.0f}" if info else f"[{k}] {rel} sin cuadros")
    print(f"hojas de cuadros en {muestras}")


if __name__ == "__main__":
    main()
