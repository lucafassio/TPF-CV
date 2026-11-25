# Demo de flexión de rodilla con una cámara

El comando recibe un video con un solo tiro libre, la mano de tiro y el segundo en que se suelta la pelota. Guarda un PNG del cuadro de máxima flexión con la cadera, la rodilla y el tobillo unidos. En la terminal muestra la devolución, el ángulo, el cuadro y el tiempo total.

## Correr el demo

1. Instalá los paquetes con `python -m pip install -r docs/piloto/requirements.txt`.
2. Elegí un recorte de perfil del lado de la mano de tiro. Incluí toda la carga, con alrededor de dos segundos antes de la suelta. Dejá a la vista la muñeca y la pierna de ese lado, con el tirador como la persona más grande en cuadro. Anotá en segundos cuándo se separa la pelota de la mano, contando desde el inicio del recorte.
3. Desde la raíz del repo, ejecutá el comando y abrí la imagen indicada en `--salida`.

```sh
python scripts/demo_rodilla.py data/demo-rodilla/clips/normal.mp4 --suelta 1.9 --mano derecha --vista perfil --salida data/demo-rodilla/normal.png
```

La primera corrida descarga los pesos ONNX de YOLOX y RTMW en `data/modelos/` y comprueba sus hashes. Si ya están descargados, pasá `--modelos RUTA` a la carpeta que contiene `yolox/end2end.onnx` y `rtmw/end2end.onnx`. El análisis vuelve a inferir la pose a partir del video en cada corrida. Se ejecuta en CPU con seis hilos por defecto. Para un tirador zurdo filmado desde su izquierda, usá `--mano izquierda`. La persona que corre el demo verifica el encuadre. Para otro ángulo o lado, `--vista otra` genera una imagen con «sin veredicto».

## Cómo se decide la devolución

YOLOX localiza al tirador y RTMW estima su pose a unos 15 cuadros por segundo. La subida de la muñeca aproxima el inicio del empuje, como en la prueba exploratoria. La flexión se mide en el cuadro con el menor ángulo cadera–rodilla–tobillo, entre medio segundo antes de ese inicio y la suelta marcada.

El [catálogo](../tecnica-objetivo/tabla.md) define un rango de 100° a 140° inclusive. Por encima, el demo devuelve «flexiona poco». Por debajo, «baja mucho». Devuelve «sin veredicto» si falta cubrir la fase de carga, si no puede ubicar el inicio del empuje o si algún cuadro muestreado del tramo de medición tiene un punto fuera de imagen o con confianza inferior a 0,5. Si el mínimo queda a 5° o menos de un límite y los cuadros a hasta 0,10 s del mínimo cruzan ese límite, muestra el cuadro y el ángulo con «sin veredicto». Los 5° y los 0,10 s son parámetros iniciales del demo.

## Reproducir las pruebas

Usar los videos originales de perfil del [registro de la sesión](../grabacion/README.md). Con FFmpeg disponible, recortar con los siguientes comandos desde la raíz del repo. Crear primero la carpeta `data/demo-rodilla/clips/` y poner los dos originales en `data/grabacion/clips/`.

```sh
ffmpeg -ss 8 -i data/grabacion/clips/20261124_135939.mp4 -t 2.5 -an -c:v libx264 -preset fast -crf 16 data/demo-rodilla/clips/normal.mp4
ffmpeg -ss 24.5 -i data/grabacion/clips/20261124_141503.mp4 -t 2.5 -an -c:v libx264 -preset fast -crf 16 data/demo-rodilla/clips/flexiona-poco.mp4
ffmpeg -ss 3 -i data/grabacion/clips/20261124_141503.mp4 -t 2.5 -an -c:v libx264 -preset fast -crf 16 data/demo-rodilla/clips/limite.mp4
```

En los tres recortes, usá `--suelta 1.9 --mano derecha --vista perfil` y un PNG de salida distinto por caso.

| Tiro | Consigna | Cuadro desde cero | Tiempo en el recorte | Ángulo | Devolución | Tiempo total |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| T2-02 | Normal | 100 | 1,667 s | 118,6° | Dentro del rango | 31,85 s |
| T5-04 | Flexionar poco | 44 | 0,733 s | 156,2° | Flexiona poco | 31,38 s |
| T5-01 | Flexionar poco | 32 | 0,533 s | 136,9° | Sin veredicto por cruce del límite | 30,01 s |

Se procesaron los recortes de 1080 × 1920 a 60 fps en Windows con un Intel Core i7-13700H, seis hilos en ONNX Runtime 1.23.2, rtmlib 0.0.16 y OpenCV 5.0.0. Cada tiempo corresponde a un proceso nuevo e incluye verificar y cargar los pesos locales, leer el clip, inferir la pose y guardar el PNG. La descarga inicial de pesos queda fuera de estos tiempos.
