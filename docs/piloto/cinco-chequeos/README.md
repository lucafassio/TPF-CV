# Evaluación de muñeca, dedos, pies y mano de apoyo

El informe automático muestra los 19 chequeos para un tiro de una sola cámara. La suelta sigue siendo manual. «Medición experimental» describe lo que se pudo observar. «Sin veredicto» indica qué vista, instante o referencia falta. Los cinco chequeos de esta evaluación quedan sin avisos de técnica.

## Método

- **Mano firme, de perfil.** Se calcula la mediana del ángulo proyectado entre muñeca–codo y muñeca–base del medio en la ventana de carga, entre 550 y 250 ms antes de la suelta. Se busca el mayor giro hacia la apertura con una mediana de tres cuadros consecutivos hasta 50 ms antes de la suelta. La salida muestra ese giro, el ángulo inicial, el cuadro central y el rango de los tres cuadros. Se pide visibilidad suficiente para al menos el 75 % de cada tramo. El final de esta ventana depende de la marca de suelta. Para asociarlo con una apertura anticipada hace falta ubicar el latigazo y confirmar el gesto en el video.
- **Separación de dedos, desde atrás.** Se miden índice–medio y medio–anular en píxeles por separado con RTMPose-hand en un recorte RTMW con 15 % de margen. Se exige coherencia con la muñeca de tiro y se descartan puntas con distancia menor que 6 px, orden invertido respecto de sus bases o longitud proyectada poco plausible. Ese umbral limita la observación de dedos muy próximos. La fila muestra cada par que pasa en el cuadro de inicio de extensión del codo y sus dos vecinos; los pares descartados quedan como ambiguos.
- **Dedo medio, desde atrás.** Se compara la punta del dedo con el centro horizontal de la pelota en radios de pelota, positivo hacia el lado de tiro. Se conserva una sola pelota cercana a la muñeca estimada, priorizando las detecciones E-BARD con confianza de al menos 0,25 y aceptando una única candidata desde 0,05 en su ausencia. Se requiere una punta identificable y una pelota completa y asociada en los tres cuadros.
- **Apertura de pies.** En los 11 tiros de la tanda 4 se marcaron los extremos proyectados de cada zapatilla en la vista lateral oblicua, alrededor del fondo de la carga estimado en perfil. La transferencia usa el desfase de audio de 14,192 s. Se compararon las marcas de contorno con la punta medial y el talón que estima RTMW, y se midió su movimiento en los cuadros vecinos. La vista permite ubicar contornos en píxeles. Para estimar apertura respecto del aro se necesita recuperar la orientación de ambos pies en el plano del piso. El informe de una cámara se abstiene para este chequeo. [Prueba trasera y de dos cámaras](../apertura-pies/README.md).
- **Mano y brazo de apoyo, desde atrás.** Se aproxima la palma con el punto medio entre la muñeca y la base del dedo medio de apoyo. La medida indica su desplazamiento horizontal en radios desde el centro de la pelota, positivo hacia el lado de apoyo. Si las manos se superponen, falta el ancla de la palma o la pelota es ambigua, corresponde abstenerse. La salida describe la posición proyectada. La orientación del codo, el contacto y la fuerza de la mano requieren evidencia adicional.

## Referencia visual

La [tabla por tiro](por-tiro.md) conserva vista, cuadro original numerado desde cero, salida, referencia y sensibilidad donde se pudo medir. En muñeca se comparan únicamente cuadros con marcas visuales previas al latigazo y dentro de la ventana automática. La referencia de carga usa tres cuadros marcados visualmente. En los chequeos de mano de atrás se comprueba el localizador de mano y pelota sobre cuadros de trabajo marcados visualmente, cercanos al inicio de la extensión del codo, para que el error de ubicación del instante no se mezcle con el error de la medida. La corrida normal estima ese instante de forma automática.

Las referencias traseras reservadas proceden de las tandas de grabación del equipo. Los dos intercambios de identidad conocidos y el único tiro deliberado a una mano son controles exploratorios aparte. La revisión de muñeca reutiliza una toma complementaria ya anotada. La lectura de pies usa las consignas de la tanda 4, que modifican el brazo, la altura de la pelota y el uso de la mano de apoyo. [Referencias de dedos](https://github.com/lucafassio/TPF-CV/issues/50) · [Referencias de muñeca](https://github.com/lucafassio/TPF-CV/issues/57#issuecomment-7263330020).

## Resultado al correr el informe

- En T3-08, el informe eligió el cuadro 3057 desde atrás. Midió 25,0 px entre índice y medio, 21,4 px entre medio y anular, +0,29 radios para el dedo medio y +1,61 radios para la palma de apoyo. El cuadro visual de trabajo fue el 3056. Allí, el filtro de tres cuadros se abstuvo para los dedos. Un cuadro de diferencia cambió la disponibilidad de la medición.
- En T4-11, el informe se abstuvo para los chequeos de mano porque el inicio de la extensión quedó ambiguo. Al fijar el cuadro visual 5270, la palma apareció retirada y el modelo midió +2,62 radios. Es un solo control con ese gesto.
- En T2-02 de perfil, la cobertura de muñeca en la carga quedó por debajo de la requerida. En los seis tiros complementarios revisados, se obtuvo un giro después de la carga en uno. Los cambios visibles más grandes se concentraron cerca de la suelta.

Los controles T1-06 y T1-09 quedaron sin veredicto para índice–medio. En T1-06, el valor central aislado subestimó la distancia en 21,4 px y los vecinos lo descartaron. El mismo filtro dejó sin medición los nueve tiros reservados para ambos pares y para el dedo medio en el cuadro visual de trabajo. Las lecturas traseras pueden aparecer en la corrida completa cuando hay tres cuadros aceptables, como en T3-08. La cobertura sigue siendo insuficiente para usar esos resultados como avisos.

## Qué falta para un aviso

| Chequeo | Tiros y vista que hacen falta |
| --- | --- |
| Mano firme | Perfil del lado de tiro con mano y antebrazo nítidos. Alternar una carga comparable con y sin una apertura sostenida que ocurra antes del latigazo. Marcar por separado la carga, el cambio y el latigazo. |
| Dedos separados | Cámara fija directamente detrás y una referencia cercana. Incluir agarres habituales y casos confirmados con índice–medio juntos y medio–anular juntos por separado. Mantener ejemplos con una punta tapada. |
| Dedo medio | Desde atrás, con pelota completa y una toma cercana para identificar la punta. Hacer agarres centrados y desplazados en ambos sentidos. |
| Apertura de pies | Vista elevada con referencias del piso y una dirección al aro conocida. Repetir postura habitual y apertura deliberada de ambos pies, con talón y punta visibles en el fondo de la carga. |
| Mano y brazo de apoyo | Vista trasera y referencia cercana oblicua durante el armado. Grabar mano al costado, deliberadamente retirada y tapada. Marcar palma, pelota y, cuando sea visible, el codo de apoyo. |

Las medidas nuevas carecen de un umbral de corrección validado y las consignas por sí solas no confirman el gesto. Por eso se informa cobertura y diferencia en la unidad de cada medida. Las tasas de falsas correcciones y omisiones quedan por estimar con etiquetas técnicas confirmadas.
