# Demo de flexión de rodilla con una cámara

El comando recibe un video con un solo tiro libre, la mano de tiro y el segundo en que se suelta la pelota. Guarda un PNG del cuadro de máxima flexión con la cadera, la rodilla y el tobillo unidos. En la terminal muestra la devolución, el ángulo, el cuadro y el tiempo total.

## Varias devoluciones después de un tiro

Poné una cámara fija de perfil del lado de la mano de tiro, con cuerpo y muñeca visibles. El clip tiene que incluir alrededor de dos segundos antes de la suelta y al menos 0,2 s después. Marcá en segundos la liberación de la pelota y ejecutá el análisis del clip.

```sh
python scripts/demo_perfil.py videos/tiro-perfil.mp4 --suelta 1.9 --mano izquierda --salida data/demo-perfil/resultado.png
```

El mismo análisis devuelve rodilla, muñeca en la carga, codo en el armado, codo estirado, hombro al arrancar y altura del brazo al terminar. Muestra un renglón por chequeo en el PNG y en la terminal. Para medir solo los dos últimos, agregá `--chequeos hombro-90 brazo-final`. Las otras opciones son `rodilla`, `muneca`, `codo-armado` y `codo-estirado`. Se puede usar `--modelos` y `--dispositivo cuda` con la misma instalación que el demo de abajo.

Los dos chequeos de codo reutilizan los eventos, ángulos y rangos del piloto de una cámara. Si el video termina antes de cubrir el seguimiento o falta visibilidad para estimar un ángulo, el chequeo correspondiente indica «Sin veredicto». Los avisos de codo siguen en evaluación sobre tiros reales.

### Pruebas de las cuatro devoluciones de perfil

| Caso | Rodilla | Muñeca en la carga | Codo en el armado | Codo estirado |
| --- | --- | --- | --- | --- |
| T2-02 de cancha, normal | 118,6°, en rango | Sin veredicto por visibilidad | 67,5°, en rango | 166,3°, en rango |
| T5-04 de cancha, poca flexión | 156,2°, flexiona poco | Fuera de la selección | 72,0°, en rango | 166,9°, en rango |
| Toma complementaria, tiro 1 habitual | Sin veredicto para el inicio del empuje | 30,6°, en rango | 54,3°, codo muy cerrado | 160,4°, en rango |
| Toma complementaria, tiro 2 con muñeca abierta | 172,2°, flexiona poco | −19,2°, cargar más la muñeca | 49,4°, codo muy cerrado | 167,1°, en rango |

Para los dos casos de cancha se usaron los recortes de abajo con `--suelta 1.9 --mano derecha`. En T5-04 se seleccionaron rodilla y codos. También se probó un recorte que termina sin completar el seguimiento y produjo «Sin veredicto» para codo estirado. El 54,3° del tiro habitual queda muy cerca del mínimo de 55° y los dos tiros de la toma complementaria se hicieron con consignas de muñeca. Los avisos de codo de esa toma quedan como lecturas exploratorias.

### Hombro y altura del brazo

Los dos chequeos nuevos reutilizan la pose corporal y los ángulos del [catálogo](../tecnica-objetivo/tabla.md). El PNG muestra el cuadro de suelta como referencia del tiro.

- `hombro-90` mide la apertura de la axila entre el brazo de tiro y el eje del tronco, con 80° a 100° inclusive. Busca una sola apertura clara del codo después de que empieza a subir la muñeca. El cuadro medido es el primero de esa apertura. Se pide una apertura de al menos 15° a partir de un 30 % de la velocidad máxima registrada. Si hay dos aperturas posibles, el movimiento ya venía desde el borde de la búsqueda o faltan puntos para medir, devuelve «Sin veredicto».
- `brazo-final` mide la inclinación de hombro a muñeca en el cuadro de mayor extensión del codo entre la suelta y los 200 ms siguientes. El rango inicial va de 45° a 60° inclusive y requiere una cámara nivelada. Si falta cubrir la ventana o algún cuadro muestreado no permite leer hombro, codo o muñeca, devuelve «Sin veredicto».

### Comparación visual en cancha

Se revisaron cuatro tiros de la [sesión exploratoria](../grabacion/README.md). En los originales de perfil se ubicaron la primera apertura clara del codo y un cuadro con el codo cerca de su máxima extensión. Los ángulos visuales se estimaron con los puntos visibles en esos cuadros. Los números son índices desde cero en los videos originales, grabados a unos 60 fps. El demo leyó pose a unos 15 fps.

| Tiro | Suelta usada (s) | Hombro visual | Hombro del demo | Brazo final visual | Brazo final del demo |
| --- | ---: | --- | --- | --- | --- |
| T1-01, izquierda | 6,198678 | 367 · 130–140° | 364 · 119,5° | 374 · 60–65° | 376 · 58,8° |
| T2-02, derecha | 9,981078 | 594 · cerca de 100° | 592 · 96,7° | 600 · 43–47° | 600 · 47,1° |
| T3-02, derecha | 9,381144 | 558 · cerca de 110° | 556 · 101,5° | 565 · 49–54° | 572 · 52,8° |
| T5-01, derecha | 4,799222 | 282 · 100–110° | 280 · 102,6° | 289 · 52–57° | 292 · 57,7° |

En los cuatro tiros, el cuadro de hombro del demo quedó de dos a tres cuadros de video antes de la lectura visual. En T3-02 el brazo ya se veía casi extendido en el cuadro 565 y siguió así hasta el 572, que fue el máximo entre los cuadros muestreados.

**Altura cerca de los límites.** Alrededor de 45°, T2-02 coincide en el cuadro elegido y la lectura visual cruza el límite inferior. Alrededor de 60°, T1-01 muestra el brazo algo más alto en la lectura visual que en el demo. En T5-01, la lectura visual y la del demo se mantienen dentro del rango, con el demo más cerca de 60°. La comparación es exploratoria y el resultado cerca de los límites queda sensible al cuadro elegido y a dónde se ubican el hombro y la muñeca.

## Correr el demo

1. Instalá los paquetes con `python -m pip install -r docs/piloto/requirements.txt`.
2. Elegí un recorte de perfil del lado de la mano de tiro. Incluí toda la carga, con alrededor de dos segundos antes de la suelta. Dejá a la vista la muñeca y la pierna de ese lado, con el tirador como la persona más grande en cuadro. Anotá en segundos cuándo se separa la pelota de la mano, contando desde el inicio del recorte.
3. Desde la raíz del repo, ejecutá el comando y abrí la imagen indicada en `--salida`.

```sh
python scripts/demo_rodilla.py data/demo-rodilla/clips/normal.mp4 --suelta 1.9 --mano derecha --vista perfil --salida data/demo-rodilla/normal.png
```

La primera corrida descarga los pesos ONNX de YOLOX y RTMW en `data/modelos/` y comprueba sus hashes. Si ya están descargados, pasá `--modelos RUTA` a la carpeta que contiene `yolox/end2end.onnx` y `rtmw/end2end.onnx`. El análisis vuelve a inferir la pose a partir del video en cada corrida. Se ejecuta en CPU con seis hilos por defecto. Agregá `--tiempos` para medir cada etapa. Para un tirador zurdo filmado desde su izquierda, usá `--mano izquierda`. La persona que corre el demo verifica el encuadre. Para otro ángulo o lado, `--vista otra` genera una imagen con «sin veredicto».

## Aviso de muñeca en la carga

Agregá `--mano-firme` para medir la muñeca. Usá un video de perfil sin reflejar, filmado del lado de la mano de tiro, con el codo, la muñeca y la base del dedo medio visibles. El comando también acepta el video de la tanda completa si indicás el segundo de suelta del tiro a evaluar.

```sh
python scripts/demo_rodilla.py videos/tiro-perfil.mp4 --suelta 1.9 --mano izquierda --vista perfil --mano-firme --salida data/demo-mano/carga.png
```

El PNG ilumina el codo, la muñeca y la base del dedo medio en el cuadro medido. Con una carga abierta, también muestra «Cargá un poco más la muñeca antes de soltar». Si faltan cuadros claros o la medida queda cerca del límite, muestra «Sin veredicto». La primera ejecución de este modo verifica los pesos `rtmpose_hand/end2end.onnx` además de los otros dos modelos.

El criterio inicial usa los cuadros entre 550 y 250 ms antes de la suelta marcada. El ángulo mide cuánto se desvía la palma de la alineación con el antebrazo, con signo positivo hacia la carga. Una mediana de hasta 12° produce el aviso y una de 20° o más indica carga dentro del criterio. Se necesita al menos un 75 % de cuadros con lectura y 100 ms consecutivos del mismo lado del umbral. Estos parámetros vienen de la tanda de perfil de un tirador y describen la postura de carga. Detectar el momento en que la muñeca se abre después de esa postura requiere medir otro evento.

## Correr en una GPU NVIDIA

En Windows, partí de un entorno virtual con las dependencias del piloto y el controlador de NVIDIA instalado. En ese entorno, reemplazá ONNX Runtime por la edición GPU e instalá PyTorch con CUDA 12.8 para proporcionar las bibliotecas de CUDA y cuDNN.

```powershell
python -m pip uninstall -y onnxruntime
python -m pip install onnxruntime-gpu==1.23.2
python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.9.1+cu128
python scripts/demo_rodilla.py data/demo-rodilla/clips/normal.mp4 --suelta 1.9 --mano derecha --vista perfil --salida data/demo-rodilla/normal-cuda.png --dispositivo cuda --tiempos
```

El comando verifica que YOLOX y RTMW hayan iniciado con el proveedor CUDA. En el mismo entorno, `--dispositivo cpu` permite repetir la medición en CPU.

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

## Tiempo de análisis

Repetimos cada recorte tres veces por dispositivo, en procesos nuevos y con los mismos pesos ya descargados. Usamos Windows, un Intel Core i7-13700H con seis hilos, una GeForce RTX 4060 Laptop de 8 GB con controlador 592.82, ONNX Runtime GPU 1.23.2, bibliotecas de PyTorch 2.9.1 con CUDA 12.8, rtmlib 0.0.16 y OpenCV 5.0.0. Ambos dispositivos usaron los mismos 26 cuadros por recorte, muestreados a 15 fps cerca de la suelta. Se usó la misma ejecución documentada arriba con `--tiempos` y `--dispositivo cpu` o `--dispositivo cuda`.

| Recorte | Cuadro | Ángulo mostrado | Devolución | Mediana CPU | Mediana CUDA |
| --- | ---: | ---: | --- | ---: | ---: |
| Normal | 100 | 118,6° | Dentro del rango | 11,24 s | 4,23 s |
| Poca flexión | 44 | 156,2° | Flexiona poco | 12,59 s | 3,40 s |
| Al límite | 32 | 136,9° | Sin veredicto por cruce del límite | 11,91 s | 3,25 s |

Las 18 corridas dieron el mismo cuadro, ángulo mostrado y devolución por recorte. Los tres pares de PNG comparados con SHA-256 fueron idénticos entre CPU y CUDA. La mediana total bajó de 11,91 s a 3,40 s, unas 3,5 veces más rápido. Los tiempos individuales fueron de 10,90 a 17,00 s en CPU y de 3,17 a 4,64 s con CUDA.

| Etapa | Mediana CPU | Mediana CUDA |
| --- | ---: | ---: |
| Verificar pesos e iniciar modelos | 1,16 s | 0,96 s |
| Localizar al tirador con YOLOX | 7,78 s | 1,07 s |
| Estimar pose con RTMW | 1,95 s | 0,41 s |
| Leer el video, evaluar y dibujar | 1,02 s | 1,01 s |
| Codificar y guardar el PNG | 0,07 s | 0,07 s |

Las medianas por etapa se calculan por separado sobre las nueve corridas de cada dispositivo. El total empieza después de interpretar los argumentos y termina cuando se guarda el PNG. La lectura incluye el tiempo restante fuera de los modelos y del guardado, como la importación del módulo de inferencia. La descarga inicial queda fuera de la comparación.

En una prueba exploratoria en CPU, reutilizar la primera caja de YOLOX en los 26 cuadros tardó de 3,68 a 3,84 s. Conservó las tres devoluciones, con variaciones en los ángulos y un cambio de cuatro cuadros en la medición de poca flexión. El demo conserva la detección por cuadro muestreado y usa CUDA de forma opcional para acelerar los mismos modelos.
