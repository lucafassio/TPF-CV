# RF-DETR en el flujo web del demo

RF-DETR quedó disponible como opción con `--dispositivo cuda --rfdetr-suelta PESOS`. Si se abstiene, la app usa el estimador habitual y deja el origen elegido en `metodo_suelta`. [Cómo activar la opción](../interfaz-demo.md#opción-de-suelta-con-rf-detr-en-gpu)

## Protocolo

- Se volvieron a subir las siete tomas reservadas de la [validación previa](../validacion-rfdetr/README.md), tres de perfil y cuatro desde atrás. Los recortes conservan 195 cuadros a unos 60 fps. Cada toma pasó por `/api/videos` y `/api/analisis` desde el flujo normal de En vivo, con clasificación automática de vista y la regla de llegada vigente.
- El control usó el mismo analizador, con seguimiento y clasificación de vista activos, y recibió el último cuadro de contacto anotado en el video. La marca de control se suministró en el analizador desde el servidor de prueba y quedó registrada como `manual`. Los tres modos corrieron en la misma computadora.
- El tiempo es el que devolvió `/api/analisis` por toma. Incluye seguimiento, estimación de suelta y cálculo de devoluciones. La carga inicial del servidor y la preparación del video durante la subida quedan fuera del tiempo indicado. Equipo Intel Core i7-13700H y NVIDIA RTX 4060 Laptop GPU, con PyTorch `2.9.1+cu128`, ONNX Runtime GPU `1.23.2` y `rfdetr==1.13.0`.
- Versión probada de la [integración](https://github.com/lucafassio/TPF-CV/commit/099e7ed9171ae9135f3d6185451493a6af723252). Pesos de RF-DETR Small de ArcVision `rfdetr_ball_rim_v1.pth`, SHA-256 `15f963e5262072d2127efa83968cdfeaefed578bfc01fcea19b11b3b3d4f3f01`. [Publicación de los pesos](https://github.com/rish-mishra/ArcVision/releases/tag/model-v1)

## Resultados

| Medida | Habitual | RF-DETR |
| --- | ---: | ---: |
| Tomas con marca | 7/7 | 7/7 |
| A un cuadro o menos del control visual | 3/7 | 6/7 |
| Coincidencia exacta del cuadro | 1/7 | 4/7 |
| Mediana del error absoluto | 3 cuadros | 0 cuadros |
| Filas aplicables con el mismo estado y dirección que el control manual | 59/64 | 64/64 |
| Mediana del tiempo de análisis | 49,07 s | 56,89 s |
| Rango del tiempo de análisis | 42,79–62,84 s | 47,88–68,05 s |

Las siete tomas recibieron la vista física correcta en ambos modos automáticos. El modo habitual usó `pelota` en cuatro y `pose` en tres. Las siete marcas de la opción salieron de `pelota-rfdetr`, incluida T5-08 desde atrás, que quedó dos cuadros antes del último contacto visual con oclusión parcial en la carga. La apertura del servidor tardó 0,71 s en modo habitual y 5,07–7,19 s en los dos arranques con RF-DETR. El servidor optativo se reinició durante la serie porque el registro de la prueba se bloqueó al acumular salida. La tabla conserva las cuatro tomas completadas antes del reinicio y las tres restantes tras redirigir ese registro a disco.

## Revisión de los avisos que cambiaron

| Toma y chequeo | Habitual → RF-DETR | Revisión del gesto |
| --- | --- | --- |
| T1-07 desde atrás, brazo al aro | Hacia afuera → en rango | En el cuadro 173, donde marcó la suelta el modo habitual, el brazo ya estaba abajo. Entre los cuadros 139 y 147 sigue levantado hacia el aro. El cambio elimina el aviso falso. |
| T3-07 desde atrás, brazo al aro | Hacia afuera (171,6°) → hacia adentro (−8,1°) | En el cuadro 171 el brazo ya está abajo. Entre los cuadros 134 y 142 la muñeca termina hacia el centro con respecto al hombro. El cambio recupera la dirección observada. |
| T5-08 desde atrás, brazo al aro | Sin veredicto → hacia adentro (−31,0°) | La muñeca queda oculta por la cabeza en el inicio de la extensión. Entre los cuadros 137 y 146 se ve al brazo continuar hacia el centro. El cambio recupera ese aviso. |
| T5-08 de perfil, llegada coordinada | Extensión tardía (+133 ms) → en rango (+100 ms) | La rodilla sigue extendiéndose después del contacto final marcado en el cuadro 135. La extensión está cerca del límite de 100 ms y el cruce de ese umbral queda sin confirmación visual. |
| T5-08 de perfil, quiebre del tronco | En rango (4,9°) → hacia adelante (6,2°) | La inclinación hacia adelante se ve en los cuadros 140 y 141. El cruce del umbral angular queda sin una medida independiente. |

La extensión del codo y la altura de liberación conservaron el estado y la dirección en las tres tomas de perfil.

## Evidencia por tiro

- [Comparación por toma](por-toma.csv) con vista detectada, cuadro de suelta, origen, error respecto del control en cuadros y milisegundos, respaldo y tiempo de análisis. Un error positivo indica una marca posterior al contacto visual.
- [Comparación de los 19 chequeos](19-chequeos.csv) con valor, estado, dirección del aviso y abstención por modo. En una toma de una sola cámara, las filas que la app agrupa bajo «Falta esa cámara» aparecen como `sin-camara`. La coincidencia considera el estado y la dirección en las filas aplicables a la vista física, incluidas las abstenciones. La revisión del gesto aporta un control adicional para los cambios de aviso.

## Respaldo

En una copia de T5-08 de perfil se taparon las detecciones de pelota entre los cuadros 116 y 157 alrededor de la suelta. Con RF-DETR activado, la app respondió con `metodo_suelta: pose` y 12 chequeos de perfil. La marca de respaldo fue el cuadro 153 frente al 135 en la toma sin tapar, una diferencia de 300 ms. El caso confirma que la app recurre a la pose y muestra el error que puede conservar ese respaldo con la pelota oculta.

Para probar la falta de señal, se repitió el cuadro 80 de la misma toma durante 195 cuadros. La app encontró al tirador y devolvió HTTP 400 con «No se pudo ubicar la suelta: no se ve la pelota ni el brazo de tiro». La respuesta no incluyó chequeos. Se verificó también que activar RF-DETR en CPU devuelve un error de configuración al arrancar. Pasaron las 149 pruebas de análisis, chequeos y servidor.
