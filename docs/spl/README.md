# Cobertura de SPL Open Data para el catalogo v1

Prueba de si [SPL Open Data](https://github.com/Sport-Performance-Lab/SPL-Open-Data)
permite calcular cada chequeo del
[Catalogo de correcciones v1](https://github.com/lucafassio/TPF-CV/issues/9#issuecomment-6583376671)
como lo calcularia el pipeline: un numero 2D por chequeo, desde una camara de perfil o
una de atras. Se corrio sobre los 583 tiros (5 tiradores, 2 sesiones). Fecha: 2/11/2026.

Los numeros son una **distribucion preliminar**: describen como tiran estos 5 tiradores,
no que tiro es correcto. El valor correcto de cada chequeo lo fija la **tecnica objetivo**
(ver `GLOSSARY.md`), que es teorica; SPL sirve para saber si cada chequeo se puede medir,
cuanto varia un tirador entre tiros y cuanto ruido mete la medicion (el margen).

## Como se reproduce

```
git clone --depth 1 --filter=blob:none --sparse https://github.com/Sport-Performance-Lab/SPL-Open-Data.git data/SPL-Open-Data
cd data/SPL-Open-Data
git sparse-checkout set basketball/freethrow
cd ../..
python scripts/spl_cobertura.py
```

`data/` esta en `.gitignore` (unos 1.6 GB). El script escribe `chequeos_por_tiro.csv`
(un renglon por tiro: eventos, cada chequeo y su valor con otras camaras) y
`resumen.json` (percentiles, medianas por tirador, sensibilidad y validaciones).
Codigo: `scripts/spl_common.py` (carga y camaras) y `scripts/spl_cobertura.py`
(eventos y chequeos).

**Licencia.** SPL Open Data es CC BY-NC-SA 4.0 (MLSE Sport Performance Lab). Los
archivos de esta carpeta son material derivado y se publican bajo la misma licencia.


## Datos para entrenar la red monocular

Desde la raíz del repo, con NumPy instalado y SPL descargado como arriba:

```bash
python scripts/spl_monocular.py --output data/spl_monocular
python -m unittest discover -s tests -p test_spl_monocular.py
```

El generador escribe un archivo NPZ por tiro, vista y variante en una carpeta por
tirador. El valor por defecto es tres proyecciones por vista: una a 15 pies de
distancia y 4 de altura, más dos con giro relativo de ±5°, distancia de 10 a 25
pies y altura de 2 a 6 pies. La semilla predeterminada es 17. La carpeta de
salida debe estar vacía. Con los 583 tiros se esperan 3498 ejemplos.

- `points_2d` y `points_2d_clean` contienen las secuencias con ruido y limpias
  respectivamente, en orden COCO-WholeBody y en coordenadas normalizadas de
  cámara (focal 1, eje vertical hacia abajo).
- `pose_3d_camera_cm` contiene las articulaciones en centímetros (derecha,
  abajo, adelante) desde el centro de cámara. `pose_3d_world_cm` y
  `ball_3d_world_cm` conservan el sistema original de SPL en centímetros para
  medir los chequeos. Los puntos ausentes se guardan como NaN.
- `time_s` conserva el tiempo de cada cuadro de SPL (30 o 60 fps, según sesión).
  El archivo también identifica tirador, sesión, tiro, vista y variante.
- `folds.json` indica las carpetas de entrenamiento y la carpeta de prueba de
  cada partición. Usar todas las variantes de un tirador en el mismo lado.

El ruido gaussiano independiente usa el desvío por punto y vista medido en
`docs/ruido-chequeos/video.json`, escalado por el largo nariz-tobillo proyectado.
Se usa el mismo desvío para las articulaciones homólogas de ambos lados, el de
la nariz para los ojos y el de la punta para ambos dedos del pie. Esta
simulación reproduce la magnitud medida y deja pendiente reproducir la
correlación temporal y las oclusiones. Los archivos generados en `data/` son
derivados de SPL Open Data y conservan su licencia.



### Prueba con MotionBERT Lite y VideoPose3D COCO

Se compararon los pesos originales sobre 24 tiros de cinco tiradores. Se tomaron
cuatro tiros espaciados por cada combinación de tirador y sesión, con una cámara
nominal por vista y ruido simulado del piloto. Perfil y atrás se procesaron por
separado. Se usaron los eventos de referencia de SPL para aislar el efecto de
la pose. La flexión de rodilla se evaluó en el fondo de referencia y el codo
estirado como máximo durante los 200 ms posteriores a la liberación.

| Medida | 2D | MotionBERT Lite | VideoPose3D COCO |
| --- | ---: | ---: | ---: |
| Error medio 3D por articulación, perfil | — | 9,23 cm | 13,00 cm |
| Error medio 3D por articulación, atrás | — | 14,07 cm | 17,41 cm |
| Codo en el armado, veredictos distintos de SPL | 1/24 | 0/24 | 1/24 |
| Codo estirado, veredictos distintos de SPL | 0/24 | 14/24 | 22/24 |
| Flexión de rodilla, veredictos distintos de SPL | 0/24 | 0/24 | 1/24 |
| Antebrazo alineado, veredictos distintos de SPL | 1/24 | 3/24 | 8/24 |
| Codo cerca del cuerpo, veredictos distintos de SPL | 3/24 | 4/24 | 16/24 |

El error 3D se centra en la pelvis y promedia 12 articulaciones observadas
durante el gesto. Se ajustó una escala por red con los otros cuatro tiradores,
sin rotar la predicción ni usar el 3D del tirador evaluado. Los dos métodos
vieron secuencias remuestreadas a 50 Hz y se promedió su inferencia con espejo.
MotionBERT usa recorte isotrópico, puntos centrales aproximados y confianza
simulada. VideoPose3D usa una cámara virtual de focal 1145 px y ancho 1000 px,
con orejas aproximadas a partir de ojos y nariz. El 2D aplica las fórmulas del
catálogo sobre puntos proyectados con ruido. En los chequeos de atrás, la
referencia es el plano frontal ortogonal de SPL. La prueba cubre cámara nominal,
ruido simulado y eventos conocidos; falta medir con video real y su detección
de fases.

Para reproducir con NumPy, OpenCV y PyTorch, ubicar las implementaciones
oficiales en `data/lifting/MotionBERT` (revisión `705d3a9`) y
`data/lifting/VideoPose3D` (revisión `1afb1ca`). Guardar el [checkpoint MotionBERT
Lite](https://huggingface.co/walterzhu/MotionBERT/blob/main/checkpoint/pose3d/FT_MB_lite_MB_ft_h36m_global_lite/best_epoch.bin)
como `data/lifting/modelos/motionbert-lite.bin` y el [checkpoint VideoPose3D
COCO](https://github.com/facebookresearch/VideoPose3D/blob/main/INFERENCE.md#step-1-downloading-the-pretrained-model)
como `data/lifting/modelos/videopose3d-coco.bin`. El script verifica los hashes.

```bash
python scripts/comparar_lifting_spl.py
```

Resultados por tiro en `data/lifting/comparacion/chequeos.csv` y `poses.csv`.



### Ajuste de la salida de MotionBERT Lite

El experimento usa los tiros marcados como derechos por el detector de eventos
de SPL. Se entrena con cuatro tiradores y se evalúa con el quinto, una vez por
tirador. En entrenamiento se mezclan las dos vistas y dos posiciones de cámara
por vista. Cada entrada sigue siendo monocular. En prueba se usa la cámara
nominal por ambas vistas.

El encoder queda congelado. Se ajusta la capa lineal de salida para predecir
posiciones relativas a la pelvis en centímetros. Se inicializa con los pesos
de la capa original, escalados usando los cuatro tiradores de entrenamiento.
Esa misma versión escalada se usa para medir el modelo original. El ajuste
tiene 60 pasos y una penalización que mantiene la capa cerca de la
inicialización. Ambos modelos reciben la misma ventana de 81 cuadros a 50 Hz
alrededor de la liberación. Se amplía hacia atrás si hace falta incluir el
inicio del gesto indicado por SPL.
Se ejecuta una sola inferencia por vista y se vuelven a usar los eventos SPL
para medir los cinco chequeos. La corrida anterior entre arquitecturas tenía
otra ventana y aplicaba espejo en inferencia.

```bash
python scripts/ajustar_motionbert_spl.py
python scripts/graficar_ajuste_spl.py data/lifting/ajuste-spl
```

Con 568 tiros y cinco particiones, el error medio por articulación bajó
de 8,92 a 6,89 cm de perfil y de 13,64 a 8,08 cm desde atrás. Mejoró el
promedio de los cinco tiradores retenidos. En los 2840 chequeos por método,
el cálculo 2D discrepó 107 veces con SPL, MotionBERT original 183 y la versión
ajustada 197. El aumento de discrepancias se concentró en el codo en el
armado (5 a 22). Se excluyeron los 15 tiros que el detector de SPL marcó como
zurdos, ya que el evaluador aplica las reglas al brazo derecho. La prueba usa
proyecciones y ruido simulado, con los eventos de SPL como referencia. Queda
pendiente medir el rendimiento con video real.

![Error 3D, curvas de entrenamiento y veredictos](motionbert_ajuste.png)

La carpeta de salida guarda los pesos de las cinco capas ajustadas
(`head-sin-P000N.pt`), la pérdida de entrenamiento (`curvas.csv`) y los
resultados de prueba (`poses.csv` y `chequeos.csv`). Los pesos corresponden
al encoder oficial Lite de la prueba anterior y se conservan en `data/`.
Para usarlos, cargar el archivo en `model.head` e interpretar la salida
después de centrarla en la pelvis. La gráfica requiere Matplotlib.



### Tres chequeos con una cámara desde atrás

Se retomaron los mismos 568 tiros de prueba, la cámara nominal trasera y la
capa ajustada sin el tirador evaluado. A cada método se le dio solo la vista
trasera. También se incluyó el cálculo 2D de perfil de los mismos tiros
como referencia práctica. Los ángulos 3D se contrastaron con el esqueleto
original de SPL, usando los eventos ya identificados para cada tiro.

| Chequeo | 2D desde atrás | MotionBERT original, atrás | MotionBERT ajustado, atrás | 2D de perfil |
| --- | ---: | ---: | ---: | ---: |
| Codo en el armado | 48,14° / 519 | 6,52° / 26 | 9,18° / 62 | 2,42° / 7 |
| Codo estirado | 9,64° / 15 | 32,19° / 533 | 36,20° / 534 | 3,38° / 12 |
| Flexión de rodilla | 44,07° / 475 | 20,65° / 264 | 14,84° / 157 | 1,48° / 0 |

Cada celda indica error angular absoluto medio y cantidad de veredictos
distintos de SPL entre 568 tiros. En el codo en el armado, había solo cinco
tiros fuera de rango y ambas versiones de MotionBERT los omitieron. En
flexión de rodilla, la versión ajustada señaló los 93 tiros fuera de rango,
con 157 correcciones extra. Ayuda a recuperar el ángulo de la rodilla desde
atrás y todavía hace falta reducir esas falsas correcciones. Para extender
el codo, el 2D desde atrás tuvo 15 omisiones y ninguna corrección extra.
El 2D de perfil conservó el menor error angular en los tres chequeos.

![Errores de ángulo y veredicto con una sola cámara trasera](motionbert_atras.png)

```bash
python scripts/chequear_spl_desde_atras.py
```

La salida queda en `data/lifting/chequeos-desde-atras/`, con los grados por
tiro, las correcciones falsas y omitidas por método, y el gráfico comparativo.


## Que trae cada sesion

| | 2024-08-28 | 2025-12-18 |
|---|---|---|
| Tiradores / tiros | P0001 / 125 | P0001-P0005 / 458 |
| Frecuencia | 30 fps (33 ms por cuadro) | 60 fps (17 ms) |
| Caderas, hombros, codos, munecas, rodillas, tobillos, pies | si | si |
| Base de pulgar y menique (mano) | si | si |
| Dedos (4 puntos por dedo) | **no** (todos vacios) | si |
| Cadera media y cuello | no (se usa el promedio de las caderas) | si |
| Pelota | falta en 46% de los cuadros; se pierde a unos 10 pies de altura, antes del aro | falta en 1%; vuelo completo hasta el aro |
| Cuadros vacios | ninguno | 0.2% |

Los cinco tiradores tiran con la derecha: la mano derecha es la ultima en tocar la pelota
en todos los tiros. No hizo falta espejar a nadie (el espejado esta implementado).

## Ver los tiros

SPL no trae video: solo el esqueleto 3D y la pelota. Para verlos como los ve el sistema,
`python scripts/spl_animar.py` arma un GIF por tirador en `docs/spl/animaciones/` (no se
commitean), con la vista de perfil y la de atras lado a lado, el brazo de tiro en rojo,
la pelota en naranja y la fase y el tiempo desde la liberacion arriba. Para un tiro
puntual: `python scripts/spl_animar.py P0002 T0011`.

## Camaras virtuales

Camaras niveladas a 4 pies (1.2 m) de altura y 15 pies (4.6 m) del tirador, con
perspectiva: perfil del lado de la mano de tiro, mirando perpendicular a la linea de
tiro; atras sobre la linea tirador-aro. Para ver cuanto depende de la camara se repitio
todo a 10 pies, 25 pies y en proyeccion ortografica (camara infinitamente lejos). La
mediana de la diferencia contra 15 pies es menor a 1.4 grados en todos los chequeos y
menor a 0.5 en la mayoria (columna "dif. max por camara"): **la distancia de camara no
es critica** dentro de ese rango.

## Eventos

Se marcan en 3D (es la referencia; el pipeline los marcara en 2D desde perfil). Se
pudieron marcar en los 583 tiros.

- **Liberacion**: ultimo cuadro en que la punta del dedo medio esta a menos de un radio de
  pelota + 0.15 pies del centro de la pelota (sesion 2025). En 2024, sin dedos, se usa la
  palma (base de pulgar y menique) corrida por el desfase medido en 2025: la palma se
  separa una mediana de **33 ms** antes que la punta del dedo (16.7 a 67 ms).
- **Inicio concentrico**: arranque de la ultima subida de la pelota mientras esta en las
  manos (primer cuadro, hacia atras desde la subida mas rapida, en que la velocidad
  vertical baja del 10% de su maximo). La pelota estuvo visible en el agarre en todos los
  tiros, asi que nunca hizo falta el respaldo. Usando la muneca en lugar de la pelota, la
  mediana de diferencia es -33 ms, salvo P0002 (ver abajo).
- **Inicio de lanzamiento**: arranque de la apertura del codo, con la misma regla sobre el
  angulo del codo.
- Duraciones (medianas): concentrica 367 ms, lanzamiento 167 ms.

**Hallazgo para "Fases del tiro".** "Punto mas bajo de la pelota" y "maxima flexion de
rodilla" no coinciden: la rodilla sigue flexionando una mediana de **350 ms** despues de
que la pelota empieza a subir (P0004 y P0003 casi juntos; P0002 1.6 s). P0002 tira en
dos tiempos: sube la pelota con las rodillas casi rectas, frena arriba y despues empuja
con las piernas. Ese es justamente el desfase que mide "arranque coordinado", pero tambien vuelve fragil al
evento: segun la regla elegida, el inicio concentrico de P0002 se corre mas de un
segundo.

## Tabla de cobertura

| Chequeo | Vista | Puntos que usa | Calculable | Comentario |
|---|---|---|---|---|
| Codo cerca del cuerpo | atras | hombros, caderas, codo | si, con aviso | En el inicio concentrico el brazo apunta hacia la camara de atras: en 44 tiros (8%) se ve menos del 40% de su largo y el angulo pierde sentido (llega a 150 grados). Hace falta marcarlo "no evaluable" cuando el brazo se ve corto. |
| Antebrazo alineado | atras | codo, muneca, eje | si | |
| Brazo a 90 | perfil | hombro, codo, eje | si | |
| Cuerpo inclinado entero | perfil | tobillos, hombros | si | |
| Tronco quebrado | perfil | tobillos, caderas, hombros | si | El maximo en la ventana lo domina la flexion del inicio concentrico (cadera atras, tronco adelante). Medido en el inicio de lanzamiento ("tronco quebrado al inicio de lanzamiento") separa mejor el tronco quebrado de la flexion normal. |
| Arranque coordinado | perfil | rodilla, tronco, brazo | si | Resolucion de 33 ms en 2024 y 17 ms en 2025. Depende del umbral de velocidad (20%). |
| Llegada coordinada | perfil | rodilla, codo | si | La rodilla llega a su maxima extension siempre despues del inicio de lanzamiento (minimo 167 ms, p5-p95 217 a 500 ms). |
| Brazo final | perfil | hombro, muneca, eje | si | |
| Mano firme | perfil | muneca, codo, base de pulgar y menique | **parcial** | Se puede calcular, pero SPL no registra la extension de muneca: el angulo dorsal queda en una mediana de 176 grados (mano casi en linea con el antebrazo; en 3D, entre el inicio concentrico y la liberacion, el desvio mano-antebrazo tiene mediana 18 grados y maximo tipico 27, sobre 153 tiros de 2025), cuando en el tiro deberia estar cerca de 90. La variacion que da es ruido del modelo de pose, no tecnica. **El rango de mano firme no puede salir de SPL**, ni tampoco calibrarse con SPL el latigazo para la liberacion sin pelota. |
| Pierde fuerza (flexion de rodillas) | perfil | cadera, rodilla, tobillo | si | |
| Pelota sale derecha | atras | pelota | si; aro **parcial** | Inclinacion: 583 tiros. Variante con aro: solo 2025 y solo cuando la pelota llega a la altura del aro con tracking (333 de 458). En 2024 la pelota se pierde antes. |
| Arco | perfil | pelota | si en 2025, **parcial** en 2024 | En 2024 la pelota se pierde subiendo y el apice se extrapola (mediana 10 pies contra 12.8 en 2025). |
| Dedo medio sobre el diametro (condicional) | atras | dedo medio, pelota | solo 2025 | Exploratorio: desplazamiento lateral de la punta del dedo medio respecto del centro de la pelota. |
| Mano guia (condicional) | atras | muneca y nudillo medio de la mano guia | solo 2025 | Bimodal: P0001 y P0005 cerca de 10 grados, el resto 36 a 42. |
| Dedos separados (condicional) | 3D | indice y menique | solo 2025 | Medido en 3D; en 2D depende de como gire la mano respecto de la camara. |

Los chequeos condicionales tienen los puntos, pero queda por ver si la misma pose que no
registra la muneca registra bien los dedos: no se uso como referencia hasta comparar con
video.

## Distribucion preliminar

Angulos en grados. Signos: en atras, positivo es hacia afuera (lado de la mano de tiro);
en perfil, positivo es hacia adelante (hacia el aro). "Arranque coordinado" es la diferencia entre el primer
y el ultimo arranque de rodilla, tronco y brazo; "llegada coordinada" es positiva cuando la rodilla llega
despues del inicio de lanzamiento. "Arco" es la altura del apice sobre la liberacion en largos
nariz-tobillo de la imagen. "IQR dentro del tirador" es la mediana del rango
intercuartil de cada tirador.

| chequeo o medida | unidad | n | p5 | p25 | p50 | p75 | p95 | medianas por tirador (min a max) | IQR dentro del tirador | dif. max por camara |
|---|---|---|---|---|---|---|---|---|---|---|
| codo cerca del cuerpo | grados | 583 | -4.5 | 0.03 | 3.1 | 7.4 | 150 | -3.6 a 14.1 | 3.5 | 0.87 |
| antebrazo alineado | grados | 583 | -35 | -30 | -27 | -18.6 | -16.1 | -33 a -17.6 | 2.5 | 0.44 |
| brazo a 90 | grados | 583 | 62 | 76 | 91 | 98 | 126 | 68 a 122 | 7.0 | 0.31 |
| cuerpo inclinado | grados | 583 | 2.8 | 3.9 | 6.2 | 7.7 | 8.5 | 3.2 a 8.3 | 0.76 | 0.02 |
| tronco quebrado | grados | 583 | 3.4 | 14.4 | 21 | 24 | 27 | 10.2 a 26 | 2.5 | 0.16 |
| tronco quebrado al inicio de lanzamiento | grados | 583 | -2.1 | 4.1 | 7.5 | 11.1 | 15.3 | 0.91 a 13.2 | 3.1 | 0.14 |
| arranque coordinado | ms | 582 | 0 | 83 | 367 | 533 | 1033 | 33 a 567 | 200 | 0 |
| llegada coordinada | ms | 583 | 217 | 233 | 317 | 433 | 500 | 217 a 467 | 33 | 0 |
| brazo final | grados | 583 | 29 | 32 | 34 | 36 | 60 | 30 a 59 | 2.0 | 0.16 |
| mano firme | grados | 549 | 1.66 | 3.7 | 5.5 | 7.6 | 10.2 | 2.8 a 8.7 | 1.98 | 0.27 |
| pierde fuerza (flexion de rodillas) | grados | 583 | 114 | 119 | 122 | 125 | 159 | 116 a 158 | 2.6 | 0.59 |
| pelota sale derecha | grados | 583 | -5.7 | -1.31 | 0.99 | 3.5 | 12.6 | -2.1 a 7.8 | 3.3 | 1.15 |
| pelota dentro del aro | radios de aro | 333 | -1.37 | -0.32 | -0.08 | 0.10 | 1.00 | -0.11 a 0.07 | 0.56 | 0 |
| arco | largos nariz-tobillo | 568 | 0.54 | 0.86 | 1.11 | 1.44 | 1.77 | 0.72 a 1.66 | 0.12 | 0.03 |
| dedo medio centrado | radios de pelota | 458 | -0.05 | 0.11 | 0.25 | 0.34 | 0.56 | 0.06 a 0.48 | 0.15 | 0 |
| mano guia | grados | 458 | 5.5 | 10.4 | 35 | 39 | 45 | 9.3 a 42 | 4.2 | 1.34 |
| dedos separados | grados | 458 | 2.3 | 6.3 | 10.0 | 14.7 | 44 | 6.8 a 22 | 4.8 | 0 |

Medianas por tirador:

| chequeo | P0001 2024 | P0001 2025 | P0002 | P0003 | P0004 | P0005 |
|---|---|---|---|---|---|---|
| codo cerca del cuerpo | 3.6 | 0.2 | 2.3 | -3.6 | 6.2 | 14.1 |
| antebrazo alineado | -33 | -27 | -17.6 | -17.8 | -28 | -26 |
| brazo a 90 | 93 | 75 | 88 | 98 | 122 | 68 |
| cuerpo inclinado | 3.2 | 7.7 | 5.2 | 8.3 | 6.8 | 5.4 |
| tronco quebrado | 21 | 23 | 10.2 | 26 | 17.9 | 21 |
| tronco quebrado al inicio de lanzamiento | 13.2 | 8.6 | 0.9 | 5.9 | 10.0 | 5.2 |
| arranque coordinado (ms) | 433 | 483 | 567 | 108 | 33 | 317 |
| llegada coordinada (ms) | 467 | 383 | 433 | 233 | 217 | 317 |
| brazo final | 33 | 34 | 35 | 30 | 59 | 32 |
| pierde fuerza (flexion de rodillas) | 119 | 122 | 158 | 124 | 123 | 116 |
| pelota sale derecha | 7.8 | 1.0 | -1.7 | 2.2 | -2.1 | 1.4 |
| arco | 0.7 | 0.9 | 0.8 | 1.4 | 1.7 | 1.2 |
| mano guia | - | 10.1 | 40 | 36 | 42 | 9.3 |
| dedos separados | - | 11.4 | 6.8 | 8.8 | 22 | 6.8 |

## Lectura

- **Cada tirador repite su tiro y los tiradores difieren mucho entre si.** En casi todos
  los chequeos la distancia entre medianas de tiradores es varias veces el rango
  intercuartil dentro de cada uno (brazo a 90: 68 a 122 grados entre tiradores contra 7 dentro;
  pierde fuerza: 116 a 158 contra 2.6). Por eso el valor correcto no puede salir del promedio
  de estos tiradores: sale de la tecnica objetivo, y cada diferencia de un tirador con ella es
  una correccion (P0004 con el brazo final bajo, 59, o P0002 casi sin flexion de rodillas,
  158). La variacion dentro de cada tirador si sirve: da una idea del margen minimo para no
  marcar como error lo que cambia de un tiro a otro.
- **Brazo a 90 cae centrado en 90** (mediana 91), coherente con la unica constante convencional
  del catalogo.
- **El mismo tirador cambia entre sesiones** (P0001: brazo a 90 da 93 en 2024 contra 75 en 2025;
  cuerpo inclinado, 3.2 contra 7.7). Puede ser el tirador o el sistema de captura, que no fue el mismo
  modelo de pose en las dos sesiones.
- **Las mediciones de pelota tienen senal.** Como control de medicion (no de tecnica), la
  inclinacion de "pelota sale derecha" sigue el punto de llegada lateral al aro (Spearman 0.35; con la variante
  de aro 0.50) y el arco sigue el angulo de entrada (0.54).
- **2024 a 30 fps es la sesion debil**: sin dedos, pelota que se pierde antes del aro y
  33 ms de resolucion en arranque y llegada coordinados. "Pelota sale derecha" de P0001 da 7.8 grados en 2024 contra
  1.0 en 2025, probablemente por la pelota ruidosa al salir del volumen de captura.

## Limites

- 5 tiradores no profesionales, sin datos de estatura ni nivel; ningun tiro esta marcado
  como buena o mala tecnica.
- La pose de SPL es de captura sin marcadores, no una referencia de laboratorio; la
  muneca muestra que puede fallar justo donde el catalogo mira.
- Las camaras son ideales: sin ruido de pose 2D, sin oclusion y con el tirador centrado.
  El pipeline real va a dar distribuciones mas anchas.
- Umbrales de eventos (0.15 pies, 10% y 20% de velocidad) elegidos para esta prueba; no
  estan validados contra marcas manuales.
