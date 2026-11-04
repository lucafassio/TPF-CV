# Ruido de cada chequeo con el esqueleto real

Resultado del ticket
[Evaluar si la pose del cuerpo mide cada chequeo](https://github.com/lucafassio/TPF-CV/issues/17).
Chequeos y rangos de `docs/tecnica-objetivo/tabla.md`. Numeros completos en `video.json` y
`spl.json`; se repiten con `scripts/ruido_video.py` (`--correr` vuelve a pasar el modelo) y
`scripts/ruido_spl.py`.

**Esto mide ruido, no precision.** Dice cuanto se mueve un numero si se repite la medicion,
no si esta bien ubicado. Un error fijo (por ejemplo una cadera siempre corrida, o la muneca
detras de la pelota) no aparece aca. Para eso falta una referencia marcada a mano.

## Que se midio

- **Repeticion sobre video real** (test1: cinco gestos sin pelota, sin aro, un tirador, 60
  fps). Dos cuentas, combinadas: cuadros pares contra impares, que el modelo ve por separado;
  y mismos cuadros con otra entrada al modelo (caja 6% mas chica o mas grande, o corrida 3%).
  Se usa el peor caso de caja. Son cinco gestos: el valor real puede ser hasta 2.5 veces mayor.
- **Ruido real sobre SPL** (458 tiros a 60 fps de la sesion 2025, cinco repeticiones por tiro).
  Se suma a los puntos de SPL el ruido que dejo RTMW dentro del gesto y se recalculan eventos y
  chequeos con las cuentas del piloto. Aporta muchos tiros y una liberacion conocida; no aporta
  oclusiones ni la pelota tapando la mano.
- **Errores de camara sobre SPL**, sin ruido: tirador o camara girados, camara torcida, cabeceo,
  distancia y altura.

## Criterio

Propuesto en este ticket, a confirmar por el equipo. El margen es la mitad del rango aceptable.

- **Alcanza**: el doble del ruido entra en el margen.
- **Justo**: el ruido es menor que el margen, pero el doble no entra.
- **No alcanza**: el ruido o el error de camara esperable supera el margen.

## Resultado por chequeo

Ruido en video: desvio combinado. SPL: mediana y percentil 95 del error absoluto.

| Chequeo | Que angulo y cuando | Margen | Ruido en video | SPL con ruido | Veredicto |
|---|---|---|---|---|---|
| Tronco quebrado | Perfil; tronco contra piernas; maxima extension de rodilla | 5 | 1.5 | 0.4 / 1.1 | Alcanza |
| Cuerpo inclinado entero | Perfil; tobillo-hombro contra la vertical; concentrica y lanzamiento | 6.25 | 0.4 | 0.2 / 0.5 | Alcanza, camara nivelada |
| Brazo final | Perfil; hombro-muneca contra la horizontal; brazo extendido | 7.5 | 2.1 | 0.4 / 3.1 | Alcanza, camara nivelada |
| Pierde fuerza / baja mucho | Perfil; muslo contra pierna; fondo de la agachada | 20 | 2.6 | 0.6 / 1.8 | Alcanza |
| Codo estirado | Perfil; brazo contra antebrazo; maximo en 0.2 s de seguimiento | 10 | 3.5 | 1.3 / 3.7 | Alcanza |
| Codo cerca del cuerpo | Atras; brazo contra eje del cuerpo; inicio concentrico | 7.5 | 1.4 | 0.5 / 2.3 | Alcanza, camara alineada |
| Brazo derecho al aro | Atras; hombro-muneca contra eje del cuerpo; brazo extendido | 7.5 | 1.9 | 0.5 / 2.4 | Alcanza, camara alineada |
| Hombro a 90 | Perfil; axila; inicio de lanzamiento | 10 | 4.5 | 1.1 / 27 | Justo |
| Codo en el armado | Perfil; brazo contra antebrazo; inicio de lanzamiento | 17.5; 5 hacia 95 | 4.2 | 1.1 / 18 | Justo; no alcanza del lado de 95 |
| Antebrazo alineado | Atras; antebrazo contra eje del cuerpo; inicio de lanzamiento | 12.5; 3 hacia +3 | 4.2 | 1.0 / 6.3 | Justo; no alcanza del lado de +3 |
| Arranque coordinado | Perfil; ms entre arranques de rodilla, tronco y brazo | 200 ms | 24 ms | 9 / 388 ms | Justo |
| Pie adelantado | Perfil; distancia entre tobillos sobre nariz-tobillo; fondo | 1.35% | 1.3% | 0.25 / 0.8% | No alcanza |
| Apertura de pies | Atras; talon-punta contra la vertical de la imagen; fondo | 10 | 3.3 | 2.3 / 14 | No alcanza: no mide el angulo |
| Llegada coordinada | Perfil; ms entre maxima extension de rodilla y liberacion | 100 ms | sin liberacion real | 17 / 50 ms con liberacion a +-33 ms | Sin cerrar: falta pelota |
| Liberacion sobre la frente | Perfil; muneca sobre linea de ojos mas 4.6%; liberacion | sin margen | 4.5% del largo (7 cm) | 2 / 6% | Sin cerrar: falta pelota |

### Lo que explica los flojos

- **Inicio de lanzamiento es el evento debil.** Sobre SPL, 1 de cada 20 repeticiones lo corre mas
  de 216 ms; por eso hombro a 90 y codo en el armado tienen mediana chica y cola larga. En el
  video, moverlo 33 ms cambia hombro a 90 en 4.2 grados y codo en el armado en 3; moverlo 100 ms,
  en 16 y 9. Hay que estabilizar el evento antes de tocar esos margenes.
- **Arranque coordinado**: el ruido comun es chico (9 ms), pero a veces salta un arranque. Con la
  cuenta del piloto, SPL da mediana 155 ms, tiradores 66 a 539 y 143 ms entre tiros de un mismo
  tirador. El margen de 200 no se puede cerrar hasta sacar esos saltos.
- **Antebrazo alineado**: la muneca es el punto mas flojo desde atras (score mediano 0.63, ruido
  0.33% del largo contra 0.12 a 0.19 de hombro y codo). Del lado de -25 alcanza; del lado de +3, que
  pesa como fundamental, el ruido ya es mayor que el margen. En el video da -7 a -19, siempre hacia
  adentro: como RTMW y SPL coinciden, no parece solo un error de la muneca de SPL. Es un solo
  tirador y sin pelota, asi que sigue sin confirmar.
- **Pie adelantado**: el ruido se come el margen y ademas cada grado de giro entre la camara y el
  tirador agrega 0.42% del largo, porque los pies estan separados 24% del largo. Con 5 grados son
  2.1%, mas que el margen. Puede explicar lo que vio Luca en el primer test: con ese ancho de pies,
  4.5% con los pies casi a la misma altura equivale a unos 11 grados de giro. La cuenta en si esta
  bien: sin giro difiere 0.13% del valor 3D de SPL.
- **Apertura de pies**: la cuenta actual no mide el angulo real. Sobre SPL difiere del 3D en 11.7
  grados de mediana (correlacion 0.70; dos tiradores dan 51 y 52 teniendo 11 y 8) y cambia con la camara:
  35 grados con camara a 0.6 m de alto, 25 a 8 m. Desde atras el pie se ve casi de punta.

### Propuesta para apertura de pies

Corrimiento lateral de la punta desde atras dividido por el largo del pie visto de perfil, cada uno
en proporcion a nariz-tobillo, y arcoseno. Sobre SPL: 2.5 grados de diferencia con el 3D,
correlacion 0.98 y a lo sumo 1 grado de cambio con cualquier error de camara probado. En el video:
ruido 1.5 grados y valores de 1 a 3. **No esta probado con la punta tapada**: SPL no tiene oclusiones
y en el video RTMW da score 0.72 para un pie de 22 px, que puede ser una estimacion. Se comprueba
grabando los pies abiertos a proposito.

Falta aclarar el objetivo: el piloto promedia cada pie, y la tabla habla de una V de 28. Con cada
pie medido por separado, SPL da 7.8 de mediana en 3D (una V de unos 16).

### Lo que pide a la camara

| Error | Efecto | Tolerancia para gastar a lo sumo medio margen |
|---|---|---|
| Camara torcida | Cuerpo inclinado y brazo final, grado por grado. Lo demas no cambia | 3 grados |
| Camara o tirador girados | Codo cerca del cuerpo y brazo derecho al aro 0.7 por grado; codo en el armado 0.5; antebrazo 0.3 | 5 grados, atras |
| Camara o tirador girados | Pie adelantado 0.42% por grado | 1.5 grados, perfil |
| Cabeceo 5 grados, distancia 3 a 8 m, altura 0.6 a 1.8 m | Menos de 1.3 grados en todo salvo la apertura de pies actual | Sin exigencia |

A mitad de resolucion (nariz-tobillo de unos 180 px) el cuerpo no empeora, salvo antebrazo alineado
y hombro a 90 (hasta 9 y 8 grados en un gesto). El modelo entra a 192x256: para el cuerpo no hace
falta mas resolucion; para la mano si.

## Modelo de mano

Pasa al modelo de mano solo lo que necesita puntos que el cuerpo no da: **mano firme, dedos
separados, dedo medio sobre el diametro y mano y brazo de apoyo**. Ninguno tiene margen todavia, asi
que no se puede decidir si alcanza. Lo medido hoy, sin ajustar el modelo y sin pelota:

- Mano firme: ruido 2.3 grados de perfil y 3 desde atras; como el chequeo mide variacion, ese es su piso.
- Dedos separados: ruido 4 grados.
- Dedo medio se mide desde atras, donde la mano coincide con la muneca solo en 46% del gesto y mide
  19 px. Con esto no se puede.

Ningun chequeo flojo del cuerpo mejora con el modelo de mano: fallan por camara o por evento, no por
falta de puntos. Tampoco la muneca: la del modelo de mano hace el mismo ruido de perfil (0.21%) y el
doble desde atras (0.71 contra 0.33).

## Lo que falta y no se puede medir hoy

No existe el video que hace falta, y no se inventaron datos para reemplazarlo.

- **Con pelota**: llegada coordinada, liberacion sobre la frente, la mano tapada y la muneca detras
  de la pelota. Tampoco se pudo revisar si la liberacion de SPL esta 30 ms antes de la real. Como
  referencia, un error de hasta 33 ms en la liberacion cambia el veredicto de llegada coordinada en
  20% de los tiros y el de la frente en 4%.
- **Sesgo**: sin referencia marcada no hay precision de ningun chequeo.
- **Varios tiradores**: todo lo real es un tirador con el mismo gesto, video recomprimido y camara de
  atras desalineada.
- Los clips BARD y Commons no se usaron: BARD es de transmision, a 15 fps en lo guardado, y no da
  este ruido; los de Commons no se descargaron.

## Como medir la precision

Descartado en [Plan de datos](https://github.com/lucafassio/TPF-CV/issues/11): no se marcan puntos a
mano, asi que la precision no se mide y la revision es a ojo. Queda como referencia de lo que haria
falta.

1. Al menos 10 tiros por vista con originales de la camara, de dos tiradores o mas.
2. Marcar a mano nariz, hombro, codo, muneca, cadera, rodilla, tobillo, talon y punta en el cuadro de
   cada evento, y el cuadro de cada evento. La misma persona repite una parte para saber su propio error.
3. Calcular cada chequeo con las mismas cuentas sobre puntos marcados y sobre RTMW. Informar sesgo,
   desvio y limites de 95%.
4. Un chequeo queda validado si el sesgo mas dos desvios entra en su margen. Un evento, si cae a 33 ms
   o menos del marcado.
