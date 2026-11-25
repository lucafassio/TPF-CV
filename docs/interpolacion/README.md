# Red para interpolar el esqueleto 2D

Experimento de [Red que interpola el esqueleto](https://github.com/lucafassio/TPF-CV/issues/24).
La red recibe una sola vista por vez. Reconstruye los puntos corporales de COCO-WholeBody
con correspondencia en SPL, incluida la muñeca. Trabaja con huecos interiores de hasta
nueve cuadros, delimitados por observaciones válidas. Las puntas de los dedos quedan fuera
del experimento.

## Protocolo

- Tiros de la sesión 2025 de SPL (60 fps). Se espejan los tiros zurdos para que la mano de
  tiro quede siempre a la derecha. Se recorta de 1,6 s antes a 0,4 s después de la liberación
  de SPL, conservando los tiempos originales. El entrenamiento usa la cámara virtual nominal
  y dos variaciones por vista. Validación y prueba usan la nominal.
- El ruido de cada articulación y vista se agrega con el mismo procedimiento de
  [SPL monocular](../spl/README.md#datos-para-entrenar-la-red-monocular), a partir de las
  mediciones del piloto en [ruido-chequeos](../ruido-chequeos/README.md).
- Se separa por tirador. P0001, P0002 y P0003 entrenan, P0004 elige la época, P0005 prueba.
  Cada repetición y vista del mismo tiro queda en el mismo conjunto.
- Una red convolucional temporal predice la corrección a una interpolación lineal dentro del
  hueco y a un suavizado de los puntos observados. Recibe la máscara de observación y la de
  puntos con soporte. El entrenamiento usa el esqueleto limpio de SPL como referencia, con
  cuatro veces el peso en los puntos ocultos. La época se elige por la suma de los errores
  cuadráticos medios de los grupos oculto y observado en validación.
- En prueba se ocultan bloques de 1, 3, 5 y 9 cuadros, centrados cerca del inicio de
  lanzamiento y de la liberación. Se mide por separado la pérdida de todo el cuerpo y la
  pérdida de la muñeca de tiro. Cada punto puntuado tiene observaciones inmediatamente antes
  y después del hueco. Se comparan también secuencias ruidosas sin huecos inyectados.
- Las bases son Savitzky–Golay de nueve cuadros y orden tres, con relleno lineal interior
  previo, e interpolación lineal sola para huecos de hasta cinco cuadros. Los errores de
  todos los métodos de una fila se calculan sobre la misma intersección de puntos o tiros
  evaluables. La pérdida de cobertura se ve comparando `n_comun` con `n_elegible`.
- Se ejecutan los chequeos del piloto sobre ambas vistas reconstruidas. Se compara el inicio
  de lanzamiento con el que da el mismo detector sobre las proyecciones limpias. Se fija la
  liberación de SPL para todos los métodos. Las diferencias de tiempo se expresan en ms,
  `pie_adelantado` en porcentaje de nariz a tobillos, `frente` como fracción de esa longitud
  y los chequeos angulares en grados.

## Reproducción y pesos

Descargar [SPL Open Data](../spl/README.md#como-se-reproduce) y usar Python 3.10 con los
paquetes del piloto y PyTorch. Corrida de CPU verificada con PyTorch 2.9.1.

```sh
python -m pip install -r docs/piloto/requirements.txt
python -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
python scripts/entrenar_interpolacion.py
python scripts/evaluar_interpolacion.py
python -m unittest tests.test_interpolar_esqueleto
```

Por defecto se escriben `pesos.pt`, `curvas.csv`, `curvas.png` y `resultados_spl.csv` en
`data/interpolacion/`, fuera del control de versiones. Usar `--spl` si los archivos originales
están en otra carpeta y `--output` si se corre una segunda variante. Los pesos se obtienen
volviendo a correr el entrenamiento. Para reproducir la variante que parte de puntos
interpolados sin suavizar, usar `--base lineal` en el entrenamiento.

## Resultados sobre SPL

CPU, semilla 24, 12 épocas. El entrenamiento usó 271 tiros con tres proyecciones por
vista. La validación usó 89 tiros y eligió la época 11. Los resultados de abajo son sobre
98 tiros del tirador reservado. La red tiene 55.978 parámetros.

![Curvas de entrenamiento y validación](curvas.png)

RMSE de posición 2D, en porcentaje de la longitud nariz–tobillos. Cada fila combina las
dos vistas y los dos momentos de ocultamiento. En la secuencia sin huecos inyectados, el
RMSE de los puntos observados fue 0,284 % antes de filtrar y 0,151 % con cada filtro.

| Puntos ocultos | Cuadros | Puntos comparados | Lineal | Savitzky–Golay | Red |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cuerpo | 1 | 8.232 | 0,210 | **0,169** | 0,210 |
| Cuerpo | 3 | 24.696 | 0,274 | **0,244** | 0,298 |
| Cuerpo | 5 | 41.160 | 0,407 | **0,378** | 0,488 |
| Cuerpo | 9 | 74.088 | — | **0,843** | 0,954 |
| Muñeca | 1 | 392 | 0,297 | **0,223** | 0,298 |
| Muñeca | 3 | 1.176 | 0,454 | **0,384** | 0,456 |
| Muñeca | 5 | 1.960 | 0,774 | **0,712** | 0,777 |
| Muñeca | 9 | 3.528 | — | **1,686** | 1,728 |

RMSE del inicio de lanzamiento en ms. Cada fila contiene 196 ensayos emparejados
(98 tiros por dos momentos de ocultamiento). Sin huecos, el RMSE fue 13,5 ms con los
puntos observados, 10,9 ms con Savitzky–Golay y 11,8 ms con la red.

| Puntos ocultos | Cuadros | Lineal | Savitzky–Golay | Red |
| --- | ---: | ---: | ---: | ---: |
| Cuerpo | 1 | **14,2** | 14,7 | 15,1 |
| Cuerpo | 3 | 16,6 | **14,7** | 16,0 |
| Cuerpo | 5 | **26,2** | 33,3 | 28,9 |
| Cuerpo | 9 | — | 73,2 | **71,3** |
| Muñeca | 1 | **13,5** | 16,4 | 16,3 |
| Muñeca | 3 | **18,9** | 21,2 | 23,0 |
| Muñeca | 5 | **32,7** | 43,2 | 46,1 |
| Muñeca | 9 | — | **75,7** | 75,8 |

Los chequeos sensibles al instante también cambian. Con cinco cuadros de muñeca ocultos,
el RMSE de **codo en el armado** fue 2,70° con lineal, 2,02° con Savitzky–Golay y 1,99°
con la red. Para **hombro a 90** fue 2,68°, 4,10° y 4,33°, respectivamente. El CSV de la
corrida conserva cada chequeo, la cobertura, la mediana y el percentil 95.
[Tabla de resultados de SPL](resultados_spl.csv)

La red queda como experimento. Savitzky–Golay obtuvo el menor error de posición en los
ocho escenarios. La mejora de la red en el inicio de lanzamiento con nueve cuadros de
cuerpo perdidos fue de 1,9 ms en RMSE, con un error de posición 13 % mayor. La prueba
describe un tirador reservado con oclusiones simuladas.

## Control sobre video propio

Con la toma de perfil alcanza para medir la variación temporal, el inicio de lanzamiento
y los chequeos visibles de costado. La salida queda en `control_piloto_perfil.csv`.

```sh
python scripts/evaluar_interpolacion.py --solo-piloto --perfil-piloto data/piloto/test1_perfil/cuerpo.jsonl
```

Agregar `--atras-piloto data/piloto/test1_trasera/cuerpo.jsonl` para incluir los chequeos
de atrás y producir `control_piloto.csv`. El desfase se estima una sola vez sobre las
detecciones originales y también se puede indicar con `--desfase-piloto`.

Se mide la segunda diferencia temporal de los puntos observados, también por separado
para la muñeca de tiro, y cuánto cambian los chequeos de los gestos emparejables respecto
de las detecciones originales. La segunda diferencia incluye el temblor de la detección y
la aceleración real del gesto. El control caracteriza estabilidad sin referencia anatómica
marcada en el video.

### Resultado con las dos vistas

Se procesaron los 1.075 cuadros de perfil (478 × 850) y los 1.044 de atrás (464 × 832),
a unos 60 fps, con los pesos de YOLOX y RTMW verificados y ONNX Runtime con DirectML.
Se obtuvo un esqueleto en cada cuadro. Las vistas se alinearon con un desfase de 0,600 s
y se emparejaron los cinco gestos en ambos métodos.

| Medida | Original | Savitzky–Golay | Red |
| --- | ---: | ---: | ---: |
| Segunda diferencia corporal de perfil, mediana (% nariz–tobillos) | 0,626 | 0,121 | 0,121 |
| Segunda diferencia de muñeca de perfil, mediana (% nariz–tobillos) | 0,559 | 0,161 | 0,161 |
| Segunda diferencia corporal desde atrás, mediana (% nariz–tobillos) | 0,460 | 0,094 | 0,094 |
| Segunda diferencia de muñeca desde atrás, mediana (% nariz–tobillos) | 0,900 | 0,264 | 0,264 |
| Gestos con cambio de cuadro en el inicio de lanzamiento | — | 1 de 5 | 0 de 5 |
| Cambio del ángulo del antebrazo, mediana absoluta (°) | — | 1,75 | 2,12 |

Los dos filtros redujeron la variación mediana corporal 81 % de perfil y 80 % desde atrás.
En la muñeca, la reducción fue 71 % en ambas vistas. El único cambio de inicio de
lanzamiento fue de un cuadro (16,7 ms) con Savitzky–Golay respecto de las detecciones
originales. Esos resultados muestran una estabilidad comparable de los dos filtros en
el piloto. La decisión de dejar la red como experimento se sostiene en la comparación
de reconstrucción con huecos sobre SPL. [Tabla del control del piloto](control_piloto.csv)

Las métricas derivadas de SPL Open Data se distribuyen con la licencia CC BY-NC-SA 4.0 del
conjunto original (MLSE Sport Performance Lab).
