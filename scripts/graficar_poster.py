"""Figuras del poster A1 con la paleta y el tamaño de impresión.

Escribe en docs/poster/img/:
- tres_chequeos.png: los tres chequeos en los 61 tiros (lee
  docs/presentacion/datos/pruebas.json, corrida base).
- motionbert.png: error 3D y veredictos distintos de la referencia SPL.
  Los valores son los de la Tabla II del informe (docs/informe/informe.tex).
- curva_relleno.png: curva de entrenamiento de la red de relleno en puntos
  ocultos. El curvas.csv del entrenamiento no está en el repo; los valores por
  época se leyeron de los marcadores de docs/presentacion/img/curvas.png
  (precisión de un píxel, ~0,0006 de RMSE).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "docs" / "presentacion" / "datos" / "pruebas.json"
SALIDA = RAIZ / "docs" / "poster" / "img"

NOCHE = "#0B0F1A"
NARANJA = "#E0611F"
GRIS = "#8E96AA"
GRIS_OSC = "#5D6275"
VERDE = "#2F7A5B"
MM = 1 / 25.4

PANELES = [
    ("perfil", "rodilla", "Flexión de rodilla (perfil)", "grados",
     ("Sin flexionar las piernas",), (100, 140)),
    ("atras", "codo-cuerpo", "Codo cerca del cuerpo (atrás)", "grados",
     ("Abrir mucho el codo",), (-5, 10)),
    ("perfil", "llegada-coordinada", "Piernas y suelta (perfil)", "ms",
     ("Soltar antes de terminar de subir", "Soltar después de subir el cuerpo"),
     (-100, 100)),
]


def estilo():
    plt.rcParams.update({
        "font.family": "Segoe UI", "font.size": 15, "axes.titlesize": 17,
        "axes.titleweight": "bold", "axes.labelsize": 15, "axes.edgecolor": GRIS_OSC,
        "axes.labelcolor": NOCHE, "text.color": NOCHE, "xtick.color": NOCHE,
        "ytick.color": NOCHE, "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": 1.2,
    })


def valor(tiro, vista, clave):
    for fila in tiro["resultados"].get(vista, []):
        if fila["clave"] == clave and fila.get("valor") is not None:
            return fila["valor"]
    return None


def tres_chequeos():
    tiros = json.loads(DATOS.read_text(encoding="utf-8"))["tiros"]
    fig, ejes = plt.subplots(1, 3, figsize=(272 * MM, 90 * MM), layout="constrained")
    for eje, (vista, clave, titulo, unidad, consignas, rango) in zip(ejes, PANELES):
        grupos = [("Tiro normal", "o", GRIS_OSC)]
        grupos += [(c, "o^"[i], NARANJA) for i, c in enumerate(consignas)]
        eje.axhspan(*rango, color=VERDE, alpha=0.14, lw=0)
        for x, (consigna, marca, color) in enumerate(grupos):
            ys = [valor(t, vista, clave) for t in tiros if t["consigna"] == consigna]
            ys = [y for y in ys if y is not None]
            xs = [x + (j % 7 - 3) * 0.06 for j in range(len(ys))]
            eje.scatter(xs, ys, s=70, marker=marca, facecolors="none",
                        edgecolors=color, linewidths=2)
        nombres = ["Normales"] + (["Pedido"] if len(consignas) == 1 else ["Antes", "Después"])
        eje.set_xticks(range(len(grupos)), nombres)
        eje.set_xlim(-0.6, len(grupos) - 0.4)
        eje.set_title(titulo, loc="left", fontsize=15.5)
        eje.set_ylabel(unidad)
    fig.savefig(SALIDA / "tres_chequeos.png", dpi=300, facecolor="white")
    plt.close(fig)


def motionbert():
    fig, (a, b) = plt.subplots(1, 2, figsize=(262 * MM, 96 * MM), layout="constrained",
                               gridspec_kw={"width_ratios": [1, 1.05]})
    vistas = ("Perfil", "Atrás")
    original, ajustado = (8.9, 13.6), (6.9, 8.1)
    for i, (vals, color, nombre) in enumerate(((original, GRIS, "Original"),
                                               (ajustado, NOCHE, "Ajustado"))):
        barras = a.bar([x + (i - .5) * .38 for x in range(2)], vals, width=.36,
                       color=color, label=nombre)
        a.bar_label(barras, labels=[f"{v:.1f}".replace(".", ",") for v in vals],
                    padding=3, fontsize=15)
    a.set_xticks(range(2), vistas)
    a.set_ylim(0, 16.5)
    a.set_yticks([])
    a.spines["left"].set_visible(False)
    a.set_title("Error 3D por articulación (cm)\n↓ el ajuste mide mejor", loc="left")
    a.legend(frameon=False, loc="upper left", fontsize=14)

    metodos = ("2D directo", "MotionBERT\noriginal", "MotionBERT\najustado")
    vals = (107, 183, 197)
    barras = b.bar(range(3), vals, width=.62, color=(VERDE, GRIS, NOCHE))
    b.bar_label(barras, padding=3, fontsize=16, fontweight="bold")
    b.set_xticks(range(3), metodos)
    b.set_ylim(0, 230)
    b.set_yticks([])
    b.spines["left"].set_visible(False)
    b.set_title("Veredictos distintos de la referencia\n(de 2840) ↑ pero aconseja peor", loc="left")
    fig.savefig(SALIDA / "motionbert.png", dpi=300, facecolor="white")
    plt.close(fig)


ENTRENA = (0.5217, 0.5177, 0.5040, 0.4874, 0.5114, 0.4869, 0.4909, 0.5086, 0.5126,
           0.4971, 0.4897, 0.4474)
VALIDA = (0.6686, 0.6691, 0.6703, 0.6691, 0.6674, 0.6680, 0.6651, 0.6594, 0.6657,
          0.6620, 0.6154, 0.6440)


def curva_relleno():
    fig, eje = plt.subplots(figsize=(150 * MM, 100 * MM), layout="constrained")
    epocas = range(1, 13)
    eje.plot(epocas, VALIDA, "-o", color=NARANJA, lw=2.5, ms=7, label="Validación (otro tirador)")
    eje.plot(epocas, ENTRENA, "-o", color=GRIS_OSC, lw=2.5, ms=7, label="Entrenamiento")
    eje.set_xticks([1, 3, 5, 7, 9, 11])
    eje.set_ylim(0.42, 0.70)
    eje.yaxis.set_major_formatter(lambda v, _: f"{v:.2f}".replace(".", ","))
    eje.set_xlabel("Época")
    eje.set_ylabel("RMSE (% nariz–tobillos)")
    eje.set_title("Puntos ocultos", loc="left")
    eje.legend(frameon=False, loc="center right", fontsize=13.5)
    eje.grid(axis="y", color="#E4E6EC")
    fig.savefig(SALIDA / "curva_relleno.png", dpi=300, facecolor="white")
    plt.close(fig)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    estilo()
    tres_chequeos()
    motionbert()
    curva_relleno()


if __name__ == "__main__":
    main()
