# Datasets publicos de tiro estatico

Investigacion para el ticket "Datasets publicos de tiro estatico" (hijo del mapa del
corrector de tiro estatico).

**Pregunta.** Que datasets o fuentes de video publicas existen de tiros libres o tiros
estaticos y que traen: video crudo, angulos de camara, pose 2D/3D, pelota, fases
anotadas, etiquetas de tecnica, cantidad de tiradores y tiros, licencia y acceso. Ranking
de aptitud para (a) desarrollar el pipeline, (b) evaluar fases, (c) evaluar correcciones,
(d) evaluar pose 3D. Que queda sin cubrir y obligaria a grabar tiros propios.

**Metodo y alcance de las fuentes.** Para cada candidato se fue a la fuente primaria: el
repositorio o la ficha del dataset (arbol de archivos, licencia y tamano consultados por
la API de GitHub o de Hugging Face) y el paper que lo describe. Donde se pudo, se abrieron
archivos reales (SPL) o se contaron etiquetas en los CSV publicados (BARD). Los papers con
referato se citan como tales; los que solo estan en arXiv se marcan **[arXiv]** y no
sostienen afirmaciones sobre disponibilidad. Cada afirmacion lleva su referencia entre
corchetes; la lista esta al final. Consultas hechas el 28/10/2026.

---

## Respuesta

1. **No existe un dataset publico de tiro libre que traiga a la vez video, pose y
   etiquetas de fases o de tecnica.** Lo que hay se reparte en tres familias que no se
   tocan: (i) **pose 3D sin video** (SPL Open Data), (ii) **video de transmision sin pose
   ni fases** (BARD, MultiSports, Basketball-51) y (iii) **datasets con fases o
   identidad cuyo dato no es publico** (PoseShot "a pedido", BALLER120 sin enlace).
2. **El mejor recurso publico es SPL Open Data de MLSE**: 583 tiros libres de 5
   tiradores no profesionales, 69 keypoints 3D por cuadro (cuerpo completo **y dedos de
   ambas manos**), centro de la pelota en 3D, resultado, punto de llegada al aro y angulo
   de entrada; 30 fps (1 sesion, 125 tiros) y 60 fps (1 sesion, 458 tiros); licencia
   CC BY-NC-SA 4.0 [SPL, SPL-FT, SPL-LIC]. **No trae video, ni fases, ni etiquetas de
   tecnica.** La liberacion se puede derivar automaticamente de la distancia
   pelota-dedos (verificado sobre un ensayo, seccion 1.3).
3. **Video publico de tiros libres = solo transmision NBA o de competencias.** BARD trae
   2547 clips de 720p que contienen un tiro libre (2293 solo con tiros libres), con
   jugador, resultado y color de equipo como etiqueta; licencia CC BY 4.0 sobre las
   anotaciones, pero el material es de la NBA [BARD, BARD-REPO]. MultiSports tiene la
   clase "Free Throw" con cajas del actor cuadro a cuadro a 25 fps en videos de YouTube
   (CC BY-NC 4.0, acceso con aceptacion automatica) [MS, MS-REPO]. Ninguno tiene camara
   fija ni los angulos prescriptos (perfil, atras).
4. **Nada publico sirve para evaluar correcciones de tiro libre.** No hay etiquetas de
   errores de tecnica en ningun dataset revisado. El proxy mas cercano es Ego-Exo4D
   (comentarios de expertos y nivel de pericia), pero sus ejercicios de basquet son
   bandeja Mikan, bandeja de reves y *jump shot* de media distancia: **no hay tiro libre**
   y el *jump shot* esta fuera de alcance [EE4D, EE4D-HTML].
5. **Nada publico sirve para medir error de pose 3D sobre video de tiro libre.** SPL tiene
   3D pero no video (no hay contra que comparar un estimador que parte de imagenes) y su
   3D es de captura sin marcadores, no referencia de laboratorio [SPL]. CMU Mocap tiene
   **un** tiro libre con marcadores (sujeto 124, ensayo 04) [CMU-KIT]. Ego-Exo4D tiene
   video multivista con 3D anotado, pero no de tiro libre.

### Ranking por uso

| Uso | 1ro | 2do | 3ro | Hueco que obliga a grabar |
|---|---|---|---|---|
| (a) Desarrollar el pipeline | **SPL** para la capa de analisis (fases, descriptores, liberacion) sin depender de la vision | **BARD** (clips de tiro libre 720p) para probar deteccion, pose y pelota sobre video real | **MultiSports** (cajas del tirador cuadro a cuadro) | Video desde los angulos fijos prescriptos, distancia de uso y un solo tirador en escena |
| (b) Evaluar fases | **SPL** con liberacion y eventos derivados automaticamente (solo en 3D, sin video) | **BARD / MultiSports** anotando a mano una muestra chica | Ninguno con fases publicas (PoseShot a pedido, BALLER120 sin enlace) | Fases anotadas sobre video del dominio |
| (c) Evaluar correcciones | Ninguno apto | Ego-Exo4D como proxy de comentarios expertos (no tiro libre) | SPL solo como referencia de variabilidad entre tiradores (el resultado no es etiqueta de tecnica) | Todo: tiros con errores inducidos o etiquetados por el experto |
| (d) Evaluar pose 3D | Ninguno con video + 3D de tiro libre | **SPL** como referencia de distribucion (rangos articulares, largo de segmentos), no error por cuadro | Ego-Exo4D (video + 3D, otros gestos); CMU 124_04 (un ensayo) | Captura multivista propia con triangulacion, o renunciar a error 3D absoluto |

---

## 1. SPL Open Data (MLSE Sport Performance Lab) - candidato principal

### 1.1 Acceso, licencia y tamano

- Repositorio publico `Sport-Performance-Lab/SPL-Open-Data` en GitHub (el README todavia
  indica clonar desde `mlsedigital/SPL-Open-Data`, que redirige) [SPL]. Ultima
  actualizacion: marzo de 2026 [SPL-FT].
- Licencia CC BY-NC-SA 4.0, con una exclusion extra: personas vinculadas a organizaciones
  deportivas profesionales o firmas de analisis financiero no pueden usarlo sin licencia
  comercial [SPL-LIC]. Para un TP universitario aplica la parte no comercial; la clausula
  **ShareAlike** obliga a publicar bajo la misma licencia cualquier material derivado que
  se redistribuya.
- 583 archivos JSON, uno por tiro; el repositorio completo pesa ~1.3 GB (suma de tamanos
  del arbol de git), cada ensayo ~1.7 MB (30 fps) o ~2.4 MB (60 fps) [SPL].
- Los participantes son "non-professional athletes" que dieron consentimiento informado
  para publicar sus datos de movimiento [SPL]. El README menciona un archivo
  `participant_information.json` con datos demograficos, pero **no esta en el arbol
  publicado** [SPL].
- El README de la carpeta enlaza la competencia de Kaggle "SPLxUTSPAN 2026 Data Challenge"
  como uso de la sesion de 2025 [SPL-FT, SPL-KAGGLE]. No se pudo leer el contenido de la
  pagina de Kaggle (requiere JavaScript); el dataset de referencia es el de GitHub.
- No hay paper con referato que describa el dataset ni el sistema de captura: es una
  publicacion de datos. El sistema se describe solo como "SPL's internal biomechanics
  technology" de captura sin marcadores [SPL].

### 1.2 Contenido verificado

| Sesion | Tiradores | Tiros | Frecuencia | Cuadros por tiro |
|---|---|---|---|---|
| 2024-08-28 | 1 (P0001) | 125 | 30 fps | 240 (8 s) |
| 2025-12-18 | 5 (P0001-P0005; 88, 93, 90, 89, 98 tiros) | 458 | 60 fps | 240 (4 s) |

Fuente: README [SPL-FT] y conteo de archivos del arbol [SPL]; cuadros por tiro verificados
abriendo ensayos de ambas sesiones. P0001 es el mismo atleta en ambas sesiones [SPL-FT].

Cada JSON trae [SPL-FT, verificado abriendo ensayos]:

- Metadatos: `sampling_rate`, `trial_date`, `participant_id`, `trial_id`, `result`
  (`made` / `missed`), `landing_x`, `landing_y` (pulgadas, punto teorico donde el centro
  de la pelota cruza el plano del aro) y `entry_angle` (grados).
- `tracking`: lista de cuadros con `time` (ms), `ball` = [x, y, z] del centro de la
  pelota y `player` = 69 keypoints 3D con nombre.
- Keypoints: cara (5), cuello, hombros, codos, munecas, base de pulgar y menique, **4
  articulaciones por dedo en ambas manos** (40 puntos), cadera media y lados, rodillas,
  tobillos, dedo gordo, dedo chico y talon de cada pie [SPL-FT]. Los dos ensayos abiertos
  (uno por sesion) traen los 69 puntos, sin faltantes. El README advierte que no todas las
  sesiones usaron el mismo modelo de pose y que la disponibilidad de keypoints puede
  variar [SPL-FT].
- Unidades en **pies**, origen en el centro de la cancha, z hacia arriba; todos los tiros
  desde la linea de libre [SPL-FT].
- Pelota: seguida hasta pocos cuadros despues de la liberacion; puede ser ruidosa al entrar
  y salir del volumen de captura, porque las camaras se optimizaron para el tirador
  [SPL-FT].

**Lo que no trae:** video o imagenes, parametros de camara, fases, etiquetas de tecnica,
datos antropometricos de los tiradores (el archivo demografico no esta publicado).

### 1.3 Liberacion derivable sin etiquetado manual

Verificacion propia sobre el ensayo `BB_FT_P0002_T0001` (60 fps): la distancia minima
entre el centro de la pelota y la punta del dedo medio de cualquiera de las dos manos se
mantiene en 0.07-0.3 pies mientras la pelota esta en las manos (cuadros 30-140), y salta a
0.75 pies en el cuadro 150 y a 3.85 pies en el 160. El instante de liberacion queda
acotado sin anotar a mano; tambien se ve un pique previo (cuadro 20, distancia ~2 pies con
la pelota cerca del piso). Esto es una comprobacion sobre un solo ensayo, no una
validacion: el umbral y el ruido de la pelota cerca de la mano [SPL-FT] hay que medirlos
sobre todo el dataset.

### 1.4 Aptitud

- **(a) Pipeline:** alta para la capa de analisis (segmentacion en fases, liberacion,
  variables cinematicas de [biomecanica-tiro-libre]) y para la representacion
  cuerpo + mano + pelota en coordenadas comunes. Nula para deteccion, pose desde imagen y
  adaptacion de manos (no hay imagenes).
- **(b) Fases:** media. Eventos derivables automaticamente (liberacion; inicio de la fase
  concentrica como punto mas bajo de cadera o maxima flexion de rodilla, segun la
  definicion de [biomecanica-tiro-libre]), pero solo en 3D. Proyectando el esqueleto 3D a
  camaras virtuales de perfil y de atras se obtienen secuencias 2D sinteticas desde los
  angulos prescriptos con etiquetas gratis (idea a probar; no se encontro un trabajo que
  lo valide en tiro libre).
- **(c) Correcciones:** baja. El resultado, el punto de llegada y el angulo de entrada son
  senales de **resultado**, fuera de alcance como etiqueta de tecnica (ver `GLOSSARY.md`).
  Sirve para estudiar variabilidad intra e inter tirador con 5 personas.
- **(d) Pose 3D:** baja como referencia por cuadro (no hay video del mismo tiro). Util como
  referencia de distribucion: rangos articulares, largo de segmentos y trayectorias
  plausibles de un tiro libre real.
- Limites: 5 tiradores no profesionales, una sola cancha, sin diversidad de estilo
  documentada; particiones por tirador dejan pocos datos por fold.

---

## 2. Video de tiros libres en transmisiones

### 2.1 BARD (Basketball Action Recognition Dataset)

- Paper con referato: Giudici, Maurino y Zuccolotto, *Computer Vision and Image
  Understanding* (2026) [BARD].
- Contenido: temporada NBA 2024-25, 60 partidos, 30 equipos, 14 676 clips de 720p
  despues de filtrar; etiquetas JSON multi-etiqueta por clip con numero de jugador,
  accion, resultado, asistencia y color de equipo [BARD-REPO].
- Conteo propio sobre `dataset/dataset.csv`: 2589 acciones "Free Throw" en **2547 clips**;
  **2293 clips contienen solo tiros libres** [BARD-REPO].
- Acceso: videos en Hugging Face (`GabrieleGiudici/BARD`, publico, sin gating, CC BY 4.0
  segun la ficha) o con un scraper de nba.com incluido en el repo [BARD-REPO, BARD-HF].
  El repo completo de HF pesa ~182 GB (API `treesize`) [BARD-HF]; los clips individuales
  van de ~2 a ~14 MB, asi que el subconjunto de tiros libres (filtrando con
  `dataset/dataset_paths.csv`) es del orden de 10 GB (estimacion).
- Que **no** trae: pose, fases, cajas del tirador, camara fija. El angulo es el de la
  transmision (variable, con repeticiones y cambios de plano). Es material de la NBA: la
  licencia CC BY 4.0 del repo cubre las anotaciones y el codigo; los derechos del video no
  son del autor (riesgo a considerar antes de mostrar cuadros en el poster).

### 2.2 E-BARD (extension de BARD) y sus detectores

- Extension con cajas de pelota, aro, jugador y arbitro: 1800 cuadros (30 por partido) y
  22 210 anotaciones (1496 pelotas, 1565 aros); CC BY 4.0 [EBARD-REPO, EBARD-DET].
- Pesos publicos (sin gating): YOLOv8n (~6 MB) y RF-DETR Nano (checkpoints de ~120-480
  MB) [EBARD-MODELS]. Entrada 704x704. En el test, la pelota es la clase mas dificil:
  YOLOv8n P 0.811 / R 0.566 / F1 0.667; RF-DETR Nano P 0.845 / R 0.322 / F1 0.467
  (IoU 0.5) [EBARD-MODELS].
- No se encontro venue con referato para el paper de E-BARD (solo pagina del grupo y
  repositorio) [EBARD-WEB]. No aporta tiros libres como tales: aporta el detector de
  pelota y aro que ya preve el `Plan`.

### 2.3 MultiSports

- Paper con referato: Li et al., ICCV 2021 [MS].
- 4 deportes, 3200 clips, 37 701 instancias de accion, anotaciones cuadro a cuadro a 25
  fps con cajas del actor; videos de competencias (Juegos Olimpicos, Mundiales) bajados de
  YouTube [MS].
- Basquet tiene 18 clases, entre ellas **"Free Throw"** (intento sin oposicion desde la
  linea) [MS].
- Acceso: Hugging Face `MCG-NJU/MultiSports`, gating automatico (aceptar condiciones),
  CC BY-NC 4.0; ~65 GB en total, con un `.tar` por deporte [MS-REPO, MS-HF]. Las
  anotaciones del test no son publicas [MS].
- Aporta mas que BARD: caja del tirador y limites temporales de la accion en cada cuadro
  (sirven para recortar y como referencia gruesa de inicio/fin del gesto). No trae pose
  ni fases internas. No se conto cuantas instancias de tiro libre hay.

### 2.4 Basketball-51

- 10 311 clips de 6 s de 51 partidos NBA grabados de TV, reducidos a 320x240; 8 clases
  por tipo de tiro y resultado; tiro libre: 1724 convertidos (ft1) y 566 errados (ft0)
  [B51].
- Descarga por un enlace de gofile.me publicado en la pagina del grupo; tambien en Kaggle
  [B51-WEB, B51-KAGGLE]. Licencia no indicada.
- Publicado en actas AIRCC (CS & IT, BIGML 2021): venue de baja confianza [B51].
- A 320x240 con plano general el tirador ocupa pocos pixeles: sirve como mucho para
  reconocer el evento, no para pose ni mano.

### 2.5 Otras fuentes de video revisadas

- **Kinetics-400/700**: clase "shooting basketball" (mezcla todo tipo de tiros) con IDs
  de YouTube [K400-LABELS]; paper solo en arXiv **[arXiv]** [K400]. Muchos videos de
  YouTube ya no estan; no es especifico de tiro libre.
- **SpaceJam**: 32 560 clips de 16 cuadros y joints 2D de un jugador, clase de tiro
  generica; Google Drive, MIT; viene de una tesis, sin paper con referato [SPACEJAM].
- **SHOT** (ACM MM 2025, datasets track segun arXiv): prediccion de intencion grupal en
  juego, 5 vistas, COCO-17; el video de terceros queda fuera de la licencia [SHOT, SHOT-HF].
  No es tiro libre.
- **PL-NBA** **[arXiv]**: posesiones NBA con eventos y subtitulos; sin enlace de datos
  [PLNBA].
- **BasketHAR** **[arXiv]**: IMU + video de entrenamiento, clase "Shoot the Ball", sin
  pose; Apache 2.0, 270 MB [BASKETHAR, BASKETHAR-HF].

---

## 3. Datasets de tiro libre con fases o identidad, sin datos publicos

### 3.1 PoseShot

- Paper con referato: Hsu et al., *Scientific Reports* 16, 11478 (2026) [POSESHOT].
- 75 videos de tiro libre de "diversas plataformas" (fuente no especificada), frecuencias
  de cuadro distintas; 3623 cuadros etiquetados en **5 clases de fase**: Dribble (906),
  Hold (920), Raise (525), Throw (200), Follow-through (1072); pose con MediaPipe (33
  puntos) y 8 angulos articulares; particion 7:2:1 [POSESHOT].
- No informa cantidad de tiradores, angulos de camara ni protocolo de anotacion
  [POSESHOT].
- Disponibilidad textual: "available from the corresponding author upon reasonable
  request"; sin repositorio [POSESHOT]. **No es publico.**
- Valor para el TP: taxonomia de fases ya usada en vision para tiro libre y punto de
  comparacion para el ticket de fases.

### 3.2 BALLER120 **[arXiv]**

- 4583 secuencias de tiro libre de 120 jugadores NBA, tomadas de repeticiones de
  transmisiones oficiales; ~1.71 s por clip; versiones RGB, silueta (Grounding DINO +
  SAM2) y esqueleto (RTMPose) [BALLER120].
- Nombra 4 fases (set, rise, release, follow-through) pero no describe etiquetas de fase
  publicadas [BALLER120].
- **Sin enlace de datos ni declaracion de disponibilidad** en el texto revisado
  [BALLER120]. No se encontro repositorio en GitHub.

### 3.3 Otros

- Saraireh et al. (2019): 480 clips de 8 jugadores juveniles filmados en el plano
  sagital; el resumen dice que el dataset esta disponible en `www.ju.edu.jo` sin enlace
  concreto; no se encontro [SARAIREH].
- Cabarkapa et al. (2023): 34 tiradores, 10 tiros libres cada uno, captura sin marcadores
  de 9 camaras a 120 Hz; no se encontro enlace de datos en el texto revisado [C23]. Es
  fuente de criterios (ver [biomecanica-tiro-libre]), no de datos.
- NPU RGB+D (Ma et al., *Applied Sciences* 2021): 10 jugadores profesionales, 12
  acciones, RGB + profundidad + esqueleto [NPU]. No se pudo verificar la lista de clases
  ni la disponibilidad (la pagina del editor rechazo el acceso automatico).

---

## 4. Pose 3D y pericia en basquet (no tiro libre)

### 4.1 Ego-Exo4D

- Paper con referato: Grauman et al., CVPR 2024; version extendida en arXiv [EE4D,
  EE4D-HTML].
- Basquet es uno de los escenarios fisicos; ejercicios: bandeja Mikan, bandeja de reves
  con la derecha y *jump shot* de media distancia [EE4D-HTML]. **No hay tiro libre.**
- Cada toma tiene la camara egocentrica (Aria) y 4-5 GoPro exocentricas; anotaciones de
  pose corporal 3D (17 puntos, con 2D por camara y si cada punto es manual o automatico),
  nivel de pericia en 4 niveles y comentarios de expertos anclados en el tiempo
  [EE4D-HTML, EE4D-POSE]. Un trabajo posterior reporta que la pose anotada es ruidosa en
  escenas con camaras lejanas, como basquet **[arXiv]** [UNIEGO].
- Acceso: acuerdo de licencia, aprobacion en ~48 h, credenciales AWS que vencen a los 14
  dias; la descarga recomendada por defecto es ~14 TiB, filtrable por partes [EE4D-GS].
- Uso posible: proxy para estudiar como se formulan correcciones de expertos en basquet
  (lo usa ExpertAF, CVPR 2025 [EXPERTAF]) y para probar estimadores 3D en un gesto de tiro
  con multivista. No sirve para evaluar tiro libre.

### 4.2 Captura de movimiento con marcadores

- **CMU Mocap, sujeto 124**: incluye un ensayo "Basketball Free Throw" (124_04) y otros
  de tiro, en C3D de Vicon a 120 Hz; espejado publicamente en la base de datos de KIT
  [CMU-KIT]. Es **un solo tiro de un solo sujeto**; no se pudo verificar si hay video
  asociado (el sitio de CMU fallo por certificado).
- **SportsPose** (5 actividades: lanzamiento de beisbol, salto, tenis, voley, futbol):
  **no incluye basquet** [SPORTSPOSE].
- **NBA2K** (ECCV 2020): imagenes y poses 3D sinteticas del videojuego, cuadros sueltos,
  acceso por formulario, CC BY-NC-SA [NBA2K]. No son secuencias de tiro libre.
- **SHOT7M2**: movimiento de basquet sintetico (7.2 M cuadros, 26 puntos), sin tiro libre
  identificado [SHOT7M2].

---

## 5. Huecos que obligarian a grabar tiros propios

1. **Video del dominio**: un tirador, camara fija desde los angulos prescriptos (perfil y
   atras), a la distancia de uso. Ningun dataset publico lo cubre; lo publico es
   transmision con plano variable.
2. **Fases sobre video**: no hay etiquetas de fase publicas de tiro libre. SPL permite
   etiquetas automaticas solo en 3D; en video hay que anotar (aunque sea una muestra) o
   transferir desde SPL.
3. **Correcciones**: no existen etiquetas de error de tecnica de tiro libre en ningun
   dataset publico. Hace falta captura con errores inducidos o revision del experto,
   como ya concluyo [feedback-tecnica-deportiva].
4. **Pose 3D con referencia**: no hay video + 3D del mismo tiro libre. Opciones: captura
   multivista propia con triangulacion (referencia aproximada, no laboratorio) o limitar
   la evaluacion 3D a plausibilidad contra la distribucion de SPL.
5. **Mano a distancia en tiro libre real**: SPL tiene dedos en 3D pero sin imagen; los
   videos de transmision tienen la mano en pocos pixeles y sin etiqueta. La evaluacion
   real a distancia del componente de manos necesita captura propia (cruza con
   [datasets-mano-distancia]).
6. **Pelota cerca de la mano en el dominio**: los detectores de E-BARD se midieron en
   transmision NBA, donde la pelota tiene recall 0.57 con YOLOv8n [EBARD-MODELS]; su
   desempeno en camara fija cercana hay que medirlo sobre video propio.

---

## Implicancias para el mapa

- **Plan de datos.** La captura propia deja de ser fallback: es necesaria para video del
  dominio, fases sobre video, correcciones y cualquier medida 3D o de mano a distancia.
  Los datos publicos complementan: SPL para la capa de analisis y referencias, BARD /
  MultiSports para robustez y desarrollo temprano sobre video real. Conviene disenar una
  captura chica y controlada (pocos tiradores, perfil + atras, eventualmente una tercera
  vista para triangular) en vez de buscar mas datasets.
- **Arquitectura del pipeline.** Separar la capa de analisis (entrada: esqueleto 3D o
  2D + pelota en coordenadas comunes) de la capa de vision, para poder desarrollarla y
  testearla con SPL antes de tener video propio. Adoptar una representacion compatible con
  SPL (keypoints con nombre, cuerpo + dedos + pelota por cuadro) simplifica reutilizarlo.
- **Experimento de deep learning central.** SPL abre una opcion con etiquetado casi nulo:
  entrenar un detector de fases / liberacion sobre esqueletos de SPL proyectados a camaras
  virtuales de perfil y atras (etiquetas derivadas de la distancia pelota-mano) y evaluar
  la transferencia sobre pose estimada de video real, con particion por tirador. Es una
  alternativa o complemento al experimento de manos; no esta validada en la literatura
  revisada.
- **Fases y liberacion.** Hay dos taxonomias de vision aplicadas a tiro libre: PoseShot
  (dribble, hold, raise, throw, follow-through; con referato) y BALLER120 (set, rise,
  release, follow-through; **[arXiv]**). La liberacion puede definirse operativamente
  como en SPL (separacion pelota-mano), alineada con la definicion biomecanica.
- **Modelos preentrenados y baselines.** La prueba de pose 3D no tiene referencia publica
  de tiro libre con video: replantear la metrica (consistencia entre vistas, plausibilidad
  contra SPL, error 2D reproyectado) o sumar captura multivista. La prueba del detector
  de pelota de E-BARD sigue pendiente en video propio.
- **Catalogo de correcciones.** Las bandas de referencia no pueden salir de un dataset
  etiquetado por tecnica porque no existe. SPL puede dar bandas descriptivas de 5
  tiradores; para que cuenten como "buena tecnica" el experto tendria que marcar que
  ensayos (o tiradores) acepta como referencia, sin usar el resultado.
- **Licencias y repo publico.** No commitear datos. SPL es CC BY-NC-SA: todo derivado
  redistribuido (por ejemplo, esqueletos proyectados) debe llevar la misma licencia.
  BARD/E-BARD son CC BY 4.0 pero el video es de la NBA; MultiSports es CC BY-NC 4.0;
  Ego-Exo4D exige firmar acuerdo. Mostrar cuadros de transmision en el poster requiere
  cuidado.

---

## Referencias

Con referato salvo indicacion **[arXiv]** o cuando se aclara que es un repositorio o una
publicacion de datos.

- **[SPL]** MLSE Sport Performance Lab. *SPL Open Data* (repositorio de datos, sin paper).
  https://github.com/Sport-Performance-Lab/SPL-Open-Data
- **[SPL-FT]** *SPL Free Throw Dataset Documentation* (README de la carpeta, marzo 2026).
  https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/main/basketball/freethrow
- **[SPL-LIC]** Licencia de SPL Open Data.
  https://github.com/Sport-Performance-Lab/SPL-Open-Data/blob/main/LICENSE
- **[SPL-KAGGLE]** SPLxUTSPAN 2026 Data Challenge (Kaggle; contenido no verificado).
  https://www.kaggle.com/competitions/spl-utspan-data-challenge-2026
- **[POSESHOT]** W.-C. Hsu et al. "PoseShot: hybrid CNN-BiLSTM transformer model for free
  throw action recognition via pose analysis". *Scientific Reports* 16, 11478 (2026).
  https://doi.org/10.1038/s41598-026-41025-0 ;
  https://pmc.ncbi.nlm.nih.gov/articles/PMC13057263/
- **[BARD]** G. Giudici, A. Maurino, P. Zuccolotto. "BARD: A Basketball Action
  Recognition Dataset for multi-label classification". *Computer Vision and Image
  Understanding* (2026). https://www.sciencedirect.com/science/article/pii/S1077314226000809
- **[BARD-REPO]** Repositorio de BARD (README, `dataset/dataset.csv`,
  `dataset/dataset_paths.csv`). https://github.com/GabrieleGiudic/BARD
- **[BARD-HF]** Dataset de BARD en Hugging Face.
  https://huggingface.co/datasets/GabrieleGiudici/BARD
- **[EBARD-REPO]** Repositorio de E-BARD (paper sin venue verificado).
  https://github.com/GabrieleGiudic/E-BARD
- **[EBARD-DET]** E-BARD detection dataset.
  https://huggingface.co/datasets/GabrieleGiudici/E-BARD-detection
- **[EBARD-MODELS]** E-BARD detection models (ficha con metricas).
  https://huggingface.co/GabrieleGiudici/E-BARD-detection-models
- **[EBARD-WEB]** Pagina del proyecto E-BARD. https://bodai.unibs.it/?p=9917
- **[MS]** Y. Li et al. "MultiSports: A Multi-Person Video Dataset of Spatio-Temporally
  Localized Sports Actions". ICCV 2021.
  https://openaccess.thecvf.com/content/ICCV2021/papers/Li_MultiSports_A_Multi-Person_Video_Dataset_of_Spatio-Temporally_Localized_Sports_Actions_ICCV_2021_paper.pdf
- **[MS-REPO]** Repositorio de MultiSports. https://github.com/MCG-NJU/MultiSports
- **[MS-HF]** MultiSports en Hugging Face. https://huggingface.co/datasets/MCG-NJU/MultiSports
- **[B51]** S. R. Shakya, C. Zhang, Z. Zhou. "Basketball-51: A Video Dataset for Activity
  Recognition in the Basketball Game". CS & IT - CSCP (BIGML 2021), pp. 141-153 (actas
  AIRCC, baja confianza). https://doi.org/10.5121/csit.2021.110712
- **[B51-WEB]** Pagina del grupo con enlace de descarga.
  https://csce.usm.edu/zhou/research/research.htm
- **[B51-KAGGLE]** Basketball-51 en Kaggle.
  https://www.kaggle.com/datasets/sarbagyashakya/basketball-51-dataset
- **[K400]** W. Kay et al. "The Kinetics Human Action Video Dataset". **[arXiv]**
  https://arxiv.org/abs/1705.06950
- **[K400-LABELS]** Lista de clases de Kinetics-400/700 (mmaction2).
  https://github.com/open-mmlab/mmaction2/tree/main/tools/data/kinetics
- **[SPACEJAM]** S. Francia. SpaceJam (repositorio y tesis, sin referato).
  https://github.com/simonefrancia/SpaceJam
- **[SHOT]** R. Zhang et al. "Beyond the Individual: Introducing Group Intention
  Forecasting with SHOT Dataset". ACM MM 2025 (segun arXiv).
  https://arxiv.org/abs/2509.20715
- **[SHOT-HF]** SHOT en Hugging Face. https://huggingface.co/datasets/muyu111/basketball
- **[PLNBA]** Y. Zhao et al. "PL-NBA: A Possession-level Universal Basketball Video
  Dataset...". **[arXiv]** https://arxiv.org/abs/2608.19646
- **[BASKETHAR]** X. Gao et al. "BasketHAR: A Multimodal Dataset for Human Activity
  Recognition and Sport Analysis in Basketball Training Scenarios". **[arXiv]**
  https://arxiv.org/abs/2604.17065
- **[BASKETHAR-HF]** https://huggingface.co/datasets/Xian-Gao/BasketHAR
- **[BALLER120]** Y. Lei et al. "Probing Identity-Specific Motion Signatures: A Controlled
  Diagnostic Study". **[arXiv]** https://arxiv.org/abs/2607.03633
- **[SARAIREH]** S. Saraireh, A. Hassanat, M. Abu Al-Taieb, H. A. Kilani. "A New Dataset
  method for Biomechanical Training Model of the Free Throws Shots in Basketball Using
  Image Processing Technique". *Modern Applied Science* 13(2), 132 (2019).
  https://ideas.repec.org/a/ibn/masjnl/v13y2022i2p132.html
- **[C23]** D. Cabarkapa et al. "Biomechanical characteristics of proficient free-throw
  shooters - markerless motion capture analysis". *Frontiers in Sports and Active Living*
  5 (2023). https://doi.org/10.3389/fspor.2023.1208915
- **[NPU]** C. Ma et al. "NPU RGB+D Dataset and a Feature-Enhanced LSTM-DGCN Method for
  Action Recognition of Basketball Players". *Applied Sciences* 11(10), 4426 (2021).
  https://doi.org/10.3390/app11104426
- **[EE4D]** K. Grauman et al. "Ego-Exo4D: Understanding Skilled Human Activity from
  First- and Third-Person Perspectives". CVPR 2024.
  https://www.cs.utexas.edu/~grauman/papers/ego-exo4d-CVPR2024.pdf
- **[EE4D-HTML]** Version extendida (lista de ejercicios de basquet, camaras).
  https://arxiv.org/html/2311.18259v4
- **[EE4D-POSE]** Documentacion de anotaciones de pose.
  https://docs.ego-exo4d-data.org/annotations/ego_pose/
- **[EE4D-GS]** Documentacion de acceso. https://docs.ego-exo4d-data.org/getting-started/
- **[EXPERTAF]** K. Ashutosh et al. "ExpertAF: Expert Actionable Feedback from Video".
  CVPR 2025.
  https://openaccess.thecvf.com/content/CVPR2025/html/Ashutosh_ExpertAF_Expert_Actionable_Feedback_from_Video_CVPR_2025_paper.html
- **[UNIEGO]** "UniEgoMotion: A Unified Model for Egocentric Motion Reconstruction,
  Forecasting, and Generation". **[arXiv]** https://arxiv.org/abs/2508.01126
- **[CMU-KIT]** CMU Graphics Lab Motion Capture Database, sujeto 124, espejado en KIT
  Whole-Body Human Motion Database (motion 1143).
  https://motion-database.humanoids.kit.edu/details/motions/1143/
- **[SPORTSPOSE]** C. Ingwersen et al. "SportsPose - A Dynamic 3D sports pose dataset".
  **[arXiv]** (version publicada no verificada). https://arxiv.org/abs/2304.01865
- **[NBA2K]** L. Zhu et al. "Reconstructing NBA Players". ECCV 2020; dataset:
  https://github.com/luyangzhu/NBA2K-dataset
- **[SHOT7M2]** Dataset sintetico de basquet. https://huggingface.co/datasets/amathislab/SHOT7M2
- **[biomecanica-tiro-libre]** Investigacion del ticket de biomecanica,
  `docs/research/biomecanica-tiro-libre.md` (rama `research/biomecanica-tiro-libre`).
- **[feedback-tecnica-deportiva]** Investigacion del ticket de feedback,
  `docs/research/feedback-tecnica-deportiva.md` (rama `research/feedback-tecnica-deportiva`).
- **[datasets-mano-distancia]** Investigacion del ticket de manos,
  `docs/research/datasets-mano-distancia.md` (rama `research/datasets-mano-distancia`).
