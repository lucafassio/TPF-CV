# Tecnica objetivo: punto de partida para fijarla

Documento para retomar en otra sesion el ticket
[Fijar tecnica objetivo: valor y margen por chequeo](https://github.com/lucafassio/TPF-CV/issues/16).
Junta todo lo que hay hasta el 2/11/2026 para armar la tecnica objetivo, sin tener que
leer el historial de issues. Las fuentes completas estan enlazadas al final.

## 0. Como usar este documento

- **Que se busca.** Una tabla, chequeo por chequeo, con: valor objetivo, margen, de donde
  sale (fuente o criterio del experto) y hacia donde va la correccion cuando el tiro se
  sale. Mas los cambios al catalogo que salgan de la charla (chequeos que se renombran,
  se agregan o se sacan).
- **Como se trabaja.** Es un ticket de charla: la sesion pregunta y discute, y el
  integrante con experiencia en basquet decide. La sesion no contesta por el; si algo no
  tiene fuente, lo dice y pide criterio. Conviene ir chequeo por chequeo, empezando por las
  decisiones abiertas de la seccion 5, que condicionan varios valores.
- **Reglas del repo** (ver `AGENTS.md`): el repo se publica; nada de datos personales ni
  paths locales; sin tildes ni enie en nada de lo que se escribe; commits de una frase
  corta en minuscula; ningun agente firma commits, issues ni comentarios.
- **Nombres, no letras.** Los chequeos se nombran con palabras ("codo cerca del cuerpo",
  "arranque coordinado"). Las letras (a1, b, e2...) solo existen como columnas del CSV de
  SPL y en el codigo; en este documento van entre parentesis solo para cruzar con ese CSV.
- **Al terminar** (ver `docs/agents/issue-tracker.md`, seccion Wayfinding): resolucion como
  comentario en el ticket, cerrarlo, agregar una linea al mapa (issue 1, "Decisions so
  far") y actualizar `progreso.html` (regla 5 de `AGENTS.md`). Si cambian definiciones,
  actualizar `GLOSSARY.md`.

## 1. El proyecto en dos parrafos

Trabajo final de Vision por Computadora: un sistema que mira el video de un tiro libre
(tiro estatico, sin salto) desde dos camaras fijas, una de perfil y una de atras, y
devuelve que corregir de la tecnica. Nunca usa el resultado del tiro (si entro o no).

Cadena de procesamiento ya decidida: detectar persona (YOLOX) y pelota (E-BARD), esqueleto
2D del cuerpo (RTMW), recorte de la mano y sus 21 puntos (RTMPose-hand, la red que
ajustamos nosotros con FreiHAND), deteccion de eventos por reglas, y una lista de
**chequeos**: cada uno mide un numero 2D en una vista y lo compara contra la tecnica
objetivo. El corrector no se entrena: son reglas.

## 2. Que es la tecnica objetivo

Definicion acordada (esta en `GLOSSARY.md`):

> Forma del tiro que se ensena como correcta y que el corrector toma como referencia
> universal. Es teorica: sale de la tecnica ensenada y la literatura, revisada por el
> integrante con experiencia en basquet; no es el promedio de buenos tiradores. Todo
> desvio de ella es una correccion, aunque el tirador sea bueno.

Por que asi, en palabras del integrante con experiencia: en basquet hay una tecnica de
tiro estudiada que se toma universalmente como la optima y es la que se ensena. Cada
jugador parte de ella y la adapta por comodidad y eficiencia, y lo sabe. Un tirador
buenisimo como Tyrese Haliburton tiene la tecnica "mal" segun ese canon. El corrector le
diria "tu tecnica tiene estas 4 diferencias", y son las 4 que el ya sabe que tiene. Para un
novato la lista son correcciones; para un experto, una forma de ver si coincide con lo que
sabe que hace distinto. Es el mismo sistema en los dos casos.

Consecuencias ya acordadas:

- **No hay estilos aceptados.** No se tolera un desvio por ser "el estilo" del tirador.
- **El valor objetivo no sale de datos de tiradores.** Inferirlo de muchos jugadores
  pediria decenas de buenos tiradores con buena tecnica filmados desde nuestros angulos,
  que no existen publicados, y los Haliburton correrian el promedio.
- **SPL sirve para otra cosa** (seccion 6): confirmar que cada chequeo se puede medir,
  medir cuanto varia un tirador entre tiros y el ruido (para el margen) y como control.
- **Margen.** Combina lo que tolera la tecnica ensenada con la variacion entre tiros y el
  ruido de medicion. Si el margen es mas chico que el ruido, el sistema marcaria errores
  que no existen.
- **Evaluacion posible** (todavia en el mapa como tema abierto): pedirle a jugadores con
  experiencia las diferencias que saben que tienen y compararlas con la lista del
  corrector.

## 3. Eventos, fases y referencias de medida

- **Eventos** (instantes): **inicio concentrico** (la pelota llega a su punto mas bajo y
  empieza a subir), **inicio de lanzamiento** (el codo de tiro empieza a abrirse; el
  glosario dice "termina la subida conjunta de piernas, tronco y brazo", ver la decision
  abierta sobre llegada coordinada), **liberacion** (ultimo instante en que la mano de tiro
  toca la pelota).
- **Fases**: preparatoria (hasta el inicio concentrico), concentrica (hasta el inicio de
  lanzamiento), lanzamiento (hasta la liberacion) y seguimiento (0.2 s despues de la
  liberacion, provisional).
- **Eje del cuerpo**: recta del centro de las caderas al punto medio de los hombros. Los
  angulos de brazo, antebrazo y tronco se miden contra el. Solo "cuerpo inclinado entero"
  usa la vertical de la imagen (por eso las camaras van niveladas).
- **Vistas**: perfil del lado de la mano de tiro (eventos, angulos del plano de tiro); atras
  alineada con el aro (codo, antebrazo, direccion de la pelota). Zurdos: se espeja la
  imagen y se los graba del otro lado.
- **Peso** de cada chequeo en la salida: fundamental, normal, leve o extra.
- **Mano**: la mano fina (dedos, mano guia) depende del modelo de mano; los chequeos que
  el esqueleto del cuerpo deja flojos o imposibles (por ejemplo mano firme) los rellena el
  modelo de mano. Eso se evalua en "Evaluar si la pose del cuerpo mide cada chequeo".

## 4. Chequeo por chequeo

Para cada chequeo: que mide el catalogo, lo que dice la tecnica que se ensena (con nivel
de acuerdo entre fuentes), lo que dio SPL y lo que hay que decidir. Abreviaturas de
fuentes en la seccion 8.

En los numeros de SPL: "mediana" es sobre los 583 tiros; "tiradores" es el rango de las
medianas de los 5 tiradores (P0001 aparece en dos sesiones); "entre tiros" es el rango
intercuartil tipico dentro de un mismo tirador (cuanto cambia de un tiro a otro). Signos:
desde atras, positivo es hacia afuera (lado de la mano de tiro); de perfil, positivo es
hacia adelante (hacia el aro).

### 4.1 Codo cerca del cuerpo (a1) - atras, inicio concentrico, peso normal

- **Mide**: angulo entre el brazo (hombro-codo) y el eje del cuerpo hacia abajo.
- **Tecnica ensenada**: codo de tiro "adentro", alineado con el cuerpo, no abierto al
  costado [W12, JNBA, CC]. Disidencia: un instructor citado por [CC] ensena postura abierta
  con el codo "naturalmente" 4-6 pulgadas afuera; otra corriente corrige primero la mano
  centrada y deja que el codo la siga [BB, no verificado]. Ningun valor publicado.
  Acuerdo: medio, con disidencia. La biomecanica mide el antebrazo, no el brazo.
- **SPL**: mediana 3 grados; tiradores -4 a 14; entre tiros 3.5. En el inicio concentrico
  el brazo apunta hacia la camara de atras: en el 8% de los tiros se ve menos del 40% de su
  largo y el angulo pierde sentido (hay que marcarlo no evaluable).
- **Decidir**: codo adentro estricto, o se tolera levemente afuera si mano, pelota y aro
  estan alineados. Valor y margen.

### 4.2 Antebrazo alineado (a2) - atras, inicio de lanzamiento, peso fundamental

- **Mide**: angulo entre el antebrazo (codo-muneca) y el eje del cuerpo.
- **Tecnica ensenada**: codo debajo de la pelota, mano detras, brazo que sube derecho:
  antebrazo vertical visto desde atras [W12, JNBA, CC]. Biomecanica: es el mejor
  respaldado; antebrazo a 7.9 grados de la vertical en tiradores eficaces contra 19.8 en no
  eficaces, y la unica variable que separo tiros convertidos (7.2) de fallados (10.7)
  [C21b]. Acuerdo: alto. Valor canon: 0 grados (vertical).
- **SPL**: mediana -27 grados (hacia adentro); tiradores -33 a -18; entre tiros 2.5. Ningun
  tirador llega a la vertical. **Revisado en 3D**: no es un efecto de la camara; en el inicio
  de lanzamiento la muneca queda de 7 a 14 cm hacia adentro del codo en los 5 tiradores. Dos
  explicaciones posibles: (1) en ese instante la pelota esta delante de la cara ("pelota
  sobre los ojos" del canon), lo que obliga a llevar la muneca hacia la linea media; (2) la
  pose de SPL ubica mal la muneca (ya falla en la extension de muneca, ver mano firme).
  [C21b] no mide necesariamente en el mismo instante.
- **Decidir**: en que instante se exige el antebrazo vertical (inicio de lanzamiento,
  mitad del lanzamiento, liberacion), y si contra el eje o contra la vertical. Valor y
  margen. No tomar el margen de SPL hasta aclarar esto.

### 4.3 Brazo a 90 (b) - perfil, inicio de lanzamiento, peso normal

- **Mide**: angulo entre el brazo (hombro-codo) y el eje del cuerpo, o sea el angulo de
  **hombro**.
- **Tecnica ensenada**: el "90" que se ensena es el del **codo** (brazo-antebrazo): "codo
  flexionado a unos 90 grados, como una L, debajo de la pelota" [CC]; [DA20] codifica como
  correcta la "flexion media" del codo cercana a 90. El metodo BEEF aparece como "Balance,
  Eyes, Elbow 90, Follow-through". Nada sobre el angulo de hombro, aunque "pelota delante y
  arriba del hombro, entre oreja y hombro" [W12] lo deja cerca de 90. Biomecanica: hombro a
  92 grados al inicio concentrico [C21a]; el codo medido en tiradores esta mas cerrado que
  90 (61 [C21a], 72 [C21b], 85 [C23]).
- **SPL**: hombro mediana 91; tiradores 68 a 122; entre tiros 7.
- **Decidir**: (1) mantener el chequeo de hombro (tiene apoyo empirico, ~90) y no llamarlo
  "el 90 que se ensena", o (2) agregar o reemplazar por un chequeo de codo a 90 en el inicio
  de lanzamiento, que es lo ensenado. Ojo: los tiradores reales tienen el codo mas cerrado
  que 90.

### 4.4 Cuerpo inclinado entero (c1) - perfil, concentrica y lanzamiento, peso normal

- **Mide**: inclinacion de la linea tobillo-hombro contra la vertical (se reporta la de
  mayor valor en la ventana).
- **Tecnica ensenada**: equilibrio, cabeza sobre cintura y pies, peso parejo, sin desplazar
  el centro de gravedad [W12, JNBA, CC, DA20]. En el seguimiento una inclinacion leve hacia
  el aro es normal [W12]; irse con todo el cuerpo, no. Sin valor. Acuerdo: medio.
- **SPL**: mediana 6 grados hacia adelante; tiradores 3 a 8; entre tiros 0.8 (muy estable).
- **Decidir**: valor (cerca de 0) y cuanto se tolera hacia adelante.

### 4.5 Tronco quebrado (c2) - perfil, concentrica y lanzamiento, peso normal

- **Mide**: angulo entre el tronco (cadera-hombros) y la linea de piernas (tobillo-cadera).
- **Tecnica ensenada**: cuerpo recto y equilibrado; flexionar rodillas y caderas en la
  carga es parte de lo ensenado [W12; H13 no verificado]. Lo que se corrige es llegar
  quebrado al empuje del brazo y a la liberacion. Tronco inclinado adelante al soltar se
  asocia con peor eficacia [C23]. Sin valor. Acuerdo: medio.
- **SPL**: maximo en la ventana: mediana 21, tiradores 10 a 26 (lo domina la flexion normal
  de la carga). Medido en el inicio de lanzamiento: mediana 7.5, tiradores 1 a 13, entre
  tiros 3.
- **Decidir**: medirlo en el inicio de lanzamiento (o en la liberacion) en vez de toda la
  ventana, como sugieren la tecnica ensenada y SPL. Valor y margen.

### 4.6 Arranque coordinado (e1) - perfil, inicio concentrico, peso fundamental

- **Mide**: diferencia en ms entre el primer y el ultimo arranque de rodilla, tronco y
  brazo despues del inicio concentrico (arranque = primer cuadro en que la articulacion
  extiende a mas del 20% de su velocidad maxima; solo cuenta la extension).
- **Tecnica ensenada**: un solo gesto continuo, "a medida que las piernas suben, el brazo
  sube", suave y ritmico [W12]; coordinar tren inferior y superior [K93]. Biomecanica: en
  eficaces los **picos** de velocidad estan escalonados de proximal a distal [T24], lo que no
  contradice que los **arranques** sean juntos. Sin valor en ms. Acuerdo: medio.
- **SPL**: mediana 367 ms; tiradores 33 a 567; entre tiros 200 (ruidoso). Resolucion 17 ms a
  60 fps. Un tirador (P0002) tira en dos tiempos: sube la pelota con las piernas casi
  rectas, frena arriba y despues empuja con las piernas; es justo lo que el canon corrige.
  Ademas, la rodilla sigue flexionando una mediana de 350 ms despues de que la pelota empieza
  a subir.
- **Decidir**: cuantos ms de desfase se aceptan, y si el arranque de la pelota (inicio
  concentrico) y el de las piernas deben coincidir.

### 4.7 Llegada coordinada (e2) - perfil, inicio de lanzamiento, peso fundamental

- **Mide**: ms entre la maxima extension de rodilla y el inicio de lanzamiento (positivo =
  la rodilla llega despues).
- **Tecnica ensenada**: piernas y brazo en un solo gesto [W12]; flexionar y empujar hasta que
  el brazo se extiende y el codo se bloquea [JNBA] ("legs up, arm up"). Ninguna fuente pide
  que las piernas terminen **antes** de que el codo empiece a abrir. Sin valor.
- **Tension**: el glosario define el inicio de lanzamiento "con las piernas ya extendidas".
  En SPL la rodilla llega **siempre despues** (minimo 167 ms; p5 a p95 de 217 a 500 ms;
  tiradores 217 a 467; entre tiros 33).
- **Decidir**: cual es la llegada correcta: (a) piernas extendidas antes de abrir el codo,
  como dice el glosario, o (b) piernas que terminan mientras el brazo extiende, como
  sugieren el canon y los 5 tiradores. Si es (b), cambia la definicion del glosario y lo que
  mide el chequeo (por ejemplo: rodilla en maxima extension cerca de la liberacion).

### 4.8 Brazo final (n) - perfil, liberacion y seguimiento, peso normal

- **Mide**: angulo entre el brazo completo (hombro-muneca) y el eje del cuerpo en la
  liberacion (y el maximo en el seguimiento).
- **Tecnica ensenada**: codo totalmente extendido y bloqueado, brazo, muneca y dedos
  dirigidos al aro a 45-60 grados [W12, JNBA, DA20]. 45-60 grados sobre la horizontal son
  ~30-45 grados de la vertical. Biomecanica: brazo a 56.5 grados de la horizontal en eficaces
  (~33 de la vertical) [C21a]; codo a ~160 grados en la liberacion [C23]. Acuerdo: alto.
- **SPL**: mediana 34 grados; tiradores 30 a 59 (P0004 termina con el brazo muy alto, 59);
  entre tiros 2. **Es el chequeo donde canon, biomecanica y SPL coinciden en el numero.**
- **Decidir**: confirmar 30-45 grados del eje como objetivo, y si tambien se exige el codo
  extendido (otro numero).

### 4.9 Mano firme (f) - perfil, del inicio concentrico al latigazo, peso normal

- **Mide**: variacion del angulo dorsal (contrapalma contra antebrazo) antes del latigazo.
- **Tecnica ensenada**: muneca cargada atras debajo de la pelota, pelota en las yemas "como
  un mozo con una bandeja" [JNBA, CC]; inclinar atras "hasta que se forme una arruga entre
  muneca y antebrazo" [W12] (extension moderada, no maxima); la muneca no se abre antes del
  final y cae en latigazo [JNBA, CC]. El "cerca de 90 grados" del glosario no aparece en
  ninguna fuente verificada. Biomecanica: no hay norma; los expertos son mas consistentes
  en codo y muneca entre tiros [B03], los fallos muestran mas variabilidad justo antes de
  soltar [MU10]: apoya "firme = estable", no un valor. Acuerdo: medio, sin numero.
- **SPL**: **no sirve**. Su pose casi no registra la extension de muneca (mano en linea con
  el antebrazo; desvio mediano de 18 grados), cuando en un tiro real la muneca se carga
  mucho. Este chequeo depende del modelo de mano sobre video propio.
- **Decidir**: valor del angulo dorsal en la carga (si se fija uno) y cuanto puede variar
  antes del latigazo.

### 4.10 Pierde fuerza (g) - perfil, inicio concentrico, peso leve

- **Mide**: angulo minimo de rodilla.
- **Tecnica ensenada**: flexionar las rodillas da potencia [W12]; "un poco flexionadas"
  [JNBA]; rodillas y caderas [H13 no verificado]. Biomecanica contradictoria: mas flexion
  en eficaces (101 contra 114 grados [C21a]; 108.5 contra 118 [C21b]), sin diferencia [C23],
  y menos flexion en tiros convertidos de novatos [A16]; 5 jugadores evaluados contra las
  reglas de Hopla con ~99 grados [IR21]. Sin valor en coaching.
- **SPL**: mediana 122 grados; tiradores 116 a 158 (P0002 casi no flexiona, 158); entre
  tiros 2.6.
- **Decidir**: valor minimo de flexion (por ejemplo cerca de 100-120, segun criterio) y si
  se corrige tambien el exceso.

### 4.11 Pelota sale derecha (i) - atras, seguimiento, peso fundamental

- **Mide**: inclinacion de la trayectoria de la pelota en la imagen de atras justo despues
  de la liberacion. Variante con aro (si se habilita): posicion lateral de la pelota al
  cruzar la profundidad del aro, en radios de aro.
- **Tecnica ensenada**: pie, codo, pelota y aro en linea; plano de tiro alineado con el aro
  [W12, K93, JNBA]. Biomecanica: la variabilidad del eje de giro predice el error lateral
  [SL22]. Valor: 0 (sin desvio). Que quede corta o larga no es tecnica. Acuerdo: alto.
- **SPL**: mediana 1 grado; tiradores -2 a 8; entre tiros 3.3. Como control de medicion,
  la inclinacion sigue el punto de llegada lateral al aro (Spearman 0.35; con la variante
  de aro 0.50).
- **Decidir**: margen en grados.

### 4.12 Arco (h) - perfil, vuelo, peso extra

- **Mide**: altura del apice de la parabola sobre la liberacion, en largos nariz-tobillo.
- **Tecnica ensenada**: brazo y pelota hacia el aro a 45-60 grados [W12]; angulo de salida
  adecuado [K93]. Optimo teorico de salida ~52 grados [TS08] o ~60 [HR97]; tiradores reales
  ~51-52 [C23]. El canon habla de **angulo de salida**, no de altura del apice: ninguna fuente
  da norma en la unidad del chequeo.
- **SPL**: apice mediana 1.11 largos nariz-tobillo (12.8 pies de altura); angulo de salida
  mediana 53 grados (tiradores 38 a 59; entre tiros 3). El apice sigue al angulo de entrada
  al aro (Spearman 0.54).
- **Decidir**: cambiar el chequeo a angulo de salida (45-60 o alrededor de 52) o traducir
  ese angulo a altura de apice.

### 4.13 Condicionales de la mano

Dependen de que el modelo de mano funcione a la distancia de las camaras. SPL tiene los
dedos solo en la sesion de 2025 y no se uso como referencia (la misma pose que falla en la
muneca puede fallar en los dedos).

- **Dedo medio sobre el diametro (j)**: el canon pide mano centrada detras de la pelota y de
  frente al aro [W12], pero **no coincide en el dedo**: indice al centro [W12] o medio como
  ultimo contacto [JNBA]. El glosario adopta el medio. Decidir indice o medio. SPL:
  desplazamiento lateral del dedo medio respecto del centro de la pelota, mediana 0.25
  radios de pelota.
- **Mano guia (k)**: al costado o levemente debajo, solo equilibra, no empuja, dedos arriba
  [W12, JNBA, CC, DA20]. No coinciden en cuando se separa: en la liberacion [W12] o justo
  antes [CC]. Decidir eso y que se mide (el chequeo hoy mide la orientacion de la mano guia
  vista desde atras). SPL: bimodal, dos tiradores cerca de 10 grados de la vertical y tres
  entre 36 y 42.
- **Dedos separados (l)**: "comodamente separados", pulgar relajado, pelota en las yemas y no
  en la palma [W12, JNBA, CC]. Solo cualitativo. SPL: angulo indice-menique mediana 10
  grados (en 3D).

## 5. Decisiones abiertas, en orden sugerido

1. **Llegada coordinada**: piernas extendidas antes de abrir el codo (glosario) o piernas
   que terminan mientras el brazo extiende (canon y SPL). Cambia la definicion de inicio de
   lanzamiento en el glosario.
2. **Brazo a 90**: angulo de hombro (actual) o de codo (lo ensenado), o los dos.
3. **Antebrazo alineado**: instante y referencia (eje o vertical); explicar los -27 de SPL.
4. **Arco**: angulo de salida en vez de altura del apice.
5. **Tronco quebrado**: medir en el inicio de lanzamiento en vez de toda la ventana.
6. **Codo cerca del cuerpo**: adentro estricto o tolerancia si la mano esta alineada.
7. **Mano**: dedo al centro (indice o medio); cuando se separa la mano guia.
8. **Ampliar el catalogo** con lo ensenado que no se mide (seccion 7).
9. Con eso, **valor objetivo y margen** de cada chequeo.

## 6. Que aporta SPL al margen y sus limites

SPL Open Data (MLSE Sport Performance Lab, licencia CC BY-NC-SA 4.0): 583 tiros libres de 5
tiradores no profesionales, esqueleto 3D de 69 puntos y pelota por cuadro, sin video.
Sesion 2024: 1 tirador, 30 fps, sin dedos, pelota que se pierde antes del aro. Sesion
2025: 5 tiradores, 60 fps, completa. Detalle en `docs/spl/README.md`.

- Todos los chequeos se pueden calcular desde perfil y atras con puntos ideales, salvo mano
  firme. Codo cerca del cuerpo necesita una marca de no evaluable.
- **Variacion entre tiros de un mismo tirador** (rango intercuartil tipico): codo cerca del
  cuerpo 3.5 grados; antebrazo alineado 2.5; brazo a 90 7; cuerpo inclinado 0.8; tronco
  quebrado 2.5-3; brazo final 2; pierde fuerza 2.6; pelota sale derecha 3.3; angulo de
  salida 3.2; arranque coordinado 200 ms; llegada coordinada 33 ms. Es el piso del margen:
  un margen mas chico marcaria como error lo que cambia de un tiro a otro.
- El ruido del esqueleto real sobre video va a ser mayor (SPL no tiene ruido 2D ni
  oclusiones); eso se mide en "Evaluar si la pose del cuerpo mide cada chequeo".
- La distancia de la camara (3 a 7.6 m) casi no cambia los numeros (menos de 1.4 grados).
- Los 5 tiradores no son referencia de tecnica: nadie los califico y sus medianas difieren
  mucho entre si (por ejemplo brazo a 90 de 68 a 122). Son el control, no la vara.

## 7. Lo que se ensena y el catalogo no mira

| Aspecto | Que se ensena | Camara posible |
|---|---|---|
| Ancho y orientacion de pies | Pies al ancho de hombros, puntas al aro | Atras |
| Pie adelantado | Pie del brazo de tiro levemente adelante, no mas de 5 pulgadas (~13 cm) [JNBA] | Perfil |
| Cuadrado al aro, sin rotacion | Cuerpo de frente al aro, sin girar al tirar | Atras |
| Sin salto | El tiro libre se ensena sin salto | Perfil |
| Pelota en el armado | Delante y arriba del hombro de tiro; por encima de los ojos | Perfil y atras |
| Liberacion en el punto mas alto | Soltar en la maxima altura (se saco del catalogo por falta de talla; se podria medir contra la cabeza) | Perfil |
| Mano de frente al aro | Mano detras de la pelota, de frente al aro, al empezar y al terminar | Atras |
| Efecto hacia atras | La pelota sale con giro hacia atras | No observable con pose |
| Muneca en el seguimiento | Latigazo hacia abajo, "cuello de cisne", dedos al aro | Perfil (mano) |
| Seguimiento sostenido | Mantener el brazo arriba hasta que la pelota llega | Perfil (duracion) |
| Mirada fija | Ojos en el aro antes y durante el tiro (unico con fuerte respaldo con referato) | No observable |
| Rutina previa | Rutina corta y constante | Fuera del gesto |

Candidatos a chequeo nuevo, por respaldo y facilidad: liberacion en el punto mas alto,
pies al aro y pie adelantado, seguimiento sostenido, sin salto.

## 8. Fuentes

Coaching (que se ensena):

- [W12] Wissel, *Basketball: Steps to Success*, 3a ed., Human Kinetics.
- [JNBA] Material oficial Jr. NBA de tiro para formativas.
- [CC] Coach's Clipboard (guia de tiro para entrenadores; cita a Nordland).
- [K93] Knudson, articulo de biomecanica del tiro para entrenadores (1993; seis puntos).
- [DA20] Diaz-Aroca y Arias-Estero 2020, con referato: instrumento de observacion de 17
  criterios que resume ASEP, Del Rio, Krause y Nelson, y Montero.
- [H13] Hopla y [BB] Breakthrough Basketball: no verificados (no se pudo descargar).

Biomecanica con referato: [C21a], [C21b], [C23] (Cabarkapa y colaboradores), [T24], [B03],
[MU10], [A16], [IR21], [OH06], [SL22], [CS25], [TS08], [HR97], [V96] (Vickers, mirada).
Referencias completas en `docs/research/tecnica-objetivo-tiro-libre.md`.

No se encontro en fuente primaria el manual de FIBA, la guia de USA Basketball ni el
origen del metodo BEEF.

## 9. Archivos para leer

- `docs/research/tecnica-objetivo-tiro-libre.md`: la investigacion completa, con citas por
  chequeo y la tabla de acuerdo.
- `docs/research/biomecanica-tiro-libre.md`: investigacion previa de variables y errores.
- `docs/spl/README.md`: cobertura de SPL, distribuciones y medianas por tirador.
- `docs/spl/chequeos_por_tiro.csv`: valores por tiro (columnas con las letras de los
  chequeos).
- `GLOSSARY.md`: vocabulario (tecnica objetivo, chequeo, eventos, fases, angulo dorsal,
  latigazo).
- Catalogo de correcciones v1: resolucion en
  [el ticket del catalogo](https://github.com/lucafassio/TPF-CV/issues/9#issuecomment-6583376671)
  y su actualizacion posterior en el mismo ticket.
- Para ver los tiros de SPL como los verian nuestras camaras:
  `python scripts/spl_animar.py` (requiere bajar SPL, ver `docs/spl/README.md`).
