# Ajuste de MotionBERT Lite con dos cámaras

El comando entrena la capa de salida con la [triangulación por tanda](triangulacion.md)
y evalúa RTMW 2D, MotionBERT Lite original y MotionBERT ajustado en tiros reservados.
Mantiene fijo el resto del modelo y usa el mismo ajuste regularizado que la
[prueba con SPL](../spl/README.md). Cada predicción usa la pose 2D de una sola vista.

## Entrenar y evaluar

Prepará las poses `cuerpo.jsonl` de perfil y atrás para cada tanda. Guardá los pesos y
el código original de MotionBERT Lite en `data/lifting/` como indica el documento de SPL.
El ajuste usa NumPy, OpenCV y PyTorch. Prepará un JSON que indique `derecha` o `izquierda`
por identificador de tirador, con el mismo identificador que figura en `tiros.csv`.
Por ejemplo, `{"A": "derecha", "B": "izquierda"}` para los tiradores A y B.

Con los esqueletos exploratorios en `data/grabacion/triangulacion/`, corré:

```bash
python scripts/ajustar_motionbert_dos_camaras.py --manos data/grabacion/manos.json --out data/lifting/ajuste-dos-camaras-exploratorio
```

Con los esqueletos métricos de la [calibración de cancha](calibracion_cancha.md),
pasá su carpeta y elegí las tandas que corresponda evaluar. Por ejemplo:

```bash
python scripts/ajustar_motionbert_dos_camaras.py --referencia data/grabacion/calibracion-cancha/cancha --tandas 2 4 --manos data/grabacion/manos.json --out data/lifting/ajuste-dos-camaras-cancha
```

El comando toma las dos poses del mismo tiro, alinea la vista de atrás con el desfase
de `tandas.csv` y usa los eventos calculados en perfil para las tres variantes y la
referencia. Si la triangulación se hizo con otro desfase, pasá el mismo CSV que usaste
para triangular con `--tandas-csv`. `--poses` y `--lifting` permiten indicar carpetas
alternativas. El comando usa CUDA si está disponible y CPU en el resto de los casos.

Cada partición reserva todos los tiros de un tirador, en ambas vistas. Ajusta la escala
y los pesos con las articulaciones válidas de los demás tiradores. La corrida requiere
al menos dos tiradores y datos válidos para entrenar en cada partición. `resumen.json`
registra qué tiros aportaron al ajuste, cuáles se reservaron y qué archivo contiene los
pesos de cada partición. `por_tiro.csv` y `por_chequeo.csv` muestran los resultados de
la evaluación. Usá una carpeta nueva para cada corrida.

## Cuándo evaluar un ajuste

Para cada método de una cámara, vista y chequeo, compará los tiros reservados con la
referencia. Vale evaluar el ajuste si la diferencia absoluta media supera el margen
del chequeo o si cambia al menos un veredicto en un par donde ambos métodos pudieron
emitirlo. Revisá los denominadores y los casos sin veredicto que informa el CSV.
El resultado del ajuste se compara con el original sobre esos mismos tiros.

La regla se activa con `--referencia-validada` una vez que una validación independiente
respalde los ángulos de las tandas seleccionadas. El control del piso respalda la escala
y el nivel de la cancha. Las corridas exploratorias registran diferencias, cobertura y
discrepancias como diagnóstico del flujo y dejan vacía la decisión de ajuste.

## Verificación del flujo

La corrida exploratoria en CPU procesó los 61 tiros de la sesión y generó tres archivos
de pesos y 1.464 filas de chequeo por tiro. Las tres particiones reservaron 10, 20 y 31
tiros, respectivamente. Se comprobó que cada tiro se evaluara con los pesos de la
partición que reservó a su tirador.

Una segunda corrida procesó 21 tiros en dos particiones con la referencia en metros
de las tandas 2 y 4, que verificaron la escala y el piso. Ambas corridas muestran que
el flujo carga los datos, entrena y escribe los informes. La comparación para decidir
si conviene ajustar queda en el [seguimiento de validación angular](https://github.com/lucafassio/TPF-CV/issues/69).
