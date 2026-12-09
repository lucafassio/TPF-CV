# Llegada coordinada: variables de forma con regla, bosque y mini red

**Ningun intento de mejorar la deteccion de la llegada funciono.** El mejor resultado sigue siendo el de la [prueba anterior](../llegada-temporal/README.md): una regresion lineal sobre la curva de la pierna y la muneca, sin cambios. Sumarle medidas de la forma del movimiento no la mejoro, y ningun otro modelo la supero. Esta prueba no cambia nada en el demo.

## Que se hizo

1. **Se midieron 8 variables nuevas por tiro**, ademas de los tres tiempos que ya usan las reglas: cuanto flexiona la rodilla, a que angulo llega al estirarse y cuanto recorre; la mayor velocidad con que se estira, cuando ocurre y cuanto dura el estiramiento; y cuanto separa el final de la rodilla del de la pelvis, y el final de las piernas del comienzo de la subida de la muneca.
2. **Se probaron 41 combinaciones** de modelos y variables: la regla de pelvis sola y con un umbral sobre cada variable nueva, un Random Forest con cada combinacion de grupos de variables, la mini red de la prueba anterior con la curva sola y con cada combinacion sumada, y la regresion lineal sobre la curva.
3. **Se eligio un ganador con un criterio fijado antes de correr**: separar mejor las sueltas tempranas de las habituales con un tirador que el modelo no vio, y desempatar por menos falsos avisos, menos cambios al mover la suelta y menos variables.
4. **Se repitio todo 20 veces con los datos mezclados** dentro de cada tirador, para descartar que el ganador saliera por azar al elegir entre tantas combinaciones.

## Que dio

- **Gano la regresion lineal sobre la curva, la misma de la prueba anterior.** Aviso las 8 tempranas sin falsos avisos (exactitud balanceada 1,00 contra 0,81 de la regla de pelvis), y ninguna de las 20 corridas mezcladas paso de 0,75: no es azar. No usa ninguna variable nueva.
- **La mini red no mejoro con las variables nuevas.** Con forma y velocidad empato con la regresion, pero cambia mas avisos al mover la suelta un cuadro. Con los tiempos de las reglas empeoro.
- **El Random Forest no funciono con ninguna combinacion.** No encontro ninguna de las tres tempranas del segundo tirador.
- **A la regla de pelvis solo la ayudo una variable**, cuanto antes del final de las piernas empieza a subir la muneca: encuentra las tres tempranas que faltaban y conserva la tardia, pero marca un tiro habitual y 7 de 8 tiros dudosos del primer tirador. Puede estar midiendo el estilo de ese tirador.
- **La regresion lineal sola mantiene sus limites**: pierde la unica tardia confirmada (T6-02), avisa los 8 dudosos de P1 y su ventaja depende de tres tiros de una misma consigna. El demo ya la usa por otro camino: la [llegada con suelta automatica](../llegada-automatica/README.md) avisa temprana con la regresion y tardia con la pelvis, y asi recupera T6-02.

## Muestra

Los mismos tiros, la misma pose y las mismas marcas que la [prueba de la curva entera](../llegada-temporal/README.md): RTMW 2D de perfil a 30 cuadros por segundo, 13 habituales, 8 tempranas (5 de P3 y 3 de P2) y una tardia (T6-02) confirmadas, mas 28 tiros dudosos o exploratorios. Las curvas de rodilla, pelvis y muneca y los eventos de las reglas salen de esa prueba: no se volvio a correr pose.

## Variables

La lista se fijo en el ticket antes de correr. Se miden sobre la curva desde 1 s antes hasta 0,5 s despues de la suelta, en la rejilla de 30 Hz. [Valores por tiro](variables.csv)

- **Tiempos (estado actual):** desfase del pico de rodilla, de la meseta de 6° y del fin de subida de pelvis respecto de la suelta, con las reglas del demo.
- **Forma de la pierna:** angulo minimo de rodilla antes de la suelta (profundidad de la flexion), angulo maximo despues de ese minimo (altura de la meseta) y su diferencia (amplitud de la extension).
- **Velocidad:** mayor velocidad de extension de rodilla despues del minimo, en grados por segundo; cuando ocurre respecto de la suelta; y duracion de la extension, desde el minimo hasta que la rodilla recorre el 90 % de la amplitud.
- **Encadenamiento:** fin de subida de pelvis menos ese fin de extension de rodilla; y comienzo de la subida de la muneca (cuando recorre el 10 % de su subida desde el punto mas bajo antes de la suelta) menos el fin de las piernas (el mas tardio entre rodilla y pelvis).

## Modelos y combinaciones

41 candidatos en una sola corrida, todos validados dejando un tirador afuera:

- **Regla de pelvis** sola, la referencia de las pruebas anteriores, y la regla de pelvis con un umbral sobre cada una de las 8 variables de los otros grupos. El umbral y su sentido se ajustan en los tiradores de entrenamiento para la regla combinada: aviso si la pelvis o la variable lo marcan.
- **Random Forest** de profundidad 2 con cada una de las 15 combinaciones de grupos, con y sin los tiempos. Aprende temprana contra habitual con los tiros confirmados. 20 semillas.
- **Mini red de evento**, la de la prueba anterior: aprende el instante visual del fin de extension de rodilla a partir de la curva, y el aviso sale de comparar ese instante con el margen de ±100 ms. Se corrio con la curva sola y con cada una de las 15 combinaciones de grupos sumadas antes de la salida. 20 semillas, aviso por mayoria.
- **Regresion lineal** con regularizacion sobre la curva aplanada, como referencia.

El ganador se eligio con el criterio fijado antes de correr: exactitud balanceada entre tempranas y habituales; a igualdad, menos falsos avisos en habituales, despues menos tiros confirmados cuyo aviso cambia al mover la suelta ±1 cuadro de 60 fps, despues menos variables. La curva cuenta como sus tres canales y, si todo sigue igual, gana el modelo mas simple (regla, lineal, bosque, red).

**Prueba barajada.** Se repitio la corrida completa 20 veces con las entradas (curva, eventos de las reglas y variables) permutadas entre los tiros de cada tirador, dejando en su lugar la clase y el instante visual. Se permutan todos los tiros del tirador, dudosos incluidos, porque la red y la regresion tambien aprenden de los instantes visuales de los dudosos: barajar solo los confirmados dejaria informacion real en el entrenamiento. El ganador cuenta si supera a la mejor combinacion de al menos 19 de las 20 repeticiones.

## Resultados

![Exactitud balanceada de cada combinacion, la regla de pelvis y el rango de la mejor combinacion con las entradas barajadas](exactitud.svg)

Todas las combinaciones, ordenadas con el criterio del ganador. Tempranas avisadas sobre 8 (entre parentesis, las 3 de P2), habituales en rango sobre 13, abstenciones en los 22 confirmados, si se aviso la tardia T6-02, avisos en los 8 dudosos de P1 y tiros confirmados cuyo aviso cambia al mover la suelta.

| Puesto | Metodo | Variables | Exactitud balanceada | Tempranas (de P2) | Habituales en rango | Abstenciones | T6-02 avisada | Dudosos P1 avisados | Cambian con ±1 / ±2 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 1 | **Lineal: curva** | 3 | 1,00 | 8 (3) | 13 | 0 | no | 8 | 1 / 3 |
| 2 | Red: curva, forma, velocidad | 9 | 1,00 | 8 (3) | 13 | 0 | no | 8 | 4 / 5 |
| 3 | Pelvis o piernas muneca | 2 | 0,96 | 8 (3) | 12 | 0 | si | 7 | 0 / 1 |
| 4 | Red: curva, encadenamiento | 5 | 0,96 | 8 (3) | 12 | 0 | no | 8 | 2 / 6 |
| 5 | Red: curva, velocidad, encadenamiento | 8 | 0,96 | 8 (3) | 12 | 0 | no | 8 | 2 / 6 |
| 6 | Red: curva | 3 | 0,96 | 8 (3) | 12 | 0 | no | 8 | 3 / 4 |
| 7 | Red: curva, forma, encadenamiento | 8 | 0,96 | 8 (3) | 12 | 0 | no | 8 | 3 / 7 |
| 8 | Red: curva, forma | 6 | 0,96 | 8 (3) | 12 | 0 | no | 8 | 4 / 4 |
| 9 | Red: curva, forma, velocidad, encadenamiento | 11 | 0,96 | 8 (3) | 12 | 0 | no | 8 | 4 / 5 |
| 10 | Red: curva, velocidad | 6 | 0,92 | 8 (3) | 11 | 0 | no | 8 | 4 / 6 |
| 11 | Red: curva, tiempos | 6 | 0,90 | 7 (3) | 12 | 1 | no | 8 | 4 / 9 |
| 12 | Red: curva, tiempos, forma, encadenamiento | 11 | 0,90 | 7 (3) | 12 | 1 | no | 8 | 4 / 8 |
| 13 | Red: curva, tiempos, encadenamiento | 8 | 0,90 | 7 (3) | 12 | 1 | no | 8 | 5 / 11 |
| 14 | Red: curva, tiempos, velocidad, encadenamiento | 11 | 0,84 | 6 (2) | 12 | 1 | no | 8 | 3 / 9 |
| 15 | Red: curva, tiempos, forma | 9 | 0,84 | 6 (2) | 12 | 1 | no | 8 | 5 / 8 |
| 16 | Red: curva, tiempos, velocidad | 9 | 0,84 | 6 (2) | 12 | 1 | no | 8 | 5 / 8 |
| 17 | Red: curva, tiempos, forma, velocidad | 12 | 0,84 | 6 (2) | 12 | 1 | no | 8 | 5 / 7 |
| 18 | Regla de pelvis | 1 | 0,81 | 5 (0) | 13 | 0 | si | 0 | 0 / 0 |
| 19 | Pelvis o amplitud extension | 2 | 0,81 | 5 (0) | 13 | 0 | si | 0 | 0 / 0 |
| 20 | Pelvis o meseta rodilla | 2 | 0,81 | 5 (0) | 13 | 0 | si | 0 | 1 / 1 |
| 21 | Pelvis o duracion extension | 2 | 0,77 | 5 (0) | 12 | 0 | si | 7 | 2 / 2 |
| 22 | Red: curva, tiempos, forma, velocidad, encadenamiento | 14 | 0,77 | 5 (1) | 12 | 1 | no | 8 | 3 / 11 |
| 23 | Pelvis o velocidad maxima | 2 | 0,74 | 5 (0) | 11 | 0 | si | 0 | 2 / 2 |
| 24 | Random Forest: tiempos, forma | 6 | 0,71 | 4 (0) | 12 | 1 | no | 0 | 2 / 8 |
| 25 | Random Forest: tiempos, velocidad | 6 | 0,67 | 4 (0) | 11 | 1 | no | 1 | 5 / 7 |
| 26 | Random Forest: tiempos, velocidad, encadenamiento | 8 | 0,63 | 4 (0) | 10 | 1 | no | 2 | 4 / 7 |
| 27 | Random Forest: tiempos, encadenamiento | 5 | 0,52 | 4 (0) | 7 | 1 | no | 3 | 7 / 10 |
| 28 | Pelvis o momento velocidad | 2 | 0,50 | 5 (0) | 5 | 0 | si | 0 | 8 / 10 |
| 29 | Random Forest: forma, encadenamiento | 5 | 0,50 | 0 (0) | 13 | 0 | no | 0 | 0 / 0 |
| 30 | Random Forest: forma, velocidad | 6 | 0,50 | 0 (0) | 13 | 0 | no | 0 | 0 / 0 |
| 31 | Random Forest: forma, velocidad, encadenamiento | 8 | 0,50 | 0 (0) | 13 | 0 | no | 0 | 0 / 0 |
| 32 | Random Forest: forma | 3 | 0,50 | 0 (0) | 13 | 0 | no | 0 | 1 / 1 |
| 33 | Random Forest: tiempos, forma, encadenamiento | 8 | 0,50 | 0 (0) | 13 | 1 | no | 1 | 1 / 2 |
| 34 | Random Forest: tiempos, forma, velocidad | 9 | 0,50 | 0 (0) | 13 | 1 | no | 0 | 1 / 2 |
| 35 | Random Forest: tiempos, forma, velocidad, encadenamiento | 11 | 0,50 | 0 (0) | 13 | 1 | no | 1 | 1 / 2 |
| 36 | Random Forest: tiempos | 3 | 0,48 | 4 (0) | 6 | 1 | no | 1 | 7 / 10 |
| 37 | Random Forest: encadenamiento | 2 | 0,46 | 0 (0) | 12 | 0 | no | 6 | 0 / 1 |
| 38 | Random Forest: velocidad | 3 | 0,46 | 0 (0) | 12 | 0 | no | 0 | 2 / 4 |
| 39 | Random Forest: velocidad, encadenamiento | 5 | 0,42 | 0 (0) | 11 | 0 | no | 3 | 1 / 1 |
| 40 | Pelvis o fondo rodilla | 2 | 0,41 | 6 (1) | 1 | 0 | si | 6 | 1 / 1 |
| 41 | Pelvis o rodilla pelvis | 2 | 0,39 | 5 (0) | 2 | 0 | si | 1 | 0 / 0 |

[Tabla completa](candidatos.csv) · [Aviso por tiro y metodo](por-tiro.csv) · [Avisos con la suelta corrida](sensibilidad.csv) · [Corridas barajadas](barajada.csv) · [Ganador y prueba barajada](ganador.csv)

### Ganador y prueba barajada

La regresion lineal sobre la curva gana con exactitud 1,00 y supera a la regla de pelvis (0,81). La red con forma y velocidad empata en exactitud y en falsos avisos, pero cambia el aviso de 4 tiros confirmados al mover la suelta un cuadro, contra 1 de la regresion.

Supera a la prueba barajada: la mejor combinacion de cada repeticion quedo entre 0,50 y 0,75, y la regla de pelvis con las entradas barajadas, entre 0,23 y 0,63. Elegir la mejor de 41 combinaciones al azar no alcanza para llegar a 1,00. Con 20 repeticiones, la prueba solo puede decir que el resultado no es de los que aparecen una vez cada veinte por azar.

### Que agregan las variables

- **A la red no le agregan.** Con la curva sola la red da un falso aviso en T3-10, un habitual de P3. Sumar forma y velocidad lo quita, pero ninguna variable la lleva por encima de la regresion lineal, que no las usa. Sumar los tiempos de las reglas la empeora: el pico no encuentra el evento en T6-09, una temprana de P3, y la red se abstiene; ademas pierde tempranas de P2 en algunas combinaciones.
- **El Random Forest no las aprovecha.** Ninguna combinacion recupera una temprana de P2. Sin los tiempos no aviso ninguna temprana. Al reservar P2, las unicas tempranas del entrenamiento son las 5 de P3, que se distinguen por el tiempo de la pelvis y no por la forma: las tempranas de P2 tienen la meseta mas baja de la muestra (166–167°, contra 171–179° de los habituales), pero ningun otro tirador tiene tempranas asi para aprenderlo. La red y la regresion si lo aprenden porque usan los instantes visuales de los dudosos, que incluyen tiros de P1 y P2.
- **A la regla de pelvis la ayuda el encadenamiento con la muneca.** En las tempranas de P2 la muneca empieza a subir entre 286 y 364 ms antes del fin de las piernas; en los habituales de P2 y P3, entre 428 y 525 ms antes. El umbral quedo entre −396 y −368 ms en los tres pliegues. Con esa variable la regla aviso las 8 tempranas y la tardia y casi no cambia al mover la suelta (0 tiros con ±1). Pero P1 encadena asi en todos sus tiros: el habitual T1-02 (−371 ms) recibe un falso aviso y 7 de sus 8 dudosos se marcan. Puede estar midiendo el estilo de P1 y de la consigna «sin cargar el tiro», no el momento del empuje. Las demas variables no mejoran a la regla o le suman falsos avisos.

### Limites

- **Los mismos tres tiros.** Lo que separa a todos los modelos que superan a la pelvis son las tres tempranas de P2, todas de la tanda 5 con la consigna «sin cargar el tiro, sin latigazo». La regresion las ubica entre 118 y 153 ms y al habitual de P2 (T2-06) en 95 ms.
- **Tardias.** Ningun modelo sobre la curva aviso T6-02. Solo las reglas, sola o con umbral, la avisan.
- **Tiros dudosos.** El ganador y todas las redes dan aviso en los 8 dudosos de P1, todos de tiro normal. En la prueba anterior el video ubico el fin de extension por encima de 100 ms en 3 de esos 8.
- **Variables definidas a mano.** Los umbrales de 90 % y 10 % y las ventanas se fijaron antes de correr y no se ajustaron; otras definiciones pueden dar otros valores.
- **Cadencia.** Pose de 30 cuadros por segundo con la rejilla fija y la suelta visual. No se probo a 60 fps ni con la suelta estimada por el demo.

## Decision

Se cierra la prueba sin cambios en el demo. Ninguna variable de forma mejoro a la curva y ningun modelo supero a la regresion lineal de la prueba anterior. Esa regresion ya esta en el demo, combinada con la pelvis para las tardias, por la [llegada con suelta automatica](../llegada-automatica/README.md); esta prueba no le agrega nada. La regla de pelvis con el encadenamiento de la muneca mejora a la pelvis sola en estos tiros, pero suma un falso aviso y marca casi todos los dudosos de un tirador, asi que no se incorpora.

Para volver a intentarlo hacen falta tiros nuevos, no mas combinaciones: tempranas de otra consigna y de otro tirador, tardias fuera de P3 y habituales de tiro normal de P1 y P2, cada uno con su marca visual de fin de extension.

## Vigencia de los numeros

Esta prueba no integra nada al demo, asi que no cambia ninguna medida ni cifra del informe. Los cambios del aviso de llegada y su vigencia estan en la [llegada con suelta automatica](../llegada-automatica/README.md).

## Reproduccion

Primero hay que tener las trayectorias de la [prueba de la curva entera](../llegada-temporal/README.md#reproduccion) en `data/llegada-temporal/series.json`. Despues, desde la raiz del repositorio, con NumPy, SciPy, scikit-learn, PyTorch y Matplotlib:

```powershell
python docs/piloto/llegada-forma/forma.py --procesos 11
```

Tarda unos 80 minutos en una computadora de 22 nucleos, casi todo en las 20 corridas barajadas. `--repeticiones` cambia su cantidad y `--solo-figura` redibuja la figura con los CSV ya escritos. Los tests del modulo estan en `tests/test_llegada_forma.py`.

[Variables, modelos y evaluacion](forma.py)
