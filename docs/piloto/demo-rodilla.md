# Demo de flexión de rodilla con una cámara

El comando recibe un video con un solo tiro libre, la mano de tiro y el segundo en que se suelta la pelota. Guarda un PNG del cuadro de máxima flexión con la cadera, la rodilla y el tobillo unidos. En la terminal muestra la devolución, el ángulo, el cuadro y el tiempo total.

## Varias devoluciones después de un tiro

Poné una cámara fija de perfil del lado de la mano de tiro, con cuerpo y muñeca visibles. El clip tiene que incluir alrededor de dos segundos antes de la suelta y 0,4 s después. Marcá en segundos la liberación de la pelota y ejecutá el análisis del clip.

```sh
python scripts/demo_perfil.py videos/tiro-perfil.mp4 --suelta 1.9 --mano izquierda --salida data/demo-perfil/resultado.png
```

El PNG y la terminal muestran los 19 chequeos del catálogo. Los que requieren otra vista aparecen como «Sin veredicto». Con `--chequeos` podés pedir solo las filas que quieras revisar. Se puede usar `--modelos` y `--dispositivo cuda` con la misma instalación que el demo de abajo.

«Mano firme» muestra, cuando alcanza la cobertura, un giro proyectado desde la carga como medición experimental. El modo específico de [muñeca en la carga](#aviso-de-muñeca-en-la-carga) conserva la prueba original de postura. Desde atrás, los chequeos de dedo medio y mano de apoyo requieren `ebard.pt` en `--modelos` y la instalación de `ultralytics` que figura en [las dependencias del baseline](../baselines/requirements.txt). Se puede descargar el peso con `python scripts/download_baseline_assets.py --out data/modelos`. Consultá los casos medidos y las condiciones de abstención en la [evaluación de mano y pies](cinco-chequeos/README.md).

Los dos chequeos de codo reutilizan los eventos, ángulos y rangos del piloto de una cámara. Si el video termina antes de cubrir el seguimiento o falta visibilidad para estimar un ángulo, el chequeo correspondiente indica «Sin veredicto». Los avisos de codo siguen en evaluación sobre tiros reales.

### Pruebas de las cuatro devoluciones de perfil

La columna de muñeca corresponde a la prueba original de postura de carga, anterior al informe de los 19 chequeos.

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

### Arranque coordinado

El informe completo incluye este chequeo experimental. El siguiente comando permite verlo por separado.

```sh
python scripts/demo_perfil.py data/grabacion/clips/20261124_135939.mp4 --suelta 9.964346 --mano derecha --chequeos arranque-coordinado --salida data/demo-perfil/T2-02-arranque.png
```

El demo muestra los milisegundos entre el primero y el último de los tres arranques. Informa cada instante en segundos desde el inicio del video para poder buscarlo en el original. El margen del [catálogo](../tecnica-objetivo/tabla.md) es de 200 ms inclusive y sigue en prueba.

El fondo de la carga se estima por la mayor flexión de la rodilla de tiro en los 1,15 s previos a la suelta. Se busca desde 0,6 s antes de ese fondo hasta el cuadro marcado de suelta. Se mide la apertura de rodilla, el ángulo entre el tronco y la línea de cadera a rodillas, y la elevación del segmento hombro–codo respecto de la horizontal de la cámara nivelada. Así, inclinar el tronco durante la carga por sí solo deja fija la elevación del brazo si el segmento mantiene su dirección. Se suaviza cada señal unos 100 ms y se retrocede desde su mayor velocidad de subida hasta el 20 % de ese pico. Ese cruce marca el arranque del brazo si después se eleva al menos 5°. En rodilla y tronco, la marca se ubica cuando el ángulo abre 5° respecto de su valor en el cruce, para registrar la primera apertura visible. El demo muestra «Sin veredicto» si falta un arranque claro o la ventana de búsqueda queda cortada.

Se mide a unos 30 cuadros por segundo. El demo comprueba la mitad de esa cadencia con los cuadros pares e impares de la misma secuencia de poses. Indica «Cambia con la cadencia» si en alguna de esas muestras cambia el orden, se cruza el margen, la diferencia en el desfase supera un intervalo de la muestra principal o falta un arranque. Los desfases medibles quedan como «Resultado de prueba» mientras se revisa el margen.

#### Comparación en cancha

Se revisaron los originales de perfil de la [sesión exploratoria](../grabacion/README.md) a unos 60 fps y se ubicaron tramos donde comienza cada movimiento. Son lecturas visuales aproximadas sobre el video. Los cuadros empiezan en cero y se muestran en orden rodilla, tronco, brazo. Cada cuadro del demo es el más cercano al instante interpolado. Se repitió el cálculo con las mismas poses y marcas de suelta para comparar el ángulo de axila del piloto y la elevación del brazo.

| Tiro | Suelta (cuadro) | Arranques visuales (cuadros) | Brazo con axila (cuadro) | Arranques del demo (cuadros) | Desfase a 30 fps (ms) | Desfase a 15 fps, dos muestras (ms) |
| --- | ---: | --- | ---: | --- | ---: | --- |
| T1-01, habitual | 371 | 350–356 / 347–353 / 347–350 | 344 | 356 / 350 / 347 | 139,7 | 167,8 / 172,2 |
| T1-04, habitual | 1752 | 1737–1743 / 1734–1743 / 1728–1731 | 1725 | 1742 / 1743 / 1728 | 239,5 | 272,7 / 263,3 |
| T2-02, habitual | 598 | 581–587 / 581–587 / 568–574 | 565 | 583 / 583 / 573 | 174,4 | 192,7 / 216,0 |
| T3-02, habitual | 562 | 547–553 / 541–547 / 532–538 | 525 | 548 / 543 / 532 | 272,0 | 287,3 / 289,1 |
| T5-10, pelota alta | 4313 | 4297–4303 / 4300–4306 / 4291–4297 | 4289 | 4303 / 4301 / 4292 | 181,4 | 215,9 / 206,8 |
| T6-06, suelta adelantada | 2332 | 2322–2328 / 2317–2323 / 2305–2311 | 2301 | 2325 / 2319 / 2310 | 247,8 | 255,6 / 260,9 |
| T6-07, suelta adelantada | 2900 | 2891–2897 / 2884–2891 / 2873–2879 | 2869 | 2892 / 2887 / 2878 | 225,2 | 261,0 / 238,4 |
| T6-08, suelta adelantada | 3410 | 3403–3409 / 3395–3401 / 3386–3392 | 3381 | 3403 / 3398 / 3389 | 239,0 | 254,3 / 257,9 |
| T6-09, suelta adelantada | 3927 | 3918–3924 / 3912–3918 / 3903–3909 | 3899 | 3920 / 3914 / 3906 | 237,3 | 255,3 / 253,9 |
| T6-10, suelta adelantada | 4479 | 4470–4476 / 4464–4470 / 4455–4461 | 4447 | 4472 / 4466 / 4455 | 288,4 | 290,5 / 290,6 |

El ángulo de axila tendía a subir durante la carga a medida que cambiaba la postura del tronco. En T3-02, medir la elevación del brazo movió el arranque del cuadro 525 al 532. Con el brazo ya ajustado, la marca de velocidad adelantaba la rodilla o el tronco entre 1 y 4 cuadros en parte de la muestra. En esos diez tiros que usamos para ajustar la regla, la coincidencia de los tres arranques a 30 fps pasó de 1 de 10 a 10 de 10 al usar la apertura de 5° para rodilla y tronco. En un control adicional sobre las poses archivadas de T1-02, los tres arranques también cayeron en sus tramos visuales.

Al bajar de 30 a 15 fps, T2-02 y T5-10 cruzaron los 200 ms en al menos una fase. En T1-01 se invirtió el orden de rodilla y tronco en una fase de 15 fps. A 10 fps se observaron más cruces, entre ellos T1-01. Los tramos visuales son aproximados y la comparación principal usa la misma muestra que motivó el ajuste.

Para calibrar el margen hacen falta ejemplos con el arranque de las tres partes marcado en más tiros, incluidos tiros con arranques deliberadamente separados. La consigna de la tanda 6 modifica el momento de la suelta. Los desfases de esos tiros se superponen con los de los tiros habituales y el demo mantiene la medición como resultado de prueba.

### Llegada coordinada y altura de liberación

Marcá el último contacto aparente entre la mano de tiro y la pelota. Incluí al menos 0,75 s antes y 0,4 s después de la suelta para cubrir toda la búsqueda de extensión.

```sh
python scripts/demo_perfil.py data/grabacion/clips/20261124_141752.mp4 --suelta 38.857525 --mano derecha --chequeos llegada-coordinada liberacion-frente --salida data/demo-perfil/T6-06.png
```

- **Llegada coordinada** muestra el tiempo desde la suelta hasta la máxima extensión de la rodilla de tiro. Un valor positivo indica que la rodilla terminó de extenderse después de soltar. El rango inicial es de −100 a +100 ms inclusive. Se lee la pierna a unos 30 cuadros por segundo, se suaviza el ángulo de cadera–rodilla–tobillo con tres cuadros y se elige el primer pico a no más de 3° del máximo después del fondo de la flexión. Si faltan puntos claros, se abre menos de 10° o el recorte termina durante la extensión, muestra «Sin veredicto».
- **Altura de liberación** compara la muñeca de tiro con la frente estimada en el cuadro exacto de la marca, el mismo que muestra el PNG. Según el [catálogo](../tecnica-objetivo/tabla.md), la frente se estima 4,6 % del largo nariz–punto medio de tobillos por encima del punto medio de los ojos. El porcentaje que informa el demo es la distancia vertical de la muñeca por encima o por debajo de esa frente, medida respecto al mismo largo. Si falta alguna referencia, el chequeo muestra «Sin veredicto».

#### Validación en cancha

Se revisaron cuadro a cuadro tres tiros habituales, uno de cada tirador, y los cinco tiros de la consigna «Soltar antes de terminar de subir». Los cuadros de suelta se marcaron en los originales de perfil de la [sesión exploratoria](../grabacion/README.md). La extensión visual se anotó como tramo porque la rodilla se mantiene casi recta durante varios cuadros. Los índices empiezan en cero.

| Tiro | Suelta (cuadro · s) | Rodilla casi extendida en video (cuadros) | Llegada del demo | Muñeca respecto de la frente |
| --- | --- | --- | --- | --- |
| T1-01, izquierda | 371 · 6,184620 | 374–380 | +100,0 ms, en rango | +12,6 %, por encima |
| T2-02, derecha | 598 · 9,964346 | 600–607 | +100,0 ms, en rango | +5,1 %, por encima |
| T3-02, derecha | 562 · 9,364471 | 564–570 | +66,6 ms, en rango | +9,5 %, por encima |
| T6-06, derecha | 2332 · 38,857525 | 2344–2352 | +333,3 ms, corregir | +7,4 %, por encima |
| T6-07, derecha | 2900 · 48,321966 | 2912–2920 | +299,9 ms, corregir | +5,1 %, por encima |
| T6-08, derecha | 3410 · 56,819966 | 3422–3430 | +299,9 ms, corregir | +3,9 %, por encima |
| T6-09, derecha | 3927 · 65,434606 | 3940–3948 | +333,3 ms, corregir | +4,0 %, por encima |
| T6-10, derecha | 4479 · 74,632443 | 4492–4500 | +333,3 ms, corregir | +8,2 %, por encima |

La rodilla siguió extendiéndose después de soltar en los cinco tiros de la consigna y el demo avisó en los cinco. Los tres tiros habituales quedaron en rango. T1-01 y T2-02 dieron algo menos de 100 ms antes de redondear y quedan como casos límite. Mover la marca un cuadro, unos 17 ms, puede cambiar esa devolución. El pico de pose quedó hacia el final del tramo visual en los tiros de la consigna. En esta muestra hubo cero falsos avisos confirmados.

En los ocho cuadros, la muñeca se veía por encima de la frente estimada. La muestra carece de tiros con la muñeca por debajo de esa referencia. Ese resultado y el caso de referencias ausentes se prueban con poses controladas.

También se probaron tres recortes de esos videos. Al cortar T6-06 unos 117 ms después de soltar, la llegada quedó «Sin veredicto» y la altura se pudo medir. Al recortar la frente y la muñeca en T2-02, la altura quedó «Sin veredicto» y la llegada subió de +100,0 a +133,3 ms. Ese aviso es dudoso porque el encuadre cambió la estimación en un tiro habitual al límite. Al recortar la rodilla y los tobillos de T2-02, ambos chequeos quedaron «Sin veredicto».

### Tronco, inclinación y pie adelantado

Usá un perfil fijo y nivelado, con la cabeza, los hombros, la cadera y ambos tobillos en cuadro. El demo lee la misma pose corporal a unos 30 cuadros por segundo para los tres chequeos. Usa la dirección de las orejas a la nariz para ubicar el aro en la imagen y la mano indicada para elegir el pie de tiro. Un valor positivo indica adelante, hacia el aro. El PNG conserva la foto de la suelta y cada devolución identifica el cuadro donde se pudo medir.

```sh
python scripts/demo_perfil.py data/grabacion/clips/20261124_135939.mp4 --mano derecha --suelta 9.964346 --chequeos tronco-quebrado cuerpo-inclinado pie-adelantado --salida data/demo-perfil/T2-02-postura.png
```

| Chequeo | Cuadro y medida | Rango del [catálogo](../tecnica-objetivo/tabla.md) |
| --- | --- | ---: |
| Quiebre del tronco | Máxima extensión de rodilla, la misma que usa llegada coordinada. Ángulo entre tobillos–cadera y cadera–hombros, con los puntos medios de cada par. | −5° a +5° |
| Inclinación del cuerpo | Mayor inclinación en valor absoluto entre el inicio del empuje estimado por la subida de la muñeca y la suelta. Conserva el signo del ángulo de tobillos–hombros respecto de la vertical. | −5° a +7,5° |
| Pie adelantado | Fondo de la carga, en la máxima flexión suavizada de la rodilla de tiro antes de soltar. Diferencia horizontal entre el tobillo de tiro y el otro, como porcentaje del largo de la nariz al punto medio de los tobillos. | +3,9 % a +6,6 % |

Si faltan puntos o el evento queda fuera del recorte, solo se omite el veredicto que depende de esa lectura. Si la pose de la cara no permite distinguir hacia dónde mira el tirador, los tres chequeos quedan sin signo y sin veredicto. Para el pie se usa un umbral provisional del 3,5 % del largo nariz–tobillos. Si la distancia entre los centros proyectados de los tobillos es igual o menor, la pose no alcanza para distinguir la separación con confianza. En un perfil cerrado, una zapatilla puede tapar parte del otro pie aunque el modelo dibuje dos tobillos.

#### Contrastación con la grabación

Se compararon los cuadros del demo con fotogramas vecinos de los originales de la [sesión exploratoria](../grabacion/README.md), a unos 60 cuadros por segundo. Los índices empiezan en cero. Se revisó el sentido del aro, el gesto en el cuadro elegido y el orden de magnitud visible. Los puntos medios estimados a ojo tienen más incertidumbre cuando una articulación queda detrás de la otra.

| Tiro | Suelta usada (s) | Quiebre del tronco | Inclinación del cuerpo | Pie adelantado |
| --- | ---: | --- | --- | --- |
| T1-01, aro a la izquierda | 6,184620 | 377 · −2,0° | 345 · +7,0° | 349 · sin veredicto por superposición |
| T1-04, aro a la izquierda | 29,206075 | 1760 · −1,3° | 1752 · +6,7° | 1736 · +7,4 % |
| T2-02, aro a la derecha | 9,964346 | 604 · +3,3° | 592 · +4,8° | 580 · +5,4 % |
| T3-02, aro a la derecha | 9,364471 | 566 · −1,3° | 534 · +2,8° | 542 · +8,3 % |

En T1-01, la línea de tobillos a hombros se inclina hacia el aro alrededor de 7° a 9° en el cuadro 345. Cerca del 377, el tronco y las piernas se ven casi en línea. En el fondo de la carga, un tobillo queda parcialmente detrás del otro pie y el modelo apenas separa los dos centros en la imagen (3,1 % del largo). En T1-04, ambos tobillos se distinguen en el fondo y el de tiro está por delante hacia la izquierda. La separación horizontal visible ronda 7 % a 10 %. En T2-02, el tobillo de tiro está por delante hacia la derecha (aproximadamente 5 % a 6 % en el cuadro 580), el cuerpo se inclina unos 4° a 6° hacia el aro en el 592 y el tronco se ve casi alineado con la pierna extendida alrededor del 604. El signo de un quiebre de pocos grados es difícil de confirmar a ojo. Se comprobó también por reflexión horizontal de la misma pose, con ambas manos de tiro.

En T6-06, al cortar el video alrededor de 117 ms después de soltar, el quiebre quedó «Sin veredicto» y se mantuvieron las dos lecturas previas a la suelta. En un recorte de T2-02 sin tobillos no se emitió veredicto de postura.

### Codo cerca del cuerpo desde atrás

Usá una cámara fija directamente detrás del tirador, con el video sin espejar. Dejá visibles el torso y el brazo de tiro durante al menos 1,15 s antes de soltar. Marcá la suelta en segundos desde el inicio del archivo. El comando toma tanto recortes como videos de una tanda completa. Para ver solo el codo, agregá `--chequeos codo-cuerpo`.

```sh
python scripts/demo_perfil.py data/grabacion/clips/IMG_2962.MOV --vista atras --mano derecha --suelta 2.6 --salida data/demo-atras/T4-01.png
```

El PNG muestra el cuadro de suelta. La terminal y el PNG muestran el ángulo firmado del segmento hombro–codo respecto del eje del torso en el inicio estimado del empuje. El [catálogo](../tecnica-objetivo/tabla.md) fija el rango de −5° a +10° inclusive. Por encima aparece «Codo abierto» y por debajo, «Codo muy adentro».

El demo usa la subida del codo desde atrás para aproximar el inicio concéntrico. En esta vista la muñeca suele quedar tapada antes del empuje. Busca el arranque de la subida más rápida en los 1,15 s previos a la suelta, con un desplazamiento de al menos un cuarto de la longitud visible del torso. Se pueden interpolar hasta dos cuadros interiores para ubicar el inicio. El ángulo se toma del cuadro real más cercano. Ambos cuadros que encierran el inicio tienen que dar la misma devolución y permitir medir el brazo. Para detectar un brazo apenas visible, se pide que su longitud proyectada alcance el 40 % del percentil 90 de las longitudes visibles de esa ventana, normalizadas por el torso. Se descarta el punto del codo si la detección del tirador queda a menos del 1 % del ancho del cuadro del borde del lado de tiro. Si hay dos subidas comparables, se cruza un límite o faltan puntos claros, el demo muestra «Sin veredicto» con el motivo.

#### Prueba con los videos de cancha

Se corrió el demo en CPU con YOLOX y RTMW 2D sobre los originales traseros de las tandas 3 y 4, con la mano derecha y las marcas de [tiros.csv](../grabacion/tiros.csv). El [inicio registrado en el piloto](monocular-exploratoria/por_tiro.csv) viene de la subida de la muñeca en la vista de perfil, trasladada a la trasera por la diferencia entre las marcas de suelta. La diferencia absoluta con el inicio del demo tuvo una mediana de 23 ms y un máximo de 53 ms. La prueba compara ambas aproximaciones sobre tomas de un solo tirador.

| Tiro | Suelta (s) | Inicio del registro (s) | Inicio desde atrás (s) | Resultado |
| --- | ---: | ---: | ---: | --- |
| T3-01 | 3,6 | 3,114 | 3,120 | 2,3°, en rango |
| T3-02 | 11,3 | 10,778 | 10,747 | 5,7°, en rango |
| T3-03 | 18,3 | 17,715 | 17,735 | 2,8°, en rango |
| T3-04 | 24,8 | 24,170 | 24,221 | Sin veredicto, cambia entre 1,0° y −12,3° |
| T3-05 | 32,0 | 31,546 | 31,564 | 6,3°, en rango |
| T3-06 | 39,6 | 38,956 | 38,965 | 7,3°, en rango |
| T3-07 | 44,1 | 43,557 | 43,598 | −2,4°, en rango |
| T3-08 | 51,1 | 50,513 | 50,529 | 2,1°, en rango |
| T3-09 | 60,3 | 59,679 | 59,732 | Sin veredicto, cambia entre −2,3° y −12,8° |
| T3-10 | 67,1 | 66,450 | 66,473 | 2,2°, en rango |
| T4-01 | 2,6 | 2,027 | 2,021 | 34,8°, codo abierto |
| T4-02 | 9,8 | 9,206 | 9,178 | 31,0°, codo abierto |
| T4-03 | 16,6 | 16,079 | 16,054 | 19,6°, codo abierto |
| T4-04 | 24,1 | 23,401 | 23,372 | 21,2°, codo abierto |
| T4-05 | 33,4 | 32,704 | 32,694 | 19,7°, codo abierto |

En los cinco tiros con consigna hubo cinco avisos correctos. En los diez tiros normales hubo ocho resultados dentro del rango, cero avisos falsos y dos sin veredicto.

Para el control de visibilidad se repitió T4-01 con los primeros 3 s del video y solo los 640 píxeles de la izquierda. Ese recorte deja el codo de tiro fuera de cuadro alrededor del empuje. Con la misma suelta de 2,6 s, el demo devolvió «Sin veredicto. Faltan cuadros claros del codo antes de soltar».

#### Prueba con los otros tiradores

Se corrieron en CPU los 30 tiros de P1 (mano izquierda) y P2 (mano derecha), desde los videos traseros originales de las tandas 1, 2 y 5 y con las sueltas registradas.

| Tirador y consigna | Tiros | En rango | Codo abierto | Sin veredicto |
| --- | ---: | ---: | ---: | ---: |
| P1, tiro habitual | 10 | 4 | 4 | 2 |
| P2, tiro habitual | 10 | 4 | 0 | 6 |
| P2, sin flexionar las piernas | 5 | 0 | 3 | 2 |
| P2, sin cargar el tiro ni hacer latigazo | 5 | 2 | 2 | 1 |

Los cuatro avisos habituales de P1 fueron de 11,2° a 13,6° y coincidieron con el piloto. Entre los 20 tiros habituales, siete quedaron sin veredicto por cruzar un límite entre los cuadros alrededor del inicio y uno porque el inicio era ambiguo. En los 12 tiros habituales con veredicto, el demo y el piloto coincidieron en 10. «Habitual» describe la consigna del tiro y la sesión carece de etiquetas visuales de codo para estos 20 casos. La sensibilidad en otros tiradores sigue pendiente porque solo P3 grabó la consigna de abrir el codo.

En los tiros habituales con inicio estimado, la diferencia absoluta mediana frente al registro fue de 116 ms para P1 (10 tiros, máximo de 122 ms) y de 65 ms para P2 (9 tiros, máximo de 143 ms). En T2-04 se revisaron los dos cuadros desde atrás. En el cuadro del piloto a 23,878 s el codo se ve más separado (12,2°). En el cuadro elegido por el demo a 24,012 s ya se acercó al torso (−1,0°). En las dos consignas de P2, los siete tiros con veredicto coincidieron con el piloto.

### Antebrazo alineado y brazo derecho al aro desde atrás

Usá el mismo video trasero sin espejar, indicá la mano de tiro y dejá al menos 200 ms de video después de la suelta marcada. El PNG conserva el cuadro de suelta y muestra una devolución por chequeo. Para pedir solo estas dos devoluciones:

```sh
python scripts/demo_perfil.py data/grabacion/clips/IMG_2962.MOV --vista atras --mano derecha --suelta 2.6 --chequeos antebrazo brazo-aro --salida data/demo-atras/T4-01-alineacion.png
```

El eje del cuerpo va del punto medio de las caderas al de los hombros. En ambos chequeos, un número negativo va hacia adentro y uno positivo hacia afuera, para cualquiera de las dos manos. Los rangos del [catálogo](../tecnica-objetivo/tabla.md) incluyen ambos límites.

| Chequeo | Cuadro de medición | Segmento contra el eje del cuerpo | Rango |
| --- | --- | --- | ---: |
| Antebrazo alineado | Inicio de lanzamiento | Codo–muñeca | −25° a +3° |
| Brazo derecho al aro | Máxima extensión del codo en los 200 ms desde la suelta | Hombro–muñeca | −5° a +10° |

Se usa RTMW 2D a aproximadamente 30 cuadros por segundo. Para el antebrazo, el demo busca en los últimos 450 ms antes de la suelta una única apertura rápida del codo de al menos 15° y dos intervalos consecutivos, que llegue a los últimos 170 ms. Mide en el primer cuadro de esa apertura. Si en ese cuadro el codo proyectado está por debajo de 25° o por encima de 135°, la vista trasera no alcanza para distinguir el inicio. Para el brazo al aro, hace falta cubrir todo el seguimiento y ver con claridad el hombro, codo y muñeca en los cuadros usados para elegir la máxima extensión. Se devuelve «Sin veredicto» si faltan referencias del cuerpo, se invierten hombros o caderas, la muñeca se superpone al tronco o a la cabeza estimada a partir de las orejas, o salta más de un cuarto del largo del torso entre cuadros vecinos al cuadro medido.

#### Validación en las seis tandas traseras

Se procesaron los 61 tiros originales con las marcas de [tiros.csv](../grabacion/tiros.csv), incluida la tanda zurda. Se revisaron cuadros vecinos a ambos eventos en 20 tiros. «Corregir» indica que la medición salió del rango. Las tandas no incluyen etiquetas manuales específicas para estos dos chequeos.

| Chequeo | En rango | Corregir | Sin veredicto |
| --- | ---: | ---: | ---: |
| Antebrazo alineado | 1 | 6 | 54 |
| Brazo derecho al aro | 17 | 42 | 2 |

El antebrazo solo tuvo veredictos en la tanda 4. En los siete tiros comparables con [RTMW 2D del piloto](monocular-exploratoria/por_tiro.csv), seis devoluciones coincidieron. La diferencia absoluta mediana fue de 63 ms en el inicio y 4,9° en el ángulo. En T4-09 el demo eligió el cuadro 4134, 82 ms después del inicio estimado en el piloto, y midió −24,3° frente a −38,1°. La diferencia cambió la devolución. La comparación exploratoria de los 61 tiros no incluye «Brazo derecho al aro». Para ese chequeo se contrastaron los cuadros de máxima extensión con el video.

| Tiro | Revisión de los cuadros originales, desde cero |
| --- | --- |
| T4-01 | El codo empieza a abrirse entre 148 y 150. El demo mide −52,5° de antebrazo en 148 y −3,7° de brazo al aro en 158, con el brazo extendido tras la suelta. |
| T1-04 | En 1597 la reconstrucción pone la muñeca zurda junto a la cabeza durante el armado. El ángulo bruto de −58,0° habría disparado un aviso basado en un punto oculto. Queda sin veredicto. El brazo ya se ve en 1617 y queda en rango. |
| T3-02 | En 662–664 la muñeca derecha estimada pasa por encima de la cabeza hacia el lado opuesto al hombro de tiro. La secuencia no sostiene un inicio visible. |
| T5-09 y T5-10 | En 3818 y 4178, respectivamente, la mano de tiro y la de apoyo se superponen cerca de la cabeza. Los ángulos brutos de brazo al aro (−14,3° y −31,5°) habrían generado avisos con la muñeca ambigua. Los dos quedan sin veredicto. |
| T5-07 | En el cuadro 3017 la pelota aún toca la mano aunque la marca ya pasó. La devolución de brazo al aro en 3025 es sensible a esa marca y queda como caso dudoso de la revisión. |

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
