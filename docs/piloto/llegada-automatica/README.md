# Llegada coordinada con suelta automática

**Con la suelta de RF-DETR, la combinación detectó 8 de 8 tempranas y la única tardía confirmada. Los falsos avisos bajaron de 6 a 1 en 13 habituales y ambos avisos dieron veredicto en 29 de 30 tiros.** Se incorpora al flujo En vivo para tomas de perfil cuya suelta proviene de RF-DETR. El respaldo y la marca manual de la app usan la medición por pico.

## Resultados

Cada celda compara el pico vigente durante la prueba con la combinación. En los dudosos se cuentan avisos y la dirección sigue sin confirmar. La sensibilidad cuenta cambios de veredicto al desplazar la suelta un cuadro hacia cualquiera de los dos lados.

| Suelta | Tempranas detectadas de 8 | T6-02 detectada | Falsos avisos en 13 habituales | Avisos en 8 dudosos de P1 | Cobertura de 30 | Cambios con ±1 cuadro |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| RF-DETR | 7 → 8 | En rango → Tardía | 6 → 1 | 7 → 7 | 29 → 29 | 10 → 6 |
| Respaldo del demo | 4 → 7 | En rango → Tardía | 7 → 4 | 3 → 4 | 23 → 26 | 8 → 8 |
| Visual, mismos 30 tiros | 7 → 8 | En rango → Tardía | 6 → 1 | 7 → 7 | 29 → 29 | 8 → 3 |

RF-DETR ubicó los 30 tiros a un cuadro o menos de la marca visual. Entre las tres tempranas de P2, la combinación recuperó T5-08 y conservó T5-09 y T5-10. Ninguna de las ocho tempranas ni T6-02 cambió de veredicto con ±1 cuadro en esa corrida. Hubo cero desacuerdos de dirección en los cuadros centrales. La abstención de la combinación con RF-DETR cayó en un dudoso de P1. El habitual que se abstenía con el pico obtuvo veredicto con la combinación.

El respaldo usó E-BARD en 16 tiros y pose en 14. Con E-BARD, ambos avisos detectaron tres de cuatro tempranas y dieron cero falsos avisos en cinco habituales. Con pose, la combinación pasó de una a cuatro tempranas correctas, detectó T6-02 y redujo los falsos avisos de siete a cuatro sobre ocho habituales. En T1-09 el respaldo por pose eligió una marca 94 cuadros anterior a la visual, y en T2-06 eligió una 41 cuadros posterior. La tasa de falsos avisos con pose justifica acotar la incorporación a RF-DETR.

La comparación por tirador usa los 30 casos con RF-DETR. Las columnas de desfase muestran mediana e IQR en milisegundos, cada una calculada sobre sus propias lecturas válidas. La combinación usa dos eventos, por lo que se conservan las dos medidas.

| Tirador | Tiros | Cobertura, pico → combinación | Pico, mediana / IQR | Regresión, mediana / IQR | Pelvis, mediana / IQR |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 | 10 | 10 → 9 | 133,3 / 25,0 | 109,9 / 23,4 | 16,7 / 33,3 |
| P2 | 4 | 4 → 4 | 150,0 / 58,3 | 115,2 / 10,5 | 33,3 / 8,3 |
| P3 | 16 | 15 → 16 | 266,7 / 200,0 | 22,7 / 223,1 | 33,3 / 166,7 |

### Alcance de la decisión

La validación reserva a un tirador por vez dentro de la misma muestra de tres personas. La única tardía es T6-02 y las tres tempranas de P2 pertenecen a una sola consigna. Quedan siete avisos sobre ocho dudosos de P1 con RF-DETR. La prueba se hizo con tomas de perfil a unos 60 fps. La cobertura y los errores de otras cámaras, cadencias y muestras siguen pendientes de comprobación.

Las cifras de la defensa y los ratios de SPL se documentaron con el pico de rodilla y las marcas de aquella corrida. La etiqueta de la figura identifica ese evento. Las cifras del modo RF-DETR corresponden a las tablas de este documento. [Informe de consistencia](../consistencia-tirador/catalogo.md)

### Verificación en En vivo

El ajuste del demo reúne las 44 trayectorias con pose utilizable y referencia de video. La comprobación pasa videos reales por los manejadores de subida y análisis de En vivo, con el ajuste completo y RF-DETR en GPU. T5-08 recibió el aviso de temprana, T6-02 el de tardía y T3-01 quedó en rango. Esta comprobación verifica la ruta de la app. Los aciertos de validación de la tabla se calculan con el tirador reservado. [Respuestas de la app](verificacion-app.json)

## Muestra y comparación

Se usaron los mismos 50 tiros de perfil de la [prueba de la trayectoria](../llegada-temporal/README.md). Hay 8 tempranas confirmadas, 13 habituales confirmados, una tardía confirmada (T6-02), 8 dudosos de P1 y 20 dudosos o exploratorios de los demás grupos. Se conservó el gesto observado en video como referencia. La consigna no se usó como etiqueta. Los avisos en tiros dudosos se informan aparte de los falsos avisos en habituales.

Para cada tiro se recortaron hasta 99 cuadros antes y 48 después de la marca visual, con los cuadros de los extremos verificados contra el original. Se usó el mismo recorte, cámara y mano para comparar los avisos. Los 22 confirmados y los 8 dudosos de P1 se pasaron por las tres corridas. Los 20 restantes aportaron solo al control visual y al entrenamiento cuando tenían intervalo de fin de extensión. La marca visual se entregó al analizador solo en la corrida manual. El detector automático recibió clips de un tiro entero que ya estaban recortados.

- **RF-DETR activado.** Se usó la marca que devuelve `analisis_auto.analizar_video`. Si RF-DETR se abstiene, el demo pasa a E-BARD (`pelota`) o al brazo (`pose`).
- **Respaldo.** Se corrió el mismo demo con RF-DETR desactivado. Se repitió la estimación en los tiros donde RF-DETR sí entregó una marca. Donde el flujo activado ya tomó el respaldo se reutilizó ese resultado. El resumen separa la fuente efectiva y, para comparar en igualdad de condiciones, también agrupa los mismos tiros que tienen marca de RF-DETR.
- **Visual.** Se entregó como marca manual el primer cuadro del intervalo de último contacto anotado. Este control conserva el seguidor de la app y la misma regla vigente.

El aviso vigente se obtuvo con el medidor del demo, que usa el pico de extensión de rodilla. Para la combinación se conservó la regresión ridge de la prueba anterior (`alpha=10`) y sus curvas de rodilla, pelvis y muñeca a 30 Hz, de 1 s antes a 0,5 s después de la suelta. Se reajustó con la pose del analizador del demo y las marcas visuales de los otros dos tiradores en cada pliegue. El objetivo fue el centro del intervalo visual de fin de extensión de rodilla medido desde la suelta visual. Se congeló cada ajuste para evaluar las tres fuentes y las perturbaciones del tirador reservado. La regla de pelvis conserva la banda de 1,5 puntos y la subida mínima de 4 puntos, en centésimos del largo nariz-tobillo.

Ambas reglas conservan el margen de ±100 ms. Se avisa temprana cuando lo marca la regresión, y tardía cuando lo marca la pelvis. Si marcan errores opuestos o falta alguna de las dos mediciones, la combinación queda «Sin veredicto». Una predicción de la regresión de tardía o de la pelvis de temprana por sí sola no activa un aviso. Se repitió la medición con la referencia corrida un cuadro hacia cada lado. Eso vuelve a anclar el muestreo de pose del demo y conserva la misma fuente de suelta y el mismo ajuste.

## Tablas

- [Por tiro](por-tiro.csv) conserva fuente, vista, cuadro visual, cuadro usado, desfases de los tres medidores y veredictos. Un desfase positivo significa que la suelta precede al evento medido.
- [Sensibilidad](sensibilidad.csv) reúne el resultado central y los dos cuadros vecinos.
- [Resumen](resumen.csv) separa grupos, fuentes, aciertos, omisiones en rango, avisos en el sentido opuesto, falsos avisos, abstenciones, cobertura y tiros cuyo veredicto cambia al menos en uno de los cuadros vecinos. La cobertura cuenta tiros con veredicto, incluidos los que quedan en rango.

## Reproducción

Instalar las dependencias del demo con RF-DETR en CUDA e `imageio-ffmpeg`. Dejar los pesos en `data/modelos` y los videos de perfil originales en una carpeta local. La adquisición guarda clips y pose en `data/llegada-automatica`. El segundo comando solo necesita los datos guardados y el código de la prueba temporal. Se pueden repartir los tiros con `--grupo` y `--grupos`.

```powershell
python docs/piloto/llegada-automatica/adquirir.py --videos data/grabacion/videos
python docs/piloto/llegada-automatica/evaluar.py --modelo scripts/llegada_modelada.json
```
