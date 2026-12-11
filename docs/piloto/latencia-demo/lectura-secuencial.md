# Lectura secuencial y reutilización de cuadros

El demo lee por orden los cuadros del escaneo y reutiliza las imágenes en la reconstrucción del tirador. Retiene hasta 256 MiB de imágenes por vista. Si no hay una imagen guardada o falla una lectura secuencial, usa la búsqueda puntual para ese cuadro. El cambio conserva la cadencia de muestreo, los modelos y las reglas de los chequeos.

## Medición en la RTX 4060 Laptop

Medimos en Chrome desde «Analizar» hasta que aparecen las correcciones, con los videos ya cargados. Repetimos la [medición original](README.md) con CUDA, los mismos recortes, pesos y configuración, y el estimador habitual de suelta. La referencia de esta comparación es [la revisión inmediatamente anterior](https://github.com/lucafassio/TPF-CV/commit/1cc986bb1741dc7c74f4d42d9b8cfc40ef2c50a4). En cada serie completa se inició un proceso nuevo y se analizaron T1-07, T5-08 y T1-07. Las series se ejecutaron en orden, sin análisis simultáneos. CPU queda como referencia en la medición original.

| Cámaras | Primer análisis de referencia | Primer análisis secuencial | Mediana siguiente de referencia | Mediana siguiente secuencial |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 41,56 s | 41,77 s | 33,56 s | 15,03 s |
| 2 | 86,01 s | 24,00 s | 71,91 s | 40,59 s |

- **Una cámara.** Los análisis siguientes cumplieron la meta de 20 s de mediana. El primero superó el tope de 30 s en las tres corridas con proceso nuevo: 41,77 s, 33,10 s y 32,33 s. La carga de modelos y apertura del video tomó de 8,02 s a 19,05 s en esas corridas.
- **Dos cámaras.** En la primera serie el primer análisis cumplió el tope de 45 s y la mediana de los siguientes quedó 5,59 s por encima de la meta de 35 s. En la repetición, el primer análisis tardó 45,38 s y la mediana de los siguientes fue 21,83 s. La mediana de los cuatro análisis siguientes de ambas series fue 31,05 s. Los resultados variaron entre las dos series.
- En las dos corridas siguientes de la primera serie con dos cámaras, el último tramo de reconstrucción y chequeos tomó entre 13,03 s y 16,10 s. El escaneo tomó entre 10,88 s y 14,61 s. Por separado, la reconstrucción inmediatamente posterior al escaneo tomó entre 2,60 s y 2,84 s frente a más de 22 s en las corridas de referencia.

## Equivalencia

Coincidieron los 132 cuadros muestreados en las cuatro vistas al comparar los hashes de los píxeles. En las once corridas optimizadas, coincidieron con su referencia la clasificación de la vista, la suelta y su método, y todos los valores, estados y motivos de los chequeos, incluidos los casos «Sin confirmar». El modo opcional de RF-DETR mantuvo su decodificación propia y se cubrió con pruebas automatizadas del recorrido de la suelta y sus respaldos. Las mediciones de navegador usaron el estimador habitual.

## Reproducción

Usá [el mismo procedimiento y los mismos recortes](README.md#reproducción) para ejecutar el ensayo con la revisión de referencia y con el cambio. Para repetir solo el primer análisis, agregá `&solo-primero` a la URL del ensayo. Compará las dos series completas y sus repeticiones con:

```text
python comparar.py referencia secuencial salida --repeticion arranque-1 --repeticion arranque-2 --repeticion dos-camaras
```

- [Tiempos por corrida y etapa](lectura-secuencial-por-corrida.csv)
- [Comparación exacta de las salidas](lectura-secuencial-chequeos.json)
