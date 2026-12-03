# Estabilidad y cobertura de tres avisos del demo

Se probaron los 61 tiros de la [sesión exploratoria](../../grabacion/README.md): 30 habituales y 31 con consignas, de tres tiradores en seis tandas. El experimento usa los 12 videos originales de perfil y de atrás. Cada tiro aporta dos chequeos desde perfil (flexión de rodilla y llegada coordinada) y uno desde atrás (codo cerca del cuerpo). Se incluyó toda la sesión para cubrir los tres tiradores, las consignas y los tiros cercanos a un límite sin seleccionar por el resultado. Solo P3 grabó las consignas específicas de codo abierto y suelta adelantada. Los códigos P1, P2 y P3 son los del registro.

## Cómo se hizo

- Se mantuvieron YOLOX, RTMW 2D, los filtros de visibilidad y las reglas del [demo](../demo-rodilla.md). La referencia es la ejecución con la marca central y la cadencia habitual de cada chequeo: 15 fps para rodilla y codo, y 30 fps para llegada. Las bandas del demo son 100°–140°, −5° a +10° y ±100 ms, respectivamente.
- Para cada tiro y chequeo se ejecutaron ambas cadencias con la marca central y con desplazamientos de −2, −1, +1 y +2 cuadros originales. Un cuadro dura alrededor de 16,7 ms. La grilla de 15 fps toma un cuadro de cada cuatro y la de 30 fps toma uno de cada dos. Para rodilla y codo la grilla parte del inicio del video. Para llegada parte de la marca de cada corrida, como en el demo, por lo que mover la marca también puede cambiar qué cuadros se analizan.
- Para ocho tiros de perfil se conservaron los [cuadros de suelta revisados previamente](../demo-rodilla.md#llegada-coordinada-y-altura-de-liberación). En los demás casos, el cuadro central se obtuvo redondeando el producto de los fps informados por el video y los segundos del [registro de tiros](../../grabacion/tiros.csv). La separación de la pelota y la mano en esas marcas aproximadas queda por verificar. Los desplazamientos miden sensibilidad alrededor de la marca disponible.
- Cada fila de [por-corrida.csv](por-corrida.csv) incluye la marca de suelta y el cuadro medido con índices desde cero, los tiempos informados por el video, el valor, el estado, el veredicto y el motivo de abstención. `cuadro_medido` puede quedar vacío si el evento no se pudo ubicar. Cuando el codo tiene un inicio interpolado, se registra también su tiempo y el cuadro original más cercano de los usados por el chequeo. `suelta_argumento_s` reproduce la entrada del demo y `suelta_video_s` conserva el tiempo leído del cuadro.

## Resultados

La cobertura es la proporción que da «En rango» o una corrección. «Cambia» incluye pasar entre en rango, corrección y abstención, o cambiar de corrección. Se distinguen las transiciones en las que ambas corridas dan veredicto para que las abstenciones no se confundan con cambios de corrección. Las comparaciones se hacen tiro a tiro dentro de cada chequeo.

| Chequeo | Tirador | Tiros | En rango base | Correcciones base | Abstenciones base | Con veredicto a 15 / 30 fps | Cambian de 15 a 30 fps | Cambian al mover la marca |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Flexión de rodilla | **Todos** | **61** | **32** | **22** | **7** | **54 / 51** | **3 (0)** | **0 (0)** |
| Flexión de rodilla | P1 | 10 | 10 | 0 | 0 | 10 / 10 | 0 (0) | 0 (0) |
| Flexión de rodilla | P2 | 20 | 15 | 5 | 0 | 20 / 20 | 0 (0) | 0 (0) |
| Flexión de rodilla | P3 | 31 | 7 | 17 | 7 | 24 / 21 | 3 (0) | 0 (0) |
| Llegada coordinada | **Todos** | **61** | **26** | **33** | **2** | **56 / 59** | **17 (12)** | **20 (15)** |
| Llegada coordinada | P1 | 10 | 6 | 4 | 0 | 10 / 10 | 1 (1) | 5 (4) |
| Llegada coordinada | P2 | 20 | 7 | 12 | 1 | 18 / 19 | 6 (5) | 8 (6) |
| Llegada coordinada | P3 | 31 | 13 | 17 | 1 | 28 / 30 | 10 (6) | 7 (5) |
| Codo cerca del cuerpo | **Todos** | **61** | **29** | **17** | **15** | **46 / 47** | **20 (1)** | **1 (0)** |
| Codo cerca del cuerpo | P1 | 10 | 4 | 4 | 2 | 8 / 10 | 2 (0) | 1 (0) |
| Codo cerca del cuerpo | P2 | 20 | 7 | 5 | 8 | 12 / 12 | 8 (0) | 0 (0) |
| Codo cerca del cuerpo | P3 | 31 | 18 | 8 | 5 | 26 / 25 | 10 (1) | 0 (0) |

Las comparaciones entre cadencias usan la marca central. La última columna cuenta tiros con al menos un cambio al mover la marca a la cadencia habitual del chequeo. Los números entre paréntesis cuentan los tiros que cambian con veredicto en ambas corridas.

- **Flexión de rodilla.** Los cuatro desplazamientos conservaron los resultados a ambas cadencias. Al subir a 30 fps, tres correcciones de P3 pasaron a abstención. En T3-10, T4-04 y T4-05 se mantuvo el ángulo medido, pero los cuadros adicionales alrededor del fondo mostraron lecturas a ambos lados de 100°.
- **Llegada coordinada.** A 30 fps, mover la marca cambió 6, 9, 13 y 9 resultados para −2, −1, +1 y +2 cuadros, respectivamente. La diferencia absoluta mediana entre cadencias fue de 33,3 ms y el percentil 90 fue de 100,0 ms en los 55 tiros con veredicto a ambas cadencias. T2-02 pasó de +99,98 ms a +133,3 ms al marcar un cuadro antes. En T2-04, la lectura de +100,00 ms cruzó el límite incluso al marcar un cuadro después (+100,01 ms), porque se eligió otro cuadro de máxima extensión. Los cinco tiros con consigna de suelta adelantada dieron corrección en la corrida base.
- **Codo cerca del cuerpo.** Al subir a 30 fps, diez tiros ganaron veredicto y nueve lo perdieron. Trece de las quince abstenciones de base se debieron a que los cuadros vecinos al inicio del empuje cruzaban un límite. T1-02 pasó de «Codo abierto» (12,4°) a abstención con +2 cuadros a 15 fps. T4-10 hizo esa misma transición al pasar de 15 a 30 fps con la marca central. Los cinco tiros con la consigna de codo abierto dieron ese aviso en la corrida base. En tiros habituales se dieron cuatro avisos de codo abierto, todos de P1, cuya precisión requiere revisar la referencia visual.

Los 1.830 resultados incluyen 183 filas de base. Se cotejaron doce de las filas de base con una ejecución directa del demo en cuatro tiros y coincidieron el estado, el valor y el motivo. Una nueva corrida de dos tiros reprodujo las 60 filas correspondientes.

## Precisión de los avisos

La ejecución base es una referencia de repetibilidad y las consignas registran el gesto intentado. Para estimar precisión se necesitan etiquetas independientes, disponibles en evaluaciones previas para subconjuntos de tiros. Este ensayo mide cobertura y cambios ante las perturbaciones.

## Reproducción

Instalá el [entorno del demo](../demo-rodilla.md) y usá los originales con los nombres de `tandas.csv`. `--modelos` apunta a la carpeta que contiene `yolox/end2end.onnx` y `rtmw/end2end.onnx`. El cargador del demo verifica los hashes. La corrida publicada usó Python 3.10, OpenCV 5.0.0, ONNX Runtime GPU 1.23.2 y una RTX 4060 Laptop. También se puede usar `--dispositivo cpu`.

```sh
python scripts/evaluar_estabilidad_demo.py --perfil data/grabacion/perfil --atras data/grabacion/trasera --modelos data/piloto/pose/modelos --salida docs/piloto/estabilidad-demo/por-corrida.csv --dispositivo cuda
```

Para probar la ejecución con menos videos, agregá `--tiros T1-01 T2-02 T4-01`. En el CSV, `es_base=1` identifica las 183 filas de referencia. Para replicar la comparación de cadencia, emparejá `fps_objetivo=15` y `fps_objetivo=30` con `desplazamiento_cuadros=0` por `tiro` y `chequeo`. Para medir el efecto de la marca, compará las cuatro perturbaciones con `desplazamiento_cuadros=0` a la misma cadencia.
