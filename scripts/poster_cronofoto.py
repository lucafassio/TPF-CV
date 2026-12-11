"""Genera la secuencia cronofotografica del poster A0 (docs/poster-a0).

Toma un tiro real del demo (pose RTMW guardada por la app) y el video original
1080x1920, recorta la misma ventana en cinco instantes alrededor de la suelta y
exporta los cuadros con un tratamiento de color sobrio mas un JSON con los puntos
en coordenadas del recorte, para dibujar el esqueleto como vector en el HTML.

Uso: python scripts/poster_cronofoto.py
"""
import json
from pathlib import Path

import cv2
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
TIRO = "T2-01"
POSE = RAIZ / "data/app/pruebas" / f"{TIRO}-perfil.json"
CLIP = RAIZ / "data/app/pruebas" / f"{TIRO}-perfil.mp4"
CRUDO = RAIZ / "data/grabacion/clips/20261124_135939.mp4"  # tanda 2, perfil
SALIDA = RAIZ / "docs/poster-a0/img"

# instantes relativos a la suelta (s) y nombre de la fase
FASES = [(-1.00, "Preparación"), (-0.45, "Subida"), (-0.216, "Carga"),
         (0.0, "Suelta"), (0.117, "Extensión")]
VENTANA = (380, 420, 820, 1400)  # x0, y0, x1, y1 en el video original


def angulo(a, b, c):
    v1, v2 = a - b, c - b
    cos = np.sum(v1 * v2, -1) / np.linalg.norm(v1, axis=-1) / np.linalg.norm(v2, axis=-1)
    return np.degrees(np.arccos(np.clip(cos, -1, 1)))


def gris(img):
    """Gradacion sobria: baja saturacion y luz para que el trazo resalte."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] *= 0.42
    hsv[..., 2] = hsv[..., 2] * 0.80 + 8
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    # tinte frio en sombras
    tinte = np.array([38, 30, 18], np.float32)  # BGR de la tinta oscura del poster
    a = (1 - out.astype(np.float32) / 255) * 0.35
    out = np.clip(out * (1 - a) + tinte * a, 0, 255).astype(np.uint8)
    # la pelota conserva su color (mascara de tono; recurso grafico, no es la deteccion)
    hsv0 = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = ((hsv0[..., 0] >= 3) & (hsv0[..., 0] <= 18) & (hsv0[..., 1] > 140)
         & (hsv0[..., 2] > 70)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1 and st[1:, 4].max() > 600:
        m = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        alfa = cv2.GaussianBlur(m.astype(np.float32), (7, 7), 0)[..., None]
        out = (img * alfa + out * (1 - alfa)).astype(np.uint8)
    return out


def leer(cap, idx):
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, f = cap.read()
    assert ok, idx
    return f


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    d = json.load(open(POSE, encoding="utf-8"))
    t = np.array(d["poses"]["tiempos"])
    escala = 1.5  # el clip del demo es 720x1280; el original, 1080x1920
    k = np.array(d["poses"]["puntos"]) * escala
    suelta = d["suelta"]
    rodilla = angulo(k[:, 12], k[:, 14], k[:, 16])
    codo = angulo(k[:, 6], k[:, 8], k[:, 10])

    clip, crudo = cv2.VideoCapture(str(CLIP)), cv2.VideoCapture(str(CRUDO))
    fps = clip.get(cv2.CAP_PROP_FPS)
    x0, y0, x1, y1 = VENTANA
    cuadros = []
    for rel, nombre in FASES:
        i = int(np.argmin(np.abs(t - (suelta + rel))))
        n = int(round(t[i] * fps))
        ref = cv2.resize(cv2.cvtColor(leer(clip, n), cv2.COLOR_BGR2GRAY), (180, 320)).astype(float)
        # el clip del demo y el original difieren en un cuadro como mucho: se busca el mejor
        mejor = min(range(n - 4, n + 5), key=lambda m: np.abs(cv2.resize(cv2.cvtColor(
            leer(crudo, m), cv2.COLOR_BGR2GRAY), (180, 320)).astype(float) - ref).mean())
        img = gris(leer(crudo, mejor)[y0:y1, x0:x1])
        nombre_arch = f"fase{len(cuadros) + 1}.jpg"
        cv2.imwrite(str(SALIDA / nombre_arch), img, [cv2.IMWRITE_JPEG_QUALITY, 93])
        estela = [[round(float(p[0] - x0), 1), round(float(p[1] - y0), 1)]
                  for p in k[max(0, i - 40):i + 1, 10]]
        cuadros.append({
            "fase": nombre, "rel_s": round(float(t[i] - suelta), 3), "img": nombre_arch,
            "puntos": [[round(float(p[0] - x0), 1), round(float(p[1] - y0), 1)] for p in k[i]],
            "rodilla": round(float(rodilla[i]), 1), "codo": round(float(codo[i]), 1),
            "estela_muneca": estela,
        })
    serie = [{"t": round(float(a - suelta), 3), "rodilla": round(float(r), 1),
              "codo": round(float(c), 1)} for a, r, c in zip(t, rodilla, codo)]
    chequeos = {c["clave"]: {"medida": c["medida"], "estado": c["estado"]} for c in d["chequeos"]}
    datos = {"tiro": TIRO, "ancho": x1 - x0, "alto": y1 - y0, "cuadros": cuadros,
             "serie": serie, "chequeos": chequeos, "metodo_suelta": d["metodo_suelta"]}
    json.dump(datos, open(SALIDA / "cronofoto.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # el HTML lo carga como script para funcionar tambien abierto desde el disco (file://)
    (SALIDA / "cronofoto.js").write_text("window.CRONO=" + json.dumps(datos, ensure_ascii=False) + ";\n",
                                         encoding="utf-8")
    print("ok", [c["rel_s"] for c in cuadros])


if __name__ == "__main__":
    main()
