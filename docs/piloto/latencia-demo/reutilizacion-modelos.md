# Inicialización y reutilización de modelos

El servidor prepara YOLOX, RTMW, RTMPose-hand y E-BARD antes de aceptar el primer análisis. Reutiliza las sesiones durante el escaneo y la reconstrucción y entre cámaras y tiros. E-BARD conserva una instancia CPU separada para los chequeos de mano. Cada vista conserva su seguimiento, sus cuadros y sus resultados.

## Medición en la RTX 4060 Laptop

Se repitió el [ensayo de lectura secuencial](lectura-secuencial.md) con los mismos clips, pesos y configuración CUDA. Las dos series usaron procesos nuevos para una y dos cámaras. Cada proceso analizó T1-07, T5-08 y T1-07 por el recorrido web normal. El arranque abarca desde la creación del proceso hasta que el servidor puede atender pedidos, con los pesos ya disponibles. El análisis abarca desde «Analizar» hasta que aparecen las correcciones, con los videos ya cargados.

| Cámaras | Serie | Arranque | Primer análisis | Mediana de los dos siguientes |
| ---: | --- | ---: | ---: | ---: |
| 1 | A | 25,87 s | 5,59 s | 11,14 s |
| 1 | B | 14,76 s | 12,08 s | 8,51 s |
| 2 | A | 6,72 s | 15,43 s | 20,50 s |
| 2 | B | 6,44 s | 13,20 s | 19,75 s |

Las cuatro series cumplieron los topes del primer análisis y las metas de mediana de los siguientes. Las dos series de dos cámaras también cumplieron el objetivo ambicioso de 30 s de mediana. La versión anterior estuvo lista en 0,52–0,58 s en dos arranques de control y cargaba los modelos durante el análisis. Con la inicialización al abrir el demo, la etapa que antes incluía carga de modelos y apertura del video quedó por debajo de 0,30 s después de pulsar «Analizar» en cada corrida de esta muestra.

## Verificación de los chequeos

Coincidieron las salidas de las 12 corridas web con la referencia por clip y vista. La comparación incluyó la clasificación de vista, la suelta y su método, y los valores, estados y motivos de los chequeos, incluidos los casos «Sin confirmar». También coincidieron un control en CPU y tres análisis CUDA ejecutados en el mismo proceso alternando mano derecha, izquierda y derecha. Pasaron 149 pruebas automatizadas. La cobertura de RF-DETR fue automatizada con un estimador sustituido en las pruebas. Las mediciones de navegador usaron el estimador habitual.

## Reproducción

Ejecutá [el ensayo web](README.md#reproducción) con los modelos locales para cada configuración. La página guarda la latencia del navegador y el servidor registra `arranque.jsonl` junto con las etapas y las salidas por corrida. Repetí las dos configuraciones en procesos nuevos. El [comparador](comparar.py) admite una segunda serie con `--repeticion`.

- [Arranque por proceso](reutilizacion-arranque.csv)
- [Tiempos por corrida y etapa](reutilizacion-por-corrida.csv)
- [Comparación de salidas](reutilizacion-chequeos.json)
- [Controles de CPU y cambio de mano](reutilizacion-controles.json)
