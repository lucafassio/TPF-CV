# Subida de la pelota y arranque coordinado

Usar la subida sostenida de la pelota como referencia complementaria en el análisis de perfil cuando se ve la transición. Conservar el chequeo experimental de rodilla, tronco y brazo para el demo. Si la pelota está tapada, aparece ya en ascenso o falta continuidad alrededor del inicio, omitir los desfases relativos a la pelota.

## Resultados por toma

Los cuadros son del recorte, a unos 60 fps. El error se mide desde el borde más cercano del intervalo visual y vale cero dentro del intervalo. Los tiempos de rodilla, tronco y brazo vienen del chequeo del demo con la suelta visual fija. Los desfases positivos indican que el segmento arrancó después de la pelota.

| Toma de perfil | Inicio visual | Inicio RF-DETR | Error | Orden medido | Rodilla / tronco / brazo respecto de la pelota | Rango del demo → rango si se incluye la pelota |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| T1-07 | 110–115 | 110 | 0 cuadros | Pelota, brazo, rodilla, tronco | +212 / +225 / +59 ms | 166 → 225 ms |
| T3-07 | 100–104 | 99 | −1 cuadro (−17 ms) | Pelota, brazo, tronco, rodilla | +367 / +242 / +75 ms | 292 → 367 ms |
| T5-08 | 113–116 | 114 | 0 cuadros | Pelota, brazo, tronco, rodilla | +125 / +97 / +80 ms | 45 → 125 ms |

El error absoluto mediano fue de **0 cuadros respecto del intervalo**. La regla se abstuvo en las **4/4 vistas traseras**. En ellas la pelota quedó total o parcialmente tapada al cambiar de dirección. La secuencia del cuerpo en la tabla es el resultado del estimador de pose. En T3-07 se ve que la pelota empieza a subir mientras la rodilla sigue flexionada. En T5-08 el movimiento previo al acomodar los pies queda separado de la subida del tiro.

## Cadencia, oclusión y aviso

- **Cadencia.** Al submuestrear las mismas trayectorias de perfil, hubo marca en **5/6 fases a 30 fps** y **6/9 a 20 fps**. Todas las abstenciones de perfil fueron en T3-07. Las marcas obtenidas se movieron hasta dos cuadros originales (~33 ms) respecto del resultado a 60 fps. Las tres direcciones respecto de la pelota se mantuvieron como «después», salvo el brazo de T1-07 en una fase a 20 fps, clasificado como «cerca» (±33 ms). La prueba usa inferencias guardadas a 60 fps, con todas las fases de muestreo.
- **Oclusión.** Al retirar 1, 3 o 5 observaciones consecutivas, centradas sucesivamente en cada cuadro de los intervalos visuales de perfil, hubo **45/45 abstenciones**. En ese escenario queda disponible la medición del cuerpo. Esta prueba simula huecos de detección durante la transición.
- **Aviso.** Restar el instante de la pelota a los tres arranques deja intacto su rango. Si además se incluye la pelota como cuarto evento y se reaplica el corte provisional de 200 ms, **T1-07 es el único cambio** y cruza el umbral en las seis fases. La revisión de video permite ver que la pelota sube antes de la extensión, pero la muestra carece de un criterio técnico independiente que valide ese aviso como corrección. Mantener los desfases para análisis.

## Método y límites

Se reutilizaron las siete tomas reservadas de la [validación de RF-DETR para la suelta](https://github.com/lucafassio/TPF-CV/blob/edcccea8efc9cbd6d9cdebcbbf6d912fdd8649f0/docs/piloto/validacion-rfdetr/README.md), que corresponden a cuatro tiros de tres tiradores. Se revisó el ascenso del centro cuadro a cuadro con un recorte fijo para delimitar el intervalo de perfil. Un solo observador hizo la revisión. Los tres tiros se usaron para evaluar esta regla exploratoria.

Se buscó el punto más bajo del último tramo continuo de centros asociados a la mano en los 750 ms previos a la suelta, con suavizado de tres observaciones. Un hueco o un salto entre centros de más de 1,5 radios por cuadro original corta el tramo. La transición necesita al menos 100 ms observados antes del punto más bajo y 120 ms después. En los primeros 120 ms debe ascender al menos un radio, sin un retroceso entre observaciones de más de 0,2 radios ni un descenso posterior de más de medio radio desde la altura acumulada. La pausa cerca de la cara en T3-07 no se toma como segundo arranque. El rango del demo se verificó repitiendo la pose RTMW a 60 fps con las cajas de la validación y tomando la fase de 30 fps alineada con la suelta. La réplica a 30 fps coincidió con el valor registrado en el demo a menos de 0,15 ms en los tres tiros.

[Mediciones por toma](por-toma.csv) · [Cadencia de la coordinación](cadencia-coordinacion.csv) · [Sensibilidad de la pelota por fase y hueco](sensibilidad-pelota.csv)
