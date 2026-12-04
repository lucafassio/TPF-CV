# Evaluación de la suelta automática del demo

## Qué se midió

Se evaluó el analizador publicado en [`06eb8dd`](https://github.com/lucafassio/TPF-CV/tree/06eb8dddc0a306065d7ac3b9fadcd42c9e644967). El analizador recibió un solo tiro por clip, sin marca temporal ni vista de entrada. Usó el método publicado de barrido a 10 Hz y ajuste cuadro a cuadro. E-BARD corrió en CPU y los modelos de persona y pose en CUDA. La selección del clip usó el registro para rodear el tiro y varió el contexto antes y después de la suelta. Los cuadros se extrajeron sin pérdida y los índices se expresan respecto del original. Para cada clip se verificaron el número de cuadros y la correspondencia de la primera y la última imagen con el original.

La muestra tiene **22 tomas** de alrededor de 60 fps, con 18 de perfil y cuatro desde atrás. Incluye los seis tiros de perfil del desarrollo anterior, seis de reserva y seis adicionales, uno por tanda. Las cuatro tomas desde atrás corresponden a esos mismos tiros. Se revisó a simple vista, cuadro a cuadro, el último contacto aparente de la pelota con la mano de tiro. En T1-02 desde atrás, el solapamiento deja dos cuadros posibles (681–682). Esta toma cuenta para cobertura y queda fuera del error y de la comparación de devoluciones con referencia única.

[Marcas, límites de los clips y métodos por toma](suelta-main.csv). Los errores en milisegundos se calculan con los tiempos del original para las marcas de cuadro. Para el registro se usa el segundo consignado. El error en cuadros usa el redondeo del demo para convertir ese segundo.

Se comparó también el catálogo completo de **19 chequeos** de la revisión de cinco chequeos (base [`b2d7773`](https://github.com/lucafassio/TPF-CV/tree/b2d7773f2e359d691bfbe75dbb97c6a6bd08a17b)). Para aislar el efecto de la marca, las corridas de los 19 usaron cada original con la vista conocida de la grabación, la misma mano, los mismos modelos y la misma configuración. Solo varió la marca (registro, revisión visual, o detector de `main`). La prueba de detección sí ejecutó la aplicación publicada con su selección de vista y tirador. [Las 19 filas de cada toma y las tres fuentes de marca](chequeos-main.csv).

## Comparaciones del detector

En el ensayo inicial con ventana aproximada, probar una máscara rectangular alrededor de la muñeca con E-BARD a igual escala y confianza de 0,25 no recuperó sueltas. El cuadro completo y la máscara con puntas de los dedos estimaron 5 de 12 tiros de perfil; las cinco marcas quedaron a un cuadro o menos. Con muñeca y máscara fueron 4 de 12. Todos se abstuvieron en las cuatro tomas traseras. [Comparación y motivos por tiro](comparacion-zona.csv).

En un ensayo adicional con los mismos clips completos, reducir la confianza de E-BARD a 0,07 y exigir un tramo ascendente coherente de la pelota toleró huecos breves cerca de la separación. Esa variante experimental dio 18/18 de perfil, 17/18 a un cuadro o menos, y 3/4 desde atrás, las tres a un cuadro o menos de una referencia única. La vista trasera con contacto ambiguo quedó sin estimación. [Tabla de la variante experimental](seguimiento-experimental.csv).

### Resultados de la versión publicada

| Vista y marca | Cobertura | A un cuadro o menos, sobre referencias únicas disponibles | Error mediano absoluto |
| --- | ---: | ---: | ---: |
| Perfil, registro | 18/18 | 3/18 | 3,5 cuadros · 59,0 ms |
| Perfil, demo publicado | 18/18 | 10/18 | 1 cuadro · 16,7 ms |
| Perfil, rama de pelota | 11/18 | 9/11 | 1 cuadro · 16,7 ms |
| Perfil, respaldo por pose | 7/18 | 1/7 | 3 cuadros · 50,0 ms |
| Atrás, registro | 4/4 | 1/3 | 4 cuadros · 73,3 ms |
| Atrás, demo publicado | 4/4 | 3/3 | 1 cuadro · 16,7 ms |

De perfil, el demo quedó dentro de dos cuadros en 12/18. Dentro de un cuadro quedaron 5/6 de desarrollo, 2/6 de reserva y 3/6 de los adicionales. El mayor error fue T2-02 (+41 cuadros, +683 ms, pose). Con el recorte corto del mismo tiro, la API había identificado correctamente el cuadro 117 del recorte (1,950 s, pelota). Con el clip de esta evaluación eligió un cuadro en que el brazo ya bajaba. En T5-07 el método de pelota eligió 3148, 14 cuadros antes del contacto final (−233 ms), cuando el tirador todavía sostenía la pelota en la carga. En T2-08 se adelantó seis cuadros (−100 ms). En la trasera ambigua eligió 670 por pose, al menos once cuadros antes del intervalo visual posible.

El clasificador de vista devolvió perfil en 17/18 tomas de perfil y oblicua en la restante. También devolvió oblicua en las cuatro tomas desde atrás. La aplicación asigna los chequeos de perfil a la vista oblicua, de modo que en estas cuatro corridas no llegó a ejecutar los chequeos traseros. El error de clasificación se observó por separado de la precisión de la marca. En tres de esas tomas, la suelta seguía estando a un cuadro o menos.

El ajuste posterior [`8a7679b`](https://github.com/lucafassio/TPF-CV/commit/8a7679b65f7c88adbb5bfebc30015ae2d0e23c93) cambió los umbrales y la orientación de la vista, y mantuvo el detector de suelta. Al ejecutar ese clasificador sobre las poses guardadas del muestreo anterior a la suelta, clasificó las 18 vistas de perfil y las cuatro traseras como correspondía. También pasaron las 43 pruebas de `analisis_auto`. La comprobación usa las poses guardadas y todavía queda verificar la ruta completa de los chequeos traseros con esa versión.

## Cambios en las devoluciones

Con vista fija correcta, se compararon 237 filas aplicables de las 21 tomas con referencia visual única. La marca del registro coincidió en estado con 214 de las 237 filas de la corrida revisada. La publicada coincidió con 212 de 237. Frente a la marca revisada, hubo 25 cambios de estado con la publicada. La auditoría visual confirmó cinco devoluciones erróneas, ocho filas pasaron a sin veredicto y doce cambios quedaron sin evidencia visual suficiente para juzgar el resultado. La comparación toma la corrida con suelta revisada como control del efecto de la marca. La auditoría del video permite confirmar solo algunos casos.

Frente al registro, hubo 27 cambios de mensaje o estado en 244 filas aplicables, incluida la toma de suelta ambigua. Se confirmó una corrección de un error (altura de liberación en T6-09) y una devolución recuperada (pie adelantado en T2-02). Se confirmaron tres nuevos errores de devolución o de dirección del aviso (llegada en T2-02, codo estirado en T5-07 y altura de liberación en T6-08). Cinco cambios pasaron a sin veredicto y 17 quedaron sin referencia concluyente. Las advertencias erróneas de altura en T2-02 y T2-08 ya aparecían con el registro y se conservaron.

| Caso | Auditoría del video |
| --- | --- |
| T2-02, altura y llegada | La muñeca supera la frente al soltar en 598. El brazo viene bajando en 639. La rodilla se aproxima a la extensión entre 600 y 607. El aviso automático de que se extendió **antes** de soltar contradice la secuencia, aunque el tramo visual cruza el margen de 100 ms. |
| T2-02, pie adelantado | El demo recuperó una lectura de 5,4 % en el cuadro 581. En los cuadros 580–581 se ve el pie de tiro unos 5–6 % adelantado, dentro del rango de 3,9–6,6 %. |
| T2-02, codo y brazo final | La marca tardía mide un segmento de la bajada del brazo. El rango visual anterior de altura final (43–47°) cruza el borde de 45°. Se pudo confirmar el error de ventana. La anatomía proyectada no da suficiente precisión para certificar ambos cambios de estado cerca de los umbrales. |
| T2-08, altura, brazo final y llegada | En 3370 la muñeca ya está encima de la frente. En 3364 todavía está al nivel de la cara. El brazo cambia de altura durante el seguimiento. La llegada pasó a sin veredicto al anticipar la ventana; el video muestra que la pierna sigue extendiéndose después de soltar. |
| T5-07, codo y llegada | En 3148 el codo todavía está en la carga. Entre 3164 y 3168 se ve el brazo casi recto. El aviso de codo corto de 75,4° no describe el seguimiento. La rodilla se acerca a la extensión entre 3166 y 3170, cerca del umbral de 100 ms desde la suelta real. La dirección del aviso de llegada es plausible, pero el desfase de 333 ms no coincide con ese tramo. |
| T6-08 y T6-09, altura | En T6-08 la muñeca está por debajo de la frente en 3406 y por encima en la suelta de 3410. En T6-09 la muñeca está por encima en 3927. La marca automática de 3930 conservó el resultado en rango y corrigió el aviso que daba el registro de 3925. |
| T1-02, T2-05, T3-06, T4-05 y T4-09, llegada | La rodilla se mantiene casi extendida durante varios cuadros. En los casos de cambio, el momento exacto respecto de ±100 ms requiere marcar el tramo y sus puntos de cadera, rodilla y tobillo. Las mediciones de toda la muestra quedan en el CSV. |
| T4-05 atrás, brazo al aro y mano de apoyo | Con la vista correcta, la marca automática de 1988 pasó al mismo estado del brazo que la referencia de 1989. La lectura de referencia fue −4,8°, a 0,2° del umbral. El video no distingue ese margen con precisión. La palma pasó a sin veredicto al cambiar un cuadro. En la aplicación publicada, la clasificación oblicua impidió que estos chequeos traseros se ejecutaran. |

## Decisión

Se puede operar el demo sin marcar la suelta. Los resultados justifican evitar avisos que dependen de una suelta dudosa. Conviene contrastar el seguimiento de pelota que admite huecos y abstenerse cuando el único respaldo es un pico del codo sin una transición visible. Para verificar el ajuste, usar clips reservados con distinta entrada y salida, la referencia cuadro a cuadro y los cambios de aviso en las mismas corridas. El ajuste de vista ya clasificó bien las cuatro tomas traseras al repetir esa etapa. Falta verificar la ruta completa con ese ajuste en la computadora de la defensa. La evidencia de este informe cubre clips de un tiro a alrededor de 60 fps.
