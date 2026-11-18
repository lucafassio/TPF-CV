# Glosario

Vocabulario del corrector de tecnica de tiro estatico.

## Tiro estatico

Tiro al aro ejecutado desde una posicion fija, sin desplazamiento ni salto. El
caso principal es el tiro libre.

_Evitar_: jump shot, tiro en suspension, tiro en movimiento (no son tiros
estaticos).

## Tecnica

Forma en que el tirador ejecuta el gesto: postura, secuencia y coordinacion de
cuerpo y mano a lo largo de las fases del tiro. Se evalua independientemente del
resultado.

## Tecnica objetivo

Forma del tiro que se ensena como correcta y que el corrector toma como referencia
universal. Es teorica: sale de la tecnica ensenada y la literatura, revisada por el
integrante con experiencia en basquet; no es el promedio de buenos tiradores. Todo
desvio de ella es una correccion, aunque el tirador sea bueno: para un novato son
correcciones; para un experto, la lista de diferencias que ya sabe que tiene.

_Evitar_: estilo (no hay estilos aceptados aparte de la tecnica objetivo), tiro modelo,
tiro perfecto.

## Resultado

Si el tiro entra o no. No es senal de tecnica: una buena tecnica puede errar y
una mala puede encestar.

## Correccion

Devolucion sobre la tecnica de un tiro concreto que senala un aspecto a cambiar.
Es lo que devuelve un chequeo cuando su numero sale del rango. Nunca se basa en
el resultado.

_Evitar_: feedback, evaluacion (ambiguos entre tecnica y resultado).

## Chequeo

Item del catalogo de correcciones: mide un numero del tiro (un angulo, un
desfase) y lo compara contra un rango. Su resultado es "bien" o una correccion.

_Evitar_: correccion (para el item del catalogo), check, regla.

## Eje del cuerpo

Recta del centro de la pelvis al punto medio de los hombros. Referencia de los
angulos de brazo, antebrazo y tronco.

## Evento

Instante del tiro que marca un corte: inicio concentrico, inicio de lanzamiento
o liberacion. Es la unidad que el sistema detecta; las fases se derivan de los eventos.

_Evitar_: fase (para un instante), punto de corte.

## Fase

Tramo del tiro entre dos eventos consecutivos: fase preparatoria (hasta el
inicio concentrico), fase concentrica (del inicio concentrico al inicio de
lanzamiento), lanzamiento (del inicio de lanzamiento a la liberacion) y
seguimiento (margen corto despues de la liberacion).

## Inicio concentrico

Evento en que la pelota llega a su punto mas bajo: termina el descenso y el
cuerpo empieza a extenderse.

_Evitar_: maxima flexion de rodilla (correlato corporal, no la definicion).

## Inicio de lanzamiento

Evento en que el codo de tiro empieza a abrirse. Las piernas siguen empujando: no
hace falta que ya esten extendidas, porque piernas y brazo terminan juntos al soltar.

_Evitar_: armado, set point.

## Brazo extendido

Cuadro de maxima extension del codo de tiro dentro del seguimiento. Es donde termina
la tecnica que mira el corrector: la pelota se usa solo hasta soltarla y no se sigue
su trayectoria.

## Lanzamiento

Fase del inicio de lanzamiento a la liberacion: el codo se extiende y al final
llega el latigazo.

_Evitar_: liberacion (es el evento, no la fase), release.

## Liberacion

Evento: ultimo instante en que la mano de tiro toca la pelota, idealmente la
punta del dedo medio.

_Evitar_: salida de la pelota (ambiguo entre la mano y el aire).

## Mano de tiro

Mano que impulsa la pelota. La otra es la mano guia, que se separa antes y no
define la liberacion.

## Angulo dorsal

Angulo entre la contrapalma y el antebrazo de la mano de tiro. En un buen tiro
se mantiene cerca de 90 grados durante la fase concentrica y el lanzamiento,
hasta el latigazo.

## Latigazo

Flexion brusca de la muneca de tiro al final del lanzamiento, en la que
el angulo dorsal pasa de cerca de 90 grados a mucho mas de 180. La pelota se
libera durante el latigazo. Distinto de abrir la mano antes, durante la fase
concentrica o el lanzamiento, que es un error de tecnica.

## Grabacion de prueba

Toma corta propia, de unos 5 tiros seguidos desde las dos vistas, hecha para probar
algo concreto (por ejemplo, el modelo sobre un zurdo). No se juntan para entrenar ni
se publican.

_Evitar_: dataset propio, captura masiva.

## Reconstruccion

Esqueleto que el sistema estima para el tirador en cada cuadro, en 2D sobre la
imagen o en 3D. Los chequeos se calculan sobre ella de forma deterministica: si
la reconstruccion esta bien puesta, el numero del chequeo sale bien.

_Evitar_: pose (ambiguo entre la postura del tirador y lo que estima el sistema).

## Revision de la reconstruccion

Juicio humano de si la reconstruccion esta bien puesta sobre el tirador: si el
codo esta donde va, si la linea del brazo o del tronco sigue al cuerpo. Se hace
en los eventos del tiro. No juzga la tecnica ni estima angulos a ojo.

_Evitar_: etiquetar errores, tagear la tecnica.

## Prueba de una camara

Comparacion entre lo que el sistema mide con una sola vista (solo perfil o solo
atras) y lo que mide con las dos. Pone a prueba si una camara alcanza para el
corrector.

## Referencia de dos camaras

Reconstruccion 3D que sale de combinar dos vistas del mismo tiro. Solo existe en
desarrollo, para entrenar y medir; el producto usa una sola camara.

_Evitar_: verdad (la unica verdad exacta es SPL).

## Error a proposito

Tiro en que el tirador comete un error de tecnica a pedido, exagerado para que se
vea sin medir. La consigna dada antes del tiro funciona como etiqueta: se espera
que el chequeo correspondiente devuelva su correccion.

_Evitar_: error simulado, tiro malo.
