# Apertura de pies en las tandas 2 y 4

**Dejar la apertura de pies fuera de las mediciones experimentales y de los avisos del demo.** Se probaron los dos estimadores en 21 tiros. Ningún tiro mostró los cuatro extremos necesarios desde atrás para calcular el promedio del piloto con respaldo visual. Se pudieron comparar las lecturas de un solo pie en 10 tiros. La diferencia mediana entre métodos en ese pie fue de 21,9°.

## Cómo se compararon los métodos

- Se usaron los 10 tiros de la tanda 2 y los 11 de la tanda 4. Las dos vistas usaron el mismo fondo de carga. En perfil se tomó el mínimo del ángulo de rodilla derecha suavizado en tres muestras, entre 0,85 y 0,12 s antes de la suelta revisada. La ventana evita elegir una preparación anterior al gesto. El fondo seleccionado quedó entre 0,217 y 0,483 s antes de la suelta.
- Se sumaron +335 ms en la tanda 2 y −4.883 ms en la 4 para buscar la pose trasera más cercana. La diferencia entre el tiempo buscado y el elegido quedó por debajo de 9 ms. Se repitieron ambas fórmulas con las poses disponibles anterior y posterior del perfil, a unos 17 o 33 ms del centro, emparejadas con atrás del mismo modo.
- **Solo atrás.** Ángulo firmado entre la vertical de la imagen y el vector talón–punta. La punta hacia afuera es positiva en cada pie. Se usó la fórmula del piloto.
- **Dos vistas.** Se normaliza el desplazamiento horizontal talón–punta de atrás por la distancia de la nariz al punto medio de los tobillos. Se divide por el largo proyectado del pie derecho en perfil, normalizado del mismo modo en su propia vista. El arcoseno del cociente da el ángulo. La propuesta original usa el mismo largo de perfil para ambos pies. Ningún cociente salió de [−1, 1] en los cuadros probados. Los dos métodos calculan el promedio firmado de los ángulos izquierdo y derecho. [Código del piloto](../../../scripts/piloto_chequeos.py) · [Estimador combinado y ensayo SPL](../../ruido-chequeos/README.md#propuesta-para-apertura-de-pies)
- Se revisaron los recortes originales de los pies y se cotejaron las marcas RTMW con los extremos visibles. Se exigió que talón y punta medial se pudieran distinguir en la imagen. En la tanda 2 se veían ambos extremos del pie izquierdo desde atrás. La punta medial del derecho quedaba tapada o se confundía con el contorno. En la tanda 4 se veía el talón de ambas zapatillas desde atrás, sin una puntera medial localizable. El lado de perfil mostró los extremos del pie derecho en los 21 tiros. El CSV conserva los píxeles de RTMW, incluso en las abstenciones, para poder revisar qué predijo el modelo. La auditoría visual comprobó disponibilidad de los extremos. La precisión de esas coordenadas se evaluó solo de forma exploratoria.

[Registro de la grabación](../../grabacion/README.md) · [Calibración de las cámaras](https://github.com/lucafassio/TPF-CV/issues/53)

## Cobertura y cambios al mover el cuadro

| Lectura con respaldo visual | Solo atrás | Dos vistas |
| --- | ---: | ---: |
| Pie izquierdo | 10/21 | 10/21 |
| Pie derecho | 0/21 | 0/21 |
| Promedio del piloto | 0/21 | 0/21 |

En los 10 pares del pie izquierdo el desacuerdo absoluto fue de 4,9° a 35,9°. Por tiro se tomó el mayor cambio entre el cuadro central y cualquiera de sus dos vecinos. La mediana de esos cambios fue de 2,4° desde atrás y 3,9° con dos vistas. En T2-05, la lectura trasera del izquierdo cambió hasta 6,4°. En T2-09, la de dos vistas cambió hasta 9,7°. La cobertura visual se conservó en ambos vecinos.

Al promediar las salidas de RTMW con puntos ocultos, ambas fórmulas devolvieron números en los 21 tiros. Esos promedios discreparon 4,8° de mediana y hasta 73,5° en T4-11, donde RTMW marcó la punta izquierda sobre el talón de la zapatilla. En T4-08 el promedio combinado cambió hasta 9,0° en los cuadros vecinos, también con puntas ocultas. En T2-05, los promedios aparentaron coincidir a 3,4° mientras los dos métodos diferían 35,9° en el pie visible. El promedio firmado puede compensar diferencias grandes entre un pie y otro.

## Control angular exploratorio

En T2-01, T2-04, T2-08 y T2-10 se marcaron a mano el talón y el contorno de la punta medial del pie izquierdo desde atrás y desde la cámara variable del lado opuesto. Se estabilizaron las marcas y se triangularon con la calibración ajustada al desfase visual. El ajuste de la cámara variable usa los tiros de la paridad opuesta. Se proyectó el vector del pie sobre el plano de la cancha y se midió su ángulo respecto de la línea del punto de tiro al círculo de control. Se volvió a calcular el ángulo 1.000 veces por tiro, perturbando cada coordenada hasta ±8 px con las cámaras fijas.

| Tiro | Control 3D izq. (°) | Variación central del 90 % (°) | Diferencia atrás / dos vistas (°) | Reproyección máxima atrás / variable (px) |
| --- | ---: | ---: | ---: | ---: |
| T2-01 | 30,6 | 27,0 a 34,4 | 44,2 / 21,8 | 26,0 / 13,3 |
| T2-04 | 32,9 | 29,3 a 36,6 | 48,4 / 43,5 | 39,0 / 20,8 |
| T2-08 | 35,7 | 31,7 a 39,5 | 49,4 / 28,0 | 37,4 / 19,2 |
| T2-10 | 34,7 | 30,5 a 39,1 | 50,2 / 31,8 | 43,5 / 22,8 |

Las cuatro lecturas 3D dejaron residuos de reproyección de 26,0 a 43,5 px en la toma trasera. La punta reconstruida quedó entre 4,5 y 5,1 cm por debajo del piso. La cámara variable se ajustó a partir de la reconstrucción previa y el control de cancha verifica la geometría cerca del suelo. Las triangulaciones sirven para mostrar la sensibilidad a las marcas y a la vista. Con esos residuos hay **0/21 tiros con referencia aceptada** para estimar el error angular del promedio. Tampoco se aceptaron los cuatro controles parciales del pie izquierdo como patrón de precisión. [Marcas y residuos del control](control-referencia-izquierdo.json)

## Resultados por tiro

Las columnas del pie izquierdo corresponden a los cuadros donde se ven sus dos extremos. Los promedios RTMW se muestran para diagnosticar qué ocurre cuando la fórmula recibe los puntos estimados aunque estén tapados. Un guion indica que el pie izquierdo quedó sin lectura con respaldo visual.

| Tiro | Perfil / atrás (cuadros) | Izq. atrás (°) | Izq. dos vistas (°) | Diferencia izq. (°) | Promedio RTMW atrás (°) | Promedio RTMW dos vistas (°) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| T2-01 | 111 / 131 | 74,7 | 52,4 | 22,4 | −7,6 | 16,4 |
| T2-02 | 581 / 601 | 73,7 | 59,1 | 14,6 | 5,5 | 13,9 |
| T2-03 | 1031 / 1050 | 67,7 | 42,3 | 25,4 | 5,5 | 0,7 |
| T2-04 | 1430 / 1449 | 81,3 | 76,4 | 4,9 | 8,6 | 19,3 |
| T2-05 | 1907 / 1926 | 86,9 | 51,0 | 35,9 | 10,9 | 7,5 |
| T2-06 | 2498 / 2516 | 72,7 | 54,7 | 18,0 | 6,1 | 4,8 |
| T2-07 | 2934 / 2952 | 84,3 | 53,6 | 30,7 | 8,2 | 10,3 |
| T2-08 | 3358 / 3376 | 85,1 | 63,7 | 21,4 | 8,1 | 13,7 |
| T2-09 | 3661 / 3679 | 88,8 | 66,2 | 22,5 | 7,8 | 12,6 |
| T2-10 | 4053 / 4070 | 84,9 | 66,4 | 18,5 | 6,0 | 9,6 |
| T4-01 | 422 / 129 | — | — | — | −4,7 | −4,8 |
| T4-02 | 855 / 562 | — | — | — | 7,1 | 5,3 |
| T4-03 | 1263 / 969 | — | — | — | 1,9 | 2,8 |
| T4-04 | 1705 / 1411 | — | — | — | 6,4 | 4,3 |
| T4-05 | 2265 / 1971 | — | — | — | 7,1 | 1,8 |
| T4-06 | 2853 / 2558 | — | — | — | −0,1 | −5,3 |
| T4-07 | 3358 / 3063 | — | — | — | 7,2 | 0,6 |
| T4-08 | 3835 / 3540 | — | — | — | 10,6 | 0,6 |
| T4-09 | 4405 / 4109 | — | — | — | 6,5 | 1,8 |
| T4-10 | 4927 / 4631 | — | — | — | 8,2 | 7,5 |
| T4-11 | 5542 / 5245 | — | — | — | −81,1 | −7,6 |

[CSV por tiro y sensibilidad a los cuadros vecinos](por-tiro.csv) · [Puntos, cobertura y valores por pie, vista y cuadro](por-pie-y-cuadro.csv)

La evidencia para la defensa es la limitación de visibilidad y la sensibilidad de los estimadores. Para evaluar más adelante un aviso con casos claros hace falta definir si se juzga cada pie o la V entre ambos y validar el margen con una referencia angular.
