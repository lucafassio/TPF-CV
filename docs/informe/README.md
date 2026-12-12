# Fuente editable del informe

Descargá esta carpeta conservando `fig/`, o cloná el repositorio. El archivo principal es `informe.tex`; `catalogo.tex` contiene la tabla de 19 chequeos y `fallos.tex` define el panel cualitativo.

Con una distribución LaTeX que incluya IEEEtran, Babel para español, AMS, graphics, booktabs, array, multirow, TikZ y hyperref, ejecutá dos veces en la carpeta extraída:

```text
pdflatex -interaction=nonstopmode -halt-on-error informe.tex
```

En Overleaf, subí esta carpeta como ZIP, seleccioná `informe.tex` como documento principal y elegí pdfLaTeX. La fuente incluye las figuras necesarias, las referencias y el formato A4.
