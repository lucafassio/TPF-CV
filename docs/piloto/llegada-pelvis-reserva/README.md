# Llegada coordinada en tiros reservados de otros tiradores

**Se conserva el aviso vigente del demo.** La pelvis quitó los falsos avisos del pico en los tres tiros habituales con referencia clara, pero dejó en rango las tres sueltas tempranas confirmadas. La meseta de rodilla de 6° también omitió las tres. El pico acertó dos a 30 fps y una a 60 fps. La reserva carece de tardías confirmadas y el criterio de pelvis llega sistemáticamente antes que la marca visual.

## Muestra y referencia

Se leyeron los originales de perfil a 60 fps cuadro por cuadro. La reserva principal reúne los 20 tiros con consigna habitual de las tandas 1 (P1, mano izquierda) y 2 (P2, mano derecha). Los diez tiros de la tanda 5 (P2, mano derecha) se revisaron para buscar otros gestos. La tanda 4 pertenece al tirador del ajuste. Dos videos posteriores de práctica de muñeca muestran lanzamientos cortos en interior con retorno de la pelota a la mano. Sirvieron para revisar la disponibilidad de material y quedaron fuera de la muestra de tiros libres. T6-02 se muestra aparte como control del ajuste previo.

La lectura de video se fijó antes de inferir pose. Se registraron último contacto mano–pelota, primer cuadro separado, fin visible de la extensión durante el empuje y fin visible de la subida de pelvis. La consigna se conservó en otra columna. Una referencia habitual exige que rodilla y pelvis queden dentro de ±6 cuadros nominales respecto de todo el intervalo de contacto. Una suelta temprana o tardía exige que ambos intervalos queden por completo del mismo lado del margen. Si un intervalo cruza el margen, los eventos discrepan o la amplitud es insuficiente para localizar un final, la lectura queda dudosa. Es una lectura visual única con intervalos marcados manualmente. [Marcas y visibilidad por tiro](marcas.csv).

| Reserva | Tirador | Habituales confirmados | Tempranas confirmadas | Tardías confirmadas | Dudosos |
| --- | --- | ---: | ---: | ---: | ---: |
| Tanda 1, consigna habitual | P1 | 2 | 0 | 0 | 8 |
| Tanda 2, consigna habitual | P2 | 1 | 0 | 0 | 9 |
| Tanda 5, otras consignas | P2 | 0 | 3 | 0 | 7 |

En la tanda 5 hubo cinco tiros con poca flexión en los que no se pudo localizar un fin de extensión o subida. Entre las sueltas tempranas confirmadas, el último contacto precedió al comienzo de ambos intervalos visuales por al menos 7 cuadros. En las tres referencias habituales hubo flexión residual, por lo que se marcó el fin de extensión del empuje y no la pierna completamente recta.

## Comparación

Se congelaron los parámetros de la [prueba anterior](../llegada-regla-simple/README.md). YOLOX se ejecutó a 10 Hz en los originales, RTMW en cada cuadro de la ventana con las cajas interpoladas del mismo tirador. Para cada condición, los tres métodos compartieron pose y suelta. El pico es el del demo, la meseta exige quedar a 6° del máximo durante 60 ms y la pelvis usa una banda de 1,5 puntos porcentuales y una subida mínima de 4 puntos de la talla en imagen. La ventana es de 750 ms antes a 400 ms después y el aviso usa la diferencia entre evento y contacto con margen inclusivo de ±100 ms. Se calculó a 30 y 60 fps nominales. Los milisegundos usan los tiempos de video.

La marca principal es el primer cuadro del intervalo de último contacto. Se evaluó cada contacto plausible y sus desplazamientos de ±1 y ±2 cuadros del original. Se repitió moviendo la rejilla temporal con la marca y conservando la rejilla fija. La comparación usa la misma toma para ambas cadencias y la pose de la pierna del lado de tiro para los dos métodos de rodilla.

Los pares de la tabla corresponden a **30 / 60 fps**. Para los habituales, en rango es acierto. En las tempranas, en rango cuenta como omisión.

| Tirador y gesto visual | Método | Aciertos | Falsos avisos | Omisiones | Sentido opuesto | Abstenciones |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| P1 habitual (2) | Pico | 2 / 1 | 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| P1 habitual (2) | Meseta 6° | 2 / 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| P1 habitual (2) | Pelvis | 2 / 2 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| P2 habitual (1) | Pico | 0 / 0 | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| P2 habitual (1) | Meseta 6° | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| P2 habitual (1) | Pelvis | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| P2 temprana (3) | Pico | 2 / 1 | 0 / 0 | 1 / 2 | 0 / 0 | 0 / 0 |
| P2 temprana (3) | Meseta 6° | 0 / 0 | 0 / 0 | 3 / 3 | 0 / 0 | 0 / 0 |
| P2 temprana (3) | Pelvis | 0 / 0 | 0 / 0 | 3 / 3 | 0 / 0 | 0 / 0 |

En los 20 tiros con consigna habitual, el pico dio 16 / 17 avisos, la meseta 0 / 2 y la pelvis 0 / 0. La referencia visual permite atribuir 1 / 2 falsos avisos al pico. Los otros avisos caen en tiros dudosos. En los 30 tiros, el pico y la meseta se abstuvieron una vez cada uno por cadencia. La pelvis se abstuvo en los cinco tiros de poca flexión en ambas cadencias. En el control T6-02, la pelvis dio aviso tardío a ambas cadencias y los métodos de rodilla quedaron en rango.

### Sensibilidad en los 30 tiros de reserva

Se cuenta un tiro si algún desplazamiento cambia el aviso respecto de la marca principal, incluida la abstención. «Intervalo» considera todos los contactos plausibles sin perturbación. Los pares corresponden a 30 / 60 fps.

| Método | Intervalo, rejilla móvil | ±1 cuadro, móvil | ±2 cuadros, móvil | Intervalo, rejilla fija | ±1 cuadro, fija | ±2 cuadros, fija | Cambios de 30 a 60 fps con marca principal |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pico | 6 / 6 | 14 / 14 | 25 / 25 | 1 / 6 | 17 / 14 | 18 / 25 | 6 |
| Meseta 6° | 1 / 1 | 5 / 5 | 8 / 7 | 0 / 1 | 7 / 5 | 8 / 7 | 3 |
| Pelvis | 0 / 0 | 0 / 1 | 1 / 2 | 0 / 0 | 0 / 0 | 1 / 1 | 0 |

Con la pelvis las tres tempranas siguieron omitidas en todas las perturbaciones y las tres habituales se mantuvieron en rango. El pico cambió en las tres tempranas con hasta ±2 cuadros y rejilla móvil, a ambas cadencias. La meseta llegó a avisar en una temprana con esa misma perturbación en ambas cadencias. [Conteos por tirador, clase y cadencia](resumen.csv).

### Momento de la pelvis

En 24 de los 25 tiros con marca visual del fin y veredicto de pelvis, la regla ubicó su evento antes del inicio del intervalo, a ambas cadencias. Cayó dentro del intervalo en el otro. La mediana de la separación firmada al borde más cercano fue −66,6 ms en ambas cadencias. En T5-08, T5-09 y T5-10, la pelvis se adelantó entre 100 y 133 ms según el tiro y la cadencia, con valores redondeados. En los tres, el adelanto llevó el desfase al rango del aviso. En T6-02, el adelanto fue de 117 / 150 ms y la distancia entre contacto y evento todavía alcanzó para advertir una tardía. [Instantes, desfases, motivos y sensibilidad por tiro](por-tiro.csv).

### Aviso con la marca principal por tiro

Cada par corresponde a 30 / 60 fps. **R** significa en rango, **E** suelta temprana, **T** suelta tardía y **—** abstención. T6-02 forma parte del ajuste previo.

| Tiro | Referencia visual | Pico | Meseta 6° | Pelvis |
| --- | --- | --- | --- | --- |
| T1-01 | Habitual | R / E | R / R | R / R |
| T1-02 | Habitual | R / R | R / R | R / R |
| T1-03 | Dudoso | E / E | R / R | R / R |
| T1-04 | Dudoso | E / E | R / R | R / R |
| T1-05 | Dudoso | E / E | R / R | R / R |
| T1-06 | Dudoso | E / E | R / R | R / R |
| T1-07 | Dudoso | R / R | R / R | R / R |
| T1-08 | Dudoso | R / E | R / R | R / R |
| T1-09 | Dudoso | E / E | R / R | R / R |
| T1-10 | Dudoso | E / E | R / R | R / R |
| T2-01 | Dudoso | E / E | R / R | R / R |
| T2-02 | Dudoso | E / E | R / R | R / R |
| T2-03 | Dudoso | E / E | R / R | R / R |
| T2-04 | Dudoso | E / E | R / R | R / R |
| T2-05 | Dudoso | E / E | R / E | R / R |
| T2-06 | Habitual | E / E | R / R | R / R |
| T2-07 | Dudoso | E / R | R / R | R / R |
| T2-08 | Dudoso | E / E | R / E | R / R |
| T2-09 | Dudoso | E / E | R / R | R / R |
| T2-10 | Dudoso | E / E | R / R | R / R |
| T5-01 | Dudoso | E / R | R / R | — / — |
| T5-02 | Dudoso | E / E | R / R | — / — |
| T5-03 | Dudoso | R / R | T / R | — / — |
| T5-04 | Dudoso | R / R | R / R | — / — |
| T5-05 | Dudoso | — / — | — / — | — / — |
| T5-06 | Dudoso | E / E | R / R | R / R |
| T5-07 | Dudoso | R / E | R / R | R / R |
| T5-08 | Temprana confirmada | R / R | R / R | R / R |
| T5-09 | Temprana confirmada | E / E | R / R | R / R |
| T5-10 | Temprana confirmada | E / R | R / R | R / R |
| T6-02 | Tardía confirmada | R / R | R / R | T / T |

## Decisión

La regla de pelvis sigue como señal exploratoria. La reducción de avisos viene acompañada de tres omisiones consistentes y un adelanto respecto de la marca visual. Falta medir la clase tardía con ejemplos confirmados fuera de T6-02. Tampoco corresponde entrenar un Random Forest o una mini red temporal con esta ronda. Para comparar por tirador hacen falta marcas independientes de las dos direcciones en más de un tirador y una separación entre ajuste y evaluación. Para una red temporal, además, hay que identificar un patrón reproducible en la trayectoria que aporte información sobre ese error. Las tres tempranas nuevas son de P2 y el tardío disponible sigue siendo de P3 y de ajuste.

## Reproducción

Ejecutar desde la raíz del repositorio con los originales en `data/grabacion/clips`, los modelos del demo en `data/modelos` y el entorno del demo más Matplotlib. Cada corrida guarda las marcas, las poses por tiro, los resultados centrales y los escenarios de sensibilidad por tiro. El control de ajuste se puede añadir con la pose interpolada de T6-02 generada en la [prueba anterior](../llegada-regla-simple/README.md).

```powershell
$prueba = 'docs/piloto/llegada-pelvis-reserva'
python "$prueba/validar.py" . "$prueba/lectura.csv" data/llegada-pelvis-reserva --aplicar
```

Para incluir el resultado de T6-02, agregar a esa corrida los dos argumentos siguientes.

```powershell
--control-marcas docs/piloto/coordinacion-visual/por-tiro.csv --control-pose data/llegada-interpolada/T6-02.npz
```

[Lectura original](lectura.csv) · [Código de reproducción](validar.py)
