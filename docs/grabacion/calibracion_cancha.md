# Calibración de dos cámaras y comparación de chequeos

Se reutilizaron los videos de la [sesión de 61 tiros](README.md). Se verificó el piso
cerca del tiro en dos de las seis tandas y se compararon cuatro métodos de una cámara
en los 21 tiros de esas dos tandas. El resultado orienta el demo. La exactitud angular
absoluta sigue pendiente de una referencia independiente.

## Método de calibración

La calibración reconstruye en metros. Las tres distancias por el piso y las dos alturas
fijan el triángulo entre los celulares y el punto de tiro. Las marcas del punto de tiro en
ambas vistas ubican ese triángulo en las imágenes. Las articulaciones sincronizadas y
estabilizadas permiten ajustar la orientación y las focales dentro de 0,8 a 1,5 veces la
focal de ficha, convertida a píxeles para el tamaño de cada video.

El círculo blanco pintado justo delante de la línea de tiro libre se triangula con
las cámaras ya calibradas. La cinta da una comparación independiente para su distancia
al punto de tiro. Como el círculo está pintado sobre la cancha, su altura esperada es cero.
Tanto las marcas del círculo como esa distancia se reservan para la verificación.

## Reproducir la calibración de cancha

Prepará los clips, los puntos y las homografías como en la [triangulación por tanda](triangulacion.md).
Exportá las cinco medidas de cancha y la distancia de control `tiro_circulo_cm` a
`data/grabacion/mediciones.csv`. El [CSV de ejemplo](mediciones_cancha_ejemplo.csv)
muestra el formato con valores inventados. Las [marcas en píxeles](marcas_cancha.json)
corresponden a la grabación del equipo. Para crear marcas de otro clip, usá
`scripts/marcar_cancha.py`.

```powershell
python scripts/triangulacion_tandas.py --fase calibrar --mediciones data/grabacion/mediciones.csv --marcas docs/grabacion/marcas_cancha.json --origen-mediciones cancha
```

La corrida guarda el control de escala y un esqueleto en metros por tanda en
`data/grabacion/calibracion-cancha/cancha/`.

## Criterio de verificación

Estos son los límites por tanda para la prueba en cancha.

- Altura reconstruida del círculo a **5 cm** o menos del nivel del piso.
- Diferencia absoluta de hasta **5 cm** entre la distancia por el piso reconstruida y
  la medida con cinta.
- Círculo delante de ambas cámaras, con error de reproyección en cada vista de hasta el
  **0,5 % de la diagonal** del video (11 px en 1080 × 1920).

El informe registra los valores esperados, los reconstruidos y su diferencia con signo.
Con medidas de cancha y los tres límites satisfechos, el informe identifica la tanda
como `cuantitativa_piso`. El resultado cubre la escala y el nivel del piso cerca del tiro.
La precisión de la reconstrucción a la altura del tirador se evalúa por separado.

## Corrida con medidas de cancha

El 1 de diciembre de 2026 se corrió la calibración de las seis tandas con los valores de
la planilla. Las distancias se tomaron con cinta en la misma cancha después de ubicar
las posiciones de la grabación. En `observaciones` quedaron registradas las alturas
estimadas de perfil en las seis tandas y de atrás en las tandas 3, 4 y 6.

| Tanda | Tiro a círculo con cinta (cm) | Tiro a círculo reconstruido (cm) | Diferencia (cm) | Altura del círculo (cm) | Reproyección perfil / atrás (px) | Verificación del piso |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 66 | 61,08 | −4,92 | 1,25 | 3,85 / 24,47 | Fuera de tolerancia en la vista de atrás |
| 2 | 86 | 85,82 | −0,18 | 1,01 | 0,93 / 6,76 | Aceptada |
| 3 | 86 | 117,65 | +31,65 | 9,00 | 1,53 / 10,76 | Fuera de tolerancia en distancia y altura |
| 4 | 86 | 85,16 | −0,84 | −0,50 | 0,92 / 6,06 | Aceptada |
| 5 | 86 | 82,52 | −3,48 | 5,75 | 1,84 / 10,45 | Fuera de tolerancia en altura |
| 6 | 86 | 71,24 | −14,76 | −0,72 | 0,97 / 6,16 | Fuera de tolerancia en distancia |

Las tandas 2 y 4 pasaron el control del piso cerca del tiro. En la prueba de sensibilidad
se variaron las cinco entradas del ajuste y la distancia de control en ±3 cm, de a una.
Las 12 variaciones por tanda dieron el mismo veredicto que la corrida con la planilla.

La corrida generó un informe de verificación y un esqueleto en metros por tanda.
La comparación cuantitativa de los métodos de una cámara requiere validar la referencia
a la altura del tirador.

## Sincronización visual y revisión de articulaciones

Se cotejó el desfase del registro con los sonidos de impacto y con la trayectoria de
la pelota en las tandas que verificaron el piso. Los desfases obtenidos con el audio
fueron +247 ms para la tanda 2 y −4.894 ms para la 4. Al comprobarlos con la pelota,
la tanda 2 empeoró. Se estimó un desfase visual constante por tanda con los tiros 04
y 06. Se reservaron los tiros 08 y 10 para comprobarlo. El desfase se suma al reloj
de perfil para ubicar el cuadro de atrás.

| Tanda | Desfase previo (ms) | Desfase visual (ms) | Error previo (px) | Error ajustando el desfase (px) | Error recalibrando con el desfase visual (px) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 | +357 | +335 | 17,0 | 5,3 | 5,0 |
| 4 | −4.845 | −4.883 | 26,2 | 3,3 | 2,9 |

El error es la mediana de la distancia epipolar simétrica aproximada del centro de la
pelota en los tiros reservados. Se usaron los mismos 27 cuadros de perfil en la tanda 2
y los mismos 37 en la tanda 4 al comparar desfases. El reajuste con las medidas de
cancha mantuvo aceptado el control del piso en las dos tandas.

En esos cuatro tiros se eligió un cuadro de flexión de rodilla y otro cerca de la
extensión de codo. Se marcaron los puntos a ojo con el esqueleto automático oculto.
Se triangularon las dos lecturas con las mismas cámaras. El codo quedó tapado desde
atrás en uno de los ocho pares. Las siete diferencias angulares absolutas fueron de
1,3° a 16,8°. En un cuadro de codo de la tanda 4, la lectura manual dio 168,1° y la
automática 151,3°, a ambos lados del umbral de 160°. Son marcas aproximadas de una
sola revisión y algunos puntos, como la cadera, quedan bajo la ropa. La discrepancia
describe sensibilidad a la ubicación de las articulaciones en la imagen.

El ajuste visual mejora la coincidencia de la pelota por encima del piso. Todavía
falta una referencia independiente a la altura de las articulaciones para usar los
ángulos de estos videos como patrón cuantitativo entre métodos.

## Revisión con la tercera cámara existente

Se recuperaron las vistas de ángulo variable de las tandas 2 y 4. Para ubicar esa cámara
en el sistema de la reconstrucción, se ajustaron su posición, orientación, focal y
desfase usando nariz, hombros, caderas y tobillos de otros tiros. El ajuste toma la
reconstrucción de perfil y atrás como punto de partida. Se reservaron los tiros 08 y 10
de cada tanda. En ellos, la mediana de la diferencia entre la proyección y los puntos
del detector en la tercera vista fue de 6,5 px en la tanda 2 y 10,9 px en la tanda 4
para las articulaciones usadas en el ajuste. Para codos, muñecas y rodillas, fue de
12,2 y 12,7 px, respectivamente.

En los ocho pares que ya se habían revisado, se marcaron a mano los mismos puntos
en la tercera vista. En siete pares se pudieron triangular las tres vistas. Para el
codo del tiro T2-10, que queda tapado desde atrás, se usaron las dos vistas donde se
ve el brazo. Eso recupera la observación del codo. Su ángulo sigue siendo sensible a
la ubicación de los puntos.

En el codo de T4-08, la estimación manual pasó de 168,1° con dos vistas a 166,1° con
tres. La reconstrucción automática dio 151,3°. Al variar cada coordenada manual en
hasta 8 px, el 90 % central de las lecturas con tres vistas quedó entre 153,5° y
173,8°. Ese rango cruza el umbral de 160°. La rodilla de T2-10 dio 117,1° con las tres
vistas manuales y 98,6° con las dos automáticas. En la misma prueba de sensibilidad,
la lectura manual quedó entre 112,3° y 122,6°, por encima del límite de 100°.

La tercera vista permite revisar los tiros existentes y recuperar algunas articulaciones
tapadas. Para comparar las correcciones de una cámara, se pueden usar marcas manuales
en las vistas disponibles y registrar como sin veredicto los casos tapados o sensibles
al umbral. El informe debe dar la cobertura y el desacuerdo de los métodos para esa
muestra. La tercera cámara se ajustó a partir de la reconstrucción original, de modo que
la evaluación sigue siendo exploratoria para la exactitud angular absoluta.

## Comparación por cuadro con las vistas disponibles

Se revisaron cuatro tiros reservados para la evaluación de la tercera cámara (T2-08,
T2-10, T4-08 y T4-10). Por tiro se marcaron dos cuadros de rodilla, cerca de 0,55 y
0,32 s antes de la suelta estimada, y dos de codo, cerca de 0,07 y 0,15 s después.
Trece casos usaron tres vistas y tres usaron las dos donde se veía el codo. En cada
caso se triangularon las marcas a mano y se repitió la triangulación con 120
variaciones de hasta ±8 px por coordenada, con las cámaras fijas. Si el mínimo y el
máximo muestreados daban correcciones distintas, la referencia quedó sin veredicto.
La prueba de sensibilidad cubre el marcado en imagen. El ángulo de referencia sigue
siendo exploratorio.

**5 de 16 casos dieron un veredicto estable.** Fueron tres cuadros de rodilla y dos
cuadros de codo del mismo tiro. Los 11 restantes cruzaron un umbral y se dejaron sin
veredicto. Un cuadro de rodilla quedó fuera al incluir todas las variaciones, al
cruzar 100° en los extremos de la prueba. Los cuatro métodos emitieron una lectura
en los 16 casos de cada vista. Para la comparación se leyó el mismo cuadro en cada
método monocular, con ventanas de entrada por tiro iguales a las de la prueba previa.

| Vista | Articulación | RTMW 2D | RTMW + profundidad | MotionBERT Lite | MotionBERT SPL |
| --- | --- | ---: | ---: | ---: | ---: |
| Perfil | Rodilla | 2/3 · 7,3° | 2/3 · 7,2° | 3/3 · 4,8° | 3/3 · 5,1° |
| Atrás | Rodilla | 2/3 · 24,8° | 2/3 · 24,8° | 2/3 · 15,5° | 2/3 · 15,7° |
| Perfil | Codo | 2/2 · 22,5° | 2/2 · 21,2° | 2/2 · 17,4° | 2/2 · 12,3° |
| Atrás | Codo | 2/2 · 15,7° | 2/2 · 12,6° | 2/2 · 22,9° | 2/2 · 16,6° |

Cada celda muestra mensajes coincidentes con la referencia sobre casos pareados y
la diferencia angular absoluta media. Hubo un cuadro de rodilla de referencia dentro
del rango y dos que indicaban corregir. Los dos cuadros de codo indicaban corregir.
En la rodilla de T4-10 a −0,55 s, la referencia dio 87,4° y marcó «baja mucho».
Desde atrás, RTMW dio 155,7° y marcó «pierde fuerza». Con profundidad dio 155,5° y el mismo mensaje. Las dos
variantes de MotionBERT quedaron dentro del rango y omitieron la corrección del
cuadro. En perfil sí coincidieron con la referencia en ese cuadro.

Las lecturas corresponden a instantes fijos. Los chequeos de la aplicación buscan
el mínimo de rodilla y el máximo de extensión del codo en ventanas completas. Los
dos cuadros de codo estables pertenecen al mismo tiro y la profundidad no cambió
el veredicto frente a RTMW en los casos comparables. Estos resultados sirven para
priorizar la revisión y todavía no permiten elegir un método. El detalle queda en
`comparacion-manual-por-cuadro.csv` y `comparacion-manual-resumen.csv`, en la carpeta
local de auditoría bajo `data/grabacion/`.

## Comparación en ventanas completas del tiro

Se volvieron a medir los cuatro tiros reservados (T2-08, T2-10, T4-08 y T4-10) con
las cuatro variantes de una cámara. Se revisó cuadro a cuadro la separación entre
la pelota y la mano. El primer cuadro con separación visible quedó a +70, −99,
−32 y −53 ms de las sueltas anotadas, respectivamente. Los métodos usaron ese
cuadro y el desfase visual de cada cámara. Se tomó el mínimo de rodilla desde
0,5 s antes del inicio concéntrico hasta la suelta y el máximo de extensión de codo
en los primeros 0,20 s desde la suelta, como hace el evaluador de una cámara.

Para localizar los extremos se triangularon los pares de cámaras con observaciones
disponibles a lo largo de cada ventana. Se revisó en los videos el cuadro candidato
de cada caso y se volvieron a marcar sus articulaciones. Se usaron las dos vistas
que mostraban el codo cuando quedaba tapado desde atrás. Se aceptó una corrección de
rodilla por flexión excesiva si había un cuadro manual dentro de las dos ventanas
plausibles de suelta cuya estimación seguía debajo de 100° en las variaciones de
hasta ±8 px. Ese cuadro confirma una flexión por debajo del umbral en la ventana.
El mínimo exacto se estimó con la serie completa. Para codo, una
extensión por encima de 160° requería el mismo tipo de confirmación en un cuadro.

**Dos de ocho casos dieron un veredicto de referencia, ambos de rodilla.** Fueron
T4-08 y T4-10. En los cuadros manuales que sostienen el veredicto, los ángulos fueron
88,7° y 87,4°. Los máximos de la prueba de sensibilidad fueron 97,4° y 98,0°.
Las otras dos rodillas y los cuatro codos quedaron sin veredicto de referencia.
Los cuatro métodos produjeron una lectura en cada ventana de las dos vistas.

| Método | Rodilla de perfil, mensajes coincidentes | Rodilla desde atrás, mensajes coincidentes | Desde atrás, corrección omitida | Desde atrás, mensaje opuesto | Desde atrás, diferencia angular media con la estimación de la ventana |
| --- | ---: | ---: | ---: | ---: | ---: |
| RTMW 2D | 2/2 | 0/2 | 0/2 | 2/2 | 64,1° · 321 % del margen |
| RTMW + profundidad | 2/2 | 0/2 | 0/2 | 2/2 | 64,0° · 320 % del margen |
| MotionBERT Lite | 2/2 | 0/2 | 2/2 | 0/2 | 18,1° · 90 % del margen |
| MotionBERT SPL | 2/2 | 1/2 | 1/2 | 0/2 | 6,5° · 33 % del margen |

La muestra con veredicto abarca solo casos que requerían corregir. El denominador
de correcciones falsas es cero. En el codo, el nuevo emparejamiento y las ventanas
corregidas cambiaron cuatro de las 32 lecturas respecto de la corrida anterior.
Los cuatro casos quedaron sin referencia firme para determinar qué método acertó.

La profundidad conservó los mensajes de RTMW en las dos rodillas verificadas.
Desde atrás, ambas variantes produjeron el mensaje opuesto en los dos tiros.
El resultado mantiene pendiente la incorporación de profundidad y el criterio de
mejora para probar la fusión con MotionBERT. La evaluación sigue siendo exploratoria.
Los datos por tiro, el resumen y la auditoría de los cuadros están en
`comparacion-por-tiro-auditada.csv`, `comparacion-por-tiro-resumen.csv` y
`referencia-por-tiro-auditada.json` en la carpeta local de auditoría.

## Ampliación a los 21 tiros de las tandas 2 y 4

Se revisó la separación visible de la pelota en los 17 tiros restantes. Los cuatro
métodos volvieron a procesar las mismas ventanas de rodilla y codo para cada vista.
Para comprobar la tercera cámara en los tiros nuevos, se ajustó con los tiros pares
y se usó para los impares, y viceversa. Se marcó a mano un cuadro candidato al
mínimo de rodilla y otro al máximo de extensión de codo por tiro. Cuando el brazo
quedó tapado desde atrás, se usaron las otras dos vistas.

La referencia dio veredicto en **10 de 42 combinaciones de tiro y chequeo**. Ocho
rodillas tuvieron al menos un cuadro por debajo de 100° que conservó ese veredicto
en las variaciones de hasta ±8 px. Dos codos de tiros normales, T2-01 y T2-02,
mostraron una extensión por encima de 160° aun con esa variación. Se conservaron
32 casos sin veredicto de referencia. Los cuatro métodos devolvieron una lectura
para cada ventana y vista, un total de 336 lecturas.

| Vista | Chequeo | RTMW 2D | RTMW + profundidad | MotionBERT Lite | MotionBERT SPL |
| --- | --- | ---: | ---: | ---: | ---: |
| Perfil | Rodilla | 7/8 · 1,67° | 7/8 · 1,61° | 7/8 · 2,06° | 7/8 · 2,11° |
| Atrás | Rodilla | 0/8 · 71,09° | 0/8 · 70,72° | 1/8 · 19,49° | 4/8 · 8,29° |
| Perfil | Codo | 2/2 · 2,33° | 2/2 · 1,85° | 2/2 · 0,84° | 2/2 · 0,46° |
| Atrás | Codo | 2/2 · 9,16° | 2/2 · 3,72° | 0/2 · 43,00° | 0/2 · 52,62° |

Cada celda indica mensajes coincidentes y diferencia angular absoluta media
frente a la estimación exploratoria de ventana. La marca manual sostiene el
veredicto y el extremo estimado con las poses de las cámaras permite comparar
magnitudes. El CSV registra la diferencia en grados y como porcentaje del margen
(20° para rodilla y 10° para codo).

- En rodilla de perfil, cada método omitió 1 de 8 correcciones. Desde atrás,
  RTMW con y sin profundidad dio el mensaje opuesto en los 8 casos. MotionBERT
  Lite omitió 7 de 8 correcciones y MotionBERT SPL omitió 4 de 8. La muestra
  confirmada de rodilla solo contiene casos que requerían corregir.
- En codo de perfil, los cuatro métodos dieron 0 de 2 correcciones falsas.
  Desde atrás, RTMW dio 0 de 2 con y sin profundidad y ambas variantes de
  MotionBERT dieron 2 de 2. La muestra confirmada de codo solo contiene casos
  dentro del rango.

La profundidad redujo la diferencia angular media frente a las tres bases, con
igual cobertura y sin subir las falsas u omitidas, en codo desde atrás y rodilla
de perfil. En esos dos grupos se probó la fusión con MotionBERT SPL sobre los
mismos tiros. En codo desde atrás, la diferencia pasó de 3,72° con profundidad a
4,44° con fusión y ambos coincidieron en 2 de 2. En rodilla de perfil pasó de
1,61° a 2,38°, y la fusión omitió 2 de 8 correcciones frente a 1 de 8 con
profundidad. Es una prueba exploratoria sobre la misma muestra que motivó la
fusión.

Para el demo se mantiene la rodilla de perfil con RTMW 2D. Se pospone incorporar
profundidad, fusionarla con MotionBERT o ampliar las correcciones desde atrás.
La calibración verificó el piso de estas tandas y el veredicto de los casos claros
usa marcas manuales. La precisión absoluta de los ángulos del cuerpo queda
pendiente de una referencia independiente. El detalle local está en
`comparacion-por-tiro-auditada-ampliada.csv`, `comparacion-por-tiro-resumen-ampliada.csv`,
`referencia-por-tiro-auditada-ampliada.json` y `resultado-fusion-ampliada.json`.
