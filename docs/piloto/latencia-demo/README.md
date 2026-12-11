# Latencia del demo de tiro libre

Medimos desde el clic en «Analizar» hasta que el navegador muestra las correcciones en el [demo de referencia](https://github.com/lucafassio/TPF-CV/commit/58d4deebf1f044886e13e9d41ee0e5fb512c1994). Los clips ya estaban cargados cuando empezó el cronómetro. Se realiza una medición por cada primer análisis del proceso y dos más en el mismo proceso. Las cuatro configuraciones se ejecutaron en serie.

## Equipo y muestra

- Windows, Intel Core i7-13700H, RTX 4060 Laptop de 8 GB, controlador 610.91. La misma computadora se usó para CUDA y CPU, con seis hilos configurados en el analizador.
- Chrome 158.0.8127.108, Python 3.11, PyTorch 2.11.0 con CUDA 12.8, OpenCV 5.0.0, ONNX Runtime GPU 1.23.2, rtmlib 0.0.16, Ultralytics 8.4.191 e imageio-ffmpeg 0.8.2. Pesos locales y estimador de suelta habitual en ambos dispositivos.
- Dos tiros reales, T1-07 y T5-08, en el orden T1-07, T5-08, T1-07. Cada vista dura unos 3,25 s y tiene 195 cuadros a unos 60 fps, a 1080 × 1920. Una cámara usa el recorte rotulado `perfil`. Dos cámaras agregan `atras`. El demo clasificó la primera vista de T1-07 como frontal y la de T5-08 como perfil. Ambos tiros se analizaron con mano derecha.
- El tiempo de las etapas se midió en el servidor con un reloj monotónico. Con dos vistas se suman los tiempos de cada etapa. «Siguientes» es la mediana de dos corridas con clips distintos. El CSV permite comparar la primera y la tercera corrida, que usan el mismo tiro.

## Tiempos

| Equipo | Cámaras | Primer análisis (s) | Mediana siguientes (s) | Rango siguientes (s) |
| --- | ---: | ---: | ---: | ---: |
| RTX 4060 Laptop | 1 | 30,55 | 23,72 | 22,77–24,67 |
| RTX 4060 Laptop | 2 | 55,10 | 48,35 | 47,01–49,69 |
| CPU | 1 | 46,24 | 107,07 | 100,25–113,90 |
| CPU | 2 | 222,17 | 213,16 | 213,02–213,30 |

| Equipo | Cámaras | Análisis | Preparar video | Cargar modelos y abrir video | Escanear personas y pelota | Reconstruir y seguir al tirador | Ubicar y refinar la suelta | Clasificar vista | Reconstrucción final y chequeos |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RTX 4060 Laptop | 1 | Primero | 0,00 | 5,08 | 12,54 | 9,03 | 1,28 | 0,05 | 2,55 |
| RTX 4060 Laptop | 1 | Siguientes | 0,00 | 1,29 | 9,36 | 8,48 | 1,29 | 0,04 | 3,25 |
| RTX 4060 Laptop | 2 | Primero | 0,00 | 5,65 | 21,43 | 18,45 | 2,66 | 0,06 | 6,83 |
| RTX 4060 Laptop | 2 | Siguientes | 0,00 | 2,26 | 19,38 | 17,14 | 2,71 | 0,07 | 6,78 |
| CPU | 1 | Primero | 0,00 | 4,00 | 21,21 | 10,34 | 6,98 | 0,04 | 3,66 |
| CPU | 1 | Siguientes | 0,00 | 2,17 | 47,83 | 26,33 | 16,30 | 0,04 | 14,33 |
| CPU | 2 | Primero | 0,00 | 8,79 | 100,69 | 53,89 | 34,66 | 0,15 | 23,97 |
| CPU | 2 | Siguientes | 0,00 | 4,34 | 95,33 | 52,19 | 33,31 | 0,09 | 27,89 |

En la RTX, el escaneo de personas y pelota y la reconstrucción del tirador sumaron alrededor del 75 % del tiempo de los análisis siguientes, con una y dos cámaras. La diferencia entre el tiempo del navegador y el del servidor fue de hasta 71 ms. En CPU con una cámara, el primer análisis fue más rápido que los siguientes, incluso al repetir el mismo tiro. Con una sola primera corrida por configuración, esa diferencia describe esta serie y no estima el efecto de iniciar el proceso.

## Reproducción

Usá una copia de la revisión de referencia enlazada arriba. Prepará los cuatro recortes de la muestra de [validación del demo](../rfdetr-demo/README.md) con los nombres `T1-07-perfil.mp4`, `T1-07-atras.mp4`, `T5-08-perfil.mp4` y `T5-08-atras.mp4`. Descargá y verificá los pesos según la [guía del demo](../interfaz-demo.md). En PowerShell, desde la carpeta que contiene el ensayo:

```powershell
$env:LATENCIA_FUENTE = 'ruta\al\clon-de-referencia'
$env:LATENCIA_CLIPS = 'ruta\a\los\recortes'
$env:LATENCIA_MODELOS = 'ruta\a\los\pesos\locales'
$env:LATENCIA_CORRIDA = 'serie'
python medir.py cuda 1 59631
```

Abrí `http://127.0.0.1:59631/medir?camaras=1` en Chrome. La página carga los clips mediante el formulario del demo, pulsa «Analizar» y detiene el reloj cuando aparece el panel de correcciones. La instrumentación del servidor registra los límites de cada etapa de análisis. Repetí con un proceso nuevo para `cuda 2`, `cpu 1` y `cpu 2`. En cada caso, elegí el número de cámaras correspondiente en la URL. Ejecutá `python resumir.py` para unir los registros del navegador, las etapas y los resultados de los chequeos.

- [CSV por corrida y etapa](por-corrida.csv)
- [Salidas por chequeo, incluidos los casos sin confirmar](chequeos.json)
