# Validación de la muñeca de perfil para «mano firme»

El eje codo–muñeca–base del medio permite comparar la muñeca en más cuadros que el promedio de tres nudillos. En este piloto conviene seguir probando ese eje y controlar los saltos de seguimiento antes de incorporar una devolución automática.

## Protocolo

Se tomaron 20 cuadros consecutivos de cada uno de seis tiros de perfil, del −17 al +2 respecto del último contacto visible con la pelota. Se marcaron el codo, la muñeca y las bases del índice, el medio y el meñique en los cuadros originales. Los puntos tapados o ambiguos quedaron registrados. En 60 cuadros las marcas se hicieron desde cero y en 60 se partió de sugerencias que usaban la pose corporal; hubo ediciones en 57 de estos últimos. La segunda persona marcó 24 cuadros sobre las imágenes originales.

Para el ángulo automático, RTMW dio el codo y el centro inicial del recorte, mientras que RTMPose-hand al 80 % dio la muñeca y los nudillos. El ángulo es proyectado en 2D. Los candidatos de inicio del latigazo se tomaron del primer cuadro con flexión visible hacia delante, un cuadro después del último contacto en estas secuencias.

## Cobertura y error

| Eje de la mano | Cuadros comparables | Cerca del contacto (−3 a +2) | Error mediano | Percentil 90 |
| --- | ---: | ---: | ---: | ---: |
| Promedio de tres bases | 73/120 | 6/36 | 3,8° | 12,3° |
| Base del medio | 119/120 | 35/36 | 3,1° | 9,8° |
| Base del índice | 74/120 | 7/36 | 3,5° | 11,4° |

El modelo devolvió un número en los 120 cuadros. En los mismos 73 cuadros, el error mediano fue de 3,8° con las tres bases y 3,9° con el medio. En los 60 cuadros marcados desde cero, el medio tuvo cobertura completa, mediana de 4,8° y percentil 90 de 11,4°. La dirección muñeca–índice y la dirección muñeca–medio difirieron en una mediana de 14,7° en los 73 cuadros con ambos puntos, de modo que alternar el nudillo dentro del tiro puede introducir un salto.

Entre personas se pudieron comparar 24/24 cuadros con el medio y 13/24 con el índice o las tres bases. Con el medio, el desacuerdo mediano fue de 4,3° y el percentil 90 de 6,8°. En los 12 cuadros repetidos cuya primera pasada se marcó desde cero, esas cifras fueron 3,5° y 5,1°.

## Seguimiento y variación temporal

En T3-02, cuadro 558, el ángulo de tres bases fue de 117,9° según las marcas, 125,7° al 80 % y 23,7° al 88 %. El recorte mayor ubicó la muñeca junto al hombro. En T6-06, cuadro 2316, las dos personas midieron 170,7° y 166,7° con el medio. El modelo dio 113,7° porque ubicó el nudillo cerca de la muñeca. Cerca de la suelta, la superposición con la pelota y el giro de la mano también dificultaron distinguir el índice.

Como prueba exploratoria, se descartó un cuadro si la diferencia entre los ángulos al 72 %, 80 % y 88 % superaba 12°. Con el medio, se conservaron 114/120 predicciones y se descartaron los dos errores de 30° o más de la muestra. Antes del latigazo quedaron 103/108 cuadros comparables y el percentil 90 del error al medir el cambio entre cuadros consecutivos fue de 9,0° en 96 pares. En los últimos cuatro cuadros previos de cada tiro quedaron 23/24 cuadros comparables y un percentil 90 de 10,9° en 17 pares.

## Decisión para el demo

Se mantiene la devolución de rodilla y se pospone un veredicto automático de «mano firme». La próxima prueba tiene que distinguir una apertura previa al latigazo del gesto esperado y fijar con ejemplos qué cambio angular y qué duración justifican corregir. Una diferencia de 10° sería del mismo orden que el error observado cerca del latigazo. La tolerancia del gesto y el filtro exploratorio requieren una prueba con tiros ajenos al piloto.

Si un modelo ajustado se evalúa con puntos claramente visibles, tendría que reducir las pérdidas de asociación, los saltos grandes y el error del cambio en tiros reservados, con cobertura comparable. Si domina la superposición en perfil, una prueba 3D requiere cámaras sincronizadas y calibradas con codo, muñeca y base del medio visibles en ambas vistas. Las otras dos bases también serían necesarias para comparar con el eje de tres nudillos.

- [Estabilizar el seguimiento de la mano de tiro en perfil](https://github.com/lucafassio/TPF-CV/issues/46)
- [Definir qué cuenta como apertura anticipada de la muñeca](https://github.com/lucafassio/TPF-CV/issues/47)
- [Validar «mano firme» de perfil en tiros fuera del piloto](https://github.com/lucafassio/TPF-CV/issues/48)
