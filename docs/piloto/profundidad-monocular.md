# Profundidad monocular relativa

El experimento reutiliza la reconstrucción RTMW 2D y lee el mapa de
[Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf)
en el píxel de cada articulación. Contrasta los chequeos con los métodos de
la [prueba de una cámara](prueba-una-camara.md).

## Extraer lecturas

Instalar las dependencias de `docs/piloto/requirements.txt`, PyTorch 2.9.1,
TorchVision 0.24.1 y Transformers 4.57.1. El script usa CPU de forma
predeterminada. `--dispositivo cuda` requiere una instalación de PyTorch con
CUDA. El modelo se descarga al correr por primera vez o se puede indicar una
carpeta de pesos con `--modelo`.

Ejecutar desde la raíz con las dos reconstrucciones 2D y sus videos originales.

```powershell
$env:USE_TF = '0'
python scripts/profundidad_monocular.py video --video videos/test1_perfil.mp4 --pose data/piloto/test1_perfil/cuerpo.jsonl --out data/profundidad/piloto-perfil
python scripts/profundidad_monocular.py video --video videos/test1_trasera.mp4 --pose data/piloto/test1_trasera/cuerpo.jsonl --out data/profundidad/piloto-atras
```

Para BARD, usar los MP4 y los JSON 2D del generador de la revisión NBA. Si está
disponible, pasar también su exportación visual. Cada video se empareja con
el JSON del mismo nombre.

```powershell
python scripts/profundidad_monocular.py nba --videos data/bard/recortes --poses data/bard/revision --revision data/bard/revision-visual/revision-bard.json --evidencia --paso 4 --out data/profundidad/nba
```

- Cada `lecturas.npz` conserva `frames`, `times` en el reloj local del video,
  `joints` como índices COCO-WholeBody, `points` en píxeles, `scores` y
  `depth` en unidades originales del modelo. `NaN` indica una articulación sin
  lectura. Los arrays `edge`, `scale` y `scale_jump` conservan las alertas y el
  contraste del mapa. En NBA, los JSON de revisión ya tienen el filtro de visibilidad y
  los puntos publicados se habilitan con valor 1, porque no traen puntaje.
- `--paso` permite muestrear el video. Se agregan los cuadros de los eventos y
  los ya inspeccionados en la revisión NBA. En un video suelto se pueden fijar
  con `--revision-cuadros`. `--evidencia` guarda el cuadro y el mapa juntos.
- `cobertura.csv` registra una fila por recorte con las lecturas disponibles
  sobre las posibles, los fallos de reconstrucción de la revisión y las
  alertas del modelo. Conserva el estado y motivo de los recortes excluidos.
  `configuracion.json` registra el paso, la resolución del procesador y la
  confianza.
- El mapa vuelve al tamaño del video antes de leer el píxel más cercano.
  Un marcador rojo señala que el rango en un vecindario de 7 × 7 supera
  el 15 % del contraste de la escena (percentil 90 menos percentil 10).
  Una alerta temporal indica un cambio mayor al 15 % de ese rango en el
  nivel del tronco, entre lecturas separadas por hasta 0,30 s. Movimiento,
  oclusión o cambios en el fondo pueden generar estas alertas. Los mapas
  coloreados se escalan por cuadro para inspección visual.

## Comparar chequeos y decidir si probar la fusión

Pasar el mismo archivo de eventos sincronizados y la misma triangulación que
en la prueba de una cámara. Para la tanda con pelota, extraer profundidad en
todos los cuadros y registrar la calidad de la referencia en los eventos.

```powershell
python scripts/evaluar_profundidad.py --eventos data/piloto/revision/resumen_ajustado.json --perfil data/profundidad/piloto-perfil/lecturas.npz --atras data/profundidad/piloto-atras/lecturas.npz --desfase-s 0.6 --triangulacion data/piloto/test1_3d/esqueleto_3d.npz --lifting data/lifting --out data/profundidad/comparacion-piloto
```

Se comparan RTMW 2D, RTMW con profundidad y, con `--lifting`, MotionBERT
original y ajustado. La comparación corta de SAM se puede incluir con
`--sam-atras`. Se conserva X e Y de RTMW para profundidad sola. Para agregar Z,
se centra la lectura en la pelvis, se invierte su signo y se multiplica por la
longitud del tronco en píxeles dividida por el contraste del mapa. La
profundidad de salida sigue siendo relativa. La escala de la escena, el
escorzo del tronco y los cambios de superficie visible pueden afectar los
ángulos reconstruidos. Los dos chequeos angulares definidos sobre el plano
trasero conservan el cálculo 2D del protocolo.

`por_tiro.csv` y `por_chequeo.csv` usan las reglas, unidades, ventanas,
veredictos y denominadores de la prueba de una cámara. Los errores y
conteos de correcciones falsas y omitidas se calculan con referencia
cuantitativa. El piloto y las tandas exploratorias conservan las lecturas
para inspeccionar discrepancias.

`fusion.json` registra la comparación pareada por vista y chequeo. Para
habilitar la fusión hacen falta la referencia cuantitativa, al menos dos
tiros comunes y las dos variantes de MotionBERT. En esos mismos tiros se
exige menor error absoluto medio contra todos los métodos incluidos, sin
perder cobertura de los métodos base ni aumentar correcciones falsas u
omitidas entre los pares. En los casos que pasan ese filtro se promedia Z
de profundidad con Z de MotionBERT ajustado, en su escala de tronco, y se
usan X e Y de MotionBERT. El informe compara la fusión con las dos
variantes de MotionBERT y la profundidad sola sobre la misma intersección
de tiros. Es una comparación descriptiva sobre la tanda.

## Resultados del piloto sin pelota

Depth Anything V2 Small corrió con la resolución objetivo del procesador
(518 × 518, con proporción conservada) en todos los cuadros disponibles.

| Vista | Cuadros con lectura | Lecturas de cuerpo | Lecturas de manos | Alertas de borde en mano sobre lecturas |
| --- | ---: | ---: | ---: | ---: |
| Perfil | 1.075 / 1.075 | 18.189 / 18.275 | 44.323 / 45.150 | 16.444 / 44.323 |
| Atrás | 1.044 / 1.044 | 17.592 / 17.748 | 34.261 / 43.848 | 14.530 / 34.261 |

Los cuatro métodos devolvieron veredicto en los 40 chequeos de los cinco
gestos. La tabla resume la diferencia absoluta mediana en grados respecto de
la triangulación del piloto, calculada a partir de `por_tiro.csv`. Los
eventos se ubicaron con las reglas del piloto sobre el RTMW de perfil, con
la velocidad del codo como sustituto de la liberación. La corrida local
conserva esos eventos en `data/profundidad/eventos-piloto.json`.

| Vista | Chequeo | RTMW 2D | RTMW + profundidad | MotionBERT Lite | MotionBERT SPL |
| --- | --- | ---: | ---: | ---: | ---: |
| Perfil | Codo en el armado | 3,5 | 3,3 | 3,1 | 8,7 |
| Perfil | Codo estirado | 3,7 | 3,4 | 2,5 | 2,6 |
| Perfil | Flexión de rodilla | 0,9 | 1,0 | 1,3 | 2,1 |
| Atrás | Codo en el armado | 100,0 | 24,7 | 20,8 | 24,5 |
| Atrás | Codo estirado | 11,7 | 3,0 | 42,4 | 47,5 |
| Atrás | Flexión de rodilla | 56,0 | 48,5 | 14,0 | 2,4 |
| Atrás | Antebrazo alineado | 1,5 | 1,5 | 5,7 | 5,2 |
| Atrás | Codo cerca del cuerpo | 0,6 | 0,6 | 2,8 | 2,9 |

Atrás, la diferencia en codo estirado fue menor con profundidad, aunque
apareció un desacuerdo de veredicto en uno de los cinco gestos.
En la revisión visual, los bordes de dedos y muñecas levantadas se mezclan
con el fondo y las manos superpuestas comparten lecturas. La triangulación
del piloto se calibró con el esqueleto y sirve para localizar discrepancias.
La comparación cuantitativa y la prueba de fusión quedan pendientes de la
[tanda con pelota](https://github.com/lucafassio/TPF-CV/issues/30) con
calibración independiente y una distancia de verificación medida.

## Resultados en los recortes NBA

Se procesaron los 51 recortes con la misma resolución objetivo. Se leyó
un cuadro de cada cuatro, más los eventos y cuadros inspeccionados en la
revisión visual.

| Recortes | Cuadros con lectura | Lecturas de cuerpo | Lecturas de manos | Alertas temporales |
| --- | ---: | ---: | ---: | ---: |
| Los 51 del lote | 1.713 / 1.836 | 29.121 / 31.212 | 71.480 / 77.112 | 8 |
| Los 50 incluidos en la revisión | 1.698 / 1.799 | 28.866 / 30.583 | 70.887 / 75.558 | 1 |

Entre los 50 incluidos, el vecindario disparó alertas en 6.608 lecturas
de cuerpo y 25.100 de mano. Son alertas de borde para revisar. En la
captura de `gsw-vs-phi-0022400864_49_1` (cuadro 128), la pelota y las manos
se funden en el mapa cerca del agarre. En `lac-vs-dal-0022400368_54_1` y
`min-vs-den-0022400952_122_1` hubo lecturas en solo 3 de 31 y 3 de 37
cuadros, respectivamente. En ambos recortes la revisión ya señalaba
oclusiones y cuadros sin detección.

El recorte excluido, `gsw-vs-nyk-0022400885_289_1`, acumuló siete de las
ocho alertas temporales. En el cuadro 128, el gráfico de la transmisión
tapa parte del cuerpo del tirador y el mapa le asigna valores de primer
plano. El salto restante fue en el cuadro 104 de
`chi-vs-tor-0022401223_48_1`. La cobertura mide la disponibilidad de
lecturas en los puntos 2D. La revisión NBA permite identificar fallos
visibles, y la tanda con dos cámaras permite contrastar los chequeos en 3D.
