# Biomecanica del tiro libre: fases, variables y errores comunes

Investigacion para el ticket "Biomecanica del tiro libre: fases, variables y errores
comunes" (hijo del mapa del corrector de tiro estatico).

**Pregunta.** Que dice la literatura con referato sobre la tecnica del tiro libre: fases
del gesto y como se delimitan (incluida la liberacion), variables cinematicas medibles
desde video, rangos de referencia, errores tipicos y diferencias entre tiradores expertos
y novatos. Que variables son observables desde una camara de perfil y una desde atras.

**Alcance de las fuentes.** Solo se usan articulos de revistas con referato o actas de
congreso (ISBS). Los preprints solo de arXiv se marcan como tales y no sostienen ninguna
afirmacion. Cada afirmacion lleva su referencia entre corchetes; la lista completa esta al
final. Donde un dato se leyo solo del resumen (no del texto completo) se aclara.

---

## Respuesta

1. **No hay un esquema de fases estandar y especifico del tiro libre.** Los estudios de
   tiro libre miden variables en **instantes** definidos por eventos, no en intervalos:
   el "inicio de la fase concentrica" (punto mas bajo / fin de la carga, al terminar la
   fase preparatoria) y la **liberacion**, definida como el instante en que la pelota deja
   la mano [C21a, C21b, C23]. El esquema de cinco fases mas citado (preparacion, elevacion
   de la pelota, estabilidad, liberacion, inercia/seguimiento) viene de la revision sobre
   el *jump shot* [O15] y no esta validado para el tiro libre.
2. **Variables con respaldo empirico** (todas medibles desde video): angulo de rodilla y
   cadera en la carga, angulo de codo y altura del codo al inicio del empuje, angulo del
   antebrazo respecto de la vertical (desvio lateral del codo), altura de liberacion
   relativa a la talla, inclinacion del tronco en la liberacion, velocidades angulares de
   rodilla y centro de masa, y secuencia temporal rodilla -> pelvis -> codo [C21a, C21b,
   C23, T24]. Variables de trayectoria (angulo, velocidad y efecto de la pelota) tienen
   respaldo **teorico** fuerte [HR97, TS08, OH06] pero discriminan poco entre tiradores
   reales [C23; Hudson 1985 segun C21b].
3. **Rangos de referencia: solo medias de grupo, no normas.** Ejemplos: angulo de pelota
   en la liberacion ~51-52 grados en tiradores reales [C23] y ~52 grados como optimo
   simulado [TS08] (60 grados en otro modelo [HR97]); altura de liberacion ~1.17 veces la
   talla en tiradores eficaces vs 1.12 en no eficaces [C23]; antebrazo ~8 grados de la
   vertical en eficaces vs ~20 grados en no eficaces [C21b]. Las muestras son chicas
   (13 a 34 hombres recreativos) y los grupos se definen por porcentaje de enceste
   (>=70%), no por tecnica.
4. **Errores tipicos con mejor evidencia:** codo abierto lateralmente (antebrazo no
   vertical) [C21b]; liberacion baja, empujando desde el pecho [C21a, C23, TS08];
   tronco inclinado hacia adelante en la liberacion [C23]; tren inferior apurado (picos
   de velocidad de rodilla y centro de masa mas altos) [C23]; mala secuencia temporal
   [T24]. La flexion de rodilla en la carga tiene evidencia **contradictoria** (mas flexion
   en eficaces [C21a, C21b]; sin diferencia [C23]; menos flexion en tiros convertidos de
   novatos [A16]).
5. **Expertos vs novatos:** la diferencia mas robusta no es un angulo ideal sino la
   **consistencia y la coordinacion**: los expertos son mas consistentes en codo y
   muneca y compensan entre ambos cerca de la liberacion [B03, MU10]; tienen menor
   variabilidad de velocidad de liberacion [S21]; y cada tirador tiene un patron
   individual reconocible [S12].
6. **Observabilidad por camara.** El **perfil** (plano sagital) concentra casi todas las
   variables: rodilla, cadera, tobillo, codo, hombro, altura de codo y de liberacion,
   inclinacion del tronco, secuencia temporal y seguimiento de la muneca [C21a usa una
   sola camara sagital a 30 fps]. La camara **de atras** es la unica que ve la
   **alineacion lateral**: angulo del antebrazo respecto de la vertical, plano de tiro y
   desvio lateral de la pelota [C21b, Te23, OH06]. Backspin, velocidad de liberacion y
   variabilidad de coordinacion en los ultimos ~10 ms no son observables con pose a
   30 fps.

---

## 1. Fases del gesto y delimitacion

### 1.1 Lo que usa la literatura de tiro libre

- Los estudios de Cabarkapa y colaboradores (video sagital, sensores inerciales y
  captura sin marcadores) no dividen el gesto en intervalos; miden en dos instantes:
  - **Inicio de la fase concentrica**: fin de la fase preparatoria, cuando termina el
    descenso y empieza el empuje. Ahi miden angulos de rodilla, cadera, tobillo, codo,
    hombro y altura de codo [C21a]. En [C23] la fase preparatoria se define como "an
    initial concentric movement during the shooting motion".
  - **Liberacion**: "the time point at which the ball left the shooter's hand" [C23].
    Ahi miden angulo y altura de liberacion, inclinacion del tronco, angulos de rodilla,
    cadera y codo [C21a, C23].
- [C21b] mide angulo de rodilla como el **maximo** angulo interno durante la fase
  preparatoria, altura de codo "immediately prior to the free throw initiation", angulo
  de codo y de antebrazo al inicio del tiro, y angulo de hombro en la liberacion.
- [MU10] analiza ventanas temporales relativas a la liberacion: las diferencias entre
  tiros fallados y limpios aparecen en el ultimo centesimo de segundo antes de soltar.
- [OG19] usa la duracion de la rutina previa al tiro, el angulo minimo al llevar la
  pelota atras, el desplazamiento angular durante el "forward swing" y valores en la
  liberacion (solo se leyo el resumen; los limites exactos estan en el texto completo).

### 1.2 Esquemas de fases propuestos (no especificos del tiro libre)

- **Revision del jump shot** [O15]: organiza el gesto en preparacion, elevacion de la
  pelota, estabilidad, liberacion e inercia (seguimiento). La revision cubre tiro libre y
  jump shot pero las fases son del jump shot. *Nota:* el texto completo no se pudo leer
  (acceso cerrado); los nombres de fases se tomaron de resumenes secundarios y no se
  verificaron en el original. En el tiro libre no hay fase de
  salto, por lo que la fase de "estabilidad" (brazo casi quieto antes de soltar) es la
  parte trasladable.
- **Fases por eventos** (jump shot, actas de congreso) [Bz15]: cinco fases, cada una con
  un evento de inicio y fin observable en video a 60 Hz (primer contacto con la pelota,
  inicio de la subida de la pelota, inicio de la extension de piernas, inicio de la
  extension de codo, fin de la flexion de muneca, fin de la amortiguacion). Sirve como
  plantilla metodologica: cada limite es un evento cinematico, no una impresion visual.

### 1.3 Propuesta de delimitacion trasladable al proyecto (sintesis propia)

| Fase del plan (provisional) | Evento de inicio | Evento de fin | Respaldo |
|---|---|---|---|
| Preparacion | Tirador quieto con la pelota | Inicio del descenso (flexion de rodilla) | Rutina previa medida en [OG19] |
| Elevacion y armado (carga) | Inicio del descenso | Maxima flexion de rodilla / punto mas bajo de la pelota = inicio concentrico | [C21a, C21b, C23] |
| Lanzamiento | Inicio concentrico | Liberacion | [C23, T24] |
| Liberacion (instante) | Ultimo cuadro con contacto mano-pelota | - | [C23] |
| Seguimiento | Liberacion | Fin de la flexion de muneca / el brazo empieza a bajar | [Bz15], [O15] (inercia) |

La duracion total del tiro libre es del orden de un segundo [Brancazio 1981 segun C21b].

---

## 2. Variables cinematicas y rangos de referencia

### 2.1 Variables de trayectoria (modelos fisicos)

| Variable | Valor de referencia | Fuente | Observacion |
|---|---|---|---|
| Angulo de liberacion de la pelota | ~52 grados (debajo de 52 aumenta el error) | [TS08] simulacion 3D | Supone liberacion a 2.134 m y tirador de 70% |
| Angulo de liberacion | ~60 grados, ~7.3 m/s | [HR97] modelo 2D | Distintos supuestos explican la diferencia con [TS08] |
| Efecto (backspin) | Hasta ~3 Hz; mas efecto, mas captura | [TS08, OH06, HR97] | No observable con pose |
| Altura de liberacion | Lo mas alta posible sin perder consistencia | [TS08] | Medible de perfil |
| Desvio lateral | Variable del modelo de captura | [OH06, TS08] | Medible desde atras |
| Punto de apunte | Hacia la parte de atras del aro | [TS08, HR97] | Requiere aro |

### 2.2 Variables corporales con datos empiricos

Medias (DE) de los estudios con datos tabulados. "Eficaces" = >=70% de enceste.

**[C21a] video sagital 30 fps, 13 hombres recreativos, inicio concentrico salvo
indicacion:**

| Variable | Eficaces | No eficaces | Diferencia |
|---|---|---|---|
| Angulo interno de rodilla (grados) | 101.1 (8.1) | 114.3 (5.9) | Si |
| Flexion interna de cadera (grados) | 126.5 (14.1) | 135.6 (6.0) | Si |
| Flexion relativa de tobillo (grados) | 52.6 (3.9) | 58.9 (5.2) | Si |
| Angulo interno de codo (grados) | 60.8 (7.5) | 61.1 (16.8) | No |
| Angulo relativo de hombro (grados) | 92.3 (19.8) | 92.6 (9.9) | No |
| Altura de codo / talla | 0.68 (0.11) | 0.72 (0.05) | Si |
| "Angulo de liberacion" del brazo (grados, en la liberacion) | 56.5 (6.3) | 58.6 (3.1) | Si |
| Altura de muneca en liberacion / talla | 1.15 (0.04) | 1.13 (0.03) | Si |

Ojo: en [C21a] el "angulo de liberacion" es el del brazo extendido respecto de la
horizontal, no el de la pelota. Entre tiros convertidos y fallados de los eficaces no
hubo diferencias [C21a].

**[C21b] sensores inerciales 3D a 60 Hz, 17 hombres recreativos:**

| Variable | Eficaces | No eficaces | Diferencia |
|---|---|---|---|
| Angulo de rodilla (maximo en preparacion, grados) | 108.5 (9.8) | 117.9 (16.3) | Si |
| Altura de codo (cm) | 147.6 (9.3) | 153.4 (16.5) | Si |
| Angulo de codo (grados) | 71.9 (5.6) | 80.5 (6.3) | Si |
| Angulo del antebrazo con la vertical (grados) | 7.9 (7.2) | 19.8 (17.6) | Si |
| Angulo de hombro en la liberacion (grados) | 123.4 (15.3) | 124.4 (14.2) | No |

El angulo de codo y el del antebrazo fueron los de mayor peso discriminante. Dentro de
los eficaces, **el angulo del antebrazo fue la unica variable que separo convertidos
(7.2 grados) de fallados (10.7 grados)** [C21b].

**[C23] captura sin marcadores, 9 camaras a 120 Hz, 34 hombres recreativos:**

| Variable | Eficaces | No eficaces | Diferencia |
|---|---|---|---|
| Angulo de pelota en la liberacion (grados) | 51.4 (3.2) | 52.1 (5.4) | No |
| Altura de liberacion / talla | 1.17 (0.05) | 1.12 (0.07) | Si |
| Inclinacion del tronco en la liberacion (grados) | -1.11 (3.49) | 1.87 (3.28) | Si |
| Rodilla en preparacion (grados) | 113.3 (9.1) | 107.3 (14.9) | No |
| Codo en preparacion / liberacion (grados) | 85.1 / 159.6 | 78.0 / 159.8 | No |
| Antebrazo en preparacion (grados) | 35.3 (8.3) | 35.2 (6.9) | No |
| Pico de velocidad angular de rodilla (grados/s) | 212.9 (47.6) | 269.4 (60.6) | Si |
| Pico de velocidad angular de codo (grados/s) | 899.0 (110.1) | 975.2 (131.9) | No (p=0.075) |
| Pico de velocidad del centro de masa (m/s) | 0.87 (0.17) | 1.07 (0.23) | Si |

Los autores advierten que exagerar la altura de liberacion puede ser contraproducente
dentro de los eficaces [C23]. El articulo tiene inconsistencias internas entre texto y
tablas en la comparacion convertidos/fallados; se reporta tal como aparece.

**Otras variables con respaldo:**

- Secuencia temporal: los eficaces muestran mas tiempo entre los picos de velocidad
  angular de rodilla, pelvis y codo y menos trabajo articular del miembro superior
  [T24] (actas ISBS; solo resumen).
- Plano de tiro, rotacion del tronco, angulo de entrada y momento de extension del codo
  contribuyen a la precision [Te23] (actas ISBS; solo resumen, sin definiciones).
- Rutina previa mas corta y menos variable, desplazamiento angular del hombro durante el
  empuje y velocidad angular de rodilla en la liberacion se asocian a mayor precision en
  jugadoras universitarias [OG19] (solo resumen).
- La velocidad de liberacion de los fallos queda mas por debajo de la velocidad optima
  que la de los tiros limpios (-0.12 vs -0.02 m/s) [MU10].

---

## 3. Errores tipicos

Ordenados por fuerza de evidencia. Ninguno tiene un umbral validado.

| Error | Evidencia | Direccion | Camara |
|---|---|---|---|
| Codo abierto / antebrazo no vertical (desvio lateral) | Discrimina eficaces y tambien convertidos vs fallados [C21b]; no replicado en [C23] con otra definicion e instante | Antebrazo lejos de la vertical = peor | Atras |
| Liberacion baja / empujar desde el pecho | [C21a, C23]; modelo [TS08]; novatos empujan desde el pecho (Nakai et al. 2018 segun C21a) | Mas alta = mejor, sin exagerar [C23] | Perfil |
| Tronco inclinado hacia adelante al soltar | [C23] | Inclinacion adelante = peor | Perfil |
| Tren inferior apurado | Picos de velocidad de rodilla y centro de masa mas altos en no eficaces [C23] | Mas suave = mejor | Perfil |
| Mala secuencia (todo a la vez) | [T24], [Te23] | Picos escalonados = mejor | Perfil |
| Codo alto / poca carga de piernas | [C21a, C21b] a favor; [C23] sin diferencia; [A16] opuesto en novatos | **Contradictoria** | Perfil |
| Arco plano | Teoria [TS08, HR97]; sin diferencia empirica entre grupos [C23; Hudson 1985 segun C21b] | Debajo de ~52 grados mas error (teorico) | Perfil + pelota |
| Inconsistencia entre tiros | [B03, S21, OG19, MU10] | Menos variabilidad = mejor | Ambas |

---

## 4. Expertos vs novatos

- **Variabilidad compensatoria.** En seis jugadoras de distinto nivel, la variabilidad
  de la trayectoria no bajo con la pericia como se esperaba; los mas habiles fueron mas
  consistentes en codo y muneca entre intentos, y codo y muneca parecen compensarse
  hacia el final del gesto para ajustar la liberacion [B03].
- **Acople codo-muneca.** En universitarios, los fallos muestran mas variabilidad de
  coordinacion codo-muneca justo antes de soltar; los autores proponen que ese acople
  determina el exito en jugadores con experiencia [MU10].
- **Variabilidad de liberacion.** La desviacion estandar intra-individual de la velocidad
  de liberacion correlaciona fuertemente con el rendimiento (r = -0.96 en triples) [S21].
- **Patrones individuales.** Una red neuronal sobre angulos y velocidades articulares
  mostro que el patron de tiro libre depende tanto del tirador como del nivel; cada
  tirador tiene una organizacion de movimiento propia y estable [S12].
- **Novatos.** En estudiantes aprendiendo, el angulo de rodilla fue la unica variable que
  separo convertidos de fallados (mayor angulo = menos flexion en convertidos) [A16],
  en direccion opuesta a [C21a, C21b]. Los no eficaces liberan mas bajo e inclinan mas
  el tronco [C23].
- **Fatiga.** En universitarios de buen nivel la fatiga no cambio los angulos de codo,
  tronco, rodilla y tobillo ni separo convertidos de fallados [U10].

---

## 5. Observabilidad por camara

| Variable | Perfil (sagital) | Atras (frontal) | Requisito extra |
|---|---|---|---|
| Angulos de rodilla, cadera, tobillo | Si [C21a] | Pobre (escorzo) | - |
| Angulo y altura de codo | Si [C21a] | Altura parcial | - |
| Angulo de hombro | Si [C21a] | No | - |
| Altura de liberacion relativa | Si [C21a] | Si (vertical) | Talla del tirador o escala |
| Inclinacion del tronco | Si [C23] | No | - |
| Antebrazo respecto de la vertical (codo lateral) | No | Si [C21b] | Mano visible sobre la pelota |
| Plano de tiro / alineacion pie-codo-pelota-aro | No | Si [Te23, OH06] | Aro en cuadro ayuda |
| Rotacion del tronco | Parcial | Parcial [Te23] | Pose 3D |
| Secuencia y velocidades angulares | Si [C23, T24] | Parcial | >= 60 fps |
| Angulo de pelota en la liberacion | Si | No | Seguimiento de pelota |
| Seguimiento (flexion de muneca, brazo extendido) | Si | Parcial | Mano con resolucion suficiente |
| Velocidad de liberacion | Con escala | No | Calibracion metrica |
| Backspin | No | No | Pelota con marcas o alta frecuencia |
| Variabilidad codo-muneca pre-liberacion | No a 30 fps | No | >~100 Hz [MU10] |

**Frecuencia de cuadros (calculo propio).** Con picos de velocidad del codo de
~900-975 grados/s [C23], a 30 fps el codo recorre ~30 grados entre cuadros; a 60 fps
~15 grados; a 120 fps ~8 grados. A 30 fps la liberacion tiene una incertidumbre de un
cuadro (~33 ms) y los valores "en la liberacion" pueden variar decenas de grados. [C21a]
midio a 30 fps, pero sus variables principales estan en el inicio concentrico, donde el
movimiento es lento.

**Perspectiva.** Los angulos 2D de perfil solo valen si el plano del gesto es
perpendicular al eje de la camara; un tirador rotado en el plano transversal sesga los
angulos (limitacion general del analisis 2D, ver uso de 3D en [C21b, C23]).

---

## 6. Fuentes descartadas o marcadas

- Barzykina, "The physics of an optimal basketball free throw", arXiv 1702.07234 (2017):
  **preprint solo arXiv**, proyecto escolar, sin publicacion con referato encontrada. No
  se usa.
- "Ball path curvature and in-game free throw shooting proficiency in the NBA", arXiv
  2506.13779 (2025): **preprint solo arXiv**, no se verifico publicacion. No se usa.
- Karlik y Hawamdah (2024), J. Physical Education and Sport: clasificacion de
  convertidos/fallados con ML (98% de exactitud) sin metodo de captura descripto en el
  resumen; no se usa como evidencia de tecnica.
- Knudson (1993), JOPERD: puntos de ensenanza del jump shot (alineacion del plano de
  tiro, liberacion alta, angulo, coordinacion, backspin); revista profesional, solo se
  pudo leer via cita secundaria (Penner 2021, Frontiers in Psychology). Util como guia
  de coaching, no como evidencia.

---

## Implicancias para el mapa

**Definicion de fases.**

- Definir las fases por **eventos cinematicos** detectables con pose + pelota, no por
  juicio visual: inicio del descenso, maxima flexion de rodilla / punto mas bajo de la
  pelota (inicio concentrico), liberacion (ultimo cuadro de contacto mano-pelota), fin
  del seguimiento. Las cuatro fases provisionales del plan encajan con esto
  (ver tabla 1.3).
- Las mediciones de la literatura viven en **dos instantes** (inicio concentrico y
  liberacion). Conviene que la evaluacion de fases priorice el error temporal de esos
  eventos sobre el F1 por intervalo.
- La liberacion es el evento mas rapido: pedir **>= 60 fps** (ideal 120) en la captura,
  y tratarla como intervalo incierto a 30 fps. Esto refuerza el rol de la pelota como
  senal auxiliar.

**Catalogo de correcciones.**

- Hay respaldo con referato para un catalogo **corto**: (1) codo/antebrazo desalineado
  lateralmente (atras), (2) liberacion baja (perfil), (3) tronco inclinado al soltar
  (perfil), (4) tren inferior apurado / mala secuencia (perfil). La carga de piernas y
  el arco son **descriptivos**, no correcciones, por evidencia contradictoria o solo
  teorica.
- **No hay umbrales validados.** Los numeros son medias de grupos chicos de hombres
  recreativos. Usarlos como bandas orientativas y validarlos con el integrante con
  experiencia en basquet; no como reglas duras.
- **Tension con el glosario.** La literatura define "buena tecnica" por porcentaje de
  enceste del tirador (>=70%); dentro de los eficaces casi nada separa convertidos de
  fallados [C21a, C23]. Esto apoya no usar el resultado de un tiro como etiqueta, pero
  muestra que los rangos de referencia disponibles derivan de grupos definidos por
  resultado agregado. Hay que decidir explicitamente si eso se acepta como referencia.
- La evidencia mas robusta sobre pericia es **consistencia entre tiros** y patrones
  individuales [B03, S12, S21]: una correccion por desvio respecto del propio patron
  del tirador (varios tiros) esta mejor respaldada que una por desvio respecto de un
  "tiro ideal" unico. Esto toca la pregunta abierta de variaciones de estilo legitimas.

**Camaras.** Perfil es imprescindible (la mayoria de las variables). Atras es necesaria
para la unica variable que separo convertidos de fallados en eficaces (antebrazo) y para
el plano de tiro. Con una sola camara, el catalogo pierde la alineacion lateral.
Tiradores zurdos: espejar la vista de perfil (lado del brazo de tiro hacia la camara).

---

## Referencias

- **[A16]** Ammar A, Chtourou H, Abdelkarim O, Parish A, Hoekelmann A. Free throw shot in
  basketball: kinematic analysis of scored and missed shots during the learning process.
  *Sport Sciences for Health* 12(1):27-33, 2016. doi:10.1007/s11332-015-0250-0. (Leido:
  resumen.)
- **[B03]** Button C, MacLeod M, Sanders R, Coleman S. Examining movement variability in
  the basketball free-throw action at different skill levels. *Research Quarterly for
  Exercise and Sport* 74(3):257-269, 2003. doi:10.1080/02701367.2003.10609090. PMID
  14510290. (Leido: resumen y registros bibliograficos.)
- **[Bz15]** Bazanov B, Rannama I, Sirel K. Optimization of a jump shot rhythm at the
  junior level of basketball performance. *Journal of Human Sport and Exercise*
  10(Proc1):S176-S180, 2015. doi:10.14198/jhse.2015.10.Proc1.03. (Actas de congreso; jump
  shot; leido completo.)
- **[C21a]** Cabarkapa D, Fry AC, Poggio JP, Deane MA. Kinematic differences between
  proficient and non-proficient free throw shooters - video analysis. *Journal of
  Applied Sports Sciences* 1:12-21, 2021. doi:10.37393/JASS.2021.01.2. (Leido completo.)
- **[C21b]** Cabarkapa D, Fry AC, Carlson KM, Poggio JP, Deane MA. Key kinematic
  components for optimal basketball free throw shooting performance. *Central European
  Journal of Sport Sciences and Medicine* 36(4):5-15, 2021. doi:10.18276/cej.2021.4-01.
  (Leido completo.)
- **[C23]** Cabarkapa D, Cabarkapa DV, Miller JD, Templin TT, Frazer LL, Nicolella DP,
  Fry AC. Biomechanical characteristics of proficient free-throw shooters - markerless
  motion capture analysis. *Frontiers in Sports and Active Living* 5:1208915, 2023.
  doi:10.3389/fspor.2023.1208915. (Leido completo.)
- **[HR97]** Hamilton GR, Reinschmidt C. Optimal trajectory for the basketball free
  throw. *Journal of Sports Sciences* 15(5):491-504, 1997. doi:10.1080/026404197367137.
  PMID 9386207. (Leido: resumen.)
- **[MU10]** Mullineaux DR, Uhl TL. Coordination-variability and kinematics of misses
  versus swishes of basketball free throws. *Journal of Sports Sciences* 28(9):1017-1024,
  2010. doi:10.1080/02640414.2010.487872. PMID 20552519. (Leido: resumen.)
- **[O15]** Okazaki VHA, Rodacki ALF, Satern MN. A review on the basketball jump shot.
  *Sports Biomechanics* 14(2):190-205, 2015. doi:10.1080/14763141.2015.1052541. PMID
  26102462. (Acceso cerrado; leido: resumen y citas secundarias.)
- **[OG19]** Ogawa M, Hoshino S, Fujiwara M, Nakata H. Relationship between basketball
  free-throw accuracy and other performance variables among collegiate female players.
  *Journal of Physical Fitness and Sports Medicine* 8(3):127-136, 2019.
  doi:10.7600/jpfsm.8.127. (Leido: resumen.)
- **[OH06]** Okubo H, Hubbard M. Dynamics of the basketball shot with application to the
  free throw. *Journal of Sports Sciences* 24(12):1303-1314, 2006.
  doi:10.1080/02640410500520401. PMID 17101533. (Leido: resumen.)
- **[S12]** Schmidt A. Movement pattern recognition in basketball free-throw shooting.
  *Human Movement Science* 31(2):360-382, 2012. doi:10.1016/j.humov.2011.01.003. (Leido:
  resumen.)
- **[S21]** Slegers N, Lee D, Wong G. The relationship of intra-individual release
  variability with distance and shooting performance in basketball. *Journal of Sports
  Science and Medicine* 20(3):508-515, 2021. PMC8256521. (Leido: resumen.)
- **[T24]** Templin T, Cabarkapa D, Miller J, Cabarkapa D, Fry A, Eliason T, Frazer L,
  Medjaouri O, Saylor K, Nicolella D. Relationship between kinematic sequence
  characteristics, upper extremity joint work, and free-throw shooting accuracy. *ISBS
  Proceedings Archive* 42(1):93, 2024. https://commons.nmu.edu/isbs/vol42/iss1/93 (Actas;
  leido: resumen.)
- **[Te23]** Templin T, Cabarkapa D, Miller J, Cabarkapa D, Fry A, Eliason T, Frazer L,
  Medjaouri O, Chambers D, Saylor K, Nicolella D. Relationship between kinematic
  characteristics and free-throw shooting precision: markerless motion capture analysis.
  *ISBS Proceedings Archive* 41(1):105, 2023. https://commons.nmu.edu/isbs/vol41/iss1/105
  (Actas; leido: resumen.)
- **[TS08]** Tran CM, Silverberg LM. Optimal release conditions for the free throw in
  men's basketball. *Journal of Sports Sciences* 26(11):1147-1155, 2008.
  doi:10.1080/02640410802004948. PMID 18645735. (Leido: resumen.)
- **[U10]** Uygur M, Goktepe A, Ak E, Karabork H, Korkusuz F. The effect of fatigue on
  the kinematics of free throw shooting in basketball. *Journal of Human Kinetics*
  24:51-56, 2010. doi:10.2478/v10078-010-0019-0. (Leido: resumen.)

Citas secundarias (no leidas en origen, se mencionan solo via [C21a] o [C21b]): Hudson
JL (1985), *Research Quarterly for Exercise and Sport* 56(2):115-121; Brancazio PJ
(1981), *American Journal of Physics* 49(4):356-365; Nakai et al. (2018).
