# Modelos preentrenados por modulo

**Pregunta.** Que modelos preentrenados conviene usar en cada modulo del corrector
de tiro estatico: deteccion y seguimiento del jugador, pose corporal (2D, 3D
monocular y con dos vistas), pose de mano (incluidos modelos whole-body) y
deteccion de pelota. Para cada uno: salida (formato, keypoints, sistema de
coordenadas), computo, velocidad, licencia, instalacion en Windows/Colab,
facilidad de fine-tuning en PyTorch y desempeno reportado con personas o manos
chicas en la imagen.

**Fuentes.** Repos oficiales (README, LICENSE, codigo), model cards, y papers en
CVF/ECVA/OpenReview/arXiv, revisados el 2026-10-28. Cada afirmacion lleva su
referencia `[n]` (lista al final). La columna "Venue" marca **arXiv** cuando el
trabajo no tiene publicacion con referato: la materia pide referencias con
referato, asi que esos modelos se pueden usar pero conviene citarlos junto a un
trabajo con referato equivalente. Lo marcado **(estimacion)** es razonamiento
propio, no dato de una fuente. Lo marcado **NO VERIFICADO** no se pudo confirmar
en fuente primaria.

**Supuesto de escena (estimacion).** Camara 1080p con unos 60 grados de campo
horizontal (f aprox. 1660 px): un jugador de 1,9 m mide unos 320 px de alto a
10 m y unos 210 px a 15 m. La mano queda en el orden de 15 a 40 px. REACH [42]
mide algo parecido: manos de unos 40 px a 4 m y unos 20 px a 8 m en imagenes de
2704x2028.

---

## Respuesta

| Modulo | 1ra opcion | Backup | Por que |
|---|---|---|---|
| Deteccion del jugador | **RT-DETR** (`rtdetr-l`, API Ultralytics o HF transformers) [2] | **YOLO11 / YOLO26** (Ultralytics) [1], o el detector que trae rtmlib [10] | Un solo tirador grande y camara fija: cualquier detector COCO alcanza. RT-DETR tiene paper con referato (CVPR 2024) y misma API que YOLO; YOLO es mas rapido pero sin paper con referato. |
| Seguimiento | **Ninguno**: caja de mayor confianza por cuadro + suavizado | **ByteTrack** (`bytetrack.yaml` en Ultralytics) [6] | Con un solo tirador el tracking es casi trivial; ByteTrack (ECCV 2022) solo si aparecen otras personas. |
| Pose 2D (cuerpo + manos) | **RTMW** 133 keypoints via **rtmlib** (ONNX, sin mmcv) [12][10] | **ViTPose** via HF transformers [14] | Un solo pase da cuerpo, pies y 21 puntos por mano en pixeles; corre en CPU en Windows; se ajusta en MMPose. ViTPose: referato (NeurIPS 2022), PyTorch puro en HF. |
| Pose 3D con dos vistas | **Triangulacion DLT** (OpenCV) o **Pose2Sim** sobre 2D de RTMPose [28] | Angulos 2D por vista sin triangular (estimacion) | Unico camino a 3D metrico en un marco comun. Exige calibracion, sincronizacion y idealmente 60 fps o mas [28]. |
| Pose 3D monocular | **MotionBERT** (lifting temporal 2D a 3D) [19] | **GVHMR** con camara estatica (`-s`) [23] o **WHAM** [21] | MotionBERT: ICCV 2023, Apache-2.0, PyTorch puro, facil de ajustar. GVHMR/WHAM dan SMPL en marco mundo pero con mas dependencias y licencia SMPL. |
| Mano (2D) | **Mano de RTMW** (dentro del whole-body) o **RTMPose-m hand** [12][10] | **HaMeR** con cajas de mano dadas desde la muneca de RTMW [33] | RTMW tiene la mejor AP de mano reportada en COCO-WholeBody (66,4) y no necesita detector de manos aparte. HaMeR es la opcion 3D (MANO) con codigo de entrenamiento publicado y licencia MIT. |
| Pelota | **E-BARD YOLOv8n** ajustado con cuadros propios [45] | **WASB** (multi-cuadro, pesos de basquet) [47] o YOLO COCO `sports ball` + SAHI [48] | E-BARD YOLOv8n tiene recall de pelota 0,566 contra 0,322 de RF-DETR Nano, pero fue entrenado con transmisiones NBA: esperar caida en nuestras vistas. WASB (BMVC 2023) es el baseline fuerte para pelota chica y rapida. |

Descartes con motivo:

- **MediaPipe (Pose y Hands)**: su propia model card deja fuera de alcance a
  personas a mas de 4 m de la camara [15] y a manos que sostienen objetos o con
  oclusion [32]. Sirve solo como baseline de manos cercanas.
- **WiLoR**: no publica codigo de entrenamiento y sus pesos son CC BY-NC-ND (el
  "ND" complica distribuir un ajuste) [34].
- **OpenPose**: C++/CUDA, sin camino PyTorch para ajustar, licencia propia y
  mantenimiento parado [16].
- **TRAM, EasyMocap, Sapiens**: mas pesados de lo que el problema necesita
  (camara fija, una persona) [22][17].
- **VideoPose3D**: repo archivado en 2023 y licencia CC BY-NC; MotionBERT lo
  reemplaza con el mismo tipo de entrada [18][19].

---

## 1. Deteccion y seguimiento del jugador

### Detectores

| Modelo | Venue | Licencia | COCO AP (mAP50-95) | AP_S (objetos chicos) | Velocidad reportada | Instalacion | Fine-tuning |
|---|---|---|---|---|---|---|---|
| YOLOv8 n/s/m/l/x [1] | sin paper | AGPL-3.0 | 37,3 / 44,9 / 50,2 / 52,9 / 53,9 | l: 35,3; x: 35,7 [2] | A100 TensorRT 0,99 a 3,53 ms | `pip install ultralytics`, Windows OK | Trivial (`model.train`) |
| YOLO11 n/s/m/l/x [1] | sin paper | AGPL-3.0 | 39,5 / 47,0 / 51,5 / 53,4 / 54,7 | NO VERIFICADO | T4 TensorRT 1,5 a 11,3 ms | idem | idem |
| YOLO26 n/s/m/l/x [1] | arXiv 2606.03748 | AGPL-3.0 | 40,9 / 48,6 / 53,1 / 55,0 / 57,5 | NO VERIFICADO (agrega ProgLoss y STAL para objetos chicos) | T4 1,7 a 11,8 ms | idem | idem |
| RT-DETR R18/R34/R50/R101 [2] | CVPR 2024 | Apache-2.0 | 46,5 / 48,9 / 53,1 / 54,3 | R50: 34,8; R101: 36,0 | R18 217 FPS, R50 108 FPS (T4) | Ultralytics `RTDETR(...)` o HF `RTDetrForObjectDetection` | Si, en ambas librerias |
| RF-DETR N/S/M/L [3] | ICLR 2026 | Apache-2.0 (N/S/M/L); PML 1.0 para XL/2XL y tamanos minimos | 48,4 / 53,0 / 54,7 / 56,5 | NO VERIFICADO | N 2,3 ms a 384 px (T4) | `pip install rfdetr` (Python 3.10+) | Si, API propia |
| D-FINE N a X [4] | ICLR 2025 | Apache-2.0 | 42,8 a 55,8 | NO VERIFICADO | 2,1 a 12,9 ms (T4) | repo propio | Si |
| YOLOX Nano a X [5] | arXiv | Apache-2.0 | 25,8 a 51,1 | NO VERIFICADO | NO VERIFICADO | lo trae rtmlib en ONNX [10] | repo sin actividad desde 2023 |

Notas:

- **Salida comun**: cajas `xyxy` en pixeles de la imagen completa, score y clase
  (COCO `person` = 0). No hay sistema de coordenadas adicional.
- **Licencia AGPL de Ultralytics**: Ultralytics declara que todo modelo
  entrenado con su libreria queda bajo AGPL-3.0, y que el uso academico esta
  cubierto si se publica el codigo fuente completo [1]. Como el repo se publica,
  no hay conflicto; si hay que publicar tambien los pesos ajustados, se
  documenta como obtenerlos.
- **Personas chicas**: en COCO, AP_S queda unos 18 puntos debajo del AP general
  (35,3 contra 52,9 en YOLOv8-L) [2]. Con un jugador de 200 a 300 px de alto
  (estimacion de escena) la persona no es un objeto chico en terminos COCO
  (area mayor a 96x96 px), asi que este modulo no es el cuello de botella.

### Trackers

| Tracker | Venue | Licencia | MOT17 test | En Ultralytics |
|---|---|---|---|---|
| ByteTrack [6] | ECCV 2022 | MIT | MOTA 80,3, IDF1 77,3, HOTA 63,1 | `bytetrack.yaml` |
| OC-SORT [7] | CVPR 2023 | MIT | HOTA 63,2, MOTA 78,0, IDF1 77,5 | `ocsort.yaml` |
| BoT-SORT [8] | arXiv | MIT | MOTA 80,5, IDF1 80,2, HOTA 65,0 | `botsort.yaml` |
| TrackTrack [9] | CVPR 2025 | NO VERIFICADO | NO VERIFICADO | `tracktrack.yaml` (default actual) |

Uso: `model.track(source, persist=True, tracker="bytetrack.yaml")`; con camara
fija conviene `gmc_method: none` (sin compensacion de movimiento de camara) [1].

---

## 2. Pose corporal

### 2.1 Backbones 2D

| Modelo | Venue | Keypoints | Entrada / salida | Velocidad | Licencia | Instalacion | Fine-tuning |
|---|---|---|---|---|---|---|---|
| RTMPose [10] | arXiv | COCO-17, Halpe-26, mano-21, cara-106 | Top-down: detector + recorte 256x192 o 384x288; salida 2D en pixeles + score | RTMPose-m: 75,8 AP COCO, 90+ FPS en CPU i7-11700, 430+ FPS en GTX 1660 Ti | Apache-2.0 | **rtmlib**: solo numpy, opencv y onnxruntime, sin PyTorch ni mmcv; CPU/CUDA/MPS | MMPose 1.x + mmcv 2.x: en Colab/Kaggle, fijando versiones |
| RTMW [12] | arXiv | COCO-WholeBody 133 (cuerpo 17, pies 6, cara 68, manos 2x21) | Igual que RTMPose; tambien RTMW3D | NO VERIFICADO | Apache-2.0 codigo; datos de entrenamiento con COCO-WholeBody CC BY-NC [43] | rtmlib | MMPose |
| RTMO [11] | CVPR 2024 | COCO-17 | One-stage (sin detector aparte) | RTMO-l: 74,8 AP, 141 FPS en V100 | Apache-2.0 | rtmlib | MMPose |
| DWPose [13] | ICCVW 2023 | 133 | Top-down | NO VERIFICADO | Apache-2.0 | rtmlib | MMPose |
| ViTPose / ViTPose++ [14] | NeurIPS 2022 / TPAMI 2024 | COCO-17 (++ agrega WholeBody y otros) | Top-down 256x192 | NO VERIFICADO | Apache-2.0 | Repo original fija mmcv 1.3.9 (doloroso); **HF transformers** `VitPoseForPoseEstimation` es PyTorch puro | En HF no hay loss implementada: hay que escribir la loss de heatmaps |
| MediaPipe Pose (BlazePose GHUM) [15] | CVPRW 2020 | 33 | Una persona; landmarks normalizados x, y, z + "world landmarks" en metros con origen entre caderas | Pixel 3 CPU: 44 / 18 / 4 FPS (Lite/Full/Heavy) | Apache-2.0 | `pip install mediapipe`, wheels Windows | Sin camino oficial de ajuste (NO VERIFICADO que no exista) |
| OpenPose [16] | TPAMI 2019 | 25 cuerpo+pies, 2x21 manos, 70 cara | Bottom-up | NO VERIFICADO | No comercial, licencia propia | C++/CUDA; binario Windows | No practico |
| Sapiens [17] | ECCV 2024 | 308 | Top-down 1024x768, 0,3B a 2B parametros | NO VERIFICADO | CC BY-NC 4.0 | "Sapiens-Lite" solo PyTorch | Pesado; solo GPU |

Desempeno a distancia:

- MediaPipe Pose declara fuera de alcance a "personas a mas de 14 pies/4 metros
  de la camara", a escenas con varias personas y a aplicaciones que necesitan
  profundidad metrica; su z es "hasta escala, no metrica" [15]. A 5 a 15 m queda
  fuera del rango documentado.
- Ningun backbone top-down reporta resultados por tamano de persona. Con 200 a
  300 px de alto el recorte nativo de 256x192 queda cerca de escala 1:1
  (estimacion), asi que el cuerpo no deberia degradarse; las manos si (seccion 3).

### 2.2 3D monocular

| Modelo | Venue | Entrada | Salida y marco | Temporal | Licencia | Instalacion | Fine-tuning |
|---|---|---|---|---|---|---|---|
| VideoPose3D [18] | CVPR 2019 | Secuencia 2D COCO (Detectron2 en el demo) | 17 joints H36M, **relativos a la raiz y en espacio camara**; no estima trayectoria global | Conv. temporal 27/81/243 cuadros | CC BY-NC | PyTorch puro; **repo archivado** (2023) | Facil |
| MotionBERT [19] | ICCV 2023 | Secuencia 2D de hasta 243 cuadros, 17 joints orden H36M (x, y, conf); el demo espera JSON Halpe-26 de AlphaPose | 17 joints H36M; por defecto normalizados a [-1, 1] (no metricos), opcion `--pixel` y modo relativo a raiz | Si | Apache-2.0 (codigo); pesos NO VERIFICADO | PyTorch puro | Facil; una sola persona |
| 4DHumans / HMR 2.0 [20] | ICCV 2023 | Recorte 256x256 por cuadro (detector ViTDet de detectron2) | SMPL (orientacion global, pose, betas) + camara debil; vertices y joints en un marco camara con focal fija | No (PHALP para tracking) | MIT codigo; SMPL con registro [27] | detectron2 (dificil en Windows); notebook Colab oficial | Codigo de entrenamiento publicado |
| WHAM [21] | CVPR 2024 | Video; 2D de ViTPose; intrinsecos opcionales | SMPL en marco camara y en marco mundo (`pose_world`, `trans_world`) | Si | MIT; SMPL con registro | Probado solo en Ubuntu, torch 1.11, mmcv 1.3.9, DPVO compilado; repo sin cambios desde 2024-04 | Dificil |
| TRAM [22] | ECCV 2024 | Video | SMPL en marco mundo con escala metrica (SLAM + ZoeDepth); flag de camara estatica | Si | MIT; SMPL con registro | Solo Linux/conda; DROID-SLAM, detectron2, SAM | Dificil |
| GVHMR [23] | SIGGRAPH Asia 2024 | Video; YOLOv8 + ViTPose + features HMR2 | SMPL-X en camara y en marco "gravity-view" mundo; flag `-s` para camara estatica | Si | **No comercial ZJU**; SMPL/SMPL-X con registro | torch 2.3 + pytorch3d, sin mmcv; demo Colab/HF | Posible, pesado |
| CameraHMR [24] | 3DV 2025 | Imagen | SMPL con intrinsecos estimados | No | **Repo sin licencia** (tratar como todos los derechos reservados) | torch 2.0 | No recomendado |
| NLF [25] | NeurIPS 2024 | Imagenes | SMPL/SMPL-X, joints y vertices 3D aparentemente absolutos en camara (unidades NO VERIFICADO) | No | MIT codigo; modelos no comerciales | Un archivo TorchScript (`torch.jit.load`) | No |
| MeTRAbs [26] | T-BIOM 2021 | Imagen | 3D absoluto en camara, varios esqueletos | No | MIT codigo; modelos no comerciales | TensorFlow (PyTorch experimental) | No |

Notas:

- **Ninguno da 3D metrico confiable en un marco de cancha.** Los de lifting
  (VideoPose3D, MotionBERT) dan esqueletos relativos a la raiz y normalizados
  [18][19]; los de malla (HMR 2.0, WHAM, GVHMR) dan SMPL con escala y
  traslacion aproximadas [20][21][23]. Para angulos articulares (codo, rodilla)
  la escala no importa; para distancias y trayectorias si.
- **SMPL** solo se descarga con registro y su licencia permite "investigacion
  cientifica no comercial, educacion no comercial" y prohibe redistribuir el
  archivo del modelo [27]. Un TP de la materia entra; cada integrante se
  registra y el `.pkl` no se commitea.

### 2.3 Dos vistas (lateral + detras)

| Herramienta | Venue | Licencia | Que hace | Requisitos |
|---|---|---|---|---|
| OpenCV DLT (`cv2.triangulatePoints`) [31] | Hartley y Zisserman (libro) | Apache-2.0 | Triangula pares de puntos 2D con matrices de proyeccion 3x4; salida homogenea en el marco mundo | Intrinsecos (`calibrateCamera`, tablero), extrinsecos (`solvePnP` con puntos de la cancha), puntos sin distorsion |
| Pose2Sim [28] | JOSS 2022; Sensors 2021 y 2022 | BSD-3 | Calibracion, 2D con RTMPose (rtmlib), sincronizacion, asociacion, triangulacion ponderada, filtrado, cinematica inversa en OpenSim; salida `.trc` y angulos `.mot` | Minimo 2 vistas; extrinsecos con tablero o con 10+ puntos medidos de la escena; instalacion Windows documentada |
| aniposelib [29] | Cell Reports 2021 | BSD-2 | Calibracion y triangulacion con regularizacion temporal y espacial | Pensado para DeepLabCut, acepta cualquier 2D |
| Learnable Triangulation [30] | ICCV 2019 | MIT | Triangulacion aprendida (algebraica y volumetrica) | Solo Human3.6M, sin mantenimiento; sirve como trabajo relacionado |

Lo que dicen las fuentes sobre dos vistas:

- Pose2Sim acepta dos camaras; su mejor configuracion con dos es frente + 45
  grados, y considera "resultados aceptables" frente + lateral a 90 grados [28].
- La sincronizacion se puede hacer por correlacion de la velocidad vertical de
  keypoints y requiere un movimiento vertical brusco y al menos 5 s de captura;
  advierte que "frecuencias menores a 60 Hz bajan la precision, sobre todo en
  movimientos rapidos" [28].

Analisis (estimacion):

- Con dos vistas no hay redundancia: un keypoint mal detectado en una vista no
  se puede descartar por votacion. En la vista lateral el brazo lejano queda
  ocluido y hay riesgo de cambiar izquierda por derecha; desde atras se
  superponen pelota, cabeza y mano de tiro. Hace falta filtrar por confianza y
  error de reproyeccion e interpolar huecos.
- Un tablero visto por dos camaras a 90 grados queda casi de canto en una de
  ellas: para extrinsecos conviene usar puntos de la cancha (lineas de la zona,
  linea de tiro libre, tablero) con `solvePnP`.
- Sin triangular, cada vista sola ya da los angulos de su plano: la lateral da
  los sagitales (rodilla, codo, angulo de salida) y la de atras el alineamiento
  frontal (apertura del codo, inclinacion lateral).

---

## 3. Pose de mano

| Modelo | Venue | Entrada | Salida y marco | Velocidad | Licencia | Instalacion | Fine-tuning | Manos chicas / oclusion |
|---|---|---|---|---|---|---|---|---|
| MediaPipe Hand Landmarker [32] | CVPRW 2020 | Imagen completa; detector de palma (192x192) y landmarks sobre recorte (224x224) | 21 puntos: x, y normalizados a la imagen, z relativo a la muneca; "world landmarks" en metros con origen en el centro de la mano | Pixel 6: 17 ms CPU, 12 ms GPU | Apache-2.0 | pip, Windows OK | Sin codigo oficial de entrenamiento (NO VERIFICADO que no exista) | Model card: pensado para "manos mostradas prominentemente"; fuera de alcance manos que sostienen objetos u ocluidas; empeora con poca luz y desenfoque |
| RTMPose-m hand [10] | arXiv | Recorte de mano 256x256; detector RTMDet-nano de manos (320x320, 76,0 AP en OneHand10K) | 21 puntos 2D en pixeles + score | NO VERIFICADO | Apache-2.0 | rtmlib | MMPose; entrenado en Hand5 (COCO-WholeBody-Hand, OneHand10K, FreiHand, RHD, Halpe) | 81,5 PCK@0,2 en COCO-WholeBody-Hand |
| Manos de RTMW [12] | arXiv | Recorte de **persona** (no de mano) | 2x21 puntos 2D dentro de los 133 | NO VERIFICADO | Apache-2.0 | rtmlib | MMPose | AP de mano en COCO-WholeBody: RTMW-x 66,4 y RTMW-l 66,3 a 384x288; DWPose-l 62,1; RTMPose-l 57,9; RTMW-l a 256x192: 59,8. El paper atribuye la dificultad a que las manos ocupan una fraccion muy chica de la imagen |
| HaMeR [33] | CVPR 2024 | Detector de personas ViTDet + keypoints ViTPose whole-body; caja de mano = min/max de puntos con confianza > 0,5, exige 4 o mas; se agranda 2x y se lleva a 256 | MANO (pose 48, forma 10): 778 vertices, 21 joints; traslacion de camara con focal fija, convertida a imagen completa | No reportada | MIT codigo; MANO con registro, no comercial [40] | detectron2 + mmcv 1.3.9 + chumpy: dificil en Windows y en Colab moderno | **Si: `train.py` publicado** | Sin analisis por tamano; benchmark HInt con etiquetas de oclusion por punto |
| WiLoR [34] | CVPR 2025 | Imagen completa; detector propio tipo YOLO + refinamiento ViT-L sobre recorte 256 | MANO + camara en imagen completa | Detector 138 a 175 FPS en RTX 4090 | **CC BY-NC-ND 4.0**; detector via Ultralytics (AGPL) | Sin detectron2 ni mmcv; WiLoR-mini por pip | **No hay codigo de entrenamiento** | Robustez a escala y desenfoque solo cualitativa; usa mosaic/mixup para escalas variadas |
| InterWild [35] | CVPR 2023 | Recorte de persona (detector propio no incluido); detecta manos dentro | MANO por mano relativo a la raiz + traslacion relativa entre manos | NO VERIFICADO | CC BY-NC 4.0; **repo archivado** 2025 | MANO con registro | `train.py` publicado | Su "dominio compartido" es normalizacion de escala 2D, no estudia baja resolucion |
| Hamba [36] | NeurIPS 2024 | Recorte de mano | MANO | NO VERIFICADO | CC BY-NC 4.0 | kernels mamba-ssm (dificil en Windows) | Solo inferencia | Sin datos |
| SMPLer-X [37] | NeurIPS 2023 (D&B) | Detector mmdet | SMPL-X | 17 a 36 FPS en V100 | S-Lab no comercial | mmcv-full 1.7.1 | Codigo SLURM | Sin metricas de mano |
| Multi-HMR [38] | ECCV 2024 | Imagen completa, sin detector | SMPL-X en espacio camara | 29 a 126 ms en V100 | NAVER no comercial | PyTorch | `train.py` | Reconoce que las manos son dificiles sin recortes por parte |
| OSX [39] | CVPR 2023 | Detector de personas | SMPL-X + 137 keypoints 2D | NO VERIFICADO | MIT | torch 1.11 | Si | Senala que manos y cara ocupan regiones muy chicas |

Lo que hay sobre manos chicas o lejanas:

- **Ningun modelo candidato reporta precision desglosada por tamano de mano.**
  RTMW es lo mas cercano: AP por parte en COCO-WholeBody y una ablacion donde
  sus modulos PAFPN y HEM suben la AP de mano de 56,4 a 59,9 a 256x192 [12].
- **REACH** [42] (arXiv, mayo 2026) es el unico trabajo encontrado con nuestro
  regimen: camaras fijas en esquinas de una habitacion, manos de unos 40 px a
  4 m y unos 20 px a 8 m. HaMeR y WiLoR ajustados sobre esos datos llegan a unos
  16 mm de PA-MPJPE (a mas de 8 m: HaMeR 16,22 y WiLoR 16,32, contra 14,86 de su
  metodo REACH-Net). Sostiene que los metodos de una sola vista fallan cuando la
  mano es muy chica o esta totalmente ocluida, y que el contexto temporal o del
  cuerpo ayuda.
- **Fan, Ren et al.** [41] (CVPR 2025) estudian reconstruccion de mano en baja
  resolucion con features temporales guiadas por la pose. Resoluciones probadas
  y codigo NO VERIFICADO (paginas CVF devolvieron 403).
- **COCO-WholeBody** [43] solo marca una mano como valida si es "suficientemente
  clara para etiquetar keypoints"; las borrosas u ocluidas quedan con caja y
  puntos en cero. Es decir, el benchmark de mano mas usado **subrepresenta
  justamente las manos chicas**; los numeros de AP de mano no predicen el
  desempeno a 20 px. Anotaciones CC BY-NC 4.0.
- Halpe-FullBody [44] (136 keypoints, 21 por mano) y UBody [39] (parte superior
  del cuerpo) son los otros datasets whole-body que usan DWPose y RTMW.

Analisis (estimacion):

- HaMeR y WiLoR agrandan la caja 2x y la llevan a 256 px: una mano de 15 a
  40 px pasa a una region de 30 a 80 px ampliada 3 a 8 veces. Los datos
  cercanos degradados para el ajuste tienen que imitar ese mismo camino
  (reducir y volver a ampliar), no solo reducir.
- HaMeR exige 4 puntos de mano de ViTPose con confianza > 0,5 para armar la
  caja: con una mano chica y tapada por la pelota puede no haber caja. Darle la
  caja desde la muneca de RTMW evita ese punto de falla.

---

## 4. Deteccion de pelota

### E-BARD (modelos de Giudici et al.) [45]

- **Clases**: basketball (0), hoop (1), player (2), referee (3).
- **Archivos**: `BODD_yolov8n_0001.pt` (Ultralytics YOLOv8n, 6,2 MB, unos 3,15M
  parametros) y `BODD_rf-detr-nano_0000/checkpoint_best_total.pth` (RF-DETR
  Nano, 121 MB, unos 30,5M parametros). No hay ONNX publicado.
- **Entrada**: cuadros 720p llevados a 704x704; la card advierte caida de
  precision con otras resoluciones o relaciones de aspecto.
- **Carga**: `YOLO("BODD_yolov8n_0001.pt").predict(img, imgsz=704)` y
  `RFDETRNano(pretrain_weights=...).predict(img)`.
- **Datos de entrenamiento**: 1.800 cuadros de 60 partidos NBA 2024-25 (30
  equipos), 22.210 cajas de las cuales 1.496 son pelotas; clips de NBA.com a
  720p via BARD. La card dice que el sesgo es hacia **angulos de camara de
  transmision**.
- **Licencia**: CC BY 4.0 (pesos, dataset y repo). Posible tension: los pesos
  YOLOv8n son un ajuste de Ultralytics, que reclama AGPL-3.0 para todo modelo
  entrenado con su libreria [1]; para un repo publico academico no cambia nada.
- **Paper**: el de E-BARD no tiene venue verificado (NO VERIFICADO). El dataset
  base BARD si tiene referato: Computer Vision and Image Understanding (2026),
  articulo 104713.

| Metrica (pelota, test de 180 imagenes) | YOLOv8n | RF-DETR Nano | Fuente |
|---|---|---|---|
| Card, IoU 0,5: precision / recall / F1 | 0,811 / 0,566 / 0,667 | 0,845 / 0,322 / 0,467 | model card |
| Ultralytics `val`: mAP50 / mAP50-95 | 0,692 / 0,368 | NO VERIFICADO | `detection/src/yolo/eval.out` del repo |
| Evaluacion estilo COCO: mAP50 / mAP50-95 / AP_S | 0,523 / 0,256 / 0,305 | 0,302 / 0,127 / 0,136 | `detection/eval/yolo_vs_detr.out` del repo |

La pelota es la clase mas debil en ambos modelos (jugador YOLOv8n: mAP50-95
0,847) y la card lo dice explicitamente para YOLOv8n. Las dos cifras de mAP50
de YOLOv8n difieren porque salen de evaluadores distintos.

### Alternativas

| Opcion | Venue | Licencia | Que aporta |
|---|---|---|---|
| COCO `sports ball` (clase 32) con cualquier detector COCO [1][49] | COCO: ECCV 2014 | segun detector | Sin entrenamiento; no hay AP por clase oficial (NO VERIFICADO); no vio pelotas de basquet tapadas por manos ni con desenfoque |
| WASB [47] | BMVC 2023 | MIT | Heatmaps sobre 3 cuadros consecutivos a 288x512; incluye basquet (clips NBA): F1 82,6 / AP 77,1 con tolerancia de 4 px, contra TrackNetV2 78,8 / 64,6. Pesos de basquet publicados |
| TrackNet [46] | AVSS 2019 | NO VERIFICADO | Heatmap multi-cuadro para pelota chica y rapida (tenis); antecedente de WASB |
| SAHI [48] | ICIP 2022 | MIT | Inferencia por recortes para objetos chicos; compatible con Ultralytics, RT-DETR, HF. No resuelve oclusion por manos ni desenfoque |

---

## Referencias

Venue entre corchetes. **arXiv** = sin referato verificado.

1. Ultralytics. YOLOv8, YOLO11 y YOLO26: documentacion y licencia. https://docs.ultralytics.com/models/ , https://www.ultralytics.com/license . YOLOv8 y YOLO11 sin paper; YOLO26: arXiv 2606.03748 [**arXiv**]. Trackers: https://docs.ultralytics.com/modes/track/
2. Zhao et al. DETRs Beat YOLOs on Real-time Object Detection. [CVPR 2024]. https://openaccess.thecvf.com/content/CVPR2024/html/Zhao_DETRs_Beat_YOLOs_on_Real-time_Object_Detection_CVPR_2024_paper.html , https://github.com/lyuwenyu/RT-DETR
3. Robinson et al. RF-DETR: Neural Architecture Search for Real-Time Detection Transformers. [ICLR 2026]. https://arxiv.org/abs/2511.09554 , https://github.com/roboflow/rf-detr
4. Peng et al. D-FINE. [ICLR 2025]. https://github.com/Peterande/D-FINE
5. Ge et al. YOLOX: Exceeding YOLO Series in 2021. [**arXiv** 2107.08430]. https://github.com/Megvii-BaseDetection/YOLOX
6. Zhang et al. ByteTrack: Multi-Object Tracking by Associating Every Detection Box. [ECCV 2022]. https://github.com/FoundationVision/ByteTrack
7. Cao et al. Observation-Centric SORT. [CVPR 2023]. https://github.com/noahcao/OC_SORT
8. Aharon et al. BoT-SORT. [**arXiv** 2206.14651]. https://github.com/NirAharon/BoT-SORT
9. Shim et al. Focusing on Tracks for Online Multi-Object Tracking (TrackTrack). [CVPR 2025]. https://github.com/kamkyu94/TrackTrack
10. Jiang et al. RTMPose: Real-Time Multi-Person Pose Estimation based on MMPose. [**arXiv** 2303.07399]. https://github.com/open-mmlab/mmpose/tree/main/projects/rtmpose ; rtmlib: https://github.com/Tau-J/rtmlib
11. Lu et al. RTMO: Towards High-Performance One-Stage Real-Time Multi-Person Pose Estimation. [CVPR 2024]. https://openaccess.thecvf.com/content/CVPR2024/html/Lu_RTMO_Towards_High-Performance_One-Stage_Real-Time_Multi-Person_Pose_Estimation_CVPR_2024_paper.html
12. Jiang et al. RTMW: Real-Time Multi-Person 2D and 3D Whole-body Pose Estimation. [**arXiv** 2407.08634]. https://arxiv.org/abs/2407.08634
13. Yang et al. Effective Whole-body Pose Estimation with Two-stages Distillation (DWPose). [ICCV 2023 Workshops]. https://arxiv.org/abs/2307.15880
14. Xu et al. ViTPose. [NeurIPS 2022]; ViTPose++ [TPAMI 2024]. https://github.com/ViTAE-Transformer/ViTPose ; HF: https://huggingface.co/docs/transformers/model_doc/vitpose
15. Bazarevsky et al. BlazePose: On-device Real-time Body Pose tracking. [CVPR 2020 Workshops]. https://arxiv.org/abs/2006.10204 ; model card: https://storage.googleapis.com/mediapipe-assets/Model%20Card%20BlazePose%20GHUM%203D.pdf
16. Cao et al. OpenPose. [TPAMI 2019]. https://github.com/CMU-Perceptual-Computing-Lab/openpose
17. Khirodkar et al. Sapiens: Foundation for Human Vision Models. [ECCV 2024]. https://github.com/facebookresearch/sapiens
18. Pavllo et al. 3D human pose estimation in video with temporal convolutions and semi-supervised training (VideoPose3D). [CVPR 2019]. https://github.com/facebookresearch/VideoPose3D
19. Zhu et al. MotionBERT: A Unified Perspective on Learning Human Motion Representations. [ICCV 2023]. https://github.com/Walter0807/MotionBERT
20. Goel et al. Humans in 4D: Reconstructing and Tracking Humans with Transformers (HMR 2.0). [ICCV 2023]. https://github.com/shubham-goel/4D-Humans
21. Shin et al. WHAM: Reconstructing World-grounded Humans with Accurate 3D Motion. [CVPR 2024]. https://github.com/yohanshin/WHAM
22. Wang et al. TRAM: Global Trajectory and Motion of 3D Humans from in-the-wild Videos. [ECCV 2024]. https://github.com/yufu-wang/tram
23. Shen et al. World-Grounded Human Motion Recovery via Gravity-View Coordinates (GVHMR). [SIGGRAPH Asia 2024]. https://github.com/zju3dv/GVHMR
24. Patel y Black. CameraHMR. [3DV 2025]. https://github.com/pixelite1201/CameraHMR
25. Sarandi y Pons-Moll. Neural Localizer Fields for Continuous 3D Human Pose and Shape Estimation. [NeurIPS 2024]. https://github.com/isarandi/nlf
26. Sarandi et al. MeTRAbs: Metric-Scale Truncation-Robust Heatmaps for Absolute 3D Human Pose Estimation. [IEEE T-BIOM 2021]. https://github.com/isarandi/metrabs
27. Loper et al. SMPL: A Skinned Multi-Person Linear Model. [ACM TOG / SIGGRAPH Asia 2015]. Licencia: https://smpl.is.tue.mpg.de/modellicense.html
28. Pagnon et al. Pose2Sim. [JOSS 7(77):4362, 2022]; Robustness [Sensors 2021]; Accuracy [Sensors 2022]. https://github.com/perfanalytics/pose2sim
29. Karashchuk et al. Anipose. [Cell Reports 36(13), 2021]. https://github.com/lambdaloop/aniposelib
30. Iskakov et al. Learnable Triangulation of Human Pose. [ICCV 2019]. https://github.com/karfly/learnable-triangulation-pytorch
31. Hartley y Zisserman. Multiple View Geometry in Computer Vision, 2da ed. Cambridge University Press, 2004. OpenCV `triangulatePoints`: https://github.com/opencv/opencv/blob/4.x/modules/calib3d/include/opencv2/calib3d.hpp
32. Zhang et al. MediaPipe Hands: On-device Real-time Hand Tracking. [CVPR 2020 Workshops]. https://arxiv.org/abs/2006.10214 ; model card: https://storage.googleapis.com/mediapipe-assets/Model%20Card%20Hand%20Tracking%20(Lite_Full)%20with%20Fairness%20Oct%202021.pdf
33. Pavlakos et al. Reconstructing Hands in 3D with Transformers (HaMeR). [CVPR 2024]. https://github.com/geopavlakos/hamer
34. Potamias et al. WiLoR: End-to-end 3D Hand Localization and Reconstruction in-the-wild. [CVPR 2025]. https://github.com/rolpotamias/WiLoR
35. Moon. Bringing Inputs to Shared Domains for 3D Interacting Hands Recovery in the Wild (InterWild). [CVPR 2023]. https://github.com/facebookresearch/InterWild
36. Dong et al. Hamba: Single-view 3D Hand Reconstruction with Graph-guided Bi-Scanning Mamba. [NeurIPS 2024]. https://github.com/humansensinglab/Hamba
37. Cai et al. SMPLer-X: Scaling Up Expressive Human Pose and Shape Estimation. [NeurIPS 2023 Datasets and Benchmarks]. https://github.com/caizhongang/SMPLer-X
38. Baradel et al. Multi-HMR: Multi-Person Whole-Body Human Mesh Recovery in a Single Shot. [ECCV 2024]. https://github.com/naver/multi-hmr
39. Lin et al. One-Stage 3D Whole-Body Mesh Recovery with Component Aware Transformer (OSX, introduce UBody). [CVPR 2023]. https://github.com/IDEA-Research/OSX
40. Romero et al. Embodied Hands: Modeling and Capturing Hands and Bodies Together (MANO). [ACM TOG / SIGGRAPH Asia 2017]. Licencia: https://mano.is.tue.mpg.de/license.html
41. Fan, Ren et al. Pose-Guided Temporal Enhancement for Robust Low-Resolution Hand Reconstruction. [CVPR 2025]. https://cvpr.thecvf.com/virtual/2025/poster/32923
42. Nakamura et al. REACH: Hand Pose Estimation from Room Corners. [**arXiv** 2605.22231, 2026]. https://arxiv.org/abs/2605.22231
43. Jin et al. Whole-Body Human Pose Estimation in the Wild (COCO-WholeBody). [ECCV 2020]. https://github.com/jin-s13/COCO-WholeBody
44. Fang et al. AlphaPose: Whole-Body Regional Multi-Person Pose Estimation and Tracking in Real-Time (Halpe-FullBody). [TPAMI 2022]. https://github.com/Fang-Haoshu/Halpe-FullBody
45. Giudici et al. E-BARD: modelos https://huggingface.co/GabrieleGiudici/E-BARD-detection-models , dataset https://huggingface.co/datasets/GabrieleGiudici/E-BARD-detection , repo https://github.com/GabrieleGiudic/E-BARD (paper sin venue verificado). Base: Giudici, Maurino y Zuccolotto, BARD [Computer Vision and Image Understanding, 2026, 104713]. https://github.com/GabrieleGiudic/BARD
46. Huang et al. TrackNet: A Deep Learning Network for Tracking High-speed and Tiny Objects in Sports Applications. [IEEE AVSS 2019]. https://arxiv.org/abs/1907.03698
47. Tarashima et al. Widely Applicable Strong Baseline for Sports Ball Detection and Tracking (WASB). [BMVC 2023]. https://github.com/nttcom/WASB-SBDT
48. Akyon et al. Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection (SAHI). [ICIP 2022]. https://github.com/obss/sahi
49. Lin et al. Microsoft COCO: Common Objects in Context. [ECCV 2014]. https://cocodataset.org

---

## Implicancias para el mapa

**Para la tarea de baselines.**

- Correr un solo stack de inferencia sobre la captura piloto: rtmlib con RTMW
  (persona + 133 keypoints) y los dos pesos de E-BARD. Todo corre en CPU con
  onnxruntime/Ultralytics en Windows, sin mmcv, asi que el baseline no depende
  de Colab.
- Medir primero el **tamano real de la mano en pixeles** en los videos piloto:
  decide si la mano es recuperable (REACH sugiere que a unos 20 px todavia se
  obtiene algo, con ajuste y contexto) y fija el rango de degradacion del
  experimento de manos.
- MediaPipe queda solo como baseline de manos **cercanas**: su model card
  excluye explicitamente nuestro escenario (mas de 4 m, mano con pelota).
- Evaluar la pelota sobre cuadros propios antes de decidir: los numeros de
  E-BARD son de transmisiones NBA y la pelota ya es su clase mas debil ahi.

**Para el experimento de deep learning.**

- El candidato mas viable para el componente ajustado es la **mano 2D**:
  RTMPose-hand o la cabeza de mano de RTMW ajustados en MMPose (Colab/Kaggle,
  mmcv fijado), exportados a ONNX para rtmlib. HaMeR es la alternativa 3D
  (MANO, `train.py` publicado) pero pide etiquetas 3D o MANO y mas computo.
  WiLoR no sirve para ajustar.
- La metrica tiene que ir **desglosada por tamano de mano en pixeles** (PCK por
  rango de tamano). Ningun modelo publica esa curva, asi que es un aporte
  medible en si mismo.
- COCO-WholeBody no etiqueta manos poco claras: no sirve como test de manos
  chicas. Hace falta un set propio (aunque sea chico) de manos reales a
  distancia anotadas a mano, como ya preve el plan.
- La degradacion sintetica debe reproducir el camino del modelo (reducir y
  volver a ampliar al recorte de entrada), no solo reducir.
- Plan B de bajo riesgo para el componente ajustado: **ajustar el detector de
  pelota E-BARD con cuadros propios** de las vistas fijas. Es casi seguro que
  hara falta igual, tiene metrica clara (AP, recall cerca de la liberacion) y
  se entrena en minutos con Ultralytics.

**Para la arquitectura del pipeline.**

- **Interfaz comun 2D**: keypoints COCO-WholeBody 133 en pixeles por cuadro y
  por vista, con score. Todos los modulos 3D (lifting, triangulacion, HaMeR)
  consumen eso o cajas derivadas de eso.
- **3D es una decision de captura, no de modelo.** El unico 3D metrico en marco
  de cancha sale de dos vistas calibradas y sincronizadas (Pose2Sim/DLT), y
  eso fija el protocolo: calibracion con puntos de la cancha, senal de sync al
  inicio y 60 fps o mas. Si la captura no puede garantizarlo, el pipeline
  deberia trabajar con **angulos 2D por vista** (lateral = plano sagital,
  detras = plano frontal) y usar MotionBERT solo para angulos 3D relativos.
- Las salidas 3D monoculares no son comparables entre si sin conversion:
  MotionBERT da esqueleto normalizado relativo a la raiz, HMR/WHAM/GVHMR dan
  SMPL en marcos de camara con focal supuesta, HaMeR da MANO en el marco de su
  recorte. Unir cuerpo 3D y mano 3D requiere alinear por la muneca y no se
  resuelve con solo superponerlos.
- **Licencias**: todo lo recomendado es apto para uso academico. SMPL y MANO
  exigen registro individual y no se redistribuyen: no se commitean ni los
  modelos parametricos ni los pesos; el README documenta como obtenerlos. AGPL
  de Ultralytics no molesta porque el repo se publica completo.
- **Entorno**: inferencia local por ONNX (rtmlib, Ultralytics); entrenamiento y
  modelos con dependencias compiladas (mmcv, detectron2, pytorch3d) solo en
  Colab/Kaggle.
- **Citas**: RTMPose y RTMW son arXiv; citarlos junto a RTMO (CVPR 2024),
  DWPose (ICCVW 2023) y COCO-WholeBody (ECCV 2020). Ultralytics YOLO no tiene
  paper con referato: si se usa, citar RT-DETR (CVPR 2024) como detector
  principal o como referencia equivalente.
