"""Figura de los tres chequeos en los 61 tiros para el informe.

Lee docs/presentacion/datos/pruebas.json (corrida base) y escribe
docs/informe/fig/tres_chequeos.pdf.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "docs" / "presentacion" / "datos" / "pruebas.json"
SALIDA = RAIZ / "docs" / "informe" / "fig" / "tres_chequeos.pdf"

PANELES = [
    ("perfil", "rodilla", "Flexión de rodilla (perfil)", "grados",
     "Sin flexionar las piernas", (100, 140)),
    ("atras", "codo-cuerpo", "Codo cerca del cuerpo (atrás)", "grados",
     "Abrir mucho el codo", (-5, 10)),
    ("perfil", "llegada-coordinada", "Llegada coordinada (perfil)", "ms",
     ("Soltar antes de terminar de subir", "Soltar después de subir el cuerpo"),
     (-100, 100)),
]


def valor(tiro, vista, clave):
    for fila in tiro["resultados"].get(vista, []):
        if fila["clave"] == clave and fila.get("valor") is not None:
            return fila["valor"]
    return None


def main():
    tiros = json.loads(DATOS.read_text(encoding="utf-8"))["tiros"]
    plt.rcParams.update({"font.size": 8, "font.family": "serif"})
    fig, ejes = plt.subplots(1, 3, figsize=(7.1, 2.3))
    for eje, (vista, clave, titulo, unidad, consignas, rango) in zip(ejes, PANELES):
        if isinstance(consignas, str):
            consignas = (consignas,)
        grupos = [("Normales", "Tiro normal", "o", "#6b7280")]
        marcas = ["o", "^"]
        for i, c in enumerate(consignas):
            grupos.append((c, c, marcas[i], "#d9480f"))
        eje.axhspan(*rango, color="#2b8a3e", alpha=0.12, lw=0)
        for x, (etiqueta, consigna, marca, color) in enumerate(grupos):
            ys = [valor(t, vista, clave) for t in tiros if t["consigna"] == consigna]
            ys = [y for y in ys if y is not None]
            xs = [x + (j % 7 - 3) * 0.05 for j in range(len(ys))]
            eje.scatter(xs, ys, s=12, marker=marca, facecolors="none",
                        edgecolors=color, linewidths=0.9)
        eje.set_xticks(range(len(grupos)))
        nombres = ["Normales"] + ["Pedido" if len(consignas) == 1 else
                                  ("Antes" if "antes" in c else "Después")
                                  for c in consignas]
        eje.set_xticklabels(nombres)
        eje.set_xlim(-0.6, len(grupos) - 0.4)
        eje.set_title(titulo, fontsize=8)
        eje.set_ylabel(unidad)
        eje.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA)


if __name__ == "__main__":
    main()
