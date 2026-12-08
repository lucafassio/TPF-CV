# Consistencia entre tiros del mismo tirador

La [comparación del catálogo con SPL](catalogo.md) mide directamente qué tiradores varían más y en qué chequeos. Es la referencia para el póster. Los análisis que siguen documentan la primera prueba de rodilla, codo y llegada, la sensibilidad a cámara y el piloto NBA auxiliar.

**La flexión de rodilla de perfil es la mejor candidata para mostrar la variación de un tirador respecto de sus propios tiros.** En la sesión SPL de 60 fps, las medianas de los cinco tiradores se separaron 42,0° y el IQR de cada uno fue de 1,9 a 5,8°. En los 30 tiros propios, las medianas se separaron 21,2° con IQR de 4,5 a 8,3°. El ángulo final del codo también se pudo medir en todos los tiros. Sus medianas se separaron menos y la cadencia tuvo más efecto en los videos propios. Esta comparación respalda mostrar una referencia descriptiva del propio tirador, con la misma vista y cadencia. La técnica objetivo sigue definiendo las correcciones.

## Muestra y mediciones

- **SPL.** 583 tiros de cinco tiradores no profesionales. En 2024, 125 tiros de P0001 a 30 fps. En 2025, 458 tiros de P0001–P0005 a 60 fps. Se usó la cámara virtual de perfil del lado de tiro a 15 pies y 4 pies de altura. La marca de suelta histórica usa la cercanía entre pelota y dedo cuando está disponible. En los demás tiros usa la palma con el desfase estimado del dedo. [Datos y protocolo de SPL](https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/d510cc472f80efa867def667f6b3d806085cc94d/basketball/freethrow) · [Cobertura anterior](../../spl/README.md)
- **Propios.** Tandas 1, 2 y 3 de la grabación del equipo, diez tiros de consigna habitual por tirador, video de perfil a 60 fps. Se reutilizó RTMW con cajas interpoladas y el primer cuadro del intervalo visual de último contacto. La pierna y el brazo corresponden a la mano de tiro. De los 30 tiros, 13 tienen gesto habitual confirmado según la revisión de origen y 17 quedaron dudosos en coordinación. Los 17 se conservaron para describir la consigna y están identificados en los datos. La selección estricta deja 2, 1 y 10 tiros por tirador. [Registro](../../grabacion/tiros.csv) · [Marcas de las tandas 1 y 2](https://github.com/lucafassio/TPF-CV/blob/3d31eb8b4e84cea11d4f439293e0bfded345c9f7/docs/piloto/llegada-pelvis-reserva/marcas.csv) · [Marcas de la tanda 3](../coordinacion-visual/por-tiro.csv)
- **Ángulos.** Mínimo de apertura de la rodilla de tiro desde 750 ms antes de soltar hasta la suelta y máximo de apertura del codo de tiro hasta 200 ms después. Los ángulos provienen de tres puntos 2D, en grados, con suavizado de tres muestras aplicado en cada ventana. Un valor menor de rodilla indica mayor flexión. Se exige cobertura temporal y puntos visibles en la ventana de cada medida.
- **Llegada.** Cada tiempo es evento menos suelta, en milisegundos. Se aplicaron el pico de rodilla del demo, el primer ingreso a la meseta de rodilla de 6° durante al menos 60 ms y la meseta de pelvis de la prueba anterior. Para las tres medidas se tomó la ventana de −750 a +400 ms, redondeada hacia afuera al siguiente paso de muestreo. La meseta de pelvis usa altura en imagen normalizada por el largo nariz–tobillos, con banda de 1,5 puntos porcentuales y subida mínima de 4 puntos. Para medir el efecto de la cadencia, se volvió a calcular sobre las mismas poses a 30 fps, tomando un cuadro de cada dos y manteniendo la suelta en la rejilla. La cantidad de muestras del filtro se mantuvo fija.

## Medianas, dispersión y cobertura

Cada celda presenta `mediana [P25–P75]` de los tiros medidos. La última columna indica cobertura del pico. Las dos medidas angulares y la pelvis cubrieron todos los tiros de esta tabla. La meseta de rodilla cubrió 91/93 en P0002 y todos en los demás grupos.

| Origen y tirador a 60 fps | Rodilla (°) | Codo final (°) | Pico (ms) | Meseta 6° (ms) | Pelvis (ms) | Pico, n/total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| SPL 2025, P0001 | 122,5 [121,4–123,3] | 167,0 [166,0–168,6] | 67 [67–83] | −16 [−17–0] | 0 [−17–0] | 88/88 |
| SPL 2025, P0002 | 158,2 [156,7–159,8] | 174,3 [173,6–175,0] | 67 [50–100] | −117 [−134 a −100] | −50 [−67 a −50] | 89/93 |
| SPL 2025, P0003 | 124,2 [123,1–125,5] | 170,7 [170,0–171,5] | 67 [66–83] | −17 [−17 a −16] | 0 [−12–0] | 90/90 |
| SPL 2025, P0004 | 123,0 [122,0–124,3] | 174,3 [173,0–175,6] | 83 [66–84] | 17 [16–33] | 50 [34–66] | 89/89 |
| SPL 2025, P0005 | 116,2 [113,7–119,5] | 168,7 [165,8–171,6] | 167 [150–184] | 83 [67–100] | 116 [100–133] | 98/98 |
| Propios, tanda 1, P1 | 110,7 [107,1–113,5] | 166,3 [158,8–167,3] | 133 [117–146] | 58 [50–67] | 17 [0–17] | 10/10 |
| Propios, tanda 2, P2 | 118,7 [117,0–121,5] | 172,7 [168,9–175,4] | 150 [117–167] | 67 [67–96] | 33 [0–33] | 10/10 |
| Propios, tanda 3, P3 | 97,5 [92,7–101,1] | 161,2 [158,9–162,0] | 125 [83–258] | 50 [33–75] | 17 [17–29] | 10/10 |

- **Ángulos.** Para el codo final, la distancia entre medianas fue de 7,4° en SPL y 11,5° en los propios a 60 fps. Los IQR por tirador fueron 1,4–5,8° y 3,1–8,4°, respectivamente. En los habituales visualmente confirmados, las medianas de rodilla fueron 115,0°, 117,3° y 97,5° en P1, P2 y P3, con 2, 1 y 10 tiros. La cobertura de ambos ángulos fue 583/583 en SPL a la cadencia original y 30/30 en los propios a ambas cadencias.
- **Llegada.** A 60 fps las medianas del pico se separaron 100 ms en SPL y 25 ms en los propios. Su IQR llegó a 175 ms en P3. La meseta de rodilla y la pelvis se separaron 200 y 166 ms entre tiradores de SPL, y 17 ms cada una entre los propios. En los propios, el IQR de la meseta fue de 17 a 42 ms y el de pelvis de 13 a 33 ms. En la prueba reservada previa, la pelvis omitió las tres sueltas tempranas confirmadas. Estos tiempos describen el gesto y su medición. La evidencia disponible no respalda usarlos para personalizar el aviso de llegada. [Validación con marcas visuales](https://github.com/lucafassio/TPF-CV/blob/3d31eb8b4e84cea11d4f439293e0bfded345c9f7/docs/piloto/llegada-pelvis-reserva/README.md)
- **Sesión.** P0001 es el único que repite sesión en SPL. A 30 fps, su mediana de rodilla pasó de 119,4° en 2024 a 123,0° en 2025 remuestreado. El pico pasó de +200 a +67 ms con cobertura de 63/125 y 88/88, respectivamente. La meseta de rodilla pasó de +100 a 0 ms (123/125 y 88/88) y la pelvis de +34 a 0 ms (122/125 y 88/88). Se mezclan cambios de gesto, sesión de captura, modelo de pose y calidad de la marca de suelta. Las tandas propias aportan una sesión por tirador.
- **Ancla histórica.** Por cada tiro de SPL se restó `lanz_ms` de `e2`, ambas en ms. El pico que había quedado a medianas de 467 ms (2024) y 283 ms (2025) desde el inicio del lanzamiento quedó a +200 y +83 ms desde la suelta. Esta resta conserva el evento histórico. La tabla usa el pico del demo recalculado de forma idéntica para ambos orígenes.

## Sensibilidad a cámara y cadencia

Se compararon los mismos tiros con la misma suelta. En SPL se cambió la cámara de proyección manteniendo las coordenadas originales y la altura de cámara. Los resultados de cámara son geométricos. En una toma real también pueden cambiar las oclusiones y los errores de pose.

| Cambio | Rodilla | Codo final | Pico | Meseta | Pelvis |
| --- | ---: | ---: | ---: | ---: | ---: |
| SPL, 15 a 10 o 25 pies, peor P90 de las dos distancias | 0,62° | 0,35° | 0 ms | 0 ms | 0 ms |
| SPL, giro horizontal de ±15°, peor P90 de los dos giros | 5,14° | 3,23° | 33 ms | 17 ms | 0 ms |
| SPL, perfil a atrás, P90 | 52,5° | 14,38° | 150 ms | 183 ms | 0 ms |
| SPL, 60 a 30 fps en perfil, P90 | 0,50° | 1,45° | 17 ms | 17 ms | 17 ms |
| Propios, 60 a 30 fps en perfil, P90 | 1,09° | 5,12° | 40 ms | 17 ms | 33 ms |

El P90 es el percentil 90 de la diferencia absoluta entre pares con lectura en ambas condiciones. Frente al perfil, desde atrás solo quedaron 210/583 pares comparables para el pico y 267/583 para la meseta, frente a 579/583 para pelvis. La estabilidad simulada de pelvis frente al ángulo de vista describe la proyección. En el video propio ya se observó que su evento puede adelantarse respecto del movimiento marcado. Para la referencia personal de rodilla, emparejar vista y cadencia y expresar la dispersión en grados evita confundir el cambio de cámara con el gesto.

## Piloto NBA

Se cruzaron los 51 recortes BARD preparados por el equipo con el dorsal y el color de la acción anotada. Hubo dos pares del mismo jugador dentro de un mismo partido. Se descartó el par GSW–NYK con dorsal azul 23 porque el plano bajo y los gráficos dificultan leer los apoyos y la extensión. En NYK–ORL se midieron dos tiros de Jalen Brunson (NYK 11, mano izquierda), en la misma vista lateral oblicua elevada, con una sola toma durante cada ventana. Se vieron la pelota, la pierna y el brazo de tiro. El archivo figura a 60 fps, pero el contenido alrededor de la suelta viene en pares casi idénticos. Se conservaron 30 imágenes distintas por segundo y se probó el contacto en los cuadros 89 y 91 (numeración desde cero). El primero corresponde al último par con contacto claro y el segundo al par dudoso antes de la separación clara en el cuadro 93. Se usó la pose RTMW archivada por el visor de BARD. [Anotaciones BARD](https://bodai.unibs.it/basketball-action-recognition/bard/) · [Mano de tiro](https://www.nba.com/news/jalen-brunson-wrist-undergoes-surgery-expected-back-on-court-this-summer)

| Jugada BARD, contacto en cuadro 89 | Rodilla | Codo final | Pico | Meseta 6° | Pelvis |
| --- | ---: | ---: | ---: | ---: | ---: |
| 75 | 114,3° | 176,1° | — | +200 ms | −33 ms |
| 92 | 116,4° | 174,5° | — | +200 ms | — |

Con ancla en 91, la meseta resultó +167 y +200 ms, y la pelvis −67 y +333 ms. El pico se abstuvo en los dos tiros con ambas marcas. Los dos ángulos se mantuvieron a las dos marcas y difirieron entre los tiros 2,2° en rodilla y 1,6° en codo. El par aporta una comprobación para esa cámara. La vista elevada, la sensibilidad de los tiempos a la suelta y la falta de un segundo tirador comparable limitan cualquier generalización a profesionales.

## Datos y reproducción

[Resultados por tiro](por-tiro.csv) · [Medianas, P25, P75, IQR y cobertura por tirador, sesión y cadencia](por-tirador.csv) · [Pares de cámara y cadencia](sensibilidad.csv) · [Piloto NBA y dos anclas](piloto-nba.csv) · [Código](comparar_tiradores.py)

Usar SPL en la revisión enlazada arriba y el entorno del demo con Matplotlib. Reconstruir primero las poses con los comandos de la [prueba de reserva](https://github.com/lucafassio/TPF-CV/blob/3d31eb8b4e84cea11d4f439293e0bfded345c9f7/docs/piloto/llegada-pelvis-reserva/README.md#reproducción) para las tandas 1 y 2, y la [prueba de llegada](../llegada-regla-simple/README.md#datos-y-reproducción) para la tanda 3. Los clips y las poses no se publican. Para reproducir también el piloto NBA se añade `--bard-revision data/bard/revision` con las poses exportadas por `scripts/revision_bard_pose.py`.

```powershell
python docs/piloto/consistencia-tirador/comparar_tiradores.py `
  --spl data/SPL-Open-Data/basketball/freethrow/data `
  --reserva data/llegada-pelvis-reserva `
  --ajuste-marcas docs/piloto/coordinacion-visual/por-tiro.csv `
  --ajuste-poses data/llegada-interpolada `
  --salida data/consistencia-tirador
```

Los números derivados de SPL se distribuyen bajo [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), con atribución a MLSE Sport Performance Lab.
