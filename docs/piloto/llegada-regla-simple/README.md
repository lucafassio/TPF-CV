# Llegada coordinada con suelta visual

La subida de pelvis separó los casos de este tirador. Detectó T6-02, la única suelta tardía confirmada y parte del ajuste, y acertó los ocho tiros reservados a 30 y 60 fps con los dos métodos de recorte. La meseta de rodilla a 6° también acertó esos ocho tiros con la marca principal y dejó T6-02 en rango. La pelvis ubica su evento entre 117 y 150 ms antes del inicio del intervalo visual de fin de subida de T6-02, según recorte y cadencia. La decisión es mantener el aviso vigente del demo y conservar la pelvis como señal exploratoria.

## Comparación

Se usaron los dos originales de perfil a 60 fps, los 20 tiros del tirador P3 y las [marcas de último contacto y postura](../coordinacion-visual/por-tiro.csv). Se fijó como marca principal el primer cuadro del intervalo de último contacto. Los grupos fueron ajuste (5 habituales, 2 tempranos y 1 tardío), reserva interna (5 habituales y 3 tempranos) y 4 exploratorios. Los dos grupos confirmados comparten sesión y tirador. La reserva carece de sueltas tardías confirmadas.

RTMW estimó pose por cuadro. YOLOX ubicó al tirador en la zona visible de cada toma. Para comprobar cuánto influye el recorte de pose, se repitió RTMW con cajas de esa misma persona cada 6 cuadros, interpoladas y ampliadas con la función del demo. Los dos métodos usan los originales y conservan la marca de video. La repetición usa el mismo interpolador de cajas que la app. La posición de la rejilla de ese escaneo, los videos y la selección inicial del tirador corresponden a esta prueba.

En la ventana del demo (unos 750 ms antes y 400 ms después) se calcularon los siguientes eventos en la misma pose de cada condición:

- **Pico actual.** Primer máximo local dentro de 3° del máximo de extensión de la rodilla de tiro, con la implementación del demo.
- **Mesetas de 3° y 6°.** Primer ingreso tras el fondo de flexión a una banda de 3° o 6° del máximo del tramo, con al menos 60 ms consecutivos dentro de la banda. Se conservó la exigencia de 10° de apertura desde el fondo.
- **Fin de subida de pelvis.** Primer ingreso sostenido de la altura del punto medio de las caderas a 1,5 puntos porcentuales de su máximo desde el fondo, con al menos 60 ms en la banda y una subida mínima de 4 puntos porcentuales. La escala por ventana es la mediana del largo proyectado nariz–centro de tobillos. Se mide el eje vertical de la cámara, que estaba fija.

Las curvas usan la media móvil de tres muestras del demo. Eso cubre dos intervalos de unos 33 ms a 30 fps y dos de unos 17 ms a 60 fps. Se conserva el desfase `evento − suelta` y el margen inclusivo de ±100 ms. Un aviso con valor positivo señala suelta temprana y uno con valor negativo, suelta tardía. Para cada marca visual plausible también se probaron desplazamientos de ±1 y ±2 cuadros del original. Con la rejilla anclada a la marca se recalcularon la ventana y los eventos. Con la rejilla fija a la primera marca se movió solo el tiempo de la suelta y se reutilizaron los instantes de pose.

## Ajuste y reserva interna

Los conteos usan las marcas principales a ±100 ms. Dentro de cada celda, los dos valores corresponden a 30 y 60 fps. Los habituales acertados quedan en rango. El ajuste de tempranos dio 2/2 con cada medida en ambas cadencias y ambos recortes.

| Cajas de pose | Medida | Habituales de ajuste en rango / 5 | T6-02 en ajuste (30 y 60 fps) | Tempranos reservados acertados / 3 | Falsos avisos en habituales reservados / 5 |
| --- | --- | --- | --- | --- | --- |
| Densas | Pico | 2 y 4 | Aviso opuesto, omisión | 3 y 3 | 2 y 3 |
| Densas | Meseta 3° | 4 y 3 | Dos omisiones | 3 y 3 | 2 y 2 |
| Densas | Meseta 6° | 5 y 4 | Dos omisiones | 3 y 3 | 0 y 0 |
| Densas | Pelvis | 5 y 5 | Dos aciertos | 3 y 3 | 0 y 0 |
| Interpoladas | Pico | 2 y 2 | Dos omisiones | 2 y 3 | 3 y 3 |
| Interpoladas | Meseta 3° | 3 y 3 | Omisión, aviso opuesto | 3 y 3 | 4 y 3 |
| Interpoladas | Meseta 6° | 5 y 5 | Dos omisiones | 3 y 3 | 0 y 0 |
| Interpoladas | Pelvis | 5 y 5 | Dos aciertos | 3 y 3 | 0 y 0 |

En la reserva, el pico se abstuvo en un temprano a 30 fps con cajas interpoladas (T6-10). Las demás celdas de reserva tuvieron cero omisiones, cero abstenciones y cero avisos opuestos en los tempranos. Con perturbaciones, la pelvis conservó el aviso de los ocho reservados en ambas cadencias y rejillas con los dos recortes. La meseta de 6° mantuvo el aviso de los tres tempranos y cruzó el margen en el habitual T3-10. El pico cambió en 3–4 tiros reservados con la rejilla anclada a la marca y en 2–3 con la fija, según recorte y cadencia.

La banda de 6° llevó el evento de rodilla hacia el intervalo visual en T6-02, pero la separación quedó en 33–67 ms con la marca principal. En una segunda pasada, con las mismas poses, el margen de 75 ms sumó un falso aviso habitual en reserva y siguió omitiendo el tardío de ajuste con esa meseta. Con la pelvis, 75, 125 y 150 ms dieron el mismo recuento central que 100 ms para las dos cadencias y los dos recortes. Se conserva 100 ms como referencia.

## Lectura por tiro

Valores en milisegundos con las cajas densas y la marca principal. Las celdas muestran 30 y 60 fps en ese orden. **E** significa aviso de suelta temprana, **T** aviso de suelta tardía y **R** en rango. El redondeo muestra algunos desfases cercanos a 100 ms como `100` aunque el aviso usa el valor completo.

| Tiro | Pico | Meseta 3° | Meseta 6° | Pelvis |
| --- | --- | --- | --- | --- |
| T6-05, dudoso | +67 R / −33 R | −33 R / −33 R | −67 R / −83 R | −133 T / −117 T |
| T6-01, dudoso | +300 E / +33 R | +33 R / +150 E | −33 R / −33 R | −167 T / −150 T |
| T6-03, dudoso | +33 R / +17 R | 0 R / 0 R | −33 R / −50 R | −100 R / −100 R |
| T6-04, compatible con habitual | +100 R / +100 R | +33 R / +33 R | +33 R / +17 R | +33 R / +17 R |
| T6-02, tardío de ajuste | +200 E / +33 R | 0 R / −17 R | −67 R / −50 R | −300 T / −300 T |

![Curvas de rodilla y altura de pelvis, marcas visuales y eventos automáticos en cinco tiros](curvas-llegada.svg)

- **T6-05.** Aunque la pierna se ve casi extendida ocho cuadros antes de soltar, el pico y las dos mesetas quedaron en rango con la marca principal en todas las corridas. La pelvis dio aviso tardío y volvió al rango al mover la marca. La meseta de 6° también llegó a aviso tardío en una perturbación a 60 fps con cajas densas.
- **T6-01.** La meseta de 6° precedió a la suelta y quedó estable en rango. La de 3° llegó a aviso temprano según rejilla y cadencia. Con cajas interpoladas el pico pasó de +300 a +33 ms a 30 fps, estable en rango con perturbaciones. La pelvis dio aviso tardío con todas las perturbaciones en las cajas densas y a 60 fps con las interpoladas. Con las interpoladas a 30 fps también hubo casos en rango.
- **T6-03.** La meseta de 6° se sostuvo en rango. La pelvis cruza el margen con pequeñas variaciones en la suelta. La meseta de 3° puede avisar temprano a 30 fps al mover la rejilla. Con cajas interpoladas a 30 fps el pico alternó entre en rango, temprano y abstención al moverla, y llegó a +367 ms con la marca principal. Con el recorte de la corrida web previa había dado +33 ms. [Corrida web previa](../coordinacion-visual/README.md#capturas-con-la-rodilla-casi-extendida-y-la-pelota-en-mano)
- **T6-04.** En la misma pose, cambiar la marca aproximada de 1464 a la visual de 1468 dejó fijo el cuadro del pico en 1474. El desfase bajó de +166,6 a +99,9 ms y el aviso pasó a en rango. El pico vuelve a avisar temprano si se adelanta la suelta dentro de las perturbaciones. Con la marca visual, las tres alternativas dieron 17–50 ms y conservaron el rango en todas las repeticiones.
- **T6-02.** La marca aproximada de 624 dio +66,7 ms con el pico a 30 fps en ambos recortes. En 627, el pico quedó en +200 ms con las cajas densas por el cambio de rejilla y en +33 ms con las interpoladas. La pelvis dio aviso tardío en todas las perturbaciones y quedó entre −267 y −300 ms en las cuatro corridas con la marca principal. La revisión visual puso el fin de subida en los cuadros 618–625, unos −150 a −33 ms. El criterio automático detecta la dirección del desvío y adelanta el evento respecto del intervalo visual.

## Decisión

La pelvis queda como indicador de dirección para futuras pruebas. El aviso se mantiene en el demo porque el único tardío pertenece al ajuste y el indicador de pelvis se adelanta al evento que pretende medir. Los tres tardíos dudosos de la tanda 6 siguen siendo exploratorios. Los 20 tiros con consigna habitual de las tandas 1 y 2, de los otros dos tiradores, podrían aportar controles de falsas alarmas con una lectura visual del contacto y de la subida. La evaluación de detección tardía requiere otro ejemplo confirmado fuera de T6-02. La muestra revisada tampoco permite comparar de forma separada por tirador un Random Forest o una red temporal.

## Datos y reproducción

- [Sensibilidad con cajas densas](sensibilidad.csv) y [con cajas interpoladas](sensibilidad-interpoladas.csv).
- [Conteos con cajas densas](resumen.csv) y [con cajas interpoladas](resumen-interpoladas.csv).
- [Extracción de pose](extraer_pose.py) y [cálculo y gráficos](comparar.py).

Desde la raíz del repo, con los modelos instalados en `data/modelos` y los originales en `data/grabacion/clips`, ejecutar en PowerShell con el mismo entorno del demo y Matplotlib. La extracción acepta `--dispositivo cpu` en equipos sin CUDA.

```powershell
$env:PYTHONPATH = 'scripts'
$prueba = 'docs/piloto/llegada-regla-simple'
$marcas = 'docs/piloto/coordinacion-visual/por-tiro.csv'
python "$prueba/extraer_pose.py" data/grabacion/clips $marcas data/modelos data/llegada-densa
python "$prueba/extraer_pose.py" data/grabacion/clips $marcas data/modelos data/llegada-interpolada --cajas-referencia data/llegada-densa
python "$prueba/comparar.py" $marcas data/llegada-densa data/llegada-resultados-densos
python "$prueba/comparar.py" $marcas data/llegada-interpolada data/llegada-resultados-interpolados
```
