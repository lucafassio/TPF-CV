# Llegada coordinada: red temporal chica contra la regla de pelvis

**La trayectoria tiene informacion que los desfases resumidos pierden, pero no alcanza para cambiar el aviso del demo.** Un modelo que lee la curva de rodilla y pelvis alrededor de la suelta y aprende el fin de extension marcado en video recupero, con un tirador afuera, las tres tempranas de P2 que omite la regla de pelvis. La red de evento dio un falso aviso en 13 habituales y una regresion lineal sobre la misma curva, ninguno: no hace falta una red. No hay una pausa que se pierda al resumir. Lo que distingue a esas tempranas en la curva es la forma de la flexion y la extension, no un tramo quieto. El resultado es fragil. Las tres quedan de 12 a 53 ms por encima del margen de 100 ms, cambian si la suelta se corre uno o dos cuadros y comparten consigna y tanda. Ademas, los modelos sobre la trayectoria pierden la unica tardia confirmada y avisan de mas en los tiros dudosos de P1. El demo conserva el aviso vigente.

## Muestra

Se usaron los mismos tiros que en la [comparacion con Random Forest](../llegada-bosque/README.md): 13 habituales, 8 tempranas (5 de P3 y 3 de P2) y una tardia (T6-02) confirmadas, mas 28 tiros dudosos o exploratorios de P1, P2 y P3. Cada tiro tiene la suelta visual y, en 45 de ellos, el intervalo visual del fin de extension de rodilla y del fin de subida de pelvis.

No se volvio a correr pose. Se uso RTMW 2D de perfil guardado por la triangulacion, un cuadro de cada dos (30 por segundo) alrededor de cada suelta. Con esa pose, las tres reglas se recalcularon con el mismo codigo del demo. La regla de pelvis quedo a un cuadro de 60 fps o menos del valor de las pruebas anteriores en 39 de 45 tiros, con 50 ms como diferencia maxima, y dio el mismo aviso en los 45. [Comparacion con las pruebas anteriores](conservacion.csv)

De cada tiro se toman tres curvas desde 1 s antes hasta 0,5 s despues de la suelta visual: angulo de rodilla del lado del tiro, altura de pelvis y altura de muneca. Las alturas se miden en centesimos del largo nariz-tobillo y relativas a su valor en la suelta.

## Que se comparo

- **Reglas fijas.** Pico de rodilla, meseta de 6° y fin de subida de pelvis, con el margen de ±100 ms del demo.
- **Random Forest.** El bosque de profundidad 2 de la prueba anterior sobre los tres desfases, ahora con la misma pose y los mismos pliegues que la red.
- **Red clasificadora.** Dos convoluciones en el tiempo de 8 filtros y una salida lineal, unos 800 parametros. Aprende directamente temprana contra habitual con los 21 tiros confirmados.
- **Red de evento.** La misma red aprende el instante del fin de extension de rodilla marcado en video (centro del intervalo) a partir de los tres canales. Usa los 45 tiros con intervalo visual, dudosos incluidos. El aviso sale de comparar ese instante con la suelta y el margen de ±100 ms. Como control se quito la muneca y se dejo la rodilla sola.
- **Regresion lineal de evento.** Regresion con regularizacion (ridge) sobre la misma trayectoria aplanada, sin red. Separa si la ganancia viene de la red o de usar la trayectoria.
- **Desfases calibrados.** Una recta que lleva el desfase de la meseta o de la pelvis al instante visual. Usa los mismos ejemplos que la red de evento pero un solo numero por tiro. Separa si la ganancia viene de la trayectoria o de corregir el sesgo de la regla.
- **Constante.** El instante visual medio de los tiradores de entrenamiento. Es la referencia sin informacion del tiro.

Todos los modelos se validan dejando un tirador afuera: para evaluar P2 se ajusta con P1 y P3, y asi con cada uno. La red y el bosque se entrenaron con 20 semillas y el aviso de cada tiro es el de la mayoria. Durante el entrenamiento la red ve la serie corrida hasta dos muestras, con las alturas vueltas a medir desde la suelta corrida, para no depender de la marca exacta.

## Resultados

Totales con un tirador afuera sobre 8 tempranas, 13 habituales y una tardia confirmadas. La exactitud balanceada promedia los aciertos de tempranas y habituales. La ultima columna cuenta los tiros confirmados cuyo aviso cambia al mover la suelta ±1 o ±2 cuadros de 60 fps sin reajustar.

| Metodo | Tempranas avisadas | Tempranas de P2 | Falsos avisos en habituales | Tardia avisada | Abstenciones | Exactitud balanceada | Cambian con ±1 / ±2 cuadros |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Regla pico | 6 | 2 | 9 | no | 1 | 0,53 | 5 / 9 |
| Regla meseta 6° | 5 | 0 | 2 | no | 0 | 0,74 | 1 / 5 |
| Regla pelvis | 5 | 0 | 0 | si | 0 | 0,81 | 0 / 0 |
| Random Forest | 4 | 0 | 7 | no | 1 | 0,48 | 7 / 10 |
| Red clasificadora | 5 | 0 | 0 | no | 0 | 0,81 | 0 / 0 |
| **Red de evento** | 8 | 3 | 1 | no | 0 | 0,96 | 3 / 4 |
| Red de evento sin muneca | 8 | 3 | 1 | no | 0 | 0,96 | 4 / 8 |
| Red de evento, solo rodilla | 7 | 2 | 2 | no | 0 | 0,86 | 5 / 8 |
| **Regresion lineal de evento** | 8 | 3 | 0 | no | 0 | 1,00 | 1 / 3 |
| Meseta calibrada | 5 | 0 | 9 | no | 0 | 0,47 | 4 / 9 |
| Pelvis calibrada | 7 | 2 | 8 | si | 0 | 0,63 | 8 / 11 |
| Constante | 5 | 0 | 12 | no | 0 | 0,35 | — |
| Intervalo visual de rodilla (referencia) | 8 | 3 | 0 | si | 0 | 1,00 | — |

La constante no mira la suelta, asi que no cambia al moverla. Las dos abstenciones son de T6-09: el pico no encontro el evento y, sin ese desfase, el bosque tampoco da aviso. Entre los dudosos, la pelvis se abstiene en 4 tiros de P2 con puntos faltantes; los modelos sobre la trayectoria no se abstienen en ningun tiro.

[Totales](totales.csv) · [Conteos por tirador y clase](resumen.csv) · [Valor, aviso y consigna por tiro](por-tiro.csv) · [Avisos con la suelta corrida](sensibilidad.csv)

### Que aporta la trayectoria

La red que aprende la clase directamente repite a la regla de pelvis: deja en rango las tres tempranas de P2. Con 21 ejemplos y dos tiradores en cada entrenamiento aprende a separar las tempranas de P3, que estan lejos de todo, y nada mas. El Random Forest con la misma pose tampoco las recupera y suma siete falsos avisos en P3, como en la prueba anterior.

Lo que cambia el resultado es aprender el instante del fin de extension con la curva entera. La red de evento y la regresion lineal recuperan las tres tempranas de P2. Las rectas calibradas sobre un solo desfase no lo logran: corrigen el sesgo medio de la regla, pero los falsos avisos suben a 8 o 9 porque cada tirador tiene su propio corrimiento. La informacion esta en la forma de la curva, no en un sesgo fijo.

No hace falta una red. La regresion lineal da el mismo resultado sin falsos avisos y es la mas estable al mover la suelta de los modelos sobre la trayectoria. Quitar la muneca no mejora la red y la rodilla sola no alcanza.

![Angulo de rodilla y altura de pelvis desde la suelta visual: habituales, tempranas de P3 y tempranas de P2](trayectorias.svg)

En la figura no aparece una pausa. Las tempranas de P2 flexionan la rodilla menos que la mayoria de los habituales (el fondo queda entre 113° y 123°) y la extension se aplana cerca de 165°, por debajo de los 170–178° de los habituales. En la pose 2D la rodilla llega a esa meseta unos 100 ms despues de soltar y la pelvis apenas sube. El video ubica el fin de la extension entre 200 y 267 ms. Lo que queda de extension despues de los 100 ms casi no se ve en la curva, por eso la meseta de 6° y la pelvis dan por terminado el empuje antes. La regresion sobre la curva no ve ese tramo final: aprende de los intervalos visuales que una flexion corta con meseta baja suele terminar mas tarde. Por eso las subestima y por eso no se puede descartar que reconozca el estilo de tiro.

### Limites

- **Margen chico.** Las tempranas de P2 quedan entre 112 y 138 ms con la red y entre 118 y 153 ms con la regresion lineal. El habitual de P2 (T2-06) queda en 92 y 95 ms. La red da aviso en T5-08 en 15 de 20 semillas y en T2-06 en 9 de 20. Correr la suelta uno o dos cuadros antes basta para dar aviso en T2-06 con los dos modelos, y correrla uno despues lo quita en T5-08 con la red. El video ubica esas tempranas entre 200 y 267 ms: la red las subestima por 12 a 83 ms y la regresion, por 0 a 82 ms.
- **Una sola consigna.** Las tres tempranas de P2 son de la tanda 5, con la consigna «sin cargar el tiro, sin latigazo». Los otros dos tiros de esa consigna (T5-06 y T5-07) tambien terminan la rodilla 125–167 ms despues de soltar en video. Con esta muestra no se puede separar si el modelo mide el tiempo del empuje o reconoce el estilo de tiro sin carga.
- **Tardias.** Ningun modelo sobre la trayectoria aviso T6-02: la red la ubico en +69 ms y la regresion en −19 ms, contra −183 ms en video. Al reservar P3, el entrenamiento no tiene ninguna tardia y los instantes visuales de P1 y P2 van de 67 a 267 ms. La regresion no extrapola a valores negativos.
- **Tiros dudosos.** La red de evento da aviso temprano en los 8 dudosos de P1 y en 6 de 16 de P2, y aviso tardio en otros 2 de P2. La regresion lineal da aviso temprano en los 8 de P1 y en 7 de P2. Todos tienen consigna de tiro normal o de coordinacion, y el video ubica el fin de extension por encima de 100 ms en 3 de esos 8 de P1. La red clasificadora tambien marca los 8 de P1. Con la referencia visual de cada dudoso, la red de evento acuerda en 15 de 23, la regresion en 16 y la regla de pelvis en 11.
- **Eleccion despues de mirar.** La red y la regresion se definieron antes de correr, pero el objetivo paso de la pelvis a la rodilla despues de la primera corrida (ver abajo). Los dos objetivos dan el mismo resultado para las tempranas de P2, pero las cifras no son una evaluacion reservada limpia.
- **Cadencia.** La pose guardada es de 30 cuadros por segundo con la rejilla fija. No se probo a 60 fps ni con la suelta estimada por el demo.

### Error temporal y orden

Distancia del evento al intervalo visual, con un tirador afuera, en los 45 tiros con intervalo. Las reglas se comparan con su propio intervalo: la pelvis con el de pelvis, el pico y la meseta con el de rodilla. Los modelos se comparan con el de rodilla, que es el que aprenden. El orden en P2 es la correlacion de Spearman entre el valor de cada metodo y el instante visual de rodilla en los 15 tiros de P2: 1 indica que ordena los tiros igual que el video.

| Metodo | Tiros dentro del intervalo | Error medio | Error maximo | Orden en P2 |
| --- | ---: | ---: | ---: | ---: |
| Regla pico | 13 de 43 | 38 ms | 183 ms | −0,07 |
| Regla meseta 6° | 27 de 45 | 17 ms | 133 ms | 0,11 |
| Regla pelvis | 1 de 45 | 58 ms | 133 ms | 0,75 |
| Red de evento | 29 de 45 | 16 ms | 202 ms | 0,57 |
| Red de evento sin muneca | 31 de 45 | 10 ms | 164 ms | 0,50 |
| Red de evento, solo rodilla | 23 de 45 | 19 ms | 211 ms | 0,34 |
| Regresion lineal de evento | 32 de 45 | 9 ms | 115 ms | 0,65 |
| Meseta calibrada | 16 de 45 | 32 ms | 215 ms | 0,11 |
| Pelvis calibrada | 23 de 45 | 18 ms | 97 ms | 0,75 |
| Constante | 17 de 45 | 42 ms | 255 ms | — |

La pelvis da por terminado el empuje unos 50 ms antes del intervalo visual en casi todos los tiros. Aun asi es la regla que mejor separa, porque el adelanto es parecido entre tiros. Dentro de P2 ordena los tiros como el video mejor que la red y la regresion: su problema es la escala, que cambia de un tirador a otro, no el orden. [Errores y orden por tirador](error-temporal.csv)

### Objetivo de pelvis

La primera corrida usaba como objetivo el fin de subida de pelvis visual. Ese intervalo no define las clases en P3: sus habituales terminan de subir la pelvis hasta 200 ms despues de soltar, y el propio intervalo visual habria dado 7 falsos avisos en 13 habituales. Por eso el objetivo paso a ser el fin de extension de rodilla, que separa las clases en los tres tiradores. Con el objetivo de pelvis, las tres variantes de la red de evento tambien recuperaron las tres tempranas de P2, con 1 o 2 falsos avisos, y la regresion lineal con 2. [Resultados con objetivo de pelvis](objetivo-pelvis/totales.csv)

## Decision

No se incorpora una red temporal ni la regresion sobre la trayectoria. La pregunta tiene respuesta parcial: el error que sigue abierto, las tempranas de P2, si necesita mirar la curva en varios cuadros, porque ningun resumen de un numero por medida las separa. Pero no por una pausa y no con una red: un modelo lineal sobre la curva hace lo mismo. Los casos que justifican una secuencia son tempranas con flexion corta y extension final lenta, como las de la consigna sin carga. La ganancia depende de tres tiros de esa consigna, con margen de pocos milisegundos y sensible a la marca de suelta. Ademas se pierde la unica tardia confirmada y aparecen avisos en tiros dudosos de tiro normal.

Para decidir si conviene medir el fin de extension con la trayectoria hacen falta estas trayectorias y marcas:

- Tempranas de otra consigna y de al menos otro tirador, con su intervalo visual de fin de extension de rodilla.
- Tardias confirmadas fuera de P3, para que el entrenamiento tenga instantes negativos.
- Habituales con consigna de tiro normal de P1 y P2 con intervalo de rodilla claro, para medir los avisos de mas que hoy caen en los dudosos.
- La misma prueba a 60 fps y con la suelta estimada por el demo.

Mientras tanto el demo conserva el aviso vigente.

## Vigencia de los numeros

No se integra ningun modelo al demo, asi que el evento, el desfase, las abstenciones y la cobertura de llegada no cambian. Las cifras por tirador del informe se mantienen sin repetir el contraste. Las reglas recalculadas con la pose guardada dieron los mismos avisos de pelvis que las pruebas anteriores en los 45 tiros comparables.

## Reproduccion

Ejecutar desde la raiz del repositorio en dos pasos. El primero usa el entorno del demo y la pose guardada en `data/grabacion/triangulacion`. Escribe las trayectorias en `data/llegada-temporal`, y los eventos de las reglas y la comparacion con las pruebas anteriores en esta carpeta. El segundo necesita NumPy, SciPy, scikit-learn, PyTorch y Matplotlib, y tarda unos cinco minutos por objetivo.

```powershell
.venv\Scripts\python docs/piloto/llegada-temporal/extraer.py
python docs/piloto/llegada-temporal/temporal.py
python docs/piloto/llegada-temporal/temporal.py --objetivo pelvis --salida docs/piloto/llegada-temporal/objetivo-pelvis
```

Los tests del modulo estan en `tests/test_llegada_temporal.py`.

[Extraccion](extraer.py) · [Modelos y evaluacion](temporal.py)
