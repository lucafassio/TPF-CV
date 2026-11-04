# Tecnica objetivo: valor y margen por chequeo

Resultado del ticket
[Fijar tecnica objetivo: valor y margen por chequeo](https://github.com/lucafassio/TPF-CV/issues/16).
Contexto y datos de partida en `punto-de-partida.md`. Las decisiones son del integrante con
experiencia en basquet; "criterio del experto" marca los numeros que no tienen fuente
publicada. Signos como en `punto-de-partida.md`: desde atras, positivo es hacia afuera.

Son 19 chequeos: 13 en la tabla, 3 con distancias y 3 que esperan al modelo de mano. Los
marcados como provisionales se revisan cuando se mida el ruido sobre video propio. SPL no
fija ningun valor: da la variacion entre tiros y sirve de control.

## Chequeos

| Chequeo | Vista e instante | Objetivo | Aceptable | Fuera de rango | Fuente | SPL |
|---|---|---|---|---|---|---|
| Llegada coordinada | Perfil; maxima extension de rodilla contra liberacion | 0 (piernas y brazo terminan juntos al soltar) | -100 a +100 ms | Fuera de rango: fundamental | Canon "legs up, arm up" [W12, JNBA]; rango criterio del experto | La rodilla llega 0 a 200 ms despues de la liberacion (mediana 100; 200 es el tope de la ventana de seguimiento); 44% marcado; nunca antes de soltar |
| Arranque coordinado | Perfil; despues del inicio concentrico; ms entre el primer y el ultimo arranque de rodilla, tronco y brazo | 0 | Hasta 200 ms | Mas de 200 ms: fundamental. Margen provisional, se ajusta con datos propios | Un solo gesto [W12, K93]; margen criterio del experto | Mediana 367; tiradores 33 a 567; entre tiros 33 a 400 (ruidoso); 58% marcado |
| Hombro a 90 | Perfil; inicio de lanzamiento; brazo contra eje del cuerpo | 90 | 80 a 100 | Fuera de rango: normal | [W12]; [C21a] 92; [F26] 95 en atletas que convierten, 86 en novatos que fallan; margen criterio del experto | Mediana 91; tiradores 68 a 122; entre tiros 7; 52% marcado |
| Codo en el armado (nuevo) | Perfil; inicio de lanzamiento; angulo interno brazo-antebrazo | 90 como tope | 55 a 90, con 5 de margen arriba por ruido | Mas de 95: fundamental. Menos de 55: leve | 90 ensenado [CC, DA20]; tiradores medidos 61 a 85 [C21a, C21b, C23]; 55 criterio del experto | Tiradores 60 a 86; 95% debajo de 90; entre tiros 1 a 6.5 |
| Antebrazo alineado | Atras; inicio de lanzamiento; antebrazo contra eje del cuerpo | 0 (paralelo al eje) como tope | -25 a 0 | Mas de +3 (hacia afuera): fundamental. Menos de -25 (hacia adentro): leve. Provisional | Canon antebrazo vertical [W12, JNBA, CC]; [C21b]; -25 criterio del experto | Mediana -27; tiradores -31 a -18; 62% de los tiros debajo de -25 |
| Codo cerca del cuerpo | Atras; inicio concentrico; brazo contra eje del cuerpo; no evaluable si se ve menos del 40% del brazo | 0 | -5 a +10 | Mas de +10 (afuera): leve. Menos de -5 (adentro, deja el brazo adelantado): normal | Codo adentro [W12, JNBA, CC], con disidencia [CC]; rango criterio del experto | Mediana 2.5; tiradores -3.6 a 10.6; entre tiros 3.5; 12% fuera de rango (8% afuera, 4% adentro) |
| Dedo medio sobre el diametro (condicional de mano) | Atras; inicio de lanzamiento; desplazamiento lateral del dedo medio respecto del centro de la pelota, en radios de pelota | 0 (dedo medio al centro) | Muy estricto; el numero se fija cuando se conozca el ruido del modelo de mano (el dedo se mueve muy poco y el ruido puede tapar el error) | Margen a definir | Mano centrada detras de la pelota [W12]; medio como ultimo contacto [JNBA]; dedo elegido por criterio del experto | Mediana 0.25 radios (solo sesion 2025, con dedos) |
| Tronco quebrado | Perfil; maxima extension de rodilla; tronco contra linea de piernas | 0 (recto) | -5 a +5 | Fuera de -5 a +5: normal | Cuerpo recto al empujar y soltar [W12]; tronco adelante al soltar peor [C23]; rango criterio del experto | Mediana -4.7 (apenas atras); tiradores -6.5 a +3.2; entre tiros 1 a 2; 44% fuera de rango (42% hacia atras) |
| Cuerpo inclinado entero | Perfil; concentrica y lanzamiento (mayor valor); linea tobillo-hombro contra la vertical | 0 | -5 a +7.5 | Fuera de rango: normal | Equilibrio, sin irse adelante [W12, JNBA, CC, DA20]; rango criterio del experto | Mediana 6; tiradores 3.9 a 8.3; entre tiros 0.8; 28% marcado (27% hacia adelante) |
| Brazo final | Perfil; brazo extendido (maxima extension del codo en los 0.2 s de seguimiento); recta hombro-muneca contra la horizontal de la imagen (camara nivelada) | 45 a 60 | 45 a 60 | Menos de 45 (brazo bajo): normal. Mas de 60 (muy alto): leve | Canon 45 a 60 [W12, JNBA, DA20]; [C21a] 56.5 en eficaces | Mediana 54.7; tiradores 49 a 57; entre tiros 0.9 a 9.2; 18% marcado (casi todo muy alto) |
| Brazo derecho al aro (reemplaza a pelota sale derecha) | Atras; mismo cuadro que brazo final; recta hombro-muneca contra eje del cuerpo | 0 | -5 a +10, igual que codo cerca del cuerpo | Fuera de rango: fundamental | Plano de tiro alineado con el aro [W12, K93, JNBA]; rango criterio del experto | Mediana -5.9; tiradores -17 a +0.8; entre tiros 1.3 a 4.2; 56% marcado (55% hacia adentro) |
| Pierde fuerza / baja mucho | Perfil; fondo de la agachada (minimo desde 0.5 s antes del inicio concentrico hasta la liberacion); muslo contra pierna | 120 | 100 a 140 | Mas de 140: "pierde fuerza", leve. Menos de 100: "baja mucho", leve | Flexionar da potencia [W12, JNBA]; eficaces 101 [C21a], 108.5 [C21b], 113 [C23], con resultados contradictorios; objetivo y rango criterio del experto | Mediana 122; tiradores 116 a 158; entre tiros 2.6; 16% marcado (todo un tirador) |
| Codo estirado (nuevo) | Perfil; maximo en los 0.2 s de seguimiento; angulo interno brazo-antebrazo | 180 (recto) | 160 o mas | Menos de 160 (brazo corto): normal | Codo extendido [W12, JNBA, DA20]; ~160 [C23], 158 en atletas [F26] | Mediana 170; tiradores 166 a 175; 6% marcado. En la liberacion da 133: se mide en el seguimiento para no marcar un brazo que todavia se esta abriendo |

## Chequeos nuevos con distancias

No se mide al tirador antes de tirar. Toda distancia se expresa en proporcion al largo
nariz-tobillo, que sale de la misma imagen; los cm son la traduccion para un largo tipico
de 153 cm (mediana de SPL).

- **Liberacion sobre la frente** (perfil, liberacion): la muneca supera la frente al soltar.
  No se busca el punto mas alto: si la pelota sigue subiendo sin soltarse, se va hacia atras
  de la cabeza y eso tampoco esta bien. El esqueleto no tiene un punto en la frente: por
  ahora se estima como la linea de los ojos mas el 4.6% del largo nariz-tobillo (unos 7 cm).
  Mas adelante se puede evaluar entrenar la deteccion de mas puntos, para este y otros
  chequeos. Peso normal. SPL: muneca +21 cm sobre los ojos (mediana); 19% marcado, casi todo
  un tirador.
- **Apertura de pies** (atras): los dos pies miran hacia adelante, objetivo 0. Aceptable de
  -5 (puntas hacia adentro) a +15 (V hacia afuera). Peso leve; provisional hasta medirlo en
  video propio, porque desde atras la punta del pie queda tapada por el talon. SPL: V de 28
  grados de mediana (tiradores 23 a 33), sin validar que ubique bien los pies; 90% marcado.
- **Pie adelantado** (perfil): el pie del lado de la mano de tiro va adelante del otro.
  Distancia hacia el aro entre tobillos, en proporcion al largo nariz-tobillo. Objetivo 8
  cm, aceptable de 6 a 10 cm para un largo nariz-tobillo tipico: 5.2% del largo, aceptable
  de 3.9% a 6.6% (criterio del experto; [JNBA] pide no mas de 13 cm). El margen es el minimo
  que deja pasar la variacion entre tiros; provisional hasta medir el ruido en video propio.
  Peso leve. SPL: mediana 6 cm; tiradores -1 a 12; entre tiros 1.7; 29% dentro del rango.

## Descartados como chequeo

- **Seguimiento sostenido**: afecta poco; alcanza con los 0.2 s de la fase de seguimiento
  que ya se miran.
- **Sin salto**: se le pide a todos que no salten, para ver el tiro en estatico. Es una
  condicion de la captura, no un chequeo.

## Pendientes

### Para revisar con video propio

- **Hombro a 90**: la columna SPL mide el brazo contra el tronco hacia arriba, asi que hay que leerla como 180 menos el angulo de la axila (mediana 89 y no 91; tiradores 58 a 112). El rango es parejo alrededor de 90 y no cambia. El piloto ya mide la axila. Falta revisar si este es el instante correcto.
- **Brazo final**: viendose en el primer test, Luca duda del limite de 45; revisar el rango.
- **Pie adelantado**: en el primer test los pies estaban casi a la misma altura y el numero dio adentro del rango; revisar si exagera la distancia.
- **Liberacion en SPL**: el codo da 133 al soltar, contra ~160 en la literatura. La liberacion
  que marcamos en SPL podria estar unos 30 ms antes de la real; sin verificar. Afectaria a
  llegada coordinada y a liberacion sobre la frente.
- **Arranque coordinado**: un mismo tirador varia hasta 400 ms entre tiros, y el limite del
  20% de la velocidad puede saltar entre un arranque y otro. Si sigue igual sobre video
  propio, hay que redefinir el arranque o bajarle el peso. En el primer test, la cuenta original cambiaba con los cuadros por segundo y cortaba el arranque del brazo. El piloto ahora va hacia atras desde la mayor velocidad de cada articulacion, con suavizado de 100 ms y busqueda desde 0.6 s antes del fondo: da 187 a 304 ms y el brazo arranca primero. La columna SPL sigue con la cuenta vieja, asi que no es comparable hasta recalcularla.
- **Antebrazo alineado**: todos los tiradores de SPL van hacia adentro en todo el
  lanzamiento; falta confirmar que no sea un error de ubicacion de la muneca.
- **Pies**: desde atras la punta queda tapada por el talon, y nadie valido que SPL ubique
  bien los pies.

### Chequeos que dependen del modelo de mano

**Mano firme** (variacion del angulo dorsal antes del latigazo) y **dedos separados** quedan
sin numeros: SPL no sirve para la muneca y los dedos solo se pueden medir sobre video propio
con el modelo de mano. Lo mismo el margen de **dedo medio**.

### Mano y brazo de apoyo

Queda abierto hasta tener la reconstruccion de la mano: hoy no se sabe si estos angulos se
ven bien desde nuestras camaras ni si la muneca de la mano de apoyo es un punto de
referencia estable. Lo acordado es que la mano de apoyo va al costado de la pelota. Que
empuje o no con ella no se puede ver con la camara.

Ideas a evaluar:

- **Posicion de la mano**: se explica imaginando la pelota como un cubo, con cada mano en la
  cara que le corresponde. Todavia no hay forma pensada de medirlo.
- **Orientacion respecto de la otra mano**: que las dos manos queden bien orientadas entre
  si.
- **Angulo entre contrapalma y antebrazo**: para estimar la inclinacion del codo de apoyo,
  que tampoco tiene que quedar muy abierto durante la concentrica.

## Cambios al catalogo y al glosario

- **Inicio de lanzamiento**: deja de exigir piernas ya extendidas; es el instante en que el
  codo de tiro empieza a abrirse.
- **Llegada coordinada**: pasa a medir los ms entre la maxima extension de rodilla y la
  liberacion.
- **Brazo a 90** mide el hombro; se agrega **codo en el armado** como chequeo aparte.
- **Brazo final**: pasa a medirse contra la horizontal de la imagen en vez del eje del
  cuerpo. Ya no es solo cuerpo inclinado el que usa la referencia de la imagen; las dos
  dependen de que las camaras esten niveladas.
- **Tronco quebrado**: deja de tomar el maximo de la ventana (lo domina la flexion normal
  de la carga) y se mide en la maxima extension de rodilla.
- **Sin trayectoria**: el corrector analiza la tecnica, que termina con el brazo extendido.
  La pelota solo se usa hasta soltarla, para el inicio concentrico y la liberacion. Salen
  **arco** (lo cubre brazo final) y **pelota sale derecha**, que se reemplaza por **brazo
  derecho al aro**, medido sobre el cuerpo.
- **Todo desvio es error.** El corrector no distingue errores "conscientes" ni adaptaciones
  del tirador: lo que sale del rango se marca siempre. Lo unico que cambia entre errores es
  el peso (por ejemplo, en antebrazo alineado pasarse hacia afuera pesa mas que hacia
  adentro).

## Referencia agregada

- [F26] Decoding free-throw accuracy: a 2D biomechanical comparison of shooting mechanics in
  athletes and novice basketball players. *Frontiers in Sports and Active Living*, 2026.
  https://doi.org/10.3389/fspor.2026.1834844
