# Datos publicos para medir los chequeos de tiro, ademas de SPL

**Pregunta.** Que datos publicos existen, ademas de SPL Open Data, para medir los chequeos
de la tecnica de tiro (angulos de codo, hombro, antebrazo y rodilla; tiempos de piernas y
brazo). Se buscaron: datasets abiertos de biomecanica de tiro de basquet (3D o 2D, con o
sin marcadores, tiro libre o tiro en suspension), proyectos tipo OpenBiomechanics
aplicados a basquet, datos suplementarios de papers con valores por tiro o por tirador, y
si SPL anuncio o publico mas sesiones. Ademas, si es viable y legal medir tiros libres de
profesionales en video publico (transmisiones, canales oficiales) con pose 2D.

**Contexto.** Hoy la unica referencia con datos por tiro es SPL Open Data (583 tiros
libres de 5 tiradores no profesionales, ver [datasets-tiro-estatico]). Sirve para el
margen (variacion entre tiros de un mismo tirador) y como control, no para fijar el valor
objetivo, que sale de [tecnica-objetivo-tiro-libre].

**Metodo.** Fuente primaria siempre que se pudo: arbol, commits y README de cada
repositorio por la API de GitHub; texto completo o XML del articulo para las
declaraciones de disponibilidad de datos; API de Wikimedia Commons para licencias y
resolucion de videos; texto vigente de los terminos de YouTube. Los trabajos que solo
estan en arXiv se marcan **[arXiv]**. No se descargo ningun dataset ni video. Consultas
hechas el 02/11/2026. Lo ya cubierto en [datasets-tiro-estatico] (BARD, MultiSports,
PoseShot, BALLER120, Ego-Exo4D, etc.) no se repite salvo que cambie algo.

Este documento no es asesoramiento legal; la seccion 5 resume terminos y normas para que
el equipo decida, idealmente con la catedra.

---

## Respuesta

1. **SPL sigue siendo el unico dataset abierto con biomecanica de tiro libre por tiro.**
   No aparecio ningun otro en GitHub, Zenodo, Figshare, Mendeley Data, OSF, *Scientific
   Data* ni *Data in Brief*. SPL no publico sesiones nuevas: el ultimo commit es del
   20/03/2026, el README sigue listando solo "Basketball / Free throw, 5 participantes,
   583 tiros, 2 sesiones" y la organizacion no tiene otro repositorio de datos [SPL-GH].
   Tampoco se encontro anuncio de una tercera sesion [SPL-LI].
2. **OpenBiomechanics de Driveline no tiene basquet.** Solo beisbol (lanzamiento y
   bateo) y "high performance"; el ultimo movimiento (09/2026) es del modulo de vision por
   computadora para beisbol [OBP]. Es el modelo que SPL dice imitar, pero no hay un
   equivalente de basquet fuera de SPL [SPL-GH].
3. **Los mejores datos "nuevos" no son publicos pero se pueden pedir.** Dos estudios con
   datos por tiro y declaracion de disponibilidad favorable:
   - **Cabarkapa et al. 2023** [C23]: 34 tiradores x 10 tiros libres, captura 3D sin
     marcadores (9 camaras, 120 Hz), separados en eficaces y no eficaces. Declaracion: los
     datos crudos "seran puestos a disposicion por los autores, sin reservas indebidas".
   - **Frontiers 2026** [F26]: 50 tiradores (25 atletas de competencia, 25 novatos) x 20
     tiros libres, **2D en el plano sagital** a 240 fps con digitalizacion manual. Es la
     misma geometria que la camara de perfil del proyecto. La declaracion dice que los
     datos estan en el articulo o el material suplementario, pero el articulo no lista
     ningun archivo suplementario: en la practica hay que pedirlos al autor.
   Pedir datos es un contacto externo: lo decide el equipo.
4. **Valores publicados por grupo (no por tiro) que sirven como referencia.** [F26] da
   medias por grupo y resultado: extension de codo 158 grados (atletas, tiro convertido)
   contra 145 (novatos, fallado); flexion de hombro 95 contra 86; flexion de rodilla 18
   contra 15 (seccion 2.2). Se suman a [C21a], [C21b] y [C23], ya usados en
   [tecnica-objetivo-tiro-libre].
5. **Otras fuentes abiertas sirven poco para los chequeos:** CMU Mocap tiene **un** tiro
   libre y **un** tiro en suspension con marcadores [CMU-KIT]; SkillMimic publico 3
   clips de tiro en formato de simulacion [SKM]; TrackID3x3 es seguimiento de jugadores
   en 3x3 con 10 puntos de pose en algunos cuadros [T3X3]; los datos de la NBA con pose
   (Hawk-Eye) existen pero solo bajo acuerdo de uso [CFS].
6. **Video publico de profesionales con pose 2D: tecnicamente debil y legalmente
   riesgoso.** Los terminos de YouTube prohiben descargar y acceder con medios
   automatizados salvo autorizacion, y solo permiten ver el contenido para uso personal
   no comercial [YT]. La ley argentina no tiene uso justo ni excepcion de mineria de
   datos; la cita con fines didacticos o cientificos esta acotada [L11723]. Ademas, el
   plano de transmision es elevado y oblicuo, con zoom y cortes, 720p y 25-60 fps; la
   pose 2D en competencia tuvo concordancia pobre aun con camaras calibradas a 200 Hz
   [ATH]. Hay **4 clips de tiro libre con licencia libre** en Wikimedia Commons (3 de
   jugadores profesionales) que se pueden usar como video de prueba [WC].

### Que aporta cada fuente a los chequeos

| Fuente | Tiros / tiradores | Nivel | Codo, hombro, antebrazo, rodilla | Tiempos piernas-brazo | Acceso |
|---|---|---|---|---|---|
| SPL Open Data [SPL-GH] | 583 / 5 | No profesionales | Si (3D por cuadro) | Si (30 y 60 fps) | Publico, CC BY-NC-SA 4.0 |
| Cabarkapa 2023 [C23] | 340 / 34 | Recreativos con experiencia | Si (3D, 120 Hz) | Si | A pedido ("sin reservas indebidas") |
| Frontiers 2026 [F26] | 1000 / 50 | Atletas regionales/nacionales y novatos | Si (2D sagital, 240 fps) | Parcial (eventos clave) | A pedido; solo medias publicadas |
| JFMK 2024 [JFMK] | 395 / 79 (libres) | Sub-18 de 1ra y 2da division | No (pelota con sensores) | Solo tiempo de liberacion | A pedido, cuando terminen los subestudios |
| CMU Mocap [CMU-KIT] | 1 libre + 1 en suspension / 1 | No informado | Si (marcadores, 120 Hz) | Si | Publico |
| SkillMimic BallPlay-M [SKM] | 3 clips de tiro / no informado | No informado | Indirecto (humanoide de simulacion) | Indirecto | Subconjunto publico; completo "proximamente" |
| NBA Hawk-Eye [CFS, BPC] | Decenas de miles / 72+ | NBA | Pose 3D existe, no se publica | No publicado | Acuerdo de uso con la liga |
| Commons [WC] | 4 clips | 3 profesionales, 1 secundario | Solo via pose 2D propia | Solo via pose 2D propia | Publico, CC BY / BY-SA |

---

## 1. Datasets abiertos

### 1.1 SPL Open Data: estado actual

- Repositorio `Sport-Performance-Lab/SPL-Open-Data`; contenido de la raiz: `basketball/`
  y nada mas; dentro, solo `freethrow/` [SPL-GH].
- Ultimos commits: 18-20/03/2026, todos sobre el README (tabla de sesiones, frecuencia de
  muestreo, aclaraciones sobre IDs de participantes y datos de la pelota). Ningun commit
  agrega datos despues de esa fecha [SPL-GH].
- La organizacion de GitHub tiene otros dos repositorios, ambos librerias de graficos
  (`mplbasketball`, `mplhockey`), sin datos [SPL-GH].
- El README general sigue diciendo "Last updated: March 2026" y conserva la frase
  "esperamos inspirar la publicacion futura de datos biomecanicos de otras
  organizaciones", sin anunciar sesiones nuevas [SPL-GH]. La ultima ampliacion
  difundida es la sesion de 458 tiros a 60 fps con dedos [SPL-LI].
- El desafio SPL x UTSPAN de la Universidad de Toronto uso datos de basquet de SPL desde
  su primera edicion (otono de 2024) [UTSPAN]; no se encontro que haya liberado datos
  adicionales al repositorio.
- Limites ya conocidos por el equipo (ver `docs/spl/`): la sesion 2024 no trae dedos ni
  cadera media, y la muneca no registra extension.

### 1.2 OpenBiomechanics (Driveline)

- Carpetas de datos: `baseball_hitting`, `baseball_pitching`, `high_performance`; mas
  `computer_vision` (calibracion, reconstruccion 4D, alineacion C3D-video) [OBP]. **No hay
  basquet.**
- Licencia de datos CC BY-NC-SA 4.0 con exclusion de personas vinculadas a
  organizaciones deportivas profesionales, igual que SPL [OBP].
- Valor para el TP: ninguno como dato; como referencia de herramientas (alineacion de
  video con captura 3D) si algun dia se triangula con dos camaras.

### 1.3 CMU Motion Capture Database

- Sujeto 124: `124_03` "Basketball Shoot", `124_04` "Basketball Free Throw", `124_05`
  "Basketball Jump Shot", `124_06` bandeja; C3D de Vicon a 120 Hz. Sujeto 86 (`86_14`):
  pique, tiro y dribling mezclados. Espejo publico en la base de movimiento de KIT
  [CMU-KIT].
- Un solo sujeto y un solo tiro por tipo: sirve para verificar que el calculo de
  angulos y tiempos de una implementacion de chequeos funcione sobre marcadores, no
  para margen ni para objetivo.

### 1.4 SkillMimic / BallPlay-M

- Captura optica con marcadores en jugador y pelota mas guantes inerciales para los
  dedos, ~35 minutos de interaccion con la pelota, 120 fps segun el paper (CVPR 2025)
  [SKM-P].
- Publico: solo un subconjunto en el repositorio (licencia Apache-2.0 del repositorio);
  las carpetas `shot_style1`, `shot_style2` y `shot_style3` tienen **un clip cada una**
  en `.pt` (formato del simulador, no articulaciones anatomicas). El dataset completo
  figura como pendiente desde 2024 y el repositorio no se actualiza desde 06/2025 [SKM].
- No es tiro libre ni dato biomecanico; descartable para los chequeos.

### 1.5 TrackID3x3

- Video de camara fija de 3x3 con cajas de los 6 jugadores en todos los cuadros y **10
  puntos de pose en algunos cuadros**; video en Google Drive, datos CC BY 4.0 [T3X3]. Un
  buscador menciona tiros libres dentro del protocolo, no verificado en el README.
- No alcanza para codo ni antebrazo (10 puntos, cuadros salteados). Descartable.

### 1.6 Datos de la NBA (Hawk-Eye)

- Desde 2023 la NBA registra pose 3D de jugadores y pelota con Hawk-Eye.
  **[arXiv]** [CFS] usa 101 679 tiros libres de las temporadas 2023-24 y 2024-25 (72
  jugadores en el analisis final), pero solo variables de pelota, con jugadores
  anonimizados "por el acuerdo de uso de datos". **[arXiv]** [BPC] usa seguimiento de
  pelota de la temporada 2023-24.
- No hay publicacion de la pose. Es la referencia profesional que mas serviria y no esta
  disponible.
- Laboratorios comerciales de tiro (ej. el que describe [ESPN], con 24 angulos
  articulares) tampoco publican datos.

### 1.7 Buscado sin resultado

- Zenodo, Figshare, Mendeley Data, OSF: ningun deposito de cinematica de tiro de basquet.
  Lo que aparece es de otros deportes o de exactitud de tiro sin cinematica.
- *Scientific Data*: hay datos de lanzamiento por encima del hombro [OZK] y de una
  evaluacion de movimiento de 183 atletas [MS183], ninguno de basquet.
- Hang-Time HAR [HTH]: IMU de muneca con clase de tiro; no da angulos articulares.
- Listado comunitario de datasets biomecanicos publicos: ninguno de basquet [BIODS].

---

## 2. Datos de papers con valores por tiro o por tirador

### 2.1 Disponibilidad

| Estudio | Diseno | Declaracion de datos | Estado |
|---|---|---|---|
| [C23] Cabarkapa et al., *Front. Sports Act. Living* 2023 | 34 tiradores, 10 libres c/u, 9 camaras sin marcadores (SwRI Enable), 120 Hz | "The raw data ... will be made available by the authors, without undue reservation" | Sin suplementario; pedir |
| [F26] *Front. Sports Act. Living* 2026 (Qilu Institute of Technology) | 50 tiradores, 20 libres c/u, 2 camaras sagitales a 6 m y 1.5 m de altura, 240 fps, digitalizacion manual (Dartfish) | "Included in the article/Supplementary Material" | No hay archivo suplementario listado; solo medias. Pedir |
| [JFMK] *J. Funct. Morphol. Kinesiol.* 2024 | 79 jugadores sub-18 de Grecia, 5 libres c/u, pelota con sensores (94Fifty) | "Upon reasonable request" cuando terminen los subestudios | No mide angulos |
| [SCSU] Tesis de maestria, St. Cloud State, 2024 | Angulos articulares de tiro libre en NCAA D-II (mejor contra peor tirador por equipo) | No verificada | No verificado |

Los articulos de Frontiers son CC BY: las medias y tablas se pueden citar y reutilizar con
atribucion.

### 2.2 Medias de [F26] (Tabla 2)

Medicion en el plano sagital, medias +- desvio por grupo y resultado.

| Variable | Atletas, convertido | Atletas, fallado | Novatos, convertido | Novatos, fallado |
|---|---|---|---|---|
| Extension de codo (grados) | 158.1 +- 3.1 | 152.3 +- 3.8 | 150.5 +- 4.0 | 145.0 +- 4.4 |
| Flexion de hombro (grados) | 94.8 +- 3.9 | 91.5 +- 4.2 | 88.6 +- 4.7 | 85.9 +- 4.9 |
| Flexion de rodilla (grados) | 18.4 +- 2.3 | 16.2 +- 2.6 | 16.8 +- 2.7 | 14.9 +- 2.9 |

Cuidados: la tabla no aclara el instante exacto de cada angulo (el metodo dice "puntos
clave, incluida la liberacion"); muestra solo de varones jovenes; los desvios son de
grupo, no de tiro a tiro, asi que no reemplazan el margen de SPL. Lo que si aporta: un
grupo de **atletas de competencia** medido con la **misma vista** que la camara de perfil
del proyecto.

---

## 3. Lo que sigue faltando

- **Tiradores profesionales con datos por tiro.** Nada publico. Lo mas cercano son
  atletas de competencia regional o nacional [F26] y universitarios [C21a, C21b], solo
  en medias.
- **Variabilidad tiro a tiro de buenos tiradores.** SPL la da para 5 no profesionales.
  [C23] y [F26] la tendrian (10 y 20 tiros por persona) si se consiguen los datos.
- **Tiempos piernas-brazo de referencia.** Ninguna fuente publica desfases en ms; SPL es
  la unica que permite calcularlos (ver [tecnica-objetivo-tiro-libre]).

---

## 4. Video publico de profesionales con pose 2D: viabilidad tecnica

| Aspecto | Transmision o canal oficial | Lo que pide el proyecto |
|---|---|---|
| Angulo de camara | Plano principal elevado desde el costado o detras del aro, oblicuo al plano del tiro; repeticiones desde otros lados [datasets-tiro-estatico] | Perfil a la altura del tirador y vista de atras, fijas |
| Continuidad | Zoom, paneo y cortes durante el gesto; repeticiones en camara lenta de frecuencia variable | Toma continua sin cortes |
| Resolucion | 720p en BARD; el tirador ocupa una parte del cuadro y la mano pocos pixeles [datasets-tiro-estatico] | Cuerpo completo grande en el cuadro |
| Frecuencia | 25-60 fps | Los estudios de referencia usan 120-240 fps [C23, F26] |
| Exactitud de pose 2D | En salto en largo de un Mundial, OpenPose contra digitalizacion manual dio ICC medio 0.17 y limites de concordancia de +-32 grados en el rango de rodilla, con 2 camaras calibradas a 200 Hz y 1080p [ATH] | Errores de pocos grados para que un margen tenga sentido |

Consecuencias:

- Un angulo medido en 2D fuera del plano de la camara se deforma por la perspectiva; con
  camaras oblicuas que cambian de toma no hay forma de corregirlo sin calibracion.
- Con 30 fps la resolucion temporal es ~33 ms. Alcanza para tiempos gruesos (en SPL la
  rodilla termina de extenderse 217 a 500 ms despues del inicio de lanzamiento), no para
  el instante de liberacion fino.
- El ruido de pose esperable es mayor que las diferencias entre grupos que reportan los
  papers (ej. 13 grados de codo entre atleta convertido y novato fallado en [F26]).
  Servirian como ilustracion cualitativa ("asi termina el brazo un profesional"), no como
  medicion del objetivo ni del margen.

### 4.1 Video con licencia libre

Wikimedia Commons tiene 5 resultados para "free throw" en video; 4 son tiros libres
reales [WC]:

| Archivo | Que muestra | Resolucion y duracion | Licencia |
|---|---|---|---|
| `Kobe Bryant.ogv` | Jugador NBA, tiro libre en la entrada en calor (subido desde Flickr) | 640x480, 3.8 s | CC BY 2.0 |
| `Marianna Tolo-lancer franc-Open LFB 2014.ogv` | Jugadora profesional, liga francesa, 2014 | 1920x1080, 4.5 s | CC BY-SA 4.0 |
| `Tirs lliures.ogv` | Partido de la liga ACB, 2013 | 1280x720, 27.7 s | CC BY-SA 3.0 |
| Clip de tiro libre de secundaria (EE.UU., 2024) | Jugador de secundaria | 1440x1920 vertical, 2.3 s | CC BY 4.0 |

El quinto resultado es una animacion 3D. No se verifico el angulo de camara de cada clip.
Sirven como video de prueba del pipeline con licencia clara; son muy pocos para medir
nada. CC BY-SA obliga a publicar bajo la misma licencia cualquier derivado que se
redistribuya. Tambien existen videos con licencia CC BY en YouTube, pero la descarga
sigue sujeta a sus terminos (5.1).

---

## 5. Viabilidad legal (resumen, no asesoramiento)

### 5.1 Terminos de YouTube

Version vigente consultada (fecha 15/12/2023) [YT]. Entre las restricciones:

- No se permite "acceder a cualquier parte del Servicio o a cualquier Contenido,
  reproducirlos, descargarlos" salvo que el servicio lo habilite o haya permiso escrito.
- No se permite acceder "con cualquier medio automatizado (como robots, botnets o
  scrapers)".
- El permiso general es ver o escuchar el contenido "para su uso personal y no
  comercial".

Correr pose sobre un video descargado de un canal oficial choca con la primera
restriccion, independientemente de lo que diga la ley de autor. Analizar en vivo desde
el navegador (sin descargar) es una zona gris y tecnicamente incomodo.

### 5.2 Derecho de autor (Argentina)

- La Ley 11.723 no tiene una clausula general de uso justo ni una excepcion de mineria
  de texto y datos. El art. 10 permite publicar con fines didacticos o cientificos
  comentarios, criticas o notas sobre obras, con fragmentos acotados (hasta mil palabras
  de obras literarias u ocho compases musicales) [L11723]. No contempla de forma clara
  el analisis de video completo.
- Las transmisiones son de la liga o del canal. BARD publica anotaciones CC BY sobre
  video de la NBA sin redistribuir el video [datasets-tiro-estatico]; BALLER120 no
  publico datos [datasets-tiro-estatico]. La practica academica evita redistribuir.

### 5.3 Derecho a la imagen

El art. 53 del Codigo Civil y Comercial exige consentimiento para captar o reproducir la
imagen de una persona, salvo, entre otras, que participe en actos publicos o que exista
un interes cientifico, cultural o educacional prioritario "y se tomen las precauciones
suficientes para evitar un dano innecesario" [CCC53]. Un partido profesional encaja en lo
primero; republicar cuadros en un repositorio publico es otra cosa.

### 5.4 Que se podria hacer sin riesgo alto

- Usar los clips de Commons con su atribucion y licencia.
- Si el equipo decide usar video de transmision: solo local, sin commitear video,
  cuadros ni keypoints derivados; presentarlo como ilustracion cualitativa; consultar
  antes con la catedra. Esto **no** resuelve la restriccion de descarga de YouTube.

---

## Implicancias para el mapa

- **El valor objetivo sigue saliendo de la tecnica ensenada y de medias publicadas.**
  Sumar [F26] como referencia de atletas en vista sagital al documento de tecnica
  objetivo.
- **El margen sigue saliendo de SPL.** Si el equipo consigue los datos de [C23] o [F26],
  se puede comparar el margen de 5 no profesionales contra 34-50 tiradores con mejores y
  peores porcentajes. Decision del equipo: escribir a los autores.
- **No usar video de transmision para medir.** Si se usa, que sea ilustracion local.
- **CMU 124_04 y 124_05** como prueba unitaria de los calculos sobre marcadores, si
  hace falta un caso independiente de SPL.
- **Clips de Commons** como video de prueba con licencia clara para la demo del pipeline.

---

## Referencias

- **[SPL-GH]** Sport-Performance-Lab/SPL-Open-Data, repositorio, README y commits;
  organizacion de GitHub. https://github.com/Sport-Performance-Lab/SPL-Open-Data
  (consultado 02/11/2026).
- **[SPL-LI]** Publicacion del equipo de datos de SPL anunciando la sesion de 458 tiros a
  60 fps con dedos (LinkedIn, encontrada via buscador; no se cita autor).
- **[UTSPAN]** Departamento de Estadistica, Universidad de Toronto. SPL x UTSPAN Data
  Challenge. https://www.statistics.utoronto.ca/node/3436
- **[OBP]** drivelineresearch/openbiomechanics, repositorio y commits.
  https://github.com/drivelineresearch/openbiomechanics
- **[CMU-KIT]** KIT Whole-Body Human Motion Database, espejo de CMU Mocap (sujetos 86 y
  124). https://motion-database.humanoids.kit.edu/ ; original http://mocap.cs.cmu.edu/
- **[SKM]** wyhuai/SkillMimic, repositorio (README y `skillmimic/data/motions/BallPlay-M`).
  https://github.com/wyhuai/SkillMimic
- **[SKM-P]** Wang Y. et al. SkillMimic: Learning Basketball Interaction Skills from
  Demonstrations. CVPR 2025.
  https://openaccess.thecvf.com/content/CVPR2025/papers/Wang_SkillMimic_Learning_Basketball_Interaction_Skills_from_Demonstrations_CVPR_2025_paper.pdf
- **[T3X3]** open-starlab/TrackID3x3, repositorio; paper **[arXiv]** 2503.18282.
  https://github.com/open-starlab/TrackID3x3
- **[CFS]** **[arXiv]** Commanding the Foul Shot: A New Ensemble of Free Throw Metrics.
  arXiv:2512.08824. https://arxiv.org/abs/2512.08824
- **[BPC]** **[arXiv]** Zhu R., Love D., Powers S. Ball path curvature and in-game free
  throw shooting proficiency in the NBA. arXiv:2506.13779.
  https://arxiv.org/abs/2506.13779
- **[ESPN]** ESPN, nota sobre laboratorio comercial de tiro (24 angulos articulares).
  https://www.espn.com/nba/story/_/id/38042314
- **[C21a], [C21b]** Cabarkapa D. et al., 2021; referencias completas en
  [biomecanica-tiro-libre].
- **[C23]** Cabarkapa D. et al. Biomechanical characteristics of proficient free-throw
  shooters: markerless motion capture analysis. *Frontiers in Sports and Active Living*
  5:1208915, 2023. https://doi.org/10.3389/fspor.2023.1208915
- **[F26]** Decoding free-throw accuracy: a 2D biomechanical comparison of shooting
  mechanics in athletes and novice basketball players. *Frontiers in Sports and Active
  Living*, 2026. https://doi.org/10.3389/fspor.2026.1834844
- **[JFMK]** Comparative Analysis of 2-Point Jump Shot and Free Throw Kinematics in High-
  and Low-Level U18 Male Basketball Players. *J. Funct. Morphol. Kinesiol.* 9(4):278,
  2024. https://doi.org/10.3390/jfmk9040278
- **[SCSU]** Optimal Joint Angles of a Free Throw Shot in NCAA Division II Basketball
  Players. Tesis, St. Cloud State University, 2024.
  https://repository.stcloudstate.edu/cgi/viewcontent.cgi?article=1021&context=pess_etds
- **[OZK]** Ozkaya G. et al. Three-dimensional motion capture data during repetitive
  overarm throwing practice. *Scientific Data* 5:180272, 2018.
  https://doi.org/10.1038/sdata.2018.272
- **[MS183]** Three-Dimensional Motion Capture Data of a Movement Screen from 183
  Athletes. *Scientific Data*, 2023. https://www.nature.com/articles/s41597-023-02082-6
- **[HTH]** Hang-Time HAR: A Benchmark Dataset for Basketball Activity Recognition Using
  Wrist-Worn Inertial Sensors. *Sensors* 23(13):5879, 2023.
  https://www.mdpi.com/1424-8220/23/13/5879
- **[BIODS]** mkjung99/biomechanics_dataset, listado de datasets biomecanicos publicos.
  https://github.com/mkjung99/biomechanics_dataset
- **[ATH]** Feasibility of OpenPose markerless motion analysis in a real athletics
  competition. https://pmc.ncbi.nlm.nih.gov/articles/PMC10796501/
- **[WC]** Wikimedia Commons, API de busqueda ("free throw", tipo video) y metadatos de
  licencia de cada archivo. https://commons.wikimedia.org/
- **[YT]** YouTube, Condiciones del Servicio, fecha 15/12/2023.
  https://www.youtube.com/static?gl=US&template=terms
- **[L11723]** Ley 11.723 de Propiedad Intelectual (Argentina), art. 10.
  https://argentina.justia.com/federales/leyes/ley-n-11723-sep-30-1933/gdoc/
- **[CCC53]** Codigo Civil y Comercial de la Nacion (Argentina), art. 53; texto citado en
  doctrina: https://www.pensamientocivil.com.ar/system/files/2015/10/Doctrina2080.pdf
- **[datasets-tiro-estatico]** `docs/research/datasets-tiro-estatico.md`.
- **[tecnica-objetivo-tiro-libre]** `docs/research/tecnica-objetivo-tiro-libre.md`.
- **[biomecanica-tiro-libre]** `docs/research/biomecanica-tiro-libre.md`.
