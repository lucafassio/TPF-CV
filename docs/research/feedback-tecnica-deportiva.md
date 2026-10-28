# Feedback automatico de tecnica deportiva

Pregunta (issue #6): como generan correcciones los sistemas publicados que
analizan tecnica deportiva desde video o pose (basquet y otros gestos cerrados),
que formato de devolucion usan y como validan que una correccion es correcta,
en especial con pocas etiquetas expertas.

Convenciones: cada afirmacion lleva la referencia entre corchetes (ver
[Referencias](#referencias)). **[arXiv]** marca trabajos sin version con
referato verificada; no usarlos como respaldo principal en el informe.
"Correccion" se usa en el sentido de `GLOSSARY.md`: devolucion sobre la
tecnica, nunca sobre el resultado.

## Respuesta

La literatura usa cuatro familias de enfoques, que en la practica se combinan:

1. **Reglas sobre variables biomecanicas**: se miden angulos, distancias o
   tiempos sobre la pose y se comparan con umbrales; cada regla violada es una
   correccion con texto asociado [PoseTrainer, Tenis-Reglas]. Interpretable y
   sin entrenamiento, pero los umbrales hay que justificarlos.
2. **Comparacion contra un movimiento de referencia**: se alinea el gesto del
   usuario con el de un experto (DTW u otro alineamiento por fases) y se
   reportan las partes del cuerpo o fases que mas difieren [AIFit, Golf-DMSM,
   Tenis-Jindo, Dance-VR, CoachMe]. La referencia puede ser un solo experto o
   una distribucion estadistica de varios ("coach estadistico" con un parametro
   de exigencia) [AIFit].
3. **Modelos aprendidos**: clasificadores de errores por tipo [Ogata-Squat,
   Fitness-AQA] o regresores de calidad (AQA) que predicen el puntaje de un
   juez [Pirsiavash-AQA, AQA-7, MTL-AQA, CoRe, FineDiving]. Los regresores dan
   un numero, no una correccion; solo unos pocos derivan feedback del modelo
   (gradiente del puntaje respecto de las articulaciones) [Pirsiavash-AQA].
4. **Generacion de texto con modelos de lenguaje**: modelos video-lenguaje
   entrenados con comentarios de expertos [ExpertAF, MTL-AQA] o con pares
   referencia-usuario [CoachMe, PoseFix]. Necesitan miles de ejemplos con texto
   experto y se evaluan con metricas de texto o jueces automaticos, no con
   acuerdo experto sobre la correccion.

**Para un corrector de tiro libre con poco etiquetado, el enfoque que encaja es
el hibrido 1+2**: un catalogo cerrado de correcciones, cada una definida como
*variable medible + fase del tiro + direccion del desvio*, cuyo umbral se ancla
en (a) la literatura biomecanica y (b) una banda de referencia estimada sobre
tiros de tiradores competentes, con un parametro de tolerancia global al estilo
de AIFit. El alineamiento temporal (por eventos de fase, o DTW dentro de cada
fase) sirve para comparar contra la referencia y para la visualizacion, no
para decidir por si solo si hay error. Las razones:

- **Los clasificadores aprendidos piden demasiadas etiquetas.** Fitness-AQA
  usa del orden de 1.600 a 3.600 videos etiquetados por entrenadores para
  sentadilla y aun asi obtiene F1 de 0,41 a 0,53 en el error sutil "rodillas
  hacia adentro" [Fitness-AQA]. En condiciones controladas (camara fija, una
  persona), en cambio, la pose de modelos preentrenados alcanza para detectar
  errores [Fitness-AQA, Ogata-Squat]. El tiro libre con angulos prescriptos
  esta en el caso controlado.
- **Los regresores AQA dependen de puntajes de jueces** que no existen para
  tiros libres, y su salida es un puntaje, no una correccion. Ademas mezclan
  facilmente tecnica con resultado (lo que el mapa excluye).
- **La generacion con LLM no es validable con un solo experto**: ExpertAF usa
  Ego-Exo4D (comentarios de 52 expertos) y evalua con BLEU/METEOR/ROUGE mas
  5 evaluadores humanos por escenario [ExpertAF, Ego-Exo4D]; CoachMe evalua con
  G-Eval, un juez automatico [CoachMe]. Un LLM sirve solo como capa de redaccion
  sobre hallazgos estructurados ya decididos por reglas.
- **Las reglas y la referencia producen correcciones verificables**: cada
  correccion apunta a un valor medido y a una banda, lo que permite validarla
  por partes (medicion correcta, umbral razonable, acuerdo del experto).

Para validar con pocas etiquetas, el patron mas aprovechable es combinar:
**errores inducidos** (el tirador ejecuta a proposito un error del catalogo,
lo que da la etiqueta gratis, como en el dataset de Waseda) [Ogata-Squat,
Fitness-AQA], **acuerdo con el experto sobre un subconjunto** (kappa o
coincidencia top-k de partes del cuerpo) [Golf-DMSM, Tenis-Jindo], y
**consistencia de la correccion frente a una medicion de referencia** (misma
correccion calculada con pose estimada vs. pose de mayor calidad) [AIFit].

## Detalle

### 1. Reglas sobre variables biomecanicas

- **Pose Trainer** (fitness, 4 ejercicios con mancuernas): normaliza los
  keypoints de OpenPose y aplica umbrales sobre angulos entre vectores; por
  ejemplo, si el angulo brazo-torso supera 35 grados en el curl, avisa que el
  brazo rota de mas. Los umbrales salen del analisis de videos anotados
  propios, y el texto de feedback dice que umbral se excedio y como mejorar
  [PoseTrainer] **[arXiv]**.
- **Saque de tenis con reglas** (Applied Sciences, 2026): MediaPipe Pose,
  angulos articulares 3D, fases detectadas por umbrales y un sistema experto
  de reglas que emite la correccion. Se valido con un cuasi-experimento de
  8 semanas sobre 82 principiantes: los grupos con feedback mejoraron mas
  que el entrenamiento convencional (+30,5 y +24,2 vs +15,5 puntos en la
  escala de calidad de saque) [Tenis-Reglas]. Es validacion por efecto en el
  aprendizaje, cara en tiempo y participantes.
- **Pose Tutor** (yoga, pilates, kung fu): clasifica la postura y, con una
  verosimilitud de angulos por clase, identifica las articulaciones mal
  formadas y sugiere la correccion; las explicaciones se validaron con
  estudios de usuario con expertos del dominio [PoseTutor].
- Para basquet no se encontro con referato un sistema de correccion de tiro
  libre validado contra expertos. PoseShot (Scientific Reports, 2026)
  clasifica fases del tiro libre con MediaPipe y angulos de 8 articulaciones,
  pero no genera correcciones y sus datos no son publicos [PoseShot]. El
  estudio de realidad aumentada para tiro libre (CHI 2021) da feedback visual
  en tiempo real (angulos y trayectoria) y lo evalua con un diseno
  intra-sujeto con tiradores con experiencia [AR-FreeThrow].

Fuente de los umbrales: en todos los casos los umbrales vienen de datos
anotados propios o de conocimiento experto; la biomecanica del tiro libre
(que variables y rangos) es materia de otro ticket del mapa y no se resume
aca.

### 2. Comparacion contra una referencia

- **AIFit** (CVPR 2021): reconstruye pose 3D, segmenta repeticiones y compara
  la ejecucion del alumno con estandares aprendidos de entrenadores; un
  parametro global regula cuan critico es el "coach estadistico" (ajustable al
  nivel del alumno o a la precision esperada de la pose). El feedback es texto
  en lenguaje natural con anclaje visual espacio-temporal. Lo validan
  comparando el feedback calculado con pose estimada contra el calculado con
  captura de movimiento, sin expertos en el lazo [AIFit, Fit3D].
- **Golf, similitud por fases** (Sensors, 2025): divide el swing en 7 fases
  detectadas por extremos de velocidad de muneca y cadera, e integra la
  diferencia entre trayectorias articulares normalizadas por escala corporal
  dentro de cada fase; DTW + coseno es la linea de base. Validacion: 3
  instructores certificados puntuaron similitud de pares (escala de 5), con
  kappa 0,71 respecto de la medida [Golf-DMSM]. La mejora sobre DTW es pequena
  (separacion 0,092 vs 0,090), y no reportan acuerdo de coaches para DTW.
- **Saque de tenis, comparacion con clip estandar** (Int. J. Racket Sports
  Science, 2023): BlazePose, un clip elegido como estandar y puntajes de
  diferencia por parte del cuerpo. Con 2 jugadores, un coach certificado marco
  manualmente que partes se movian distinto; esas partes estuvieron entre las
  3 de mayor diferencia en 8 de 12 condiciones [Tenis-Jindo]. Es un protocolo
  de validacion barato y aplicable con un solo experto.
- **Danza en realidad virtual** (IEEE TLT, 2011): el alumno imita a un
  profesor virtual, el sistema captura y compara su movimiento y devuelve
  feedback; estudios de usuario reportan mejora de habilidad [Dance-VR].
- **CoachMe** (ACL 2025): genera instrucciones comparando el movimiento del
  alumno con uno de referencia en aspectos temporales y fisicos (patinaje
  artistico y boxeo) [CoachMe]. Ver seccion 4 por su evaluacion.
- **Pose Trainer** tambien usa DTW + vecino mas cercano para clasificar
  correcto/incorrecto, con F1 0,73 a 1,0 sobre 16 a 36 videos por ejercicio
  [PoseTrainer] **[arXiv]**. La salida es binaria: DTW decide si se parece,
  no que corregir.

Patron comun: la referencia da *donde* difiere el gesto (fase, parte del
cuerpo), pero no si esa diferencia es un error o un estilo valido. Eso lo
resuelve una regla, un umbral de tolerancia o el experto.

### 3. Modelos aprendidos

**Clasificadores de errores por tipo.**

- **Ogata et al.** (CVPRW 2019): matrices de distancias entre articulaciones
  3D en el tiempo, clasificadas con una CNN 1D, para errores de sentadilla
  (rodillas adentro, espalda redondeada, sentadilla corta, etc.). El dataset
  de Waseda tiene errores *actuados a proposito* por el sujeto
  [Ogata-Squat, Fitness-AQA].
- **Fitness-AQA** (ECCV 2022): videos reales de gimnasio, errores anotados por
  2 entrenadores profesionales, preentrenamiento autosupervisado para reducir
  la dependencia de etiquetas. Aun asi usa miles de clips etiquetados y el F1
  en errores sutiles queda bajo (0,41 a 0,53 en rodillas adentro). Los propios
  autores senalan que en condiciones simples la pose de modelos preentrenados
  funciona bien y que su ventaja aparece en condiciones no controladas
  [Fitness-AQA].

**Regresores de calidad (AQA).**

- **Pirsiavash et al.** (ECCV 2014): regresion de caracteristicas de pose
  (transformadas de frecuencia de las trayectorias) al puntaje de jueces en
  clavados y patinaje; el feedback sale del modelo aprendido y se muestra como
  flechas sobre las articulaciones. Supera a un humano no experto ordenando
  atletas, pero queda lejos de los jueces [Pirsiavash-AQA].
- **AQA-7** (WACV 2019, 1.106 muestras de 7 deportes olimpicos) y **MTL-AQA**
  (CVPR 2019, 1.412 clavados con puntaje, accion y comentario) evaluan con
  correlacion de rangos contra los jueces [AQA-7, MTL-AQA].
- **CoRe** (ICCV 2021) y **FineDiving** (CVPR 2022) puntuan relativo a un
  ejemplar: comparan el video con otro de referencia, y FineDiving lo hace
  paso a paso del procedimiento con atencion cruzada entre pasos [CoRe,
  FineDiving]. Es la version aprendida de "comparar contra referencia".
- **Am I a Baller?** (ICCV 2017, basquet en primera persona): aprende a
  evaluar jugadores a partir de *pares* de videos donde un experto indica cual
  es mejor, adaptandose al criterio de ese evaluador [Baller].

Todos estos necesitan cientos o miles de muestras con puntaje experto y
devuelven un puntaje o una clase; ninguno resuelve por si solo la correccion
concreta para un gesto nuevo.

### 4. Generacion de texto con modelos de lenguaje

- **Ego-Exo4D** (CVPR 2024): 52 expertos con experiencia de entrenadores
  comentaron los videos pausando cada vez que tenian algo que decir (unas 7
  veces por minuto, 4 oraciones de media), con 2 a 5 expertos por video y
  117.812 comentarios; incluye basquet. Define estimacion de competencia del
  demostrador (4 niveles) y de la demostracion ("buena ejecucion" vs
  "necesita mejorar", localizado en el tiempo) [Ego-Exo4D].
- **ExpertAF** (CVPR 2025): con Llama3-70B resume cada comentario de
  Ego-Exo4D en una oracion y etiqueta 6 regiones (cabeza, hombros, manos,
  brazos, piernas, salto) como "a mejorar" / "correcto"; arma pares
  novato-experto alineados por PA-MPJPE y entrena un modelo video-lenguaje
  que devuelve texto experto y una pose 3D corregida. En basquet trabaja
  jump shots, forma de tiro, follow-through y bandejas; no tiros libres.
  Evaluacion: BLEU-4, METEOR, ROUGE-L, error de pose y un estudio de
  preferencia con 5 evaluadores por escenario (escala 1-4, 250 de 1.272
  muestras de prueba) [ExpertAF].
- **CoachMe** (ACL 2025): instrucciones comparando alumno y referencia,
  adaptadas a cada deporte con pocos datos; evaluacion con G-Eval (juez LLM),
  donde supera a GPT-4o [CoachMe].
- **PoseFix** (ICCV 2023): pares de poses 3D con texto que describe como
  pasar de una a otra; resuelve "generar texto correctivo a partir de la
  diferencia entre dos poses" y la tarea inversa [PoseFix].
- **MTL-AQA** incluye generacion de comentario como tarea auxiliar del
  puntaje [MTL-AQA].

Leccion para el TP: el texto se puede generar desde una plantilla a partir de
la correccion estructurada (como PoseFix muestra que la diferencia entre poses
determina el texto). Un LLM agrega fluidez, no validez.

### 5. Formatos de presentacion

| Formato | Ejemplos | Comentario |
|---|---|---|
| Texto por regla violada | PoseTrainer, Tenis-Reglas | Simple; requiere plantillas por correccion |
| Texto con anclaje espacio-temporal | AIFit, ExpertAF | Frase + instante + articulacion resaltada |
| Flechas o articulaciones resaltadas sobre el esqueleto | Pirsiavash-AQA, PoseTutor | Senala donde y hacia donde corregir |
| Pose o video de referencia corregido al lado | ExpertAF (pose generada o recuperada), Dance-VR | Comparacion visual lado a lado |
| Curvas de una variable vs referencia por fase | Golf-DMSM | Util para explicar el umbral |
| Visualizacion en tiempo real (AR o pantalla) | AR-FreeThrow | Fuera del alcance del TP |
| Puntaje o nivel | AQA-7, Ego-Exo4D | No es una correccion |

### 6. Como validan las correcciones

| Estrategia | Ejemplos | Costo en etiquetas | Que demuestra |
|---|---|---|---|
| Errores inducidos/actuados | Waseda (Ogata-Squat) | Bajo: la etiqueta es la instruccion | Que el sistema detecta errores conocidos; sesgo a errores exagerados [Fitness-AQA] |
| Etiquetas de error por expertos | Fitness-AQA (2 entrenadores) | Alto | Precision/recall por tipo de error |
| Acuerdo experto en un subconjunto | Golf-DMSM (3 coaches, kappa 0,71), Tenis-Jindo (1 coach, 8/12 top-3) | Bajo a medio | Que lo senalado coincide con lo que ve un experto |
| Comparaciones por pares | Baller | Bajo por etiqueta | Orden relativo segun un evaluador |
| Medicion de referencia vs estimada | AIFit (pose estimada vs mocap) | Requiere medicion de mejor calidad | Que la pose estimada no cambia la correccion |
| Estudio de usuario / preferencia | PoseTutor, ExpertAF, Dance-VR | Medio | Utilidad percibida, no correccion correcta |
| Efecto en el aprendizaje | Tenis-Reglas (8 semanas, 82 personas) | Muy alto | Que el feedback mejora la tecnica |
| Metricas de texto o juez LLM | ExpertAF (BLEU, etc.), CoachMe (G-Eval) | Requiere textos de referencia | Parecido al texto experto, no validez |
| Errores sinteticos en esqueleto | EGPA [arXiv] | Nulo | Aumentacion; validez dependiente del simulador |

## Implicancias para el mapa

**Catalogo de correcciones.**

- Definir cada correccion como tupla cerrada: *fase* (de las fases del
  `Plan`), *variable medible* desde los angulos fijos, *direccion* del desvio,
  *umbral o banda de referencia* con su fuente (literatura o tiros de
  referencia) y *texto plantilla*. Si una correccion no se puede escribir asi,
  queda fuera del catalogo.
- Mantener el catalogo chico (del orden de 5 a 8 correcciones) y elegir solo
  variables observables con la calidad de pose esperada a la distancia de
  captura; la mano entra solo en correcciones donde su estimacion sea
  confiable.
- Variaciones de estilo legitimas y zurdos: usar una banda de tolerancia con
  parametro global de exigencia (AIFit) en lugar de un "tiro ideal" unico, y
  espejar las variables para zurdos. Esto responde parte del punto abierto
  del mapa sobre estilos.
- El resultado del tiro no entra en ninguna banda ni umbral: la referencia se
  construye con tiros de buena tecnica segun el experto, no con tiros
  encestados.

**Formato de salida.**

- Salida estructurada por tiro: lista de correcciones con fase, instante,
  variable, valor medido, banda de referencia y confianza (de la pose), mas
  una frase plantilla por correccion. Cuando la confianza es baja, no emitir
  correccion y decirlo (alineado con la seccion de riesgos del `Plan`).
- Visualizacion para el demo/poster: esqueleto superpuesto con la articulacion
  de la correccion resaltada en el instante relevante, y comparacion lado a
  lado con un tiro de referencia alineado por fase. Opcional: curva de la
  variable con la banda.
- Un LLM, si se usa, solo reescribe la salida estructurada; no decide
  correcciones ni se evalua como parte del corrector.

**Evaluacion end-to-end con poco etiquetado** (punto abierto del mapa).

- Separar en tres niveles y reportar cada uno: (1) **medicion**: error de las
  variables del catalogo contra medicion manual sobre una muestra; (2)
  **deteccion de la correccion**: precision/recall por correccion sobre tiros
  con **errores inducidos** (el tirador ejecuta a proposito un error del
  catalogo; la etiqueta es la instruccion) y sobre tiros "correctos";
  (3) **acuerdo experto**: el integrante con experiencia en basquet revisa a
  ciegas un subconjunto y marca que corregiria; reportar acuerdo (kappa o
  coincidencia top-k como en Golf-DMSM y Tenis-Jindo), aclarando que es un
  solo evaluador.
- Consecuencia para el plan de datos: los errores inducidos requieren grabar
  tiros propios controlados. Esto mueve la captura propia de "fallback" a
  "necesaria para validar el corrector", aunque sea en pequena escala. Los
  datos publicos siguen sirviendo para pose, fases y referencia.
- Los errores inducidos tienden a ser exagerados [Fitness-AQA]; reportar esa
  limitacion y, si hay tiempo, incluir tiros naturales etiquetados por el
  experto.
- El componente de deep learning propio no deberia ser el corrector: con las
  etiquetas disponibles un clasificador de errores no es defendible
  [Fitness-AQA]. El aporte entrenado queda aguas arriba (manos, pose o fases)
  y el corrector se evalua como consumidor de esas senales.

## Referencias

Con referato salvo indicacion **[arXiv]**.

- **[AIFit]** M. Fieraru, M. Zanfir, S. C. Pirlea, V. Olaru, C. Sminchisescu.
  "AIFit: Automatic 3D Human-Interpretable Feedback Models for Fitness
  Training". CVPR 2021, pp. 9919-9928. doi:10.1109/CVPR46437.2021.00979.
  https://openaccess.thecvf.com/content/CVPR2021/html/Fieraru_AIFit_Automatic_3D_Human-Interpretable_Feedback_Models_for_Fitness_Training_CVPR_2021_paper.html
  (detalles tomados del resumen y de https://fit3d.imar.ro/)
- **[Fit3D]** Dataset de AIFit: https://fit3d.imar.ro/
- **[Fitness-AQA]** P. Parmar, A. Gharat, H. Rhodin. "Domain
  Knowledge-Informed Self-Supervised Representations for Workout Form
  Assessment". ECCV 2022. https://arxiv.org/abs/2202.14019 (cifras de las
  secciones 4 y 5 y Tabla 2)
- **[Ogata-Squat]** R. Ogata, E. Simo-Serra, S. Iizuka, H. Ishikawa.
  "Temporal Distance Matrices for Squat Classification". CVPR Workshops
  2019, pp. 2533-2542. doi:10.1109/CVPRW.2019.00309.
  https://openaccess.thecvf.com/content_CVPRW_2019/html/CVSports/Ogata_Temporal_Distance_Matrices_for_Squat_Classification_CVPRW_2019_paper.html
- **[PoseTrainer]** S. Chen, R. R. Yang. "Pose Trainer: Correcting Exercise
  Posture using Pose Estimation". arXiv:2006.11718, 2020. **[arXiv]**
- **[PoseTutor]** B. Dittakavi et al. "Pose Tutor: An Explainable System for
  Pose Correction in the Wild". CVPR Workshops 2022.
  doi:10.1109/CVPRW56347.2022.00398.
  https://openaccess.thecvf.com/content/CVPR2022W/CVSports/html/Dittakavi_Pose_Tutor_An_Explainable_System_for_Pose_Correction_in_the_CVPRW_2022_paper.html
  (detalles tomados del resumen)
- **[Pirsiavash-AQA]** H. Pirsiavash, C. Vondrick, A. Torralba. "Assessing
  the Quality of Actions". ECCV 2014, LNCS 8694, pp. 556-571.
  doi:10.1007/978-3-319-10599-4_36.
  https://people.csail.mit.edu/hpirsiav/quality.html
- **[AQA-7]** P. Parmar, B. T. Morris. "Action Quality Assessment Across
  Multiple Actions". WACV 2019, pp. 1468-1476.
  doi:10.1109/WACV.2019.00161. https://arxiv.org/abs/1812.06367
- **[MTL-AQA]** P. Parmar, B. T. Morris. "What and How Well You Performed? A
  Multitask Learning Approach to Action Quality Assessment". CVPR 2019.
  https://arxiv.org/abs/1904.04346
- **[CoRe]** X. Yu, Y. Rao, W. Zhao, J. Lu, J. Zhou. "Group-Aware
  Contrastive Regression for Action Quality Assessment". ICCV 2021,
  pp. 7919-7928.
  https://openaccess.thecvf.com/content/ICCV2021/html/Yu_Group-Aware_Contrastive_Regression_for_Action_Quality_Assessment_ICCV_2021_paper.html
- **[FineDiving]** J. Xu, Y. Rao, X. Yu, G. Chen, J. Zhou, J. Lu.
  "FineDiving: A Fine-Grained Dataset for Procedure-Aware Action Quality
  Assessment". CVPR 2022, pp. 2949-2958.
  doi:10.1109/CVPR52688.2022.00296.
  https://openaccess.thecvf.com/content/CVPR2022/html/Xu_FineDiving_A_Fine-Grained_Dataset_for_Procedure-Aware_Action_Quality_Assessment_CVPR_2022_paper.html
- **[Baller]** G. Bertasius, H. S. Park, S. X. Yu, J. Shi. "Am I a Baller?
  Basketball Performance Assessment from First-Person Videos". ICCV 2017.
  doi:10.1109/ICCV.2017.239.
  https://openaccess.thecvf.com/content_ICCV_2017/papers/Bertasius_Am_I_a_ICCV_2017_paper.pdf
- **[Ego-Exo4D]** K. Grauman et al. "Ego-Exo4D: Understanding Skilled Human
  Activity from First- and Third-Person Perspectives". CVPR 2024.
  https://www.cs.utexas.edu/~grauman/papers/ego-exo4d-CVPR2024.pdf
  (secciones 3.3 y 5.3)
- **[ExpertAF]** K. Ashutosh, T. Nagarajan, G. Pavlakos, K. Kitani,
  K. Grauman. "ExpertAF: Expert Actionable Feedback from Video". CVPR 2025,
  pp. 13582-13594. doi:10.1109/CVPR52734.2025.01268.
  https://openaccess.thecvf.com/content/CVPR2025/html/Ashutosh_ExpertAF_Expert_Actionable_Feedback_from_Video_CVPR_2025_paper.html
  (detalles de metodo y evaluacion tomados de https://arxiv.org/html/2408.00672v3)
- **[CoachMe]** W.-H. Yeh et al. "CoachMe: Decoding Sport Elements with a
  Reference-Based Coaching Instruction Generation Model". ACL 2025 (Long
  Papers), pp. 29126-29151. https://arxiv.org/abs/2509.11698
- **[PoseFix]** G. Delmas, P. Weinzaepfel, F. Moreno-Noguer, G. Rogez.
  "PoseFix: Correcting 3D Human Poses with Natural Language". ICCV 2023.
  doi:10.1109/ICCV51070.2023.01379.
  https://openaccess.thecvf.com/content/ICCV2023/papers/Delmas_PoseFix_Correcting_3D_Human_Poses_with_Natural_Language_ICCV_2023_paper.pdf
- **[Golf-DMSM]** S.-S. Lee, J.-H. Choi, J. Byun, K.-I. Hwang. "Dynamic Golf
  Swing Analysis Framework Based on Efficient Similarity Assessment".
  Sensors 25(22):7073, 2025. https://pmc.ncbi.nlm.nih.gov/articles/PMC12656346/
- **[Tenis-Jindo]** T. Jindo et al. "Detection of similarities and
  differences within the same shot movement using artificial
  intelligence-based performance analysis: An example of a tennis service".
  International Journal of Racket Sports Science 5(1):34-46, 2023.
  doi:10.30827/ijrss.33247
- **[Tenis-Reglas]** D. Li, J. Sun, J. Kuang, G. Wang. "Monocular 3D Tennis
  Serve Analysis and Rule-Based Feedback: System Design and Quasi-Experimental
  Validation". Applied Sciences, 2026. doi:10.3390/app16136485 (cifras del
  resumen; no se verifico el texto completo)
- **[Dance-VR]** J. C. P. Chan, H. Leung, J. K. T. Tang, T. Komura. "A
  Virtual Reality Dance Training System Using Motion Capture Technology".
  IEEE Transactions on Learning Technologies 4(2):187-195, 2011.
  doi:10.1109/TLT.2010.27 (detalles tomados del resumen)
- **[PoseShot]** W.-C. Hsu et al. "PoseShot: hybrid CNN-BiLSTM transformer
  model for free throw action recognition via pose analysis". Scientific
  Reports 16:11478, 2026. doi:10.1038/s41598-026-41025-0.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC13057263/
- **[AR-FreeThrow]** T. Lin, R. Singh, Y. Yang, C. Nobre, J. Beyer,
  M. A. Smith, H. Pfister. "Towards an Understanding of Situated AR
  Visualization for Basketball Free-Throw Training". CHI 2021.
  https://arxiv.org/abs/2104.04118
- **[EGPA]** "Error-Guided Pose Augmentation: Enhancing Rehabilitation
  Exercise Assessment through Targeted Data Generation".
  arXiv:2506.09833, 2025. **[arXiv]**

Limites de esta revision: AIFit, Pose Tutor, Dance-VR y Tenis-Reglas se
revisaron a nivel de resumen y paginas oficiales (el texto completo no fue
accesible); el detalle de como Pirsiavash et al. calculan el feedback
(derivada del puntaje respecto de las articulaciones) proviene de resumenes
que lo citan y conviene confirmarlo en el PDF antes de citarlo en el informe.
