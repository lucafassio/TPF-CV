# TP final — Análisis de la técnica de tiro estático en básquet

**Materia:** Visión Artificial I308 · Universidad de San Andrés  
**Última actualización:** 28 de octubre de 2026  
**Estado:** idea reformulada; planificación y definición técnica pendientes.

Este documento organiza la idea actual del proyecto, la información disponible y el trabajo pendiente. Es la referencia de la nueva propuesta dentro de esta carpeta. Los documentos anteriores se conservan como antecedentes; las alternativas de reconocimiento de rebotes, equipos y dorsales no forman parte del alcance actual.

## 1. Idea central

Desarrollar un sistema que analice videos de una persona realizando un tiro estático de básquet. El sistema debería detectar al jugador, estimar su estructura esqueletal en 3D y estimar la postura y el movimiento de la mano, incluso cuando esta ocupe una región pequeña de la imagen por la distancia a la cámara.

La integración de esas señales permitiría identificar las fases del tiro y analizar su ejecución. El objetivo final es construir un **“corrector” de tiro estático** que pueda ofrecer devoluciones sobre la técnica.

Ese objetivo se desarrollará de manera progresiva: primero obtener detecciones y estimaciones utilizables, después integrar y analizar el movimiento, y finalmente evaluar qué correcciones pueden justificarse con los datos y criterios disponibles.

## 2. Lo que ya acordamos

- El foco es el **tiro estático**, no el análisis de partidos completos.
- La propuesta se organiza conceptualmente en **tres componentes o “tres redes”**: detección del jugador, estimación del esqueleto 3D y estimación de la mano.
- Se comenzará por estudiar la detección de manos a corta distancia.
- Se buscará un dataset de manos, mencionado inicialmente como **“dataset háptico”**.
- Se explorará transformar los ejemplos de manos cercanas para representar su apariencia a mayor distancia de cámara.
- Se contempla realizar **fine-tuning**, es decir, ajustar un modelo preentrenado para la tarea de manos a distancia.
- Se integrará la información corporal y de la mano para detectar fases y analizar la técnica del tiro.
- Se incorporará un detector preentrenado de pelota como apoyo para localizar la liberación y relacionar el movimiento de la pelota con la mano y el cuerpo. Se probarán los modelos de E-BARD identificados previamente.
- La detección del aro se evaluará como un extra para contextualizar la trayectoria y explorar el resultado del tiro cuando sea observable.
- Se analizarán los resultados y las limitaciones de cada etapa y del sistema completo.

**Todavía no está decidido** qué modelos o datasets se usarán definitivamente, cuántas cámaras habrá ni cómo se implementará la integración. E-BARD queda identificado como candidato concreto para la detección auxiliar de pelota y, como extra, de aro. Las tres redes son una organización inicial del problema, no una arquitectura definitiva ni la obligación de entrenar tres modelos desde cero.

## 3. Objetivos

### Objetivo general

Investigar la integración de detección de personas, estimación de pose corporal 3D y estimación de manos para analizar las fases y la técnica de un tiro estático de básquet desde video.

### Objetivos específicos

1. Detectar y localizar al jugador que realiza el tiro.
2. Estimar su estructura esqueletal en 3D a lo largo de la secuencia.
3. Obtener una referencia de detección o estimación de manos a corta distancia.
4. Adaptar el componente de manos a las condiciones de captura a distancia.
5. Asociar la mano detectada con el jugador y con la muñeca correspondiente.
6. Integrar las señales en una secuencia temporal coherente.
7. Identificar las fases del tiro y los instantes relevantes que puedan observarse.
8. Evaluar qué información permite describir la técnica y qué criterios adicionales hacen falta para recomendar correcciones.
9. Probar la detección de pelota y medir su utilidad para localizar la liberación y describir su movimiento respecto de la mano.
10. Como extra, evaluar la detección del aro y su utilidad para contextualizar la trayectoria y el resultado observable del tiro.

## 4. Componentes del sistema

| Componente | Función prevista | Salida esperada | Pendiente principal |
|---|---|---|---|
| 1. Detección del jugador | Localizar a la persona que realiza el tiro | Región del jugador por cuadro y, si hace falta, identidad temporal | Elegir y probar un detector |
| 2. Pose corporal 3D | Estimar postura y movimiento del cuerpo | Articulaciones 3D y señales de confianza cuando el modelo las provea | Elegir método, referencia de coordenadas y forma de evaluación |
| 3. Mano | Localizar la mano y estimar su postura o puntos articulares | Región de la mano, puntos y confianza según el modelo elegido | Definir salida 2D o 3D, dataset y adaptación a distancia |
| Auxiliar: pelota | Detectar y seguir la pelota para apoyar la localización de la liberación | Cajas, confianza y trayectoria 2D cuando pueda mantenerse | Probar pesos E-BARD y validar continuidad y oclusiones en videos propios |
| Extra: aro | Localizar el objetivo y contextualizar la trayectoria | Caja del aro y posición relativa de la pelota en imagen | Evaluar detección y visibilidad; definir si permite analizar el resultado |
| Integración y análisis | Combinar cuerpo, mano y señal auxiliar de pelota a lo largo del tiempo | Secuencia integrada, fases y descriptores del tiro | Resolver correspondencias, coordenadas y evaluación temporal |

Los tres componentes centrales se complementan con detección auxiliar de pelota y, como extra, de aro. Un mismo detector podría aportar jugador, pelota y aro si funciona adecuadamente; esta organización no obliga a usar una red independiente por objeto ni a entrenar otro modelo desde cero. La integración y el análisis pueden necesitar reglas, seguimiento o procesamiento temporal adicionales.

### Flujo conceptual

```text
Video del tiro estático
        |
Detección del jugador
        |
        +--> Estimación del esqueleto corporal 3D --+
        |                                          |
        +--> Localización y estimación de la mano --+
                                                   |
                              Integración corporal y de la mano
                                                   |
                                   Detección de fases del tiro
                                                   |
                                      Análisis de la técnica
                                                   |
                           Devolución, si hay criterios validados
```

El detector auxiliar de pelota se ejecutará sobre el video y aportará señales a la integración y a la detección de fases. La detección del aro se conectará al análisis de trayectoria y resultado como una extensión opcional.

Este diagrama representa dependencias conceptuales. Aún no fija si los modelos recibirán el cuadro completo, un recorte del jugador o un recorte específico de la mano.

### Detector candidato de pelota y extra de aro

Se propone probar los modelos preentrenados de [E-BARD detection models](https://huggingface.co/GabrieleGiudici/E-BARD-detection-models), identificados en la investigación previa: **YOLOv8n y RF-DETR Nano**, documentados para pelota, aro, jugadores y árbitros. El [repositorio de E-BARD](https://github.com/GabrieleGiudic/E-BARD) y el [dataset de detección](https://huggingface.co/datasets/GabrieleGiudici/E-BARD-detection) quedan como referencias del recurso.

**Estado del recurso:** se había revisado su documentación y una muestra del dataset; los pesos no se habían descargado ni ejecutado. Su rendimiento en nuestros videos de tiro estático sigue pendiente de comprobación. La primera prueba reutilizará pesos publicados; cualquier ajuste posterior se decidirá según los errores observados.

- **Pelota, auxiliar previsto:** obtener detecciones y una trayectoria 2D cuando sea posible, relacionarlas con la mano y estimar un intervalo de liberación. La separación aparente en una imagen puede ser ambigua por perspectiva u oclusión; el instante se contrastará con anotaciones manuales.
- **Aro, extra:** aprovechar la clase correspondiente del mismo detector si resulta útil, sin exigir otra red. Explorar posición relativa pelota–aro y resultado visible del tiro. Una caja del aro y una trayectoria 2D no bastan por sí solas para asegurar enceste ni reconstruir una trayectoria 3D.
- **Prueba inicial:** comparar los candidatos sobre una muestra corta, registrar cobertura, falsos positivos, pérdidas cerca de la mano, continuidad temporal y tiempo de inferencia; seleccionar el que resulte adecuado para el equipo y las capturas.

## 5. Línea de trabajo de manos: de cerca a distancia

### 5.1. Dataset de partida

La idea es buscar un dataset de manos capturadas de cerca que permita entrenar o adaptar un estimador. El nombre **“háptico” se conserva como lo mencionado en la conversación**, pero todavía no identifica un dataset concreto ni confirma qué tipo de datos contiene.

Al seleccionar el recurso habrá que verificar:

- Si contiene imágenes o videos utilizables por el modelo visual.
- Si incluye localización, articulaciones 2D, articulaciones 3D u otras anotaciones.
- Si incluye manos interactuando con objetos y oclusiones relevantes.
- Qué resolución, cámaras, participantes y diversidad de poses ofrece.
- Qué condiciones de acceso y uso tiene.

Si el recurso contiene señales táctiles o de contacto, habrá que determinar si también ofrece imágenes y etiquetas compatibles con nuestra tarea. No damos por confirmada esa compatibilidad.

### 5.2. Transformación para representar mayor distancia

La propuesta inicial es **escalar la mano para que ocupe menos píxeles**, aproximando su apariencia desde una cámara más alejada. Se evaluarán también transformaciones de resolución, desenfoque, compresión y contexto visual cuando sean pertinentes.

Reducir el tamaño es una hipótesis de adaptación que debe probarse: no equivale por sí solo a reproducir una captura real a distancia. Volver a ampliar un recorte pequeño tampoco recupera automáticamente el detalle perdido.

Las transformaciones deben mantener coherentes las etiquetas. Para una primera simulación de menor resolución aparente, se puede reducir y reinsertar la imagen o región de mano en un lienzo compatible con la entrada del modelo, transformando las coordenadas 2D correspondientes. No se deben escalar las coordenadas físicas 3D como si se cambiara el tamaño real de la mano. El procedimiento concreto dependerá del dataset y de la representación del modelo.

### 5.3. Ajuste fino y comparación

El experimento candidato es comparar:

1. Un modelo preentrenado sin adaptación.
2. El mismo modelo ajustado con los datos cercanos disponibles.
3. El mismo modelo ajustado con datos transformados para representar menor tamaño aparente.

Se intentará evaluar las variantes sobre **capturas reales a distancia**, además de los ejemplos transformados. Eso permitirá comprobar si la adaptación se transfiere al escenario del proyecto.

## 6. Integración de cuerpo y mano

“Unir” los componentes implica resolver al menos lo siguiente:

- **Correspondencia:** determinar a qué jugador y a qué lado del cuerpo pertenece cada mano.
- **Tiempo:** mantener las predicciones alineadas con los mismos cuadros del video.
- **Coordenadas:** convertir las salidas de los recortes a una referencia compatible. Si cuerpo y mano producen 3D, verificar origen, unidades, orientación y escala antes de combinarlos.
- **Continuidad:** tratar detecciones faltantes, oclusiones y cambios bruscos entre cuadros.
- **Confianza:** identificar cuándo la información es insuficiente para analizar un movimiento.

Como primera integración se propone usar la muñeca corporal para orientar la búsqueda de la mano y superponer las salidas sobre el video. Las detecciones de pelota se alinearán con esos mismos cuadros y coordenadas de imagen para analizar su separación de la mano; cuando falten detecciones, se registrará la incertidumbre. La posición del aro se incorporará solo en los experimentos del extra. Una reconstrucción 3D conjunta y consistente requerirá una validación específica; no queda resuelta solo por mostrar ambas predicciones juntas.

## 7. Fases del tiro y análisis técnico

Como esquema inicial de trabajo se proponen las siguientes fases:

1. Preparación.
2. Elevación y armado.
3. Lanzamiento y liberación.
4. Seguimiento del gesto.

**Son categorías provisionales.** La definición final, sus límites y el tratamiento del instante de liberación deberán fijarse con bibliografía y un protocolo de anotación. Si la liberación no puede observarse con claridad, habrá que registrar esa incertidumbre. Se incorpora la detección de pelota como herramienta auxiliar para estimar la liberación y contrastarla con las señales de cuerpo y mano. Su aporte se medirá comparando la localización temporal con y sin esta señal. El aro queda como extra y no condiciona la detección de las fases corporales.

Entre las variables candidatas a estudiar están la trayectoria de la muñeca, la relación entre hombro, codo y muñeca, el movimiento corporal y la postura de la mano durante el lanzamiento y el seguimiento. No se han fijado ángulos ideales ni umbrales de corrección.

Detectar fases, describir una ejecución y calificar su calidad son tareas diferentes. La consistencia entre tiros no demuestra por sí sola una buena técnica, y el enceste tampoco constituye una etiqueta suficiente de técnica correcta. Para ofrecer correcciones habrá que definir criterios y contar con referencias o anotaciones apropiadas, idealmente revisadas por una persona con conocimiento técnico del deporte.

## 8. Plan de trabajo por etapas

| Etapa | Trabajo | Entregable o evidencia para avanzar |
|---|---|---|
| 1. Manos cercanas | Precisar el dataset y probar un modelo de manos | Ejemplos, cobertura, errores y definición de la salida |
| 2. Jugador y cuerpo 3D | Probar detección de persona y pose sobre videos de tiro estático | Secuencias visualizadas y registro de articulaciones utilizables |
| 2b. Pelota y extra de aro | Probar detectores E-BARD en la captura piloto y seguimiento de pelota; explorar aro si es visible | Video con cajas, cobertura, pérdidas, costo e intervalos de liberación contrastados manualmente |
| 3. Manos a distancia | Construir transformaciones, ajustar el modelo y comparar variantes | Resultados por tamaño aparente y capturas reales cuando estén disponibles |
| 4. Integración | Asociar cuerpo y mano e incorporar pelota; alinear tiempos y coordenadas | Video integrado y registro de fallos de correspondencia y detecciones faltantes |
| 5. Fases | Definir etiquetas temporales y comparar referencias con y sin pelota | Comparación con anotaciones de fases y error temporal de liberación |
| 6. Análisis técnico | Definir descriptores y criterios de devolución | Mediciones interpretables y ejemplos revisados |
| 7. Evaluación y presentación | Comparar variantes y analizar errores | Resultados cuantitativos, visualizaciones, informe y demostración |

Las etapas 1 y 2 pueden avanzar de forma independiente. No se asignan fechas ni horas definitivas hasta conocer los datos, el equipo y los resultados de las primeras pruebas.

## 9. Información y materiales que ya tenemos

### Información de esta reformulación

Contamos con la definición conceptual del objetivo, los tres componentes, la propuesta de adaptar manos cercanas a distancia y la intención de integrar todo para detectar fases y analizar el tiro. **No se presentaron resultados experimentales nuevos para esta arquitectura en la conversación.**

### Antecedentes documentados en la carpeta

| Material | Información recuperable | Estado frente a la nueva idea |
|---|---|---|
| [Revisión de candidatos de básquet](Revision_basquet_I308.md) | Propuesta anterior de fases del tiro libre, anotación temporal y evaluación por persona | Antecedente útil; la nueva idea amplía el foco a cuerpo 3D y mano |
| `evidencia_basquet/spl_sample_0.json` y `spl_sample_1.json` | El informe anterior registra dos muestras de secuencias 3D de cuerpo y pelota de SPL | Posible material exploratorio; no constituye referencia de videos propios |
| Referencia a PoseShot en la revisión anterior | Antecedente de detección de fases del tiro libre | Acceso a videos no confirmado en ese informe; requiere revisión para el nuevo alcance |
| [Estado anterior de la idea de básquet](Estado_idea_basquet_I308.md) | Investigación de acciones, rebotes e identidad y resumen de requisitos académicos | Se conserva como historial; su objetivo principal no es el actual |
| Modelos de detección E-BARD enlazados en la sección 4 | Candidatos YOLOv8n y RF-DETR Nano para pelota, aro y jugador | Recurso identificado; pesos pendientes de descarga, ejecución y evaluación en tiros estáticos |
| Archivos de BARD y E-BARD | Material reunido para reconocimiento de acciones y detección en partidos | No se asume que provea etiquetas de mano o pose 3D para este proyecto |

Esta tabla resume lo registrado en documentos existentes, sin una nueva verificación externa de sus fuentes. La existencia de archivos o antecedentes no demuestra que sean suficientes para entrenar o evaluar el sistema propuesto.

### Recursos y condiciones registrados anteriormente

Los informes previos mencionan tres integrantes, 16 GB de RAM del sistema y acceso a GPU cuya memoria no estaba determinada. Son antecedentes de planificación que deben confirmarse antes de elegir modelos y presupuesto de entrenamiento.

También registran entregables de informe, código y póster con defensa, y la necesidad de plantear un aporte propio y un alcance evaluable. Los requisitos exactos y la aprobación de esta reformulación deben cotejarse con la consigna vigente y la cátedra.

## 10. Datos que faltan para el nuevo proyecto

- Un dataset concreto de manos y sus anotaciones verificadas.
- Videos de tiro estático adecuados para observar cuerpo y mano.
- Ejemplos reales con diferentes distancias o tamaños aparentes de mano.
- Anotaciones de fases y, si se pretende medir precisión 3D, una referencia 3D compatible.
- Criterios y etiquetas de técnica para evaluar las devoluciones del corrector.
- Una muestra anotada de pelota e intervalos de liberación para evaluar el detector y su aporte temporal.
- Para el extra de aro: capturas donde se vean aro y llegada de la pelota, con cajas y resultado anotados si se evalúa esa tarea.

Como primera captura piloto se propone una persona por escena, cámara fija y cuerpo completo visible. La posición de cámara, cantidad de cámaras, resolución, frecuencia de cuadros, distancia y número de participantes siguen abiertos. El tiro libre puede ser un escenario inicial, pero **tiro estático no queda restringido todavía a tiro libre**.

## 11. Evaluación propuesta

Las métricas se elegirán según las etiquetas disponibles; no se fijan metas numéricas sin una prueba inicial.

| Parte | Qué queremos comprobar | Evaluación candidata |
|---|---|---|
| Jugador | Que se localice al tirador | Cobertura y calidad de localización frente a cajas anotadas |
| Cuerpo 3D | Que la pose sea útil y consistente | Error 3D solo si existe referencia compatible; análisis visual y estabilidad como diagnósticos complementarios |
| Mano | Que la adaptación ayude a distancia | Error de puntos 2D o 3D según las etiquetas, cobertura y resultados por tamaño en píxeles |
| Pelota | Que se localice y aporte a identificar la liberación | Calidad de cajas, cobertura, pérdidas temporales y error de liberación con y sin pelota |
| Aro (extra) | Que se localice el objetivo y aporte contexto observable | Calidad de cajas; si se implementa resultado, evaluarlo por separado frente a etiquetas manuales |
| Integración | Que mano y cuerpo correspondan | Frecuencia de asociaciones correctas, pérdidas y discontinuidades |
| Fases | Que se localicen las etapas del gesto | F1 por fase y error temporal de límites frente a anotaciones |
| Devolución técnica | Que el análisis coincida con criterios definidos | Comparación con etiquetas o revisión experta; sin esa referencia, limitar conclusiones a descripción |

Para medir generalización entre personas se propone separar entrenamiento, validación y prueba por participante. Las versiones transformadas de una misma imagen o secuencia deben permanecer en la misma partición. El conjunto de prueba real a distancia se reservará para evaluar, sin utilizarlo para ajustar transformaciones o modelos.

## 12. Posible aporte e hipótesis de investigación

**Aporte candidato, aún no confirmado:** estudiar si la adaptación de un modelo de manos mediante transformaciones de escala y degradación visual mejora su utilidad al integrarlo con pose corporal para analizar tiros estáticos a distancia.

Preguntas posibles:

- ¿La adaptación mejora la estimación de la mano en capturas reales a distancia frente al modelo sin adaptar?
- ¿La información de la mano aporta a la detección de fases respecto de usar solo el cuerpo?
- ¿En qué tamaños aparentes y condiciones de oclusión deja de ser útil la mano?

La novedad y el alcance académico requieren revisar trabajos previos. No damos por demostrado que la integración sea nueva ni que el ajuste fino vaya a producir una mejora.

## 13. Riesgos y decisiones pendientes

| Punto | Por qué afecta al proyecto | Decisión o comprobación necesaria |
|---|---|---|
| Mano pequeña | Puede haber pocos píxeles para estimar dedos | Medir tamaño aparente y calidad en una captura piloto |
| Oclusión por pelota o cuerpo | Puede ocultar los puntos más relevantes | Evaluar visibilidad y definir tratamiento de faltantes |
| Diferencia entre datos cercanos y tiros reales | Las transformaciones podrían transferirse poco | Comparar con ejemplos reales a distancia |
| Pose 3D | Depende del método y de las condiciones de cámara | Definir si será monocular o multicámara y cómo se validará |
| Pelota pequeña, rápida u oculta | Puede perderse justo en la liberación | Medir pérdidas, desenfoque y error temporal; permitir intervalos inciertos |
| Aro y resultado (extra) | Perspectiva y oclusiones pueden volver ambiguo el enceste | Exigir visibilidad y anotaciones antes de concluir el resultado |
| Unión de modelos | Pueden producir coordenadas incompatibles | Definir una representación común |
| Corrección técnica | Requiere criterios más allá de detectar puntos | Determinar qué devoluciones podrán validarse |
| Alcance y recursos | Integrar todos los componentes puede exceder el plazo | Medir una primera referencia y priorizar un experimento central |

## 14. Alcance progresivo y próximos pasos

**Visión completa:** jugador + cuerpo 3D + mano a distancia + pelota auxiliar + integración + fases + devolución técnica. **Extra:** aro y análisis del resultado observable del tiro.

**Primer hito propuesto:** ejecutar los componentes sobre una muestra corta de tiros y comprobar si la mano y las articulaciones corporales contienen información suficiente; probar también el detector de pelota y su utilidad cerca de la liberación. Si el aro es visible, registrar su detección como exploración del extra. Este hito permite evaluar la viabilidad antes de comprometer un entrenamiento extenso.

**Recorte experimental posible:** concentrar el aporte en la adaptación de manos a distancia y medir su efecto sobre una tarea definida de análisis del tiro. Si las correcciones no pueden validarse, la salida deberá describir las fases y mediciones disponibles, conservando el corrector como objetivo posterior.

Próximas acciones:

1. Identificar qué se quiso señalar con “dataset háptico” y verificar su contenido.
2. Reunir una primera muestra de video representativa de la distancia de uso.
3. Elegir modelos candidatos para los tres componentes centrales y ejecutar una referencia. En paralelo, descargar y probar los pesos de detección E-BARD, evaluar pelota y registrar aro como extra.
4. Definir la representación y el experimento de adaptación de manos.
5. Medir visibilidad, errores y costo para cerrar un alcance concreto.
6. Revisar bibliografía y presentar la reformulación a la cátedra.

## 15. Resumen de la propuesta para reutilizar

El proyecto propone analizar la técnica de tiro estático en básquet mediante la integración de tres componentes de visión artificial: detección del jugador, estimación de pose corporal 3D y estimación de la mano. Se investigará la adaptación de un modelo de manos a condiciones de captura a distancia, partiendo de datos cercanos y transformaciones que representen un menor tamaño aparente. La información corporal y de la mano se combinará con un detector auxiliar de pelota, inicialmente con modelos preentrenados de E-BARD, para identificar fases del tiro y estudiar su ejecución, especialmente la liberación. Como extra se evaluará detectar el aro para contextualizar la trayectoria y explorar el resultado observable del tiro. El objetivo final es ofrecer devoluciones sobre la técnica, cuyo alcance dependerá de la calidad de las estimaciones y de los criterios de evaluación que puedan validarse.
