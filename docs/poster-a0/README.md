# Póster A0 · versión rediseñada

- `index.html`: fuente editable. Lienzo de 1180 × 1668 px CSS (1 px = 0,713 mm) que se imprime en A0 vertical (841 × 1189 mm) con `zoom: 2.69368`.
- `poster.pdf`: listo para imprimir, una página A0 sin márgenes.
- `vista-previa.png`: el PDF rasterizado a 60 dpi.
- `img/`: fotos, captura del demo, QR y datos de los gráficos.

La versión anterior queda intacta en `docs/poster/`.

## Exportar

Con Chrome instalado, desde la raíz del repo:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --no-pdf-header-footer --virtual-time-budget=4000 --print-to-pdf="docs\poster-a0\poster.pdf" "file:///$((Resolve-Path docs\poster-a0\index.html) -replace '\\','/')"
```

Para la vista previa: `python -c "import fitz; fitz.open('docs/poster-a0/poster.pdf')[0].get_pixmap(dpi=60).save('docs/poster-a0/vista-previa.png')"`.

Tipografías: Bahnschrift (títulos y números) y Segoe UI (texto), las dos vienen con Windows. En otro sistema el HTML cae a Arial Narrow y Arial; el PDF ya las trae embebidas.

## Secuencia del encabezado

`python scripts/poster_cronofoto.py` toma el tiro T2-01 de perfil: la pose RTMW que guardó el demo (`data/app/pruebas/T2-01-perfil.json`) y el video original 1080 × 1920 (`data/grabacion/clips/`). Recorta la misma ventana en cinco instantes, baja la saturación del fondo, deja la pelota en color con una máscara de tono y guarda `img/fase*.jpg` y `img/cronofoto.js`. El esqueleto, la estela de la muñeca y los arcos se dibujan como vector en el HTML. Los valores marcados (rodilla 130,7°, codo en el armado 71,6°, codo estirado 175,9°) son los que devolvió el demo para ese tiro. La pelota en color es un recurso gráfico, no la detección.

## De dónde sale cada número

Todos salen del informe final (`docs/informe/informe.tex`) salvo donde se indica.

| Bloque | Fuente |
| --- | --- |
| Hipótesis, datos, pipeline | Resumen y secciones 3 y 4 del informe |
| Prueba en cancha (puntos por tiro) | Mismos datos que la figura `tres_chequeos` del póster anterior; totales en la tabla de confusión del informe |
| Suelta: 12/33 y 32/33, 14 de 18 | Sección "Suelta automática" del informe |
| Cuadros 135 y 139 de T5-08 | Póster anterior (detección de RF-DETR) |
| Coordinación: curvas y métodos | Curvas del póster anterior (`img/curvas_coord.js`); tabla de llegada coordinada del informe |
| MotionBERT | Tabla de MotionBERT del informe |
| Relleno | Tabla de relleno del informe (cuerpo; la muñeca da el mismo orden) |
| Consistencia | `docs/piloto/consistencia-tirador/catalogo.md` (rama de avisos de suelta) |
| Demo T5-04 | `docs/presentacion/img/demo-t504.jpg` |
