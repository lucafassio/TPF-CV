# Referencia de dos camaras por tanda (exploratoria)

Esqueleto 3D de cada tiro de la [sesion de grabacion](README.md), sacado de las vistas de
perfil y de atras. Sigue el mismo metodo que el [primer test](../piloto/triangulacion.md):
estabilizar cada camara con el fondo, calibrar con el propio esqueleto y triangular cuadro
por cuadro. **Es exploratoria**: no hay medidas de cancha ni patron de calibracion, asi que
no sirve como referencia cuantitativa hasta que se calibre con medidas.

El flujo con [medidas de cancha y verificación independiente](calibracion_cancha.md)
reutiliza las poses y homografías de este proceso.

## Como correrlo

Necesita los clips de perfil (`2026*.mp4`) y de atras (`IMG_29*.MOV`) en
`data/grabacion/clips/`, con sus nombres originales.

```
.venv\Scripts\python scripts\triangulacion_tandas.py
```

Corre tres fases, que tambien se pueden pedir sueltas con `--fase pose|triangular|video` y
para algunas tandas con `--tandas 1 3`:

1. **pose**: persona y cuerpo (YOLOX + RTMW) en uno de cada dos cuadros (30 por segundo),
   desde 2 s antes hasta 0,8 s despues de cada suelta de `tiros.csv`. En la vista de atras
   la ventana se corre con el desfase de `tandas.csv`. Es lo lento: en CPU con 6 hilos tarda
   unas 2 horas las seis tandas. Retoma lo que ya este guardado.
2. **triangular**: estabiliza, calibra y triangula cada tanda. Unos minutos.
3. **video**: un video de revision por tanda.

Guarda:

- `data/grabacion/triangulacion/<tanda>/<vista>/cuerpo.jsonl`: pose 2D por cuadro.
- `data/grabacion/triangulacion/<tanda>/<vista>/homografias.npz`: movimiento de la camara
  (`--rehacer-homografias` lo recalcula).
- `data/grabacion/triangulacion/<tanda>/esqueleto_3d.npz`: esqueleto 3D con el contrato que
  lee `scripts/prueba_una_camara.py --triangulacion`: `times` en el reloj de perfil,
  `points` (cuadros, 23, 3) en orden COCO con pies, `valid`, `R`, `t`, `K1`, `K2` y el error
  de reproyeccion por articulacion en cada vista. Escala: la distancia entre camaras vale 1;
  ejes de la camara de perfil.
- `docs/grabacion/triangulacion.json`: resumen de calidad por tanda.
- `data/grabacion/revision/tanda_<n>.mp4`: las dos camaras con lo que detecto el modelo
  (rojo) y el esqueleto 3D proyectado (verde), y al costado el 3D girando. A mitad de
  velocidad. No se commitea ni se sube: muestra a los tiradores.

Nada de `data/` se commitea.

## Diferencias con el primer test

- **Ventanas por tiro.** Cada clip dura mas de un minuto; solo se procesan los segundos
  alrededor de cada suelta.
- **Estabilizacion en dos pasos.** Cada cuadro se lleva al cuadro del medio de su ventana
  con rasgos del fondo, y el cuadro del medio de cada ventana al de la ventana central de la
  tanda. Si una ventana no comparte suficiente fondo con la central, se engancha con la
  vecina. Asi toda la tanda queda en un mismo sistema y se calibra una vez por tanda.
- **Focal acotada a la ficha de cada celular.** Perfil (Samsung Galaxy S24) y atras
  (iPhone 17 Pro) graban con la camara principal de 24 mm equivalentes. En un video
  vertical de 1080x1920 eso da 1331 px. El esqueleto solo no fija la focal (ver el primer
  test), asi que se deja moverse entre 0,8 y 1,5 veces ese valor: la estabilizacion de
  video recorta la imagen y la alarga.
- **Calibracion separable.** `calibrar` en `scripts/triangulacion_tandas.py` es el unico
  punto que cambia cuando haya medidas de cancha: recibe los pares de puntos y devuelve las
  dos camaras. Lo demas (triangular, resumir, guardar, video) no cambia.

## Resultados

**Exploratoria.** Calibrada con el propio esqueleto y la focal de ficha de cada celular, sin
medidas de cancha: los numeros dicen si las dos vistas cuentan la misma historia, no cuanto
mide nada. Corrida del 29 nov 2026 sobre los 18 clips de la sesion (1080x1920 px, perfil y
atras de cada tanda).

| Tanda | Tiros | Cuadros emparejados | Focal perfil | Focal atras | Angulo entre camaras | Reproyeccion perfil (mediana / p90) | Reproyeccion atras (mediana / p90) | Lado de tiro | Brazo de tiro | Antebrazo de tiro |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 10 | 834 | 1766 px (1,33x) | 1701 px (1,28x) | 94 grados | 2,4 / 7,3 px | 3,7 / 11,1 px | izquierdo | 3,5% | 7,2% |
| 2 | 10 | 835 | 1748 px (1,31x) | 1639 px (1,23x) | 94 grados | 2,9 / 9,0 px | 4,6 / 14,1 px | derecho | 4,0% | 12,0% |
| 3 | 10 | 828 | 1997 px (1,50x, limite) | 1624 px (1,22x) | 87 grados | 4,0 / 12,1 px | 6,5 / 18,7 px | derecho | 6,1% | 12,4% |
| 4 | 11 | 922 | 1997 px (1,50x, limite) | 1532 px (1,15x) | 89 grados | 3,1 / 9,1 px | 5,4 / 15,4 px | derecho | 7,0% | 9,9% |
| 5 | 10 | 838 | 1997 px (1,50x, limite) | 1570 px (1,18x) | 96 grados | 3,6 / 11,5 px | 5,7 / 17,9 px | derecho | 5,0% | 10,7% |
| 6 | 10 | 837 | 1997 px (1,50x, limite) | 1708 px (1,28x) | 92 grados | 5,1 / 13,8 px | 7,4 / 20,0 px | derecho | 4,4% | 10,1% |

Focal entre parentesis: multiplos de la de ficha (1331 px); el rango permitido es de 0,8 a
1,5x. Brazo y antebrazo: variacion de largo a lo largo de la tanda (rango intercuartil, en %
del largo tipico), y son huesos de control, que no entran al ajuste. El lado de tiro sale de
que hombro queda mas cerca de la camara de perfil, que se puso del lado de la mano habil. El
resto (por articulacion, huesos de calibracion, pies) esta en
[triangulacion.json](triangulacion.json).

Revision a ojo: dos cuadros por tanda del video de revision, a mitad de dos tiros. En los
doce el esqueleto proyectado cae sobre la persona en las dos vistas y el 3D tiene forma de
persona, incluso en los cuadros de mayor error (15-20 px desde atras, tanda 3 en la suelta y
tanda 6 en la carga).

### Hallazgos

- **Los 61 tiros tienen esqueleto 3D.** 5094 cuadros emparejados entre perfil y atras, con
  el 99% de los puntos del modelo usables en las dos vistas. Las seis tandas se calibran
  solas, sin tocar nada a mano.
- **El error es del mismo orden que en el primer test.** Mediana de 2,4 a 5,1 px en perfil y
  de 3,7 a 7,4 px atras (primer test: 3,4 y 4,0 px). Aca la imagen es mas grande (1920 px de
  alto contra 850) y la persona ocupa unos 650 px en perfil y unos 1000 px atras: en
  proporcion de su altura el error queda por debajo del 1%, como en el primer test.
- **El brazo de tiro se mantiene igual de estable.** Varia de 3,5 a 7,0% segun la tanda
  (primer test: 5,5%) y el antebrazo de 7 a 12% (primer test: 9,2%), sin haber entrado al
  ajuste. El antebrazo sigue siendo lo mas inestable de los dos por lo rapido que se mueve
  la muneca en la suelta.
- **La focal de perfil quedo pegada al limite en cuatro de seis tandas.** En las tandas 3 a
  6 el ajuste empuja la focal de perfil hasta 1,5 veces la de ficha, el maximo permitido. Es
  el mismo problema que el primer test: el esqueleto solo no fija la focal, y aca la decide
  el limite. El angulo entre camaras (87 a 96 grados) si coincide con una toma de perfil y
  otra de atras. Hasta tener medidas de cancha, profundidades y anchos de estas tandas son
  los menos confiables.
- **El error crece de la primera tanda a la ultima.** La mediana de atras pasa de 3,7 px en
  la tanda 1 a 7,4 px en la 6. Las tandas mas altas (3 a 6) son justo las que tienen la
  focal en el limite, asi que la calibracion forzada es la sospechosa principal; que 4 a 6
  sean de tiros intencionales no alcanza para explicarlo, porque la 3 (tiros normales) da
  igual de alto. El error casi no depende de la velocidad de las articulaciones
  (correlacion de 0,11 a 0,36), asi que el desfase entre camaras no parece ser la causa.
