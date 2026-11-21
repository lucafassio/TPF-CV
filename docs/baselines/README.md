# Baselines sobre tiros libres de BARD

Medicion exploratoria, 28 de octubre de 2026. Resuelve la prueba sobre video
publico; **no valida el setup de camaras fijas ni el corrector de tecnica**.

Para la revisión visual del lote de 51 recortes, ver [Revisión local de la reconstrucción 2D de BARD](../bard/revision.md).

## Muestra y procedimiento

Se revisaron cinco clips del partido `bkn-vs-det-0022400861` del dataset
[BARD de los autores](https://huggingface.co/datasets/GabrieleGiudici/BARD).
Se procesaron dos tiros completos del mismo tirador, en dos angulos de
transmision distintos: `17.mp4` y `18.mp4`. No son dos vistas sincronizadas del
mismo tiro y no permiten triangular. No hay diversidad de tiradores, partidos
ni camaras suficiente para generalizar.

Los clips `20.mp4` y `57.mp4` se excluyeron porque cambian de primer plano a
plano general durante la liberacion. `58.mp4` se inspecciono, sin incluirlo en
las mediciones finales. No se interpreta un corte como un fallo del estimador.
Una corrida preliminar de `57.mp4` queda fuera de todos los CSV y resumenes.

Video nativo: 1280 x 720, 60 fps. Muestreo cada cuatro cuadros: 15 fps, sin
reescalar el video antes del pipeline. Ventanas de indices **base cero**:

| Clip | Ventana, final exclusivo | Cuadros | Identificacion inicial del tirador |
|---|---|---:|---|
| 17 | 252:396 (4,20 a 6,60 s) | 36 | Punto manual (900, 435) |
| 18 | 216:336 (3,60 a 5,60 s) | 30 | Punto manual (680, 415) |

YOLOX detecta personas; se elige la caja mas cercana al centro seleccionado en
el cuadro anterior. El punto inicial **es una ayuda manual**, no deteccion
automatica de quien tira. Se revisaron snapshots distribuidos en ambas
ventanas. No se evalua tracking de un partido completo.

Modelos efectivamente ejecutados:

- YOLOX-m HumanArt, ONNX, entrada 640 x 640, para la persona.
- RTMW `rtmw-dw-x-l_simcc-cocktail14_270e-256x192_20231122`, via rtmlib
  0.0.16, una persona por cuadro, entrada 192 x 256, 133 puntos WholeBody.
- [E-BARD YOLOv8n `BODD_yolov8n_0001.pt`](https://huggingface.co/GabrieleGiudici/E-BARD-detection-models),
  Ultralytics 8.4.191, `imgsz=1280`, confianza minima 0,25. Clases basketball,
  hoop, player, referee. La inferencia incluye las cuatro clases.

Se eligio un stack ejecutable en CPU del conjunto recomendado en
[Modelos preentrenados por modulo](../research/modelos-preentrenados.md).
No se compararon RF-DETR, RT-DETR, RTMPose-hand separado, MotionBERT ni modelos
3D. Esto es una prueba de funcionamiento y limitaciones, no un ranking de
todos los candidatos. **No hubo entrenamiento ni ajuste de pesos.**

## Mediciones

| Medicion | Clip 17 | Clip 18 |
|---|---:|---:|
| Alto de caja de persona detectada, min-max | 228-341 px | 96-149 px |
| Dimension mayor de la silueta visible de la mano de tiro, tres cuadros | 33, 24, 36 px | 15, 18, 18 px |
| Puntos corporales con score >= 0,3, promedio | 100% | 100% |
| Puntos de mano izquierda con score >= 0,3 | 100% | 78,6% |
| Puntos de mano derecha con score >= 0,3 | 100% | 92,1% |
| CV de longitud 2D de brazo superior, izquierda/derecha | 5,3% / 8,7% | 27,8% / 31,3% |
| CV de longitud 2D de muslo, izquierda/derecha | 2,8% / 5,0% | 5,7% / 6,5% |

La mano se midio **a partir de la imagen**, no de la extension de los puntos
predichos: cajas aproximadas de la silueta visible en seguimiento, tres por
clip. Se informa la dimension mayor; no es una escala fisica, ni mano completa
desocluida, ni distancia a la camara. Las cajas de persona incluyen el cambio
de postura al levantar los brazos, por eso su alto varia dentro del tiro.

La cobertura es la fraccion de puntos que supera un umbral operativo, **no
precision de pose ni visibilidad real**. RTMW puede dibujar dedos sobre la
pelota aunque los dedos esten ocultos. En los recortes de la vista mas lejana
no se distinguen todos los dedos. No hay anotaciones articulares para calcular
PCK, error angular ni error 3D.

Como chequeo de consistencia temporal se midio el coeficiente de variacion
`std(longitud 2D)/mean(longitud 2D)` de segmentos con ambos extremos de score
>= 0,3. La mayor variacion de brazos en el clip 18 merece revisar esa vista;
**incluye movimiento real y escorzo**, de modo que no mide jitter puro ni
demuestra que los puntos corporales sean correctos. No se suavizaron salidas.

### Pelota cerca de la liberacion

Se marcaron manualmente cajas aproximadas de pelota en siete cuadros por
clip: 316:340 y 252:276, paso cuatro. Error de marcado estimado: unos tres
pixeles nativos. Son anotaciones exploratorias de una sola revision visual,
sin validacion experta. Las bandas temporales visuales son [328,332] y
[268,272]: **no fijan la definicion de liberacion del proyecto** ni son una
estimacion del evento hecha por el modelo.

Un acierto requiere una prediccion de clase basketball, score >= 0,25 e IoU
>= 0,3 con la caja manual. Se informa tambien IoU >= 0,5 porque en una pelota
de 11-15 px el error de marcado cambia sensiblemente el resultado.

| Comprobacion | Clip 17 | Clip 18 | Total |
|---|---:|---:|---:|
| Aciertos con IoU >= 0,3 | 5/7 | 5/7 | 10/14 |
| Aciertos con IoU >= 0,5 | 5/7 | 4/7 | 9/14 |
| Aciertos mientras pelota y manos estan en contacto, IoU >= 0,3 | 2/4 | 4/5 | 6/9 |
| Aciertos con pelota separada, IoU >= 0,3 | 3/3 | 1/2 | 4/5 |
| Detecciones adicionales sin coincidencia, en esos cuadros | 0 | 2 | 2 |

En los nueve cuadros marcados como contacto hay superposicion u oclusion
parcial entre mano y pelota. **Contacto no cuantifica que porcentaje de la
mano esta oculto**; no se anotaron mascaras. En 17 faltan detecciones de pelota
en 320 y 324; en 18 faltan en 256 y 272. En 18 aparecen dos falsos positivos
en otra zona del cuadro (264 y 268). No se usa el resultado del tiro como
etiqueta de tecnica.

Estas fracciones describen solo 14 cuadros seleccionados alrededor del evento;
no son AP, mAP ni recall de todo BARD. E-BARD fue entrenado con transmisiones
NBA y **no se comprobo que estos clips esten fuera de su entrenamiento**.
Por eso no son una evaluacion independiente ni evidencia de generalizacion.


### Ángulo del codo con MotionBERT sobre los clips 17 y 18

Se reutilizaron las poses RTMW del tirador guardadas en los 66 cuadros
muestreados a 15 Hz. Las dos variantes de MotionBERT recibieron la misma
secuencia remuestreada a 50 Hz y la misma confianza de RTMW. La versión
ajustada promedia las salidas de las cinco capas entrenadas con SPL. Los
ángulos se vuelven a comparar en los cuadros observados. Se informa el
máximo de los primeros 200 ms tras la liberación visual y se comprueban los
dos extremos de la banda visual ya anotada. Se mide el brazo derecho.

| Clip y recorte | Liberación visual | 2D | MotionBERT original | MotionBERT ajustado |
| --- | ---: | ---: | ---: | ---: |
| 17, original | 332 | 167,9° | 143,6° | 135,4° |
| 18, original | 272 | 160,1° | 66,8° | 70,9° |
| 18, ampliado arriba | 272 | 175,7° | 158,7° | 154,0° |

En el clip 17 los tres máximos ocurren en el cuadro 344. La diferencia
persiste al usar el otro extremo de la banda de liberación. En el clip 18,
cuadro 272, RTMW ubicó la muñeca a la altura del torso con confianza 0,50.
Ampliar la caja un 35% de su altura hacia arriba y repetir RTMW sobre el
mismo video recuperó la muñeca visible. Los tres máximos de la repetición
ocurren en el cuadro 284. Los ángulos de 2D y 3D se comparan como diagnóstico
de discrepancia. Los clips carecen de una referencia 3D del mismo tiro.

Con los [pesos de MotionBERT y SPL preparados](../spl/README.md), ejecutar con
los dos archivos de detecciones del baseline. Para repetir el recorte del
clip 18, añadir `--pad-clip18 <assets-del-baseline>` y usar un `--out` distinto.
El script escribe los ángulos por cuadro en NPZ y los máximos en
`veredictos.csv`.

```bash
python scripts/comparar_motionbert_bard.py <predicciones-17.json> <predicciones-18.json>
```


## Costo observado en CPU

Windows, Python 3.10, PyTorch 2.9.1 CPU, ONNX Runtime 1.23.2, cuatro hilos por
motor. Identificador de CPU y versiones en [environment.json](environment.json).
Se excluyen los primeros tres cuadros de cada clip de estas estadisticas.

| Modulo | Clip 17, mediana / p90 | Clip 18, mediana / p90 |
|---|---:|---:|
| YOLOX, cuadro completo | 795 / 877 ms | 785 / 800 ms |
| RTMW, una persona | 221 / 265 ms | 206 / 278 ms |
| E-BARD, cuadro completo 1280 | 407 / 465 ms | 393 / 437 ms |
| Suma secuencial, mediana por cuadro | 1451 ms | 1406 ms |

Tiempos de pared alrededor de cada llamada: incluyen preproceso y posproceso,
excluyen lectura del video, visualizacion y escritura del overlay. El primer
pase E-BARD tardo aproximadamente 21,3 s y 6,1 s respectivamente, fuera de la
mediana. La maquina no estuvo aislada de otras cargas; parte del inicio de la
segunda corrida coincidio con el fin de la prueba descartada. No comparar
estas cifras con benchmarks GPU ni prometer tiempo real. Sirven para mostrar
que el procesamiento offline funciona. El video de overlay se reproduce a
15 fps para conservar el tiempo original; esa tasa **no es la velocidad de
inferencia**.

## Que aporta a las decisiones pendientes

- El stack funciona en CPU y produce cuerpo, manos y pelota en coordenadas
  2D de imagen. Todavia hace falta validar precision en las vistas prescriptas.
- En estos ejemplos la mano ocupa aproximadamente 15-36 px; este rango sirve
  para una primera exploracion de degradacion sintetica. El rango de
  entrenamiento definitivo depende de la captura piloto y no se fija aqui.
- Pelota perdida durante contacto y en un cuadro inmediatamente posterior
  a la salida, mas falsos positivos en la vista lejana: una regla de
  liberacion no puede asumir deteccion continua. Hay que tratar cuadros sin
  evidencia y evaluar un posible ajuste del detector en datos propios.
- La cobertura de manos no decide entre ajustar mano o pelota como aporte
  propio. Esa eleccion sigue en **Experimento de deep learning central**.
- **Plan de datos** debe contemplar una captura piloto de las vistas fijas,
  cuadro completo y liberacion visibles, tamanos de mano reales y un pequeno
  conjunto de referencia anotado. BARD no reemplaza esa validacion.

No se cerraron decisiones de fases, correcciones, entrenamiento, captura ni
arquitectura como parte de esta prueba.

## Evidencia y reproduccion

- [Videos con overlays, H.264](https://github.com/lucafassio/TPF-CV/releases/tag/baseline-tiro-2026-10-28)
  (contenedor de evidencia; conserva atribucion y procedencia de BARD).
- [frames.csv](frames.csv): tiempos y cobertura por cuadro.
- [predictions.json](predictions.json): cajas, puntos, scores y detecciones,
  incluidos falsos positivos; no solo el resumen favorable.
- [annotations.json](annotations.json): cajas visuales y bandas temporales.
- [ball_checks.json](ball_checks.json) y [summary.json](summary.json): cuentas
  y estadisticas recalculables.
- [environment.json](environment.json): SHA-256 de los clips y pesos.

Crear un entorno Python y ejecutar desde la raiz del repo, usando una carpeta
de assets externa al repo:

```powershell
python -m pip install -r docs/baselines/requirements.txt
python scripts/download_baseline_assets.py --out ../baseline_assets
python scripts/baseline_tiro.py --assets ../baseline_assets --out ../baseline_results
```

El runner genera CSV, predicciones y MP4 con los cuadros muestreados. Para
recalcular las cuentas a partir de la evidencia ya guardada:

```powershell
python scripts/measure_baseline.py
```

Las sumas coinciden con las dos corridas originales guardadas aqui; los tiempos
cambiaran en otra maquina o con distinta carga. El downloader verifica hashes
y falla si los assets publicados cambian. Pesos y clips se descargan de sus
autores, no se incorporan al historial Git. Consultar sus condiciones de uso
antes de redistribuirlos: la disponibilidad publica no elimina los derechos
del material de transmision.
