# Validación de RF-DETR para la suelta

Mantener RF-DETR como opción en GPU, con el estimador habitual como respaldo si RF-DETR se abstiene. En la muestra reservada corrigió dos marcas tardías con avisos de brazo equivocados. La pasada optativa tardó una mediana de 11,2 s en la computadora objetivo.

## Resultados

| Medida | Habitual | RF-DETR |
| --- | ---: | ---: |
| Tomas con marca | 7/7 | 7/7 |
| A un cuadro o menos del control visual | 3/7 | 6/7 |
| En las seis tomas nuevas, a un cuadro o menos | 2/6 | 5/6 |
| Coincidencia exacta | 1/7 | 4/7 |
| Mediana del error absoluto | 3 cuadros (50 ms) | 0 cuadros |
| Filas aplicables con el mismo estado y dirección que el control visual | 59/64 | 64/64 |

RF-DETR produjo sus siete estimaciones sin respaldo. El modo habitual usó pelota en cuatro tomas y pose en tres. RF-DETR todavía quedó dos cuadros antes en T5-08 desde atrás, con oclusión parcial durante la carga. Pasaron las tres pruebas del estimador optativo, incluida la recuperación de la suelta habitual cuando RF-DETR se abstiene. La sustitución de la marca cambió cinco devoluciones. El video respalda dos correcciones en «Brazo al aro» y la dirección del aviso recuperado en otra toma. Los dos cruces de umbral de T5-08 de perfil quedan sin referencia técnica concluyente. «Extensión de codo» y «Altura de liberación» conservaron sus devoluciones en esta muestra.

En el Intel Core i7-13700H con RTX 4060 Laptop GPU, el análisis habitual llevó de 43,0 a 58,7 s por recorte y la pasada optativa auditada llevó de 11,0 a 12,8 s. Son tiempos de cómputo sobre recortes locales, con la vista fijada para comparar devoluciones. La pasada optativa incluye el registro de trayectoria y su tiempo se mide por separado del resto del flujo. Cargar el checkpoint tomó 9,35 s en el proceso de la prueba. La verificación previa del flujo completo en GPU, con clasificación automática de vista, dio 29,6 → 35,0 s en T5-07 de perfil, 22,7 → 26,8 s en T4-05 desde atrás y 36,5 → 33,8 s en T6-02 de perfil. La medición del flujo web final forma parte de la [integración en el demo](https://github.com/lucafassio/TPF-CV/issues/94).

Como referencia, el banco anterior de estimación quedó a un cuadro o menos en 33/33 tomas evaluables con RF-DETR frente a 30/33 con E-BARD y la misma regla de pelota. En esa prueba anterior, mover un cuadro la suelta en T6-01 y T6-02 cambió el aviso de llegada al seleccionar otro máximo de extensión de rodilla. La nueva comparación mide el modo habitual completo, que también puede recurrir a la pose.

## Muestra y protocolo

- Se seleccionaron tres tiros con ambas vistas (T1-07, T3-07 y T5-08) antes de correr los detectores. Se agregó T6-08 desde atrás como control con referencia previa. Son siete tomas de cuatro tiros y tres tiradores de la misma grabación. Las primeras seis tomas quedan fuera del banco anterior de 34 tomas de pelota.
- Se revisó el último contacto aparente cuadro a cuadro, con la mano de tiro como referencia. Hay oclusión parcial de la pelota detrás de la cabeza durante la carga en las tomas traseras. El aro queda detrás de algunos contactos en imagen. La revisión marca la separación visible en cada cámara y conserva observaciones por toma.
- Se usó el escaneo habitual de la app para seguir al tirador y obtener ambas propuestas de suelta en el mismo recorte. La comparación de devoluciones fijó la vista y reutilizó el seguimiento, los modelos y la configuración. Se conservaron las 19 filas en cada condición, incluidas las filas reservadas a la otra vista. Una abstención de RF-DETR conserva el modo habitual. Se guarda su origen.
- Recortes de 195 cuadros a aproximadamente 60 fps y resolución original, codificados sin pérdida RGB. El cuadro original se recupera sumando el cuadro de inicio del recorte. Código de partida `fce42696863a9d0da05f64ddb06f468ec5398f60` con la variante experimental local `--rfdetr-suelta`, RF-DETR Small de ArcVision y el checkpoint `rfdetr_ball_rim_v1.pth` con SHA-256 `15f963e5262072d2127efa83968cdfeaefed578bfc01fcea19b11b3b3d4f3f01`.

## Archivos

- [Comparación por toma](por-toma.csv) con cobertura, cuadros de referencia, error en cuadros y milisegundos, respaldo y tiempos. Un error positivo indica una suelta posterior a la marca visual.
- [Comparación de los 19 chequeos](19-chequeos.csv) con valor, estado, dirección del aviso, abstención y coincidencia con la corrida de marca visual. Para las tasas de coincidencia cuentan las filas aplicables, incluidas las que se abstienen.
- [Trayectoria anterior a la suelta](trayectoria-previa.csv) con tiempo, centro y radio de la pelota asociada a la mano, separación en radios y cantidad de cajas candidatas. Los campos vacíos indican que faltó detectar la pelota o asociarla con una mano visible. Las coordenadas están en píxeles del recorte a resolución original.

La coincidencia con la corrida de marca visual mide el efecto de cambiar la suelta. La revisión del gesto se registra aparte, sin usar la consigna como referencia técnica.

## Revisión de cambios en video

| Toma y chequeo | Cambio de habitual a RF-DETR | Revisión del gesto |
| --- | --- | --- |
| T1-07 desde atrás, brazo al aro | De «Brazo termina hacia afuera» a en rango | El modo habitual marcó el cuadro 173, cuando el brazo de tiro ya había bajado. En el seguimiento inmediato a la suelta, cuadros 139–147, el brazo permanece levantado hacia el aro. Se corrige un aviso falso por medir fuera del seguimiento del tiro. |
| T3-07 desde atrás, brazo al aro | De 171,6° y aviso hacia afuera a −8,1° y aviso hacia adentro | En el cuadro 171 el brazo ya está abajo. Al extenderlo, en los cuadros 134–142, la muñeca derecha termina hacia el centro con respecto al hombro. La dirección hacia adentro coincide con el gesto observado. |
| T5-08 desde atrás, brazo al aro | De sin veredicto a −31,0° y aviso hacia adentro | La muñeca se superpone a la cabeza al principio. En la continuación visible, entre los cuadros 137 y 146, el brazo derecho cruza hacia el centro. La dirección del aviso se ve en video. |
| T5-08 de perfil, llegada coordinada | De +133 ms, extensión tardía, a +100 ms, en rango | La rodilla sigue extendiéndose tras el contacto final, cerca del límite temporal. Los cuadros de la extensión final son muy parecidos entre sí. La revisión confirma la suelta usada por RF-DETR y deja sin confirmar el cruce del umbral de 100 ms. |
| T5-08 de perfil, quiebre del tronco | De 4,9° en rango a 6,2° con aviso hacia adelante | Se ve la inclinación hacia adelante, con poca diferencia entre los cuadros 140 y 141. No hay una medida independiente que confirme el cruce del umbral del aviso. |
