# ¿Qué tan consistentes son nuestros tiros frente a SPL?

**En 32 de 38 comparaciones válidas, un tirador propio varió más que la tanda típica de SPL.** El contraste principal abarca **13 de los 19 chequeos** a 60 fps. En 16 comparaciones, la dispersión propia superó incluso el percentil 90 de las tandas comparables de SPL. Al repetir a 30 fps, el patrón se sostuvo en 35 de 39 comparaciones. SPL aporta cinco tiradores no profesionales y funciona como referencia de repetición. [Datos SPL](https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/d510cc472f80efa867def667f6b3d806085cc94d/basketball/freethrow)

![Figura para el póster. Dispersión de cada tirador propio en 13 chequeos, relativa a la mediana de SPL](consistencia-poster.svg)

La corrida del 8 de diciembre usa el pico de rodilla para Llegada coordinada. Para el modo En vivo con suelta de RF-DETR en perfil, la prueba del 9 de diciembre registra por separado el fin de extensión estimado y la subida de pelvis, con cobertura y dispersión por tirador en 30 tiros. [Comparación con la medición automática](../llegada-automatica/README.md#resultados)

## Diferencias por tirador

| Tirador | Chequeos con mayor dispersión que la mediana de SPL, 60 fps | Chequeos sobre el percentil 90 de SPL | Ejemplo de mayor variación |
| --- | ---: | ---: | --- |
| P1 | 11/13 | 3 | Codo estirado, 5,8° frente a 1,7° de dispersión típica |
| P2 | 11/12 | 7 | Inclinación del cuerpo, 2,4° frente a 0,65° |
| P3 | 10/13 | 6 | Brazo al aro desde atrás, 6,6° frente a 1,5° |

Los tres mostraron más dispersión que la tanda típica de SPL en flexión de rodilla, extensión del codo, altura final del brazo, llegada coordinada, inclinación del cuerpo, adelanto del pie y dirección del brazo al aro. En **pie adelantado**, los tres superaron también el percentil 90, con entre **3,1 y 4,0 veces** la dispersión mediana de SPL. Hay diferencias específicas por tirador. P2 tuvo menos dispersión que la referencia en codo en el armado. P3 tuvo menos en altura de liberación y P1 en quiebre del tronco.

## Cobertura del catálogo a 60 fps

IQR es el ancho del intervalo que contiene la mitad central de los tiros. Las celdas con `×` muestran el IQR de ese tirador dividido por el IQR mediano de las tandas SPL comparables. `%` en los datos indica puntos porcentuales de la longitud nariz–tobillos. Los números entre paréntesis indican lecturas válidas sobre 10.

| Chequeo | SPL, lecturas de 458 | P1 | P2 | P3 |
| --- | ---: | ---: | ---: | ---: |
| Flexión de rodilla | 458 | 1,89× (10) | 2,30× (10) | 2,96× (10) |
| Codo en el armado | 458 | 1,67× (10) | 0,54× (10) | 1,55× (10) |
| Codo estirado | 458 | 3,44× (10) | 2,05× (10) | 1,94× (10) |
| Apertura del hombro | 457 | 3,42× (10) | 2,82× (9) | 0,99× (10) |
| Altura final del brazo | 458 | 2,13× (10) | 3,37× (10) | 1,35× (10) |
| Arranque coordinado | 444 | 0,95× (9) | 1,42× (8) | 0,84× (10) |
| Llegada (pico de rodilla) | 454 | 1,22× (10) | 1,83× (10) | 1,52× (10) |
| Altura de liberación | 458 | 2,46× (10) | 1,24× (10) | 0,65× (10) |
| Quiebre del tronco | 454 | 0,87× (10) | 3,53× (10) | 4,05× (10) |
| Inclinación del cuerpo | 458 | 1,27× (10) | 3,65× (10) | 3,73× (10) |
| Pie adelantado | 458 | 4,00× (9) | 3,13× (8) | 3,06× (10) |
| Codo cerca del cuerpo desde atrás | 417 | 2,18× (10) | — (5) | 3,29× (8) |
| Brazo al aro desde atrás | 455 | 1,21× (10) | 2,89× (10) | 4,49× (10) |
| Antebrazo alineado | 43 | — (0) | — (1) | — (0) |

Los otros cinco chequeos quedaron fuera del contraste cuantitativo. **Mano firme** requiere una pose que registre la extensión real de la muñeca, un límite documentado de SPL. **Apertura de pies** requiere una lectura comparable de talón y punta sobre el plano del piso. **Dedos separados**, **dedo medio sobre la pelota** y **mano y brazo de apoyo** necesitan una referencia común de mano, visibilidad y fase. SPL tiene puntos de dedos en 2025 y los recortes propios disponibles para estos chequeos provienen de evaluaciones con otro protocolo. [Cobertura SPL](../../spl/README.md#tabla-de-cobertura) · [Evaluación del catálogo](../evaluacion-19.md) · [Prueba de apertura de pies](../apertura-pies/README.md)

## Cómo se comparó

- **Tiros y poses.** Usamos los 30 tiros de consigna habitual de P1, P2 y P3, con RTMW de perfil y de atrás, y los 583 tiros de SPL proyectados desde sus poses 3D a dos cámaras virtuales. El contraste usa los 458 tiros de la sesión SPL 2025 para compartir la cadencia original de 60 fps. Los 125 tiros de 2024 se incluyen en la tabla por tirador y sesión, con resultados a sus 30 fps originales. Se retomó la suelta marcada visualmente en los videos propios. Para los chequeos traseros se transfirió la marca con el desfase de audio registrado. En SPL se usó el ancla publicada de dedo o palma. [Registro de tomas](../../grabacion/README.md)
- **Regla compartida.** Se aplicaron las rutinas de medición del demo de forma idéntica tras proyectar SPL. Codo en el armado y hombro usan el inicio estimado, codo estirado y altura final usan el seguimiento, y la llegada mide el pico de extensión desde la suelta. La estimación de arranque requiere la carga previa de la pose archivada. El análisis temporal anterior usaba un recorte más corto y una definición distinta de la flexión de rodilla. Los números del catálogo corresponden a la medición del demo sobre las poses RTMW de las tandas.
- **Tandas del mismo tamaño.** Para cada chequeo con al menos siete lecturas propias, se tomó su IQR y se comparó con todas las ventanas consecutivas de ese mismo número de tiros válidos de cada tirador SPL en 2025, sin cruzar una sesión. Se exigieron al menos cuatro tiradores SPL con ventanas completas y se dio el mismo peso a cada uno. El percentil 90 es descriptivo. Las ventanas se solapan, los chequeos del mismo tiro se relacionan y cada tirador propio aporta una sola tanda.
- **Alcance.** La diferencia observada combina variación del gesto y variación de medición. Una cámara virtual proyecta puntos de SPL aunque parte del cuerpo quedaría tapada en un video real. RTMW puede variar con la vista y la nitidez. Conviene usar como hallazgos centrales los patrones que se sostienen a ambas cadencias. Los resultados describen a estos ocho tiradores.

## Archivos y reproducción

[Figura vectorial para el póster](consistencia-poster.svg) · [Anexo de medias y variación por tirador](valores-por-tirador.md) · [Datos por tirador y sesión](catalogo-por-tirador.csv) · [Por tiro](catalogo-por-tiro.csv) · [Contraste de tandas igualadas](catalogo-contraste-spl.csv) · [Código](consistencia_catalogo.py)

Usar las poses RTMW a un cuadro por muestra de las tandas 1–3, en `data/grabacion/rtmw/<tanda>/<vista>/cuerpo.jsonl`, generadas para la [evaluación monocular](../profundidad-monocular.md). El script usa las coordenadas 2D y no requiere ejecutar los modelos de profundidad. Las marcas de reserva provienen de la [prueba de pelvis](../llegada-pelvis-reserva/README.md). Ejecutar desde la raíz del repositorio con el entorno del demo y Matplotlib.

```powershell
python docs/piloto/consistencia-tirador/consistencia_catalogo.py `
  --spl data/SPL-Open-Data/basketball/freethrow/data `
  --rtmw data/grabacion/rtmw `
  --reserva-marcas docs/piloto/llegada-pelvis-reserva/marcas.csv `
  --ajuste-marcas docs/piloto/coordinacion-visual/por-tiro.csv `
  --salida data/consistencia-catalogo
```

Los resultados que derivan de SPL se distribuyen bajo [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), con atribución a MLSE Sport Performance Lab.

## Vigencia de los números

La corrida del 8 de diciembre de 2026 queda como referencia reproducible. Los archivos de medición del demo que se usaron en la corrida coinciden con esta [revisión del repositorio](https://github.com/lucafassio/TPF-CV/tree/32e3b7b816def1b69972a3513cd686905e0a1fc7/scripts). La marca de suelta de los tiros propios proviene del video y de la sincronización trasera descrita arriba. La automática se puede evaluar en paralelo usando la misma selección de tiros.

- Si cambia la fórmula, la fase, la marca de suelta, la vista, el modelo de pose, la cadencia, la muestra o un criterio que decide si hay una lectura válida, repetir la medición de los chequeos afectados. Comparar primero los valores por tiro, las abstenciones y los denominadores. Después revisar medias, medianas, dispersión y los totales citados en el informe, la figura y el tablero.
- Si cambia un margen de corrección que solo reclasifica el mismo valor, verificar los avisos que cambian. Si el margen también modifica qué lecturas se aceptan, revisar además las tablas de consistencia.
- Antes de cerrar un issue que cambie un chequeo, dejar el enlace a la nueva corrida o el resultado de la verificación de que la medición y su cobertura se conservaron. Si el informe usa cifras de otra revisión, indicar qué corrida produjo cada cifra.
