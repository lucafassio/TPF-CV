# Póster A0

El archivo fuente es [`fuente/index.html`](fuente/index.html). Imprimir con Chrome, sin encabezados ni pies del navegador, sin márgenes y con el tamaño A0 vertical indicado por `@page`. El PDF de entrega está en esta carpeta.

La cronofoto de T2-01 corresponde a la corrida histórica guardada en `fuente/img/cronofoto.json`. La captura de T5-04 proviene de la reevaluación del visualizador en «Pruebas». Se seleccionó el tiro T5-04 y se llevó el reproductor a 2,55 s. Tanto la imagen como el valor de rodilla de 155,7° corresponden a esa ejecución. La figura del informe recorta el video lateral y el panel de resultados de esa misma captura.

El recuadro de T6-02 comparte el origen temporal de la suelta de RF-DETR del ensayo de perfil fijado, cuadro 626 del original. La franja verde indica ±100 ms. Pelvis muestra el cambio de altura respecto de la suelta, en porcentaje del largo proyectado nariz–tobillos (`L`). Los marcadores indican el pico de rodilla a +33,3 ms y el fin de subida de pelvis a −266,7 ms.

Para regenerar el SVG desde las series reducidas que acompañan el póster:

```text
python docs/poster/fuente/graficar_pelvis.py
```

Para volver a extraer las series, pasar `--adquisicion RUTA/T6-02.json` a ese script. El archivo de entrada se obtiene con el [protocolo de llegada automática](../piloto/llegada-automatica/README.md). El script toma la evaluación central de RF-DETR, comprueba sus instantes contra `por-tiro.csv` y deja en el repositorio solo ángulos, alturas relativas y tiempos de ese tiro.
