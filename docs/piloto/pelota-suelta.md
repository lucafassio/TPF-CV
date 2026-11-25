# Pelota y suelta en videos propios

Para el demo de rodilla se mantiene el marcado manual de la suelta. Si se pierde la pelota durante la transición, se pide el tiempo al operador. La regla con RTMW necesita detecciones de pelota antes y después de que se separe de la mano.

## Muestra y protocolo

Se eligieron seis tiros de perfil de los tres tiradores de la [sesión exploratoria](../grabacion/README.md). La muestra incluye tres tiros normales, dos con poca flexión de rodilla y uno con la consigna de soltar antes de terminar de subir. Tres eran los recortes ya usados en el [demo de rodilla](demo-rodilla.md). Los otros tres se buscaron en los originales con el tiempo del registro.

Se revisó la secuencia ampliada cuadro a cuadro para marcar el último contacto aparente entre la mano de tiro y la pelota. Se auditó la detección en ese cuadro y en los ocho anteriores y posteriores. La categoría «en contacto» abarca desde el inicio de la ventana hasta el último contacto aparente inclusive. Se contó un acierto cuando una caja de clase pelota coincidía visualmente con la pelota real y se contaron aparte las cajas sobrantes. Fue una revisión visual exploratoria de una sola pasada. El perfil, el desenfoque y la superposición pueden dificultar distinguir el último cuadro de contacto.

E-BARD YOLOv8n procesó el cuadro completo con tamaño de inferencia 1280 y confianza mínima de 0,25, como en la [prueba sobre la NBA](../baselines/README.md#pelota-cerca-de-la-liberacion). YOLOX localizó al tirador más grande y RTMW estimó sus puntos de cuerpo y mano. El estimador buscó en los 450 ms a cada lado de la marca del registro, antes de comparar con la revisión visual. El valor de entrada era aproximado y la prueba mide qué tan bien se ajusta ese tiempo en un recorte de un tiro.

## Resultados

La pelota se veía en **102/102 cuadros** y E-BARD la detectó en **59/102**. La detectó en **25/54** cuadros con la pelota en contacto y en **34/48** después de separarse. Hubo **43 pérdidas** y **4 cajas falsas en 4/102 cuadros**.

| Tiro | Último contacto visual | En contacto | Separada | Cajas falsas | RTMW mano | RTMW muñeca |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| T1-02 | 823 | 6/9 | 8/8 | 0 | 823 (0) | 823 (0) |
| T2-02 | 117 | 8/9 | 3/8 | 0 | Sin estimación | Sin estimación |
| T3-02 | 562 | 2/9 | 4/8 | 0 | Sin estimación | Sin estimación |
| T5-01 | 106 | 7/9 | 5/8 | 0 | 106 (0) | 106 (0) |
| T5-04 | 116 | 2/9 | 7/8 | 4 | 117 (+1) | 117 (+1) |
| T6-06 | 2332 | 0/9 | 7/8 | 0 | Sin estimación | Sin estimación |
| **Total** | | **25/54** | **34/48** | **4** | **3/6 estimados** | **3/6 estimados** |

Los cuadros se cuentan desde cero en el archivo procesado. Entre paréntesis figura el error con signo en cuadros. Cada variante obtuvo los mismos tres tiempos, con errores de 0, 0 y +1 cuadro (≈ +16,7 ms), y se abstuvo en los otros tres tiros.

- En T6-06, la pelota era visible durante todo el contacto auditado (2324–2332). La primera detección de esa ventana llegó en 2333, ya en vuelo.
- En T2-02, la pelota se detectó en el último contacto y en los dos cuadros siguientes. Las pérdidas de 120 a 124 impidieron confirmar la separación con la regla.
- En T3-02 se perdió en 554–560 durante el contacto y en 563, justo al separarse.
- En T5-04, las cajas falsas cubrían la cara en 112, 115, 116 y 117. En 112 y 115 reemplazaron a la detección de la pelota. En 116 y 117 aparecieron junto con una caja correcta.

## Qué cambia cuando se pierde la pelota

Volvimos a correr E-BARD en 16 cuadros de cuatro tiros con la pelota visible. Elegimos 13 fallos y tres aciertos de la prueba inicial. Comparamos cada variante en los mismos cuadros, con un umbral de confianza de 0,25 y una intersección sobre unión (IoU) de al menos 0,30 con una caja de referencia aproximada.

| Variante | Cuadros con detección correcta |
| --- | ---: |
| Cuadro completo, tamaño de inferencia 1280 | 3/16 |
| Cuadro completo aclarado digitalmente | 4/16 |
| Cuadro completo oscurecido digitalmente | 2/16 |
| Exterior de la región del tiro reemplazado por gris, sin cambiar la escala | 6/16 |
| Cuadro completo, tamaño de inferencia 1920 | 4/16 |
| Cuadro completo, tamaño de inferencia 960 | 3/16 |
| Región del tiro recortada y ampliada a tamaño de inferencia 1280 | 0/16 |

En T2-02, cuadro 122, la pelota ya estaba en el aire. Al reemplazar por gris el exterior de una región rectangular que incluía la pelota y su entorno inmediato, su puntaje pasó de 0,147 a 0,330. La pelota conservó sus píxeles, tamaño y posición. Con ese cambio se recuperaron tres detecciones en ese tiro. Subir el tamaño de inferencia a 1920 recuperó dos cuadros y perdió uno que antes se detectaba.

El contexto de la imagen influyó en algunos fallos incluso con la pelota separada de la mano. Aclarar la imagen recuperó solo un cuadro de esta muestra, que se eligió para examinar fallos puntuales.

## Reproducir

Instalá las dependencias del [piloto](requirements.txt) y Ultralytics 8.4.191. Colocá el peso E-BARD que figura en la [guía de baselines](../baselines/README.md) como `ebard.pt` junto a las subcarpetas `rtmw` y `yolox`. El script infiere a la frecuencia del video y guarda las detecciones y los puntos de pose en JSONL para revisarlos. Mantené los videos y las salidas del modelo en `data/`.

```sh
python scripts/evaluar_suelta.py data/grabacion/clips/20261124_135737.mp4 --centro 13.7 --mano izquierda --modelos data/modelos --salida data/suelta/T1-02.jsonl
```

| Tiro | Archivo | Tiempo de entrada | Mano |
| --- | --- | ---: | --- |
| T1-02 | `20261124_135737.mp4` | 13,7 s | Izquierda |
| T2-02 | `normal.mp4` | 1,9 s | Derecha |
| T3-02 | `20261124_140137.mp4` | 9,4 s | Derecha |
| T5-01 | `limite.mp4` | 1,9 s | Derecha |
| T5-04 | `flexiona-poco.mp4` | 1,9 s | Derecha |
| T6-06 | `20261124_141752.mp4` | 38,9 s | Derecha |

Los tres recortes se preparan con los comandos del [demo de rodilla](demo-rodilla.md#reproducir-las-pruebas). Todos los archivos se procesaron a 1080 × 1920 y alrededor de 60 cuadros por segundo.

La regla asocia la caja de pelota más cercana a la muñeca de tiro, con confianza de muñeca ≥ 0,5. Compara dos referencias para la distancia al centro de la pelota, expresada en radios de la caja. Para la mano toma la menor distancia a las puntas de los dedos, con al menos dos puntas con confianza ≥ 0,3, y usa 1,25 radios para cercanía y 1,65 para separación. Para la muñeca usa 2,25 y 2,75 radios, respectivamente. Exige dos cuadros seguidos cerca y luego dos separados, con hasta un cuadro intermedio de distancia entre umbrales. Durante la transición, el centro debe subir al menos un radio sin saltar más de tres radios entre cuadros. Devuelve el último cuadro cercano cuando encuentra una única transición en la ventana.
