# Datasets de mano y estimacion de mano a distancia

Investigacion del ticket #4 (hijo del mapa #1). Fuentes primarias: paginas y
repositorios oficiales de cada dataset y papers con referato. Los trabajos que
solo existen como preprint de arXiv estan marcados **[preprint]**. Fecha de
consulta: octubre 2026.

## Respuesta

**"Haptico" no es un dataset concreto.** Lo que mejor encaja con la idea es la
familia de datasets mano-objeto con contacto: ContactPose mide el contacto con
camara termica [1] y HOGraspNet trae mapas de contacto [5]. Pero para el
experimento de distancia el contacto no es la senal que importa. Lo que importa
es tener imagenes cercanas con keypoints 2D/3D consistentes que se puedan
degradar.

**Mejores candidatos (en orden):**

1. **FreiHAND** [2] (ICCV 2019): base para el experimento de degradacion.
   32.560 muestras de entrenamiento unicas (130.240 con las 4 versiones de
   post-procesado) y 3.960 de evaluacion. Imagenes de 224x224 con la mano
   ocupando casi todo el cuadro, MANO + keypoints 3D + intrinsecos K por
   muestra, 32 participantes y 35 objetos. Uso solo para investigacion, descarga
   directa. Es chico, cabe en Colab, y los labels 2D salen de proyectar el 3D
   con K.
2. **HOGraspNet** [5] (ECCV 2024): el unico verificado con **pelotas**
   (`baseball`, `golf_ball`) entre 30 objetos. 99 participantes de 10 a 74 anos,
   ~1,5M frames RGB-D a 1920x1080 desde 4 Azure Kinect, MANO, keypoints 3D,
   mapas de contacto y mascaras. Como trae el cuadro completo en alta resolucion,
   permite simular distancia sobre la escena entera y no solo sobre el recorte.
   En contra: los keypoints 2D salen de MediaPipe y se levantan a 3D, o sea que
   son semi-automaticos. Ademas se accede por formulario, y los terminos
   prohiben redistribuir y modificar el dataset.
3. **DexYCB** [4] (CVPR 2021): la licencia mas clara (CC BY-NC 4.0). 582K frames
   desde 8 vistas a 640x480, 10 sujetos, 20 objetos YCB, MANO y keypoints 2D
   anotados por humanos (AMT). No tiene pelotas.

Para evaluar **a distancia real**, ningun dataset publico reemplaza una captura
propia con 2D anotado a mano (ver "Detalle", seccion 2). COCO-WholeBody [9] sirve
solo como complemento: excluye las manos borrosas o demasiado chicas.

**Protocolo de degradacion: no hay uno estandar para manos.** La practica
defendible, armada con piezas que si son estandar, es:

- **Down-up del recorte de mano:** reducir el recorte para que la mano mida
  `s` px de lado (por ejemplo entre 16 y 64) y volver a ampliarlo al tamano de
  entrada del modelo (256 en HaMeR [10]). Asi se simula lo que hace un modelo
  top-down con una mano lejana. Los labels no cambian, porque la geometria del
  recorte se conserva.
- **Ruido de captura opcional:** blur, ruido y JPEG con rangos tomados de
  BSRGAN [14] y Real-ESRGAN [15] (por ejemplo JPEG con calidad 30-95 e
  interpolacion aleatoria entre area, bilinear y bicubic).
- **Reporte por tamano en pixeles:** metricas por intervalos de tamano de mano,
  al estilo de los benchmarks de corrupciones [12][13].

Advertencia con referato: la baja resolucion sintetica por submuestreo simple no
reproduce la baja resolucion real [16]. Por eso la evaluacion final tiene que
hacerse sobre capturas reales.

## Detalle

### 1. Que podria ser el "dataset haptico"

- **ContactPose** [1] (ECCV 2020) es lo mas cercano a "haptico" en sentido
  literal. Registra el contacto con una camara termica FLIR Boson 640 sobre
  objetos impresos en 3D y lo cruza con pose de mano y pose de objeto. Tiene
  2.306 agarres, 50 participantes, 25 objetos y mas de 2,9M imagenes RGB-D de 3
  Kinect v2 [1].
  - La pose 3D se reconstruye proyectando detecciones 2D de OpenPose obtenidas
    en un **recorte de 200x200 alrededor de la muneca** (la muneca se localiza
    con Detectron) [1]. Es un precedente directo de la idea de recortar
    alrededor de la muneca.
  - Objetos: `apple, banana, binoculars, bowl, camera, cell_phone, cup,
    door_knob, eyeglasses, flashlight, hammer, headphones, knife, light_bulb,
    mouse, mug, pan, ps_controller, scissors, stapler, toothbrush, toothpaste,
    utah_teapot, water_bottle, wine_glass`. **No hay esfera ni pelota** [3].
  - Los objetos son azules lisos (el paper admite que la textura simple es una
    limitacion) [1].
  - Codigo y datos con licencia MIT, y los modelos 3D con licencias propias [3].
    Pero los links de Dropbox ya no funcionan y el dataset completo esta en
    IEEE DataPort como "Standard Dataset", **solo con suscripcion**, con unos
    616 GB en total (596 GB de video) [3][17]. Queda una muestra en Google
    Drive [3].
  - Veredicto: es el que mejor corresponde al nombre, pero el acceso es riesgoso
    y no tiene pelota. No conviene como dataset principal.
- **GRAB** [8] (ECCV 2020) tambien tiene contacto (cuerpo completo + mano, 10
  sujetos, 51 objetos), pero es captura de movimiento sin imagenes RGB
  utilizables por un modelo visual. Se descarta para entrenar con imagenes.

### 2. Comparacion de datasets

| Dataset | Venue | Escala | Imagen | Anotaciones | Pelota | Licencia / acceso | Veredicto |
|---|---|---|---|---|---|---|---|
| FreiHAND [2] | ICCV 2019 | 32.560 train unicas (130.240 con versiones), 3.960 eval | 224x224 (`pred.py`) | MANO, 3D, K | No (35 objetos sin pelota) | Solo investigacion, no comercial | **Base de degradacion** |
| HOGraspNet [5] | ECCV 2024 | ~1,49M frames, 99 participantes | 1920x1080, 4 vistas | MANO, 3D, 2D (MediaPipe), contacto, mascaras | **Si: baseball, golf_ball** | Formulario; academico; prohibe redistribuir y modificar | **Mano + pelota** |
| DexYCB [4] | CVPR 2021 | 582K frames, 1.000 secuencias | 640x480, 8 vistas | MANO, 2D humano, 3D, mascaras renderizadas | No (20 objetos YCB) | CC BY-NC 4.0 | **Licencia mas limpia** |
| HO-3D v3 [6] | CVPR 2020 | 103.462 imagenes | no verificado | MANO, 3D | No (objetos YCB) | Academico; prohibe redistribuir y modificar | Alternativa a DexYCB |
| ContactPose [1] | ECCV 2020 | 2.306 agarres, 2,9M RGB-D | Kinect v2, 3 vistas | 3D, MANO ajustado, contacto termico | No | MIT, pero imagenes solo con suscripcion IEEE DataPort | Descartado por acceso |
| InterHand2.6M [7] | ECCV 2020 | 2,59M frames (5 fps) | no verificado | 3D, 2D, MANO (NeuralAnnot) | No (mano-mano) | CC BY-NC 4.0; ~80 GB | No aplica (interaccion mano-mano) |
| ARCTIC [18] | CVPR 2023 | 2,1M frames | multi-vista | MANO, SMPL-X, contacto | No (objetos articulados) | Registro | No aplica |
| OakInk [19] | CVPR 2022 | ~230K frames, 100 objetos | no verificado | MANO a partir de 2D | No mencionada | No verificada | No aplica |
| GRAB [8] | ECCV 2020 | 10 sujetos, 51 objetos | sin imagenes | mocap cuerpo + mano | - | Registro, no comercial | Descartado (sin imagenes) |
| COCO-WholeBody [9] | ECCV 2020 | 200K imagenes, 42 keypoints de mano | in-the-wild | 2D, cajas de mano, flags de validez | Algunas escenas | CC BY-NC 4.0 (anotaciones); imagenes bajo terminos de Flickr | Evaluacion complementaria |
| HInt [10][11] | CVPR 2024 | 40,4K manos | in-the-wild y egocentrico | 2D (21 kp) + oclusion por keypoint | No especifico | Repo MIT; frames de Ego4D con licencia aparte | Evaluacion de robustez |

Notas:

- **COCO-WholeBody** solo anota manos "suficientemente claras para el
  anotador". Las manos borrosas u ocluidas quedan como invalidas, con
  keypoints en cero [9]. Hay sesgo de seleccion: las manos mas chicas o
  borrosas, justo el caso del proyecto, quedan afuera.
- **Datasets de basquet con keypoints de mano:** no se encontro ninguno publico
  con referato. Las busquedas solo devolvieron trabajos con MediaPipe sobre
  tiros libres propios, sin dataset de mano publicado. Esto no prueba que no
  exista; sin un hallazgo positivo, la evaluacion a distancia real depende de
  una captura propia.
- **MANO:** casi todos los datasets 3D anteriores necesitan el modelo MANO,
  que se descarga con registro y licencia no comercial y no se puede
  redistribuir (lo aclara ContactPose [3]).

### 3. Se puede achicar una imagen cercana sin romper los labels?

Si, siempre que la transformacion sea solo de imagen:

- **Keypoints 2D:** con un factor de escala `k` y convencion de centro de pixel
  en medio pixel (la de `cv2.resize`), queda `u' = (u + 0.5) * k - 0.5`, y lo
  mismo para `v`. Si despues se pega el recorte en un lienzo, se suma el offset.
- **Intrinsecos:** `fx' = k fx`, `fy' = k fy`, `cx' = (cx + 0.5) k - 0.5`, y lo
  mismo para `cy`.
- **3D y MANO:** quedan iguales. Achicar la imagen no cambia el tamano fisico
  de la mano. El plan ya lo advierte (seccion 5.2).
- **Down-up:** si el recorte se reduce y despues se vuelve a ampliar al mismo
  tamano, los labels 2D no cambian. Solo se pierde informacion de la imagen.
  Es la forma mas simple y la menos propensa a errores.
- **Terminos de uso:** HO-3D y HOGraspNet prohiben "modificar" y redistribuir
  [5][6]. Lo prudente es degradar al vuelo dentro del dataloader, no guardar ni
  publicar copias degradadas, y no subir nada al repo publico.

### 4. Trabajos con referato sobre baja resolucion y distancia

- **Tiny People Pose** (Neumann y Vedaldi, ACCV 2018) [20]: estima pose de
  personas de hasta 24 px de alto. Se evalua sobre versiones submuestreadas de
  benchmarks conocidos y predice distribuciones en lugar de un punto, porque a
  esa escala la pose es ambigua. Es el precedente directo de degradar datos
  cercanos para simular distancia.
- **Low-resolution Human Pose Estimation** (Wang et al., Pattern Recognition
  2022) [21]: los metodos basados en heatmaps se degradan mas a baja
  resolucion, y el aprendizaje de offsets compensa parte de la caida. HRNet-W48
  baja de 77,1 AP (384x288) a 62,9 AP (128x96), y HRNet-W32 da 29,7 AP a 64x48.
  Implicancia: con manos de pocos pixeles conviene medir y considerar cabezas
  con regresion de offsets o subpixel.
- **Robustez a corrupciones** (Hendrycks y Dietterich, ICLR 2019 [12]; Wang et
  al., CVPR 2021 [13]): COCO-C aplica 15 corrupciones (ruido, blur, clima y
  digitales, entre ellas pixelado y JPEG) en 5 severidades sobre COCO val2017,
  y muestra que los estimadores de pose se confunden con facilidad. De ahi sale
  el formato estandar de reporte: severidades discretas y metrica por
  severidad.
- **Recorte de alta resolucion guiado por el cuerpo:** ExPose (Choutas et al.,
  ECCV 2020) [22] usa la estimacion del cuerpo para ubicar manos y cara y
  recortarlas de la imagen original a mayor resolucion, porque al achicar la
  imagen del cuerpo para la red las manos quedan con muy pocos pixeles.
  ContactPose [1] hace algo parecido con un recorte de 200x200 alrededor de la
  muneca. Es exactamente la variante "recorte de alta resolucion alrededor de
  la muneca" que sugirio el profesor.
- **Degradacion realista** (BSRGAN, ICCV 2021 [14]; Real-ESRGAN, ICCVW 2021
  [15]):
  - BSRGAN baraja al azar blur (gaussiano isotropo y anisotropo),
    submuestreo (nearest, bilinear o bicubic), ruido gaussiano, JPEG y ruido de
    sensor [14].
  - Real-ESRGAN aplica dos rondas: blur con sigma en [0,2; 3] y despues
    [0,2; 1,5]; resize por area, bilinear o bicubic; ruido gaussiano o Poisson;
    JPEG con calidad en [30; 95]; filtro sinc para ringing [15].
  - Bulat et al. (ECCV 2018) [16] muestran que el submuestreo bilineal simple no
    representa bien imagenes reales de baja calidad, lo que justifica sumar
    ruido y compresion y evaluar sobre capturas reales.
- **Modelos de mano preentrenados:**
  - HaMeR (CVPR 2024) [10]: ViT-H, recorte de entrada de 256 px, entrenado con
    2,7M ejemplos de 10 datasets (FreiHAND, HO3D, MTC, RHD, InterHand2.6M,
    H2O3D, DexYCB, COCO-WholeBody, Halpe, MPII NZSL). No analiza manos chicas
    en pixeles.
  - WiLoR (CVPR 2025) [23]: deteccion y reconstruccion de mano en video, con un
    dataset de mas de 2M imagenes in-the-wild. Tampoco reporta resultados por
    tamano de mano.
- **REACH** **[preprint]** [24]: el unico trabajo encontrado sobre exactamente
  este problema. Las camaras estan a 5-10 m y las manos miden ~40 px a 4 m y
  ~20 px a 8 m. HaMeR y WiLoR de una sola vista fallan con manos chicas u
  ocluidas, y sumar features del cuerpo mejora el resultado (14,47 contra
  14,64 mm de PA-MPJPE). No usa degradacion sintetica: captura real
  multi-vista. Sirve como motivacion, no como referencia citable con referato.

### 5. Protocolo concreto propuesto para el proyecto

1. **Medir primero el tamano real de la mano en la captura piloto.** Estimacion
   propia con pinhole `px = f * L / Z`, suponiendo 1080p, FOV horizontal de 70
   grados (f ~ 1371 px) y largo de mano L ~ 0,19 m:
   - Z = 3 m: ~87 px.
   - Z = 5 m: ~52 px.
   - Z = 8 m: ~33 px.
   - En 4K los valores se duplican.

   Estos supuestos hay que validarlos con la captura. Los numeros son
   consistentes con lo que reporta REACH [24].
2. **Entrenamiento:** sobre FreiHAND (y HOGraspNet o DexYCB si el computo da),
   down-up con lado de mano `s` muestreado log-uniforme en [16, tamano
   original]. Interpolacion aleatoria entre area, bilinear y bicubic. Con
   probabilidad p, blur gaussiano, ruido y JPEG en rangos moderados tomados de
   [14][15]. Las versiones degradadas de una misma imagen van a la misma
   particion (plan, seccion 11).
3. **Evaluacion sintetica:** intervalos fijos de lado de mano (16, 24, 32, 48,
   64 px y original). Error 2D normalizado por el tamano de la caja (PCK o
   EPE), y PA-MPJPE si el modelo es 3D.
4. **Evaluacion real:** frames propios a distancia con 21 keypoints 2D anotados
   a mano (el unico ground truth posible a distancia real), reportados por
   intervalo de tamano. COCO-WholeBody y HInt sirven como chequeo extra de
   robustez in-the-wild.
5. **Rama alternativa (recorte guiado por la muneca):** recortar alrededor de
   la muneca corporal en el cuadro a resolucion nativa [1][22], en vez de en
   el cuadro achicado para el modelo de cuerpo. Se compara contra el modelo
   ajustado con degradacion.

## Implicancias para el mapa

- **El experimento central de DL queda bien definido y es factible:** ajustar
  un modelo de mano preentrenado con down-up + degradacion realista sobre
  FreiHAND (con HOGraspNet como fuente con pelota), y comparar tres variantes:
  sin ajuste, ajuste con datos cercanos y ajuste con datos degradados (plan,
  seccion 5.3). La comparacion se hace por tamano de mano en pixeles, sobre
  datos sinteticos y sobre una captura real chica anotada en 2D.
- **La resolucion de captura es una variable de diseno que condiciona el
  experimento.** Si con 4K y el recorte por muneca las manos quedan en 80 px o
  mas, la degradacion aporta poco y el experimento pierde peso. Si quedan en
  20-40 px, es central. Conviene fijar camara, resolucion y distancia antes de
  decidir el experimento, o hacer que el barrido por tamano en pixeles sea el
  resultado en si.
- **La evaluacion a distancia real va a ser 2D.** No hay 3D de referencia a
  distancia sin multi-vista o sensores, y REACH necesito una infraestructura
  dedicada [24]. Esto empuja la salida de mano del corrector hacia 2D o hacia
  descriptores derivados del 2D, con 3D solo como extra.
- **El contacto o lo "haptico" no hace falta para el experimento.** Los mapas
  de contacto de ContactPose y HOGraspNet son un extra posible, no un
  requisito, y ContactPose tiene ademas un riesgo de acceso (suscripcion).
- **Licencias:** todo es no comercial y para investigacion, y MANO pide
  registro. HO-3D y HOGraspNet prohiben modificar y redistribuir. Al repo
  publico solo van scripts de descarga y de degradacion, nunca datos ni
  derivados.
- **Computo:** FreiHAND entra en Colab o Kaggle. DexYCB y HOGraspNet van por
  subconjuntos (por sujeto o por objeto). HaMeR con ViT-H es pesado para ajustar
  en Colab, asi que el modelo base (2D liviano o HaMeR/WiLoR) es una decision
  aparte que depende de este punto.
- **Aporte propio:** no se encontro trabajo con referato que adapte estimadores
  de mano a baja resolucion por degradacion sintetica y lo evalue en tiros
  deportivos. El precedente mas cercano es un preprint [24]. Eso respalda el
  aporte candidato de la seccion 12 del plan, con la salvedad de que la
  busqueda no fue exhaustiva.

## Referencias

1. Brahmbhatt, Tang, Twigg, Kemp, Hays. "ContactPose: A Dataset of Grasps with
   Object Contact and Hand Pose". ECCV 2020.
   https://www.ecva.net/papers/eccv_2020/papers_ECCV/papers/123580358.pdf ,
   https://contactpose.cc.gatech.edu/
2. Zimmermann, Ceylan, Yang, Russell, Argus, Brox. "FreiHAND: A Dataset for
   Markerless Capture of Hand Pose and Shape from Single RGB Images". ICCV 2019.
   https://lmb.informatik.uni-freiburg.de/projects/freihand/ ,
   https://github.com/lmb-freiburg/freihand (tamanos, terminos, `pred.py` con
   la entrada de 224x224)
3. Repositorio ContactPose (licencia, lista de objetos en
   `data/object_names.txt`, descarga y MANO).
   https://github.com/facebookresearch/ContactPose
4. Chao et al. "DexYCB: A Benchmark for Capturing Hand Grasping of Objects".
   CVPR 2021. https://dex-ycb.github.io/ , https://arxiv.org/abs/2104.04631 ,
   https://github.com/NVlabs/dex-ycb-toolkit (clases YCB, 640x480)
5. Cho et al. "Dense Hand-Object (HO) GraspNet with Full Grasping Taxonomy and
   Dynamics". ECCV 2024. https://hograspnet2024.github.io/ ,
   https://arxiv.org/html/2409.04033 (lista de objetos y resolucion),
   https://github.com/UVR-WJCHO/HOGraspNet (terminos y descarga)
6. Hampali, Rad, Oberweger, Lepetit. "HOnnotate: A method for 3D Annotation of
   Hand and Object Poses". CVPR 2020. https://github.com/shreyashampali/ho3d
7. Moon, Yu, Wen, Shiratori, Lee. "InterHand2.6M". ECCV 2020.
   https://mks0601.github.io/InterHand2.6M/ ,
   https://github.com/facebookresearch/InterHand2.6M
8. Taheri, Ghorbani, Black, Tzionas. "GRAB: A Dataset of Whole-Body Human
   Grasping of Objects". ECCV 2020. https://grab.is.tue.mpg.de/
9. Jin et al. "Whole-Body Human Pose Estimation in the Wild". ECCV 2020.
   https://github.com/jin-s13/COCO-WholeBody (y `data_format.md` para los flags
   de validez)
10. Pavlakos et al. "Reconstructing Hands in 3D with Transformers" (HaMeR,
    HInt). CVPR 2024. https://geopavlakos.github.io/hamer/ ,
    https://arxiv.org/html/2312.05251 , config `IMAGE_SIZE: 256` en
    https://github.com/geopavlakos/hamer
11. HInt (anotaciones y descarga). https://github.com/ddshan/hint
12. Hendrycks, Dietterich. "Benchmarking Neural Network Robustness to Common
    Corruptions and Perturbations". ICLR 2019.
    https://github.com/hendrycks/robustness
13. Wang et al. "When Human Pose Estimation Meets Robustness: Adversarial
    Algorithms and Benchmarks". CVPR 2021.
    https://openaccess.thecvf.com/content/CVPR2021/html/Wang_When_Human_Pose_Estimation_Meets_Robustness_Adversarial_Algorithms_and_Benchmarks_CVPR_2021_paper.html ,
    https://arxiv.org/abs/2105.06152
14. Zhang, Liang, Van Gool, Timofte. "Designing a Practical Degradation Model
    for Deep Blind Image Super-Resolution" (BSRGAN). ICCV 2021.
    https://arxiv.org/abs/2103.14006
15. Wang, Xie, Dong, Shan. "Real-ESRGAN: Training Real-World Blind
    Super-Resolution with Pure Synthetic Data". ICCV Workshops 2021.
    https://openaccess.thecvf.com/content/ICCV2021W/AIM/html/Wang_Real-ESRGAN_Training_Real-World_Blind_Super-Resolution_With_Pure_Synthetic_Data_ICCVW_2021_paper.html ,
    https://ar5iv.labs.arxiv.org/html/2107.10833 (parametros de degradacion)
16. Bulat, Yang, Tzimiropoulos. "To learn image super-resolution, use a GAN to
    learn how to do image degradation first". ECCV 2018.
    https://arxiv.org/abs/1807.11458
17. ContactPose en IEEE DataPort (acceso por suscripcion, tamanos de archivos).
    https://ieee-dataport.org/documents/contactpose-part-1
18. Fan et al. "ARCTIC: A Dataset for Dexterous Bimanual Hand-Object
    Manipulation". CVPR 2023. https://arctic.is.tue.mpg.de/
19. Yang et al. "OakInk: A Large-scale Knowledge Repository for Understanding
    Hand-Object Interaction". CVPR 2022. https://oakink.net/
20. Neumann, Vedaldi. "Tiny People Pose". ACCV 2018, LNCS 11365.
    https://doi.org/10.1007/978-3-030-20893-6_35 ,
    https://ora.ox.ac.uk/objects/uuid:8fad928d-f70a-485a-8f26-c4bf12cf114d
21. Wang, Zhang, Zhu, Ge. "Low-resolution Human Pose Estimation". Pattern
    Recognition 126, 108579, 2022. https://doi.org/10.1016/j.patcog.2022.108579 ,
    https://arxiv.org/abs/2109.09090
22. Choutas, Pavlakos, Bolkart, Tzionas, Black. "Monocular Expressive Body
    Regression through Body-Driven Attention" (ExPose). ECCV 2020.
    https://expose.is.tue.mpg.de/
23. Potamias et al. "WiLoR: End-to-end 3D Hand Localization and Reconstruction
    in-the-wild". CVPR 2025. https://rolpotamias.github.io/WiLoR/
24. **[preprint]** Nakamura et al. "REACH: Hand Pose Estimation from Room
    Corners". arXiv:2605.22231, 2026. https://arxiv.org/abs/2605.22231
