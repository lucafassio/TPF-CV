# Llegada coordinada. Revisión visual de perfil

De los diez tiros con consigna de coordinación de P3, cinco muestran suelta temprana (T6-06 a T6-10) y uno muestra suelta tardía (T6-02). T6-04 es compatible con los habituales. T6-01, T6-03 y T6-05 muestran las piernas casi estiradas con la pelota todavía en mano. El instante exacto en que termina la extensión sigue siendo sensible al criterio de lectura. Los diez tiros habituales de la tanda 3 sirven como controles del mismo tirador. La clasificación describe esta grabación y depende de las marcas visuales de la extensión.

| Tiro | Consigna | Gesto observado | Suelta menos fin de extensión, en cuadros | Uso |
| --- | --- | --- | ---: | --- |
| T6-01 | Tardía | Dudoso, extensión gradual | −1 a +8 | Exploratorio |
| T6-02 | Tardía | Tardía confirmada | +8 a +15 | Ajuste |
| T6-03 | Tardía | Dudoso, diferencia pequeña | −1 a +3 | Exploratorio |
| T6-04 | Tardía | Compatible con habitual | −6 a −2 | Exploratorio |
| T6-05 | Tardía | Dudoso, diferencia pequeña | −1 a +3 | Exploratorio |
| T6-06 | Temprana | Temprana confirmada | −17 a −12 | Ajuste |
| T6-07 | Temprana | Temprana confirmada | −19 a −14 | Ajuste |
| T6-08 | Temprana | Temprana confirmada | −18 a −13 | Reserva interna |
| T6-09 | Temprana | Temprana confirmada | −19 a −13 | Reserva interna |
| T6-10 | Temprana | Temprana confirmada | −21 a −15 | Reserva interna |

Los diez habituales abarcan de −6 a +1 cuadros al tomar los extremos de sus intervalos (aprox. −100 a +17 ms). En T6-02 la rodilla ya se ve casi estable mientras el tirador conserva la pelota. La suelta queda entre +8 y +15 cuadros respecto del fin de extensión (aprox. +133 a +250 ms). En los cinco tempranos, la rodilla sigue extendiéndose claramente después de soltar (entre 12 y 21 cuadros de separación según el tiro). En T6-03 y T6-05 las ventanas se pisan o quedan cerca del rango habitual. En T6-01 cuesta fijar el fin de una extensión gradual. Estos casos se conservan como ejemplos exploratorios, fuera de las cuentas de aciertos y errores.

## Cómo se hicieron las marcas

Se revisaron los dos originales de perfil del [registro de grabación](../../grabacion/tiros.csv) a unos 60 fps. Se empezó por T6-03 a T6-05. Un observador anotó el último contacto aparente de la mano de tiro y el primer cuadro con separación clara, el paso a una extensión de rodilla visualmente estable y, por separado, el fin de la subida visible de pelvis tomando como referencia la cintura del pantalón. Se inspeccionó el contacto cuadro a cuadro y la postura en pares de cuadros alrededor de la transición. Las marcas de rodilla y pelvis son intervalos de lectura de una proyección 2D de perfil. La ropa, la superposición de las piernas y el movimiento gradual limitan su precisión.

Los índices empiezan en cero y corresponden al archivo original. Se cotejaron las marcas de contacto con la [revisión previa de cancha](../demo-rodilla.md#validación-en-cancha). La revisión conserva intervalos cuando el borde de la pelota y los dedos resultan ambiguos, como en T6-09 y T6-10. La columna de pelvis señala la estabilización visible de la subida por separado, incluso cuando su intervalo se solapa con el de rodilla. La diferencia se calcula como `[contacto_mín − rodilla_máx, contacto_máx − rodilla_mín]`. Los milisegundos son aproximados a 60 fps. El signo positivo indica suelta posterior a la extensión y es el inverso del que usa el demo.

[Marcas, intervalos, visibilidad y uso de los 20 tiros](por-tiro.csv)

## Contraste con el aviso base

Se consultaron los avisos de la [evaluación de los 19 chequeos](../evaluacion-19.md) después de fijar las marcas. La corrida base avisó en la dirección esperada en los cinco tempranos. Dio «en rango» en T6-02 con la suelta aproximada en el cuadro 624 (+66,7 ms en la convención del demo), mientras que en video el último contacto queda en 627–628. En T6-04 avisó que la rodilla termina de extenderse después de soltar (+166,6 ms), aunque la separación vista en el video entra en el rango habitual de P3. Entre los diez habituales del mismo tirador, hubo cuatro avisos de rodilla después de soltar, cinco en rango y una abstención. La corrida base combina una marca de suelta que en general era aproximada con el pico del estimador de pose. Separar ambos efectos requiere compararlos con la misma marca visual.

## Segunda lectura de los cinco intentos tardíos

Se volvieron a revisar las secuencias de perfil con el encuadre fijo, mirando por separado la rodilla y el ascenso visible de la cintura. La diferencia de pelvis se calculó con los extremos de las marcas de contacto y fin de subida, igual que para la rodilla.

| Tiro | Suelta menos fin de extensión de rodilla | Suelta menos fin de subida de pelvis |
| --- | ---: | ---: |
| T6-01 | −1 a +8 cuadros | −5 a +5 cuadros |
| T6-02 | +8 a +15 cuadros | +2 a +10 cuadros |
| T6-03 | −1 a +3 cuadros | −5 a +2 cuadros |
| T6-04 | −6 a −2 cuadros | −11 a −4 cuadros |
| T6-05 | −1 a +3 cuadros | −5 a +1 cuadros |

T6-01 es el candidato dudoso más cercano a una suelta tardía respecto de la rodilla. La extensión se vuelve gradual cerca de la suelta y el intervalo del fin de la subida de la pelvis atraviesa ese mismo momento. T6-03 y T6-05 también admiten una diferencia breve, con intervalos que incluyen la coincidencia. En T6-04 se ve que la pierna sigue estirándose y la pelvis sigue subiendo al soltar. En T6-02 la mano conserva la pelota después de que la rodilla y la pelvis se ven estables. «Confirmada» indica que el orden queda claro con estas marcas de video.

## Capturas con la rodilla casi extendida y la pelota en mano

Se ubicaron las tres capturas en el original de perfil por coincidencia del fondo y del gesto. En las tres, el tirador ya muestra las piernas casi rectas, conserva la pelota en la mano y todavía tiene el brazo de tiro flexionado. La distancia que sigue es desde la captura hasta el último contacto visible. El inicio de la postura mostrada puede ser anterior a la captura.

| Tiro | Cuadro de la captura | Último contacto | Tiempo entre ambos a 60 fps |
| --- | ---: | ---: | ---: |
| T6-01 | 146–148 | 152–153 | 4–7 cuadros (67–117 ms) |
| T6-03 | 1002 | 1008 | 6 cuadros (100 ms) |
| T6-05 | 2037 | 2045 | 8 cuadros (133 ms) |

Las capturas aportan evidencia de la secuencia que interesa detectar. La revisión anterior ubicaba el final de la subida y la estabilización de la rodilla, que pueden ocurrir después del primer tramo en que las piernas ya se ven casi extendidas. Para los tres tiros, comparar el inicio sostenido de la extensión con el máximo local que elige el código. Mantener el último contacto visual fijo al comparar las señales de rodilla.

## Repetición con RF-DETR y con la suelta visual

Se corrió el mismo análisis del demo a partir de los tres clips de perfil guardados en Pruebas. Primero se habilitó RF-DETR. En una segunda pasada se entregó al análisis el último contacto visual en forma manual. Los cuadros de las dos corridas están expresados en el original de perfil. Los desfases de la tabla son los del demo, donde un valor positivo indica que el máximo de rodilla que eligió el código llegó después de la suelta.

| Tiro | Cuadro automático y método | Aviso automático | Cuadro visual | Aviso con marca visual |
| --- | --- | --- | ---: | --- |
| T6-01 | 150 (respaldo por pose) | En rango, +66,7 ms | 152 | En rango, +33,3 ms |
| T6-03 | 1007 (RF-DETR) | En rango, +33,3 ms | 1008 | En rango, +33,3 ms |
| T6-05 | 2044 (RF-DETR) | En rango, +100,0 ms | 2045 | En rango, +33,3 ms |

RF-DETR quedó un cuadro antes del contacto visual en T6-03 y T6-05. En T6-01, la opción se abstuvo en el clip de Pruebas y entró el respaldo por pose. En los tres, el aviso siguió «En rango» con la marca visual. La regla busca el primer máximo local dentro de 3° del máximo del tramo y acepta hasta 100 ms de diferencia con la suelta. Ese máximo puede llegar después de que la pierna ya se ve casi extendida. El resultado deja un motivo para medir cuándo empieza a sostenerse la extensión, incluso con una suelta bien ubicada.

[Integración y comportamiento del respaldo de RF-DETR](../rfdetr-demo/README.md)

## Tiros para observar al probar la regla

| Tiro | Qué conviene observar |
| --- | --- |
| T6-01 | Revisar primero. Ver si aparece una pausa antes de la suelta al medir el inicio de la meseta de rodilla y el fin de la subida de pelvis por separado. |
| T6-02 | Usar como tardío confirmado de ajuste. Comparar el aviso con la marca aproximada y la visual para ver cuánto cambia al corregir la suelta. |
| T6-03 | Usar como caso de borde. Ver si mover la suelta uno o dos cuadros cambia la dirección del aviso cerca del fin de la extensión de rodilla. |
| T6-04 | Usar como control de un aviso discordante. La diferencia visual cae en el rango de los habituales de P3. Revisar cuánto aportan al aviso la marca de suelta y el pico estimado de extensión. |
| T6-05 | Revisar el caso más separado de las capturas. La pierna se ve casi extendida ocho cuadros antes de soltar y el aviso queda en rango con la marca visual. |

La columna `motivo_revision_regla` del CSV permite ubicar estos tiros por separado. Los cuatro casos exploratorios sirven para informar estabilidad, cambios de dirección y abstenciones. El recuento de tardías confirmadas sigue usando la clasificación visual.

## Ajuste y reserva con los videos disponibles

Para ajustar la regla, usar T6-02, T6-06 y T6-07 con T3-01 a T3-05 como controles. Dejar T6-08 a T6-10 y T3-06 a T3-10 como reserva interna para comprobar el comportamiento sin reajustar la regla. Algunos de esos tiros ya se usaron en pruebas previas. La reserva comparte tirador y sesión con el ajuste y carece de una suelta tardía confirmada. Los casos dudosos sirven para explorar la sensibilidad a la marca visual. Reportar por separado el resultado del único caso tardío de ajuste y las métricas de tempranos y habituales en la reserva. La capacidad de detectar tardías en una muestra reservada queda sin estimar.
