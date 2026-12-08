# Avisos sensibles a la suelta con RF-DETR

Comparamos tres modos de marcar la suelta sobre los mismos recortes: el estimador habitual, RF-DETR y la marca visual. Lo hicimos con tres chequeos: **Brazo al aro** desde atrás, **Codo estirado** y **Liberación sobre la frente** de perfil.

Resultado:

- Con RF-DETR desaparecen todos los avisos falsos que daba el estimador habitual por mover la suelta.
- Los avisos que persisten aparecen también con la marca visual. Son cuatro codos a menos de 1,5° del umbral de 160° y dos muñecas que en el video quedan a la altura de la frente.
- RF-DETR agregó un solo aviso nuevo: una liberación a −0,9 % en T5-10, con la marca un cuadro antes.
- Cuando la pelota queda oculta y la app recurre a la pose, vuelven los avisos falsos de liberación y de brazo al aro.

## Protocolo

- **Muestra:** 38 recortes de [la planilla de la muestra](muestra.csv).
  - Las 22 tomas de la [auditoría de la suelta automática](../suelta-impacto/README.md): 18 de perfil y 4 desde atrás.
  - Las 7 tomas de la [verificación en el demo](../rfdetr-demo/README.md), para regresión: T1-07, T3-07 y T5-08 de perfil y desde atrás, y T6-08 desde atrás.
  - Seis tiros de perfil que no se habían usado en estas pruebas: T1-09, T3-08, T4-06, T4-08, T5-06 y T5-09.
  - Cinco copias con la pelota oculta entre 20 cuadros antes y 20 después de la marca visual: T1-07, T2-08, T5-07 y T6-08 de perfil, y T3-07 desde atrás.
  - Están incluidos los fallos conocidos: el codo de T5-07 y la altura de T2-02, T2-08 y T6-08.
- **Marca visual:** las tomas de las auditorías usan la marca revisada que ya tenían. En los seis tiros sin usar, el último cuadro de contacto se marcó antes de correr el demo.
- **Gesto:** también antes de mirar la salida, se anotó la [posición de la muñeca al soltar y el codo en el seguimiento](gesto.csv) de los 27 tiros de perfil.
  - Excepción: el gesto de T5-07 se volvió a anotar después de ver la salida y quedó como ambiguo. La planilla indica esa revisión posterior.
  - La dirección del brazo desde atrás se revisó en video después de la corrida.
- **Recortes:** se cortaron sin pérdida, con cada cuadro guardado entero. Se comprobó que fueran idénticos al original píxel por píxel.
- **Condiciones fijas en los tres modos:** la misma pose RTMW, la vista física conocida y las reglas vigentes del demo. Solo cambia el cuadro de suelta.
  - Si RF-DETR no da marca, la corrida usa el estimador habitual y queda registrada como respaldo.
  - Para ocultar la pelota se borraron sus detecciones en ese tramo, tanto para RF-DETR como para el detector habitual.
- **Equipo:** NVIDIA RTX 3050 Laptop de 6 GB, PyTorch `2.14.1+cu126`, ONNX Runtime GPU `1.23.2` y `rfdetr==1.13.0`. Se usaron los mismos pesos `rfdetr_ball_rim_v1.pth` que en la [verificación en el demo](../rfdetr-demo/README.md).
  - Los tiempos no se pueden comparar con los de la RTX 4060.
  - En esta máquina, estimar solo la suelta llevó unos 2,7 s con el modo habitual y 11–13 s con RF-DETR.
- **Código:** [arnés](../../../scripts/validar_avisos_suelta.py) y [resumen](../../../scripts/resumir_avisos_suelta.py). Los recortes y las corridas quedan fuera del repositorio.

## Marca de suelta

En las 33 tomas sin oclusión, RF-DETR dio marca en todas. Quedó a un cuadro o menos de la marca visual en 32 de 33. La excepción es T1-04, a dos cuadros.

El modo habitual quedó a un cuadro o menos en 12 de 33 y erró por 14 cuadros o más en 8. El peor caso fue T6-08 desde atrás, con 44 cuadros tarde. [Marcas por toma](por-toma.csv)

## Avisos por chequeo

En la tabla, un **aviso falso** es una corrección que contradice el gesto anotado. **Persiste** significa que el aviso sigue con la marca visual. **Nuevo** es un aviso que el modo habitual no daba. [Avisos por toma](avisos.csv)

| Chequeo | Tomas | Falsos del habitual | Corregidos con RF-DETR | Persisten con la marca visual | Nuevos con RF-DETR | Abstenciones habitual → RF-DETR |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Codo estirado | 27 de perfil | 8 | 4 | 4 | 0 | 0 → 0 |
| Liberación sobre la frente | 25 de perfil con la muñeca por encima | 7 | 7 | 0 | 1 | 0 → 0 |
| Brazo al aro | 6 desde atrás | 3 | 3 | 0 | 0 | 1 → 0 |

**Codo estirado.** Las 27 tomas tienen el codo estirado en el seguimiento.

- El modo habitual dio «Brazo corto» en cuatro tomas por medir dentro de la carga: T1-07 (121,7°), T1-09 (127,9°), T5-07 (88,8°) y T5-09 (138,8°). Con RF-DETR, las cuatro quedaron entre 166° y 177°, igual que con la marca visual.
- T3-08, T3-09, T5-08 y T6-06 dan «Brazo corto» en los tres modos, con 158,6–159,3°. Ese medio grado a un grado y medio no se distingue a ojo. Son avisos del umbral, no de la suelta.

**Liberación sobre la frente.** Corrige T1-07, T1-09, T2-02, T2-08, T5-08, T5-09 y T6-08. Con la marca habitual, la muñeca quedaba entre 7 y 42 % del largo nariz–tobillos por debajo de la frente. Con RF-DETR quedó por encima en las siete tomas, igual que con la marca visual.

- El aviso nuevo es T5-10. RF-DETR marcó un cuadro antes que la marca visual y la muñeca quedó a −0,9 %. Con la marca visual queda a +2,6 %.
- En T5-08, RF-DETR y la marca visual dan +0,03 %: un acierto justo en el límite.
- En las tomas en que RF-DETR y la marca visual difieren en uno o dos cuadros, la medida cambia hasta 3,8 puntos. Un valor de pocos puntos depende del cuadro exacto.

**Brazo al aro.** La suelta habitual quedó entre 26 y 44 cuadros tarde en T1-07, T3-07 y T6-08. En esos cuadros el brazo ya había bajado, y por eso midió 170–179° y avisó «hacia afuera». En T5-08 no dio veredicto porque la muñeca tapaba la cabeza.

- RF-DETR coincidió con la marca visual en las seis tomas:
  - en rango en T1-07 y T4-05,
  - hacia adentro en T2-02, T3-07, T5-08 y T6-08, entre −9,6° y −30°.
- En los cuadros del seguimiento de T2-02 y T6-08, la mano termina hacia la cabeza, de acuerdo con el aviso hacia adentro. Las tres tomas de regresión repiten la [revisión anterior](../rfdetr-demo/README.md#revisión-de-los-avisos-que-cambiaron).

## Pelota oculta

En las cinco copias, RF-DETR no encontró la pelota y la app recurrió a la pose. La marca quedó a +1 y −4 cuadros en T2-08 y T6-08, +31 en T5-07, +36 en T3-07 y −106 en T1-07.

| Toma | Error de la marca | Avisos con el respaldo por pose | Con la marca visual |
| --- | ---: | --- | --- |
| T1-07 de perfil | −106 cuadros | Liberación falsa (−40,7 %) y codo en rango | Todo en rango |
| T6-08 de perfil | −4 cuadros | Liberación falsa (−8,1 %) | En rango |
| T3-07 desde atrás | +36 cuadros | Brazo al aro «hacia afuera» (172°) | Hacia adentro (−9,9°) |
| T5-07 de perfil | +31 cuadros | Liberación −35,3 %, codo en rango | Liberación −4,2 %, ambigua en el video |
| T2-08 de perfil | +1 cuadro | Todo en rango | Todo en rango |

El codo quedó en rango en las cinco copias. Igual, el modo habitual sin oclusión también usó la pose en T5-09, con la marca 32 cuadros tarde, y dio un codo falso de 138,8°. T6-08 muestra que bastan cuatro cuadros para pasar la liberación de +4,9 % a −8,1 %.

## Decisión

- **Con marca de RF-DETR**, el demo puede dar los tres avisos. En esta muestra no queda ningún aviso falso atribuible a la suelta que la marca visual no repita, salvo la liberación de T5-10, que quedó en el límite.
- **Sin marca de RF-DETR**, el demo se abstiene en Brazo al aro, Codo estirado y Liberación sobre la frente. Esto incluye el respaldo por pose y el modo habitual. En lugar del aviso, muestra «Sin veredicto» y el motivo: la suelta salió de un estimador de respaldo.
  - El respaldo por pose falló en 3 de 5 copias con la pelota oculta y en la toma T5-09 sin ocultar.
  - El modo habitual también se equivocó con la pelota visible: dio codos falsos en T1-07, T1-09 y T5-07, y liberación falsa en T1-07, T1-09, T2-08 y T5-08.
  - El respaldo por la pelota del detector habitual no apareció en esta muestra, porque RF-DETR siempre encontró la pelota cuando estaba visible. Como el mismo detector erró en el modo habitual, se trata igual que el respaldo por pose.
- **Liberación sobre la frente** cerca de cero sigue siendo frágil con RF-DETR, porque un cuadro mueve la medida varios puntos. Fijar un margen de duda exige otros tiros con la muñeca a ambos lados de la frente. Los valores de esta muestra no alcanzan para elegirlo sin ajustarlo a ellos.

Límite de la muestra: casi no hay positivos confirmados. Ninguna toma de perfil tiene un codo corto confirmado y ninguna tiene la muñeca claramente debajo de la frente. Por eso se pueden contar avisos falsos, pero no omisiones.

## Casos ambiguos

- **T5-06 de perfil, liberación.** Empuja desde el pecho y suelta con la muñeca a la altura de la frente. Avisa en los tres modos, con −2,3 % a −6,1 %.
- **T5-07 de perfil, liberación.** La muñeca está en el límite entre la frente y el nacimiento del pelo en el cuadro 3162. Avisa con −4,2 % en RF-DETR y en la marca visual. El gesto se volvió a anotar después de ver la salida.
- **T3-08, T3-09, T5-08 y T6-06 de perfil, codo.** Con 158,6–159,3°, están a menos de 1,5° del umbral. A ojo se ven estirados.
- **T5-10 de perfil, liberación.** Un cuadro de diferencia cambia el estado: −0,9 % con RF-DETR y +2,6 % con la marca visual.
- **T5-08 de perfil, liberación.** Pasa por +0,03 % con RF-DETR y con la marca visual.

## Números del informe

En el informe, la consistencia y la [evaluación de los 19 chequeos](../evaluacion-19.md) usan la marca revisada del video como ancla. Esta prueba no cambia esa ancla, la ventana de medición, las fórmulas, los márgenes ni qué lecturas se aceptan. Por eso las mediciones de referencia y su cobertura se conservan, como pide la [vigencia de los números](../consistencia-tirador/catalogo.md#vigencia-de-los-números).

Solo cambia el resultado de los avisos automáticos, y se actualizó en las filas de los tres chequeos de la evaluación. Los ángulos de T5-07 que cita la evaluación (75,4° y 176,5°) provienen de la versión de la auditoría de suelta. En esta corrida, con la versión vigente, se midieron 88,8° con la marca habitual y 168,4° con la marca visual. Los dos números describen el mismo aviso falso.
