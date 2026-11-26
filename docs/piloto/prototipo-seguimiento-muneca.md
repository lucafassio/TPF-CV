# Seguimiento de la mano de tiro en perfil

Prototipo exploratorio sobre 120 cuadros de seis tiros del piloto. La pregunta es si conviene mostrar la lectura del ángulo codo–muñeca–base del medio al 80 % o abstenerse cuando hay indicios de una pérdida de seguimiento.

## Comparación

Todas las variantes usan el mismo ángulo al 80 %. El codo y el centro inicial del recorte vienen de RTMW. La muñeca y el nudillo del medio vienen de RTMPose-hand. Cada control agrega un motivo para descartar el cuadro. El cambio angular se calcula entre cuadros adyacentes con dos lecturas. Un hueco interrumpe el tramo.

- **Continuidad.** Descarta si la muñeca o el nudillo se mueven más de la mitad del largo medio proyectado del antebrazo entre cuadros adyacentes. El primer cuadro de cada tiro carece de historia y este control no lo descarta. También se probó el 25 % para ver cómo afecta la cobertura un umbral más estricto.
- **Desacuerdo.** Descarta si las muñecas de RTMW y RTMPose-hand quedan separadas más del 25 % del largo del antebrazo de RTMW.
- **Recortes.** Descarta si el rango de los ángulos al 72 %, 80 % y 88 % supera 12°, el límite exploratorio de la validación anterior.

| Variante | Lecturas | Útiles perdidos | Errores grandes que pasan | Saltos erróneos que pasan | Pares consecutivos | Tiros sin huecos | P90 del error de cambio |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base al 80 % | 120/120 | 0/107 | 2/2 | 2/2 | 112/112 | 6/6 | 9,6° |
| Continuidad al 50 % | 117/120 | 2/107 | 1/2 | 0/2 | 108/112 | 5/6 | 9,4° |
| Desacuerdo entre muñecas | 118/120 | 1/107 | 1/2 | 0/2 | 109/112 | 5/6 | 9,4° |
| Diferencia entre recortes | 114/120 | 2/107 | 0/2 | 0/2 | 105/112 | 3/6 | 9,2° |
| Continuidad al 50 % + desacuerdo | 116/120 | 2/107 | 0/2 | 0/2 | 108/112 | 5/6 | 9,4° |
| Continuidad al 50 % + recortes | 113/120 | 3/107 | 0/2 | 0/2 | 104/112 | 3/6 | 9,2° |
| Desacuerdo + recortes | 114/120 | 2/107 | 0/2 | 0/2 | 105/112 | 3/6 | 9,2° |
| Las tres señales | 113/120 | 3/107 | 0/2 | 0/2 | 104/112 | 3/6 | 9,2° |
| Continuidad al 25 % | 74/120 | 41/107 | 1/2 | 0/2 | 60/112 | 0/6 | 8,7° |

Hubo 119 referencias angulares. Se llamó útil a un cuadro con error al 80 % de hasta 10°. Un error angular grande es de 30° o más. Un salto erróneo es un error de 30° o más en el cambio entre dos cuadros. El P90 de cada variante usa sus pares conservados. Como todas conservan los ángulos al 80 %, el cambio medido es idéntico en los pares que comparten. Los umbrales definen las métricas de esta comparación exploratoria.

Antes del latigazo, continuidad más desacuerdo conservó 104/108 lecturas, 103/107 comparables y 97/101 pares, con un P90 de 9,0° y 5/6 tiros completos. El control entre recortes conservó las mismas cantidades de cuadros, 96/101 pares y 4/6 tiros completos. En los últimos cuatro cuadros antes del latigazo, ambos dieron 24/24 lecturas, 23/23 cuadros con referencia y 17/17 pares comparables. El P90 del error de cambio fue 10,9° en ese intervalo. Las dos pérdidas grandes pertenecen al mismo tiro y quedan antes de ese intervalo. Se reutilizaron las referencias del piloto, 60 marcadas desde cero y 60 a partir de sugerencias revisadas.

Como control exploratorio de falsa estabilidad, se contaron pares conservados donde la marca manual cambió al menos 10° y el modelo midió 5° o menos. Antes del latigazo ocurrió en 2/8 pares con la base, 1/7 con continuidad más desacuerdo y 2/8 con el control entre recortes. En T5-01, del cuadro 102 al 103, el modelo midió −0,6° frente a unos −10° de la marca. Las dos variantes conservan ese par.

## Cuadros para revisar

| Tiro y cuadro | Qué pasó al 80 % | Qué señal lo detectó |
| --- | --- | --- |
| T6-06, 2315 | La muñeca cayó en la zona de los dedos, a 43,8 px de la marca. El ángulo dio 5,9° frente a 167,7°. | Desacuerdo y recortes. Era el primer cuadro evaluado. |
| T6-06, 2316 | El nudillo quedó a 36,5 px de la marca. El ángulo dio 113,7°, frente a 170,7° y 166,7° de las dos personas. | Continuidad y recortes. La separación entre muñecas quedó debajo del límite. |
| T6-06, 2317 | El error angular fue de 7,2° pese a que la muñeca quedó a 18,8 px de la marca. | Las tres señales. El 80 % recuperó un ángulo parecido antes de recuperar bien los puntos. |
| T3-02, 558 | El 80 % dio 119,1° frente a 113,4° de la referencia. El 88 % dio 92,4°. | Recortes. Continuidad más desacuerdo conservó la lectura. |

## Costo y decisión

En CPU (Intel Core i7-13700H, ONNX Runtime 1.23.2, dos hilos por sesión), las medianas de tres corridas abarcaron 27–126 ms por cuadro con un recorte y 82–378 ms con tres. Los tiempos absolutos variaron, con un costo aproximado de 3× al pasar de uno a tres recortes en cada corrida. Se midieron los dos modos en los mismos 120 PNG, tras calentar el modelo y alternando el orden. Quedan fuera la lectura del PNG, YOLOX, RTMW y la inicialización de la sesión. Continuidad y desacuerdo usan las posiciones ya disponibles y una sola inferencia de mano. El costo en GPU queda por medir.

Vamos a **comparar ambos filtros en los mismos tiros reservados**: continuidad al 50 % más desacuerdo al 25 %, y diferencia de hasta 12° entre los recortes al 72 %, 80 % y 88 %. La base al 80 % sirve como referencia común. Los dos fallos grandes del piloto provienen de un solo tiro. La prueba reservada tiene que medir nuevamente las pérdidas, los huecos, el error del cambio cerca del latigazo y el costo, con los mismos criterios para ambas variantes, antes de habilitar una devolución de técnica.

## Reproducción

Desde la raíz del repo, indicar la carpeta de [Validación de muñeca en perfil](https://github.com/lucafassio/TPF-CV/issues/44), que contiene los JSONL en `procesamiento/predicciones`, el inicio visual y los dos CSV de comparación en `resultados-preliminares`, y la exportación `marcas-revisadas.json` de esa validación. La comparación a partir de las predicciones guardadas usa Python 3.10 y la biblioteca estándar.

```text
python scripts/prototipo_seguimiento_muneca.py <validacion-muneca> --marcas <marcas-revisadas.json> --salida <carpeta-salida>
```

Para cronometrar el costo de inferencia, agregar `--cronometrar <carpeta-modelos>` con los pesos ONNX de RTMPose-hand y el entorno del piloto con OpenCV, NumPy, rtmlib y ONNX Runtime. El script escribe `comparacion.json` con los denominadores y `prototipo-seguimiento-muneca.html`, que se abre directamente y permite alternar variantes y examinar cada caso.
