# Llegada coordinada: Random Forest contra la regla simple

**El bosque no mejora la separacion fuera de los tiradores usados para ajustarlo.** Con las mismas tres medidas y un tirador afuera en cada pliegue, el Random Forest poco profundo no recupero ninguna de las tres sueltas tempranas de P2 que omite la regla de pelvis. Ademas, sumo seis falsos avisos en los diez habituales de P3 y, a 30 fps, omitio las cinco tempranas de ese tirador. La regla de pelvis sigue siendo la mejor de las comparadas. El error que queda esta en la medicion: dos tempranas de P2 tienen, a 30 fps, los mismos tres desfases que dos tiros habituales confirmados. Ningun clasificador sobre estas medidas puede separarlas.

## Muestra

Se usaron los desfases ya medidos con RTMW 2D y la suelta visual de la [comparacion de llegada](../llegada-regla-simple/README.md) (P3) y de la [prueba con otros tiradores](../llegada-pelvis-reserva/README.md) (P1 y P2). No se volvio a correr pose. Cada tiro aporta tres desfases en milisegundos, evento menos suelta: pico de rodilla del demo, meseta de rodilla de 6° y fin de subida de pelvis. Un valor positivo indica que el evento llega despues de soltar.

| Tirador | Habituales confirmados | Tempranas confirmadas | Tardias confirmadas | Dudosos o exploratorios |
| --- | ---: | ---: | ---: | ---: |
| P1 | 2 | 0 | 0 | 8 |
| P2 | 1 | 3 | 0 | 16 |
| P3 | 10 | 5 | 1 | 4 |

La clase tardia tiene un solo ejemplo (T6-02). Por eso el bosque se entreno como clasificador binario, temprana contra en rango. T6-02 y los dudosos se predicen pero quedan fuera del entrenamiento.

## Que se comparo

- **Regla fija.** Cada medida por separado, con el margen de ±100 ms del demo. Es la referencia sin ajuste.
- **Umbral reajustado.** La misma medida con el umbral que mejor separa tempranas y habituales en los tiradores de entrenamiento. Sirve para saber si una ganancia del bosque viene solo de mover el umbral.
- **Random Forest.** 200 arboles de profundidad 2 o 3 sobre las tres medidas, con pesos balanceados por clase. Se repitio con 20 semillas.

La validacion deja un tirador afuera: para evaluar P2 se ajusta con P1 y P3, y asi con cada uno. Como P1 no tiene tempranas confirmadas, en cada pliegue que evalua tempranas el entrenamiento las toma de un solo tirador. La condicion de tener ejemplos confirmados de mas de un tirador se cumple para las tempranas y para los habituales, pero no para las tardias. Cada cadencia, 30 y 60 fps, se ajusta y evalua por separado. Los habituales cuentan como acierto si quedan en rango y como falso aviso si reciben aviso. Las tempranas cuentan como acierto si reciben aviso temprano y como omision si quedan en rango.

## Resultados

Totales con un tirador afuera, sobre 8 tempranas y 13 habituales confirmados. Los pares corresponden a **30 / 60 fps**. La exactitud balanceada promedia los aciertos de ambas clases.

| Metodo | Tempranas avisadas | Tempranas de P2 | Falsos avisos en habituales | De ellos en P3 | Exactitud balanceada |
| --- | ---: | ---: | ---: | ---: | ---: |
| Regla pico | 7 / 6 | 2 / 1 | 6 / 6 | 5 / 4 | 0,71 / 0,64 |
| Regla meseta 6° | 5 / 5 | 0 / 0 | 0 / 1 | 0 / 1 | 0,81 / 0,77 |
| Regla pelvis | 5 / 5 | 0 / 0 | 0 / 0 | 0 / 0 | 0,81 / 0,81 |
| Umbral pico | 5 / 5 | 0 / 0 | 5 / 2 | 5 / 2 | 0,62 / 0,74 |
| Umbral meseta 6° | 5 / 5 | 0 / 0 | 2 / 3 | 2 / 3 | 0,74 / 0,70 |
| Umbral pelvis | 5 / 5 | 0 / 0 | 6 / 5 | 6 / 5 | 0,58 / 0,62 |
| Bosque, profundidad 2 | 0 / 5 | 0 / 0 | 6 / 6 | 6 / 6 | 0,27 / 0,58 |
| Bosque, profundidad 3 | 0 / 5 | 0 / 0 | 6 / 6 | 6 / 6 | 0,27 / 0,58 |

Las reglas fijas reproducen los conteos de las dos pruebas anteriores. La comparacion favorece a las reglas en P3: la banda de 6° y los parametros de la pelvis se eligieron con los tiros de ajuste de ese tirador, mientras que el bosque y los umbrales nunca ven al tirador que evaluan. En P1 y P2 la comparacion es pareja, porque ningun metodo uso esos tiros para ajustarse. En T6-02, la tardia de ajuste, la regla de pelvis dio aviso tardio a ambas cadencias. El bosque la dejo en rango a 30 fps y le dio aviso temprano a 60 fps, porque solo aprende la direccion temprana.

### Por tirador

- **P1, dos habituales.** Todos los metodos salvo el pico a 60 fps los dejaron en rango.
- **P2, un habitual y tres tempranas.** Ningun metodo ajustado aviso una temprana. El pico fijo aviso dos a 30 fps y una a 60, pero tambien dio aviso en el habitual.
- **P3, diez habituales y cinco tempranas.** Al reservar P3, el bosque se ajusta con los tres habituales y las tres tempranas de P1 y P2. Con esos seis tiros, el umbral de pelvis queda en 17 ms a 30 fps y en 25 ms a 60 fps. El bosque se comporta de forma parecida y marca seis habituales de P3. A 30 fps, ademas, deja en rango las cinco tempranas, que tienen desfases de 200 a 370 ms. Entre los seis tiros de entrenamiento, el mayor pico es el de un habitual (T2-06, 167 ms) y el bosque asigna esa clase a los valores mayores.

[Conteos por tirador, clase, cadencia y metodo](resumen.csv) · [Aviso de cada metodo por tiro](por-tiro.csv)

### Por que combinar no alcanza

![Pico de rodilla y fin de subida de pelvis respecto de la suelta, por tiro](desfases.svg)

Las tempranas de P3 quedan lejos de los habituales en las tres medidas: su menor pico es 300 ms a 30 fps y su menor pelvis, 200 ms. Las de P2 quedan dentro de la nube de habituales. A 30 fps, T5-08 tiene los tres desfases de T3-03 (100, 33 y 33 ms) y T5-09 los de T2-06 (167, 100 y 33 ms), con diferencias menores a 0,1 ms. A 60 fps, cada temprana de P2 queda a 29–37 ms de algun habitual, menos de dos cuadros de la rejilla. Un clasificador solo puede separarlas ajustandose al redondeo de la rejilla. Eso explica que el bosque cambie de criterio entre tiradores.

En el video, las tres tempranas de P2 sueltan al menos 7 cuadros antes del comienzo de los intervalos visuales de rodilla y pelvis. La pose ubica esos eventos cerca de la suelta. La [prueba anterior](../llegada-pelvis-reserva/README.md#momento-de-la-pelvis) ya mostro que la pelvis medida se adelanta 100–133 ms respecto del video en esos tres tiros. La informacion que separa las clases se pierde al estimar el evento, antes de combinar las medidas.

### Sensibilidad a la marca de suelta

Se movio la suelta ±1 y ±2 cuadros del original sin reajustar los modelos. En P3 se usaron los desfases medidos con rejilla anclada y fija. En P1 y P2 la suelta se movio sobre la rejilla fija restando el corrimiento a cada desfase. En P3, esa aproximacion quedo a menos de 0,1 ms de los valores medidos en las 480 comparaciones.

Tiros de P3 cuyo aviso cambia con alguna perturbacion, rejilla anclada, **30 / 60 fps**:

| Metodo | ±1 cuadro | ±2 cuadros |
| --- | ---: | ---: |
| Regla pelvis | 2 / 2 | 2 / 2 |
| Regla meseta 6° | 1 / 1 | 1 / 2 |
| Regla pico | 6 / 6 | 7 / 7 |
| Bosque, profundidad 2 | 7 / 3 | 13 / 6 |
| Bosque, profundidad 3 | 7 / 3 | 12 / 6 |

En P1 y P2 el bosque cambio a lo sumo un tiro. [Cambios por perturbacion y tiro](sensibilidad.csv)

### Semillas

Con 20 semillas, el resultado del bosque no depende de la semilla elegida. A 30 fps, reservando P3, las cinco tempranas recibieron aviso en 4 de 20 semillas con profundidad 2 y en 1 de 20 con profundidad 3. Los seis falsos avisos en habituales de P3 aparecieron en al menos 12 de las 20 semillas. La columna `semillas_temprana_de_20` del [detalle por tiro](por-tiro.csv) da la cuenta de cada tiro.

### Aplicacion a SPL

SPL no tiene sueltas tempranas o tardias marcadas y P0001 es el unico tirador que repite sesion. No permite evaluar aciertos con tiradores separados ni un objetivo continuo independiente. La pelota da la suelta, que ya es el ancla de los tres desfases. El otro extremo del desfase es el fin del empuje de las piernas, un evento del cuerpo. En SPL se definiria con las mismas reglas aplicadas al mismo esqueleto que se proyecta para obtener las medidas, y el bosque aprenderia a reproducir la regla. Se uso solo para ver cuantos avisos dan los modelos ajustados con todos los tiros propios confirmados. A 60 fps, en los 458 tiros de 2025, la regla de pelvis dio 53 avisos tempranos y 2 tardios. Los 53 avisos tempranos fueron de P0005. El bosque de profundidad 2 dio 54 avisos tempranos, todos en P0005. El de profundidad 3 dio 50 y repartio 26 en P0004, que no recibio avisos de la pelvis. El pico fijo dio 120 avisos. A 30 fps, los bosques de profundidad 2 y 3 dieron 70 y 13 avisos en la sesion de 2025. El bosque no reduce avisos respecto de la pelvis en otra poblacion y cambia de tirador marcado segun la profundidad. [Avisos por tirador, sesion y cadencia](spl.csv)

## Decision

No se incorpora el Random Forest. Con tiradores separados empeora la regla de pelvis: omite las mismas tempranas de P2, agrega falsos avisos en habituales de otro tirador y es menos estable al mover la marca de suelta. Reajustar el umbral de una sola medida tampoco mejora la regla fija. El limite esta en la medicion del evento con pose 2D, no en la forma de combinar las medidas.

Para que una prueba supervisada pueda responder la pregunta hacen falta dos cosas. La primera es una medida del fin del empuje que no confunda las tempranas de P2 con los habituales. La segunda es una muestra con tempranas, tardias y habituales confirmadas en al menos tres tiradores, con unos cinco tiros por clase y tirador. Asi, cada pliegue entrena cada clase con dos tiradores distintos y evalua al tercero con mas de un ejemplo por clase. Hoy hay 13 habituales, 8 tempranas de dos tiradores y una sola tardia (T6-02). Mientras falten, el demo conserva el aviso vigente y la pelvis sigue en estudio.

## Vigencia de los numeros

El bosque no se integra al demo, asi que el evento, el desfase y la cobertura de llegada y arranque no cambian. Las cifras por tirador del informe se mantienen sin repetir el contraste.

## Reproduccion

Ejecutar desde la raiz del repositorio con un Python que tenga NumPy, scikit-learn y Matplotlib. Lee los CSV de las pruebas anteriores y del contraste con SPL, y reescribe los resultados y la figura en esta carpeta. Tarda unos dos minutos y medio.

```powershell
python docs/piloto/llegada-bosque/bosque.py
```

Los tests del modulo estan en `tests/test_llegada_bosque.py`.

[Codigo](bosque.py)
