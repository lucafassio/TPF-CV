# Referencia de dos camaras: triangulacion del primer test

Posicion 3D de cada articulacion del primer test, sacada de los dos videos propios (perfil
y atras). Es solo para desarrollo y entrenamiento: el producto usa una camara.

## Como correrlo

```
.venv\Scripts\python scripts\piloto_triangulacion.py
```

Usa los puntos ya guardados en `data/piloto/test1_perfil/` y `data/piloto/test1_trasera/`
y los videos de `videos/`. Tarda unos 3 minutos. Guarda:

- `data/piloto/test1_3d/esqueleto_3d.npz`: esqueleto 3D por cuadro (23 puntos de cuerpo y
  pies), error de reproyeccion por cuadro y por articulacion en cada vista, y las dos
  camaras calibradas. Escala: la distancia entre camaras vale 1; ejes de la camara de
  perfil. No se commitea (esta en `data/`).
- `docs/piloto/triangulacion_test1.json`: resumen de calidad con y sin estabilizar, y el
  barrido de focales fijas.
- `docs/piloto/triangulacion_test1.png`: esqueleto 3D en cuatro momentos del primer tiro,
  error de reproyeccion mediano por cuadro en el tiempo y largos de huesos en el tiempo.
- `data/piloto/revision/triangulacion_test1.mp4` (con
  `.venv\Scripts\python scripts\piloto_triangulacion_video.py`, despues del anterior): las dos
  camaras con lo que detecto el modelo (rojo) y el esqueleto 3D proyectado (verde), y al
  costado el 3D girando. Es la forma de revisarlo a ojo. No se commitea (muestra a la
  persona).
- `data/piloto/<vista>/homografias.npz`: movimiento de cada camara, se reutiliza
  (`--rehacer-homografias` lo recalcula).

Las funciones estan en `scripts/triangulacion.py` y tienen tests en `tests/`
(`.venv\Scripts\python -m unittest discover -s tests -t .`).

## Pasos

1. **Sincronizar.** Cada cuadro de perfil se empareja con el de atras mas cercano a
   `t - 0,6 s` (desfase medido antes con la altura de la muneca). Quedan 1038 pares.
2. **Estabilizar.** Las dos camaras se movieron durante la toma (telefonos sin tripode):
   la de atras corre la imagen unos 50 px en los primeros 6 s y la de perfil unos 25 px a
   lo largo del video. Cada cuadro se lleva al cuadro del medio del video con una
   homografia estimada con rasgos del fondo, tapando la caja de la persona.
3. **Calibrar con el esqueleto.** Sin tablero ni objeto de medida, la calibracion sale de
   las mismas articulaciones vistas desde las dos camaras. Se ajustan las dos focales y la
   posicion de la camara de atras respecto de la de perfil minimizando dos cosas a la vez:
   el error de reproyeccion y cuanto cambia el largo de los huesos de piernas, tronco y
   cabeza entre cuadros. Brazos y pies quedan afuera del ajuste a proposito: son los
   **huesos de control**, y su estabilidad es una verificacion que el ajuste no fuerza. Se
   usan puntos con puntaje >= 0,5 en ambas vistas (99% de las observaciones).
4. **Triangular** cuadro por cuadro (metodo lineal) y medir el error de reproyeccion en
   cada vista.

## Que mide el error

No hay ground truth 3D: nadie midio donde estaba cada articulacion. El error de
reproyeccion compara el punto 3D, proyectado a cada camara, contra el punto 2D que detecto
el modelo en ese video. Mide si las dos vistas cuentan la misma historia, no si el modelo
acerto: si el modelo pone mal un codo en las dos vistas de forma coherente, el error da
bajo igual. Tampoco detecta una deformacion en profundidad que se vea igual desde las dos
camaras (justo lo que deja abierto la focal, ver hallazgos). Los largos de huesos de
control son un chequeo independiente de eso, y el video permite juzgarlo a ojo. Una
referencia de verdad necesita el tablero de la sesion de grabacion.

## Resultados

| | Sin estabilizar | Estabilizado |
|---|---|---|
| Error de reproyeccion mediano, perfil | 5,3 px | 3,4 px |
| Error de reproyeccion mediano, atras | 6,2 px | 4,0 px |
| Percentil 90, perfil / atras | 20 / 22 px | 12 / 16 px |

La imagen mide 478x850 px y la persona unos 600 px de alto: 4 px es menos del 1% de su
altura. Sin estabilizar, el error de cabeza y hombros es de 7 a 11 px; estabilizado baja a
1,3-2,2 px. Codos 3-4 px, munecas 6 px. Lo que mas erra son los pies (8 a 11 px): desde
atras los dedos quedan tapados por el talon y el modelo los inventa.

Variacion de largo de huesos a lo largo del video (rango intercuartil, en % del largo
tipico; un hueso real no cambia), con estabilizacion:

| Huesos de control (no calibran) | Variacion | Huesos de calibracion | Variacion |
|---|---|---|---|
| Brazo derecho (tiro) | 5,5% | Muslo derecho / izquierdo | 5,6% / 5,2% |
| Antebrazo derecho (tiro) | 9,2% | Pierna derecha / izquierda | 4,1% / 6,1% |
| Brazo izquierdo | 7,1% | Costado derecho / izquierdo | 4,7% / 3,2% |
| Antebrazo izquierdo | 9,2% | Hombro a hombro | 12,2% |
| Pie derecho | 5,3% | Cadera a cadera | 8,7% |
| Pie izquierdo | 19,8% | Oreja a oreja | 8,6% |

El brazo de tiro varia 5,5% sin haber entrado al ajuste: es la verificacion honesta. Los
antebrazos varian mas porque la muneca se mueve rapido y se desdibuja. Los anchos
(hombros, caderas, orejas) son lo peor: se ven de punta desde la camara de perfil, asi que
su profundidad depende de una sola vista y de una calibracion que no quedo bien fijada
(siguiente punto). Sin estabilizar, los brazos dan 7-11% y los anchos 13-14%.

## Hallazgos

- **La camara se mueve y hay que compensarlo.** Con camaras fijas en la cuenta, el error
  mediano de la vista de atras en los primeros segundos llega a 20 px. Estabilizar con el
  fondo lo resuelve sin pedir nada en la grabacion, pero solo corrige giros de la camara:
  si el telefono se desplaza, queda error en lo que esta a otra distancia que la pared del
  fondo. Por eso pies y piernas, que estan sobre el piso, empeoran al estabilizar (pies de
  3-6 px a 8-11 px; piernas de 3-4% a 4-6% de variacion).
- **El esqueleto solo no fija la focal ni el angulo entre camaras.** La persona ocupa una
  franja angosta de la imagen y las dos camaras apuntan a ella, que es justo el caso en que
  la focal y la profundidad se compensan entre si. Con focales fijas de 1100 a 1800 px el
  ajuste queda practicamente igual de bueno (costo dentro del 1,3% del mejor, reproyeccion
  3,8-3,9 px) con angulos entre camaras de 87 a 104 grados. Sin limite, el ajuste llego a
  dar 6579 px para la camara de atras (un zoom de 11x) con el mismo costo. Por eso la focal
  quedo acotada a lo razonable para un telefono (de 0,5 a 3 veces la de su camara
  principal). La calibracion elegida (focales 943 y 818 px, 79 grados) es una de muchas casi
  equivalentes, y la forma 3D, sobre todo profundidades y anchos, hereda esa duda. Con
  focales chicas (500 a 900 px) el ajuste empeora y el angulo baja a 47-70 grados, que no
  coincide con una toma de perfil y otra de atras.
- **El desfase de 0,6 s alcanza.** El error no crece con la velocidad de las articulaciones
  (correlacion 0,02), asi que medio cuadro de desfase residual no es el problema.

## Que agregar en la sesion de grabacion

En orden de prioridad:

1. **Telefonos en tripode (o apoyados), sin tocarlos durante la toma.** Elimina la
   estabilizacion y su error en piernas y pies. Es lo mas barato y lo que mas error saca.
2. **Un tablero de ajedrez impreso (A3 o mas grande, pegado sobre carton rigido), mostrado
   a cada camara por separado desde varias inclinaciones al principio, y despues sostenido
   un par de segundos donde lo vean las dos a la vez.** Lo primero fija la focal y la
   distorsion de cada telefono, que es justo lo que el esqueleto no logra; lo segundo fija
   la posicion de una camara respecto de la otra y la escala en centimetros. Con eso la
   triangulacion deja de depender de la forma del cuerpo y todos los largos de huesos pasan
   a ser verificacion. Se calibra con `cv2.calibrateCamera` y `cv2.stereoCalibrate`.
3. **Si no hay tablero: un objeto rigido de medida conocida (por ejemplo un palo de 1 m)
   pasado por varias posiciones frente a las dos camaras.** Da escala y ayuda a fijar el
   angulo, pero no resuelve la focal tan bien como el tablero.
4. **Zoom en 1x y sin cambiarlo durante la toma, y la persona entera con margen abajo**:
   desde atras los pies quedaron pegados al borde inferior.
