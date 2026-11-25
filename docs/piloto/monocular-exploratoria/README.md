# Evaluación exploratoria de una cámara

Se compararon RTMW 2D, MotionBERT Lite original y MotionBERT Lite con las cinco capas de salida reajustadas sobre SPL. Se usaron los mismos 61 tiros en seis tandas. El registro identifica 30 normales y 31 con consignas deliberadas, anotadas después de grabar. [Registro de la sesión](https://github.com/lucafassio/TPF-CV/tree/main/docs/grabacion)

Cada método recibió solo una vista para estimar la pose. La comparación comparte eventos aproximados, derivados de la suelta registrada y de la pose RTMW de perfil. En cada clip se procesó uno de cada cuatro cuadros, unos 15 Hz. Se verificó visualmente la mano de tiro por tirador. Una detección por debajo de 0,5 de confianza queda fuera de la medición correspondiente.

La sesión se grabó sin calibración independiente ni distancia de verificación. Los números describen cobertura, concordancia y respuesta a las consignas. La precisión frente a una referencia 3D, las correcciones falsas y las omitidas quedan para una sesión con referencia cuantitativa. La prueba corta de SAM 3D Body sigue pendiente de los pesos oficiales. [Acceso al modelo](https://huggingface.co/facebook/sam-3d-body-dinov3)

## Perfil y vista trasera

Cada celda indica los tiros **sin veredicto / total**. Los CSV conservan el ángulo, el veredicto y la corrección por tiro.

| Vista | Chequeo | RTMW 2D | MotionBERT Lite | MotionBERT SPL |
| --- | --- | ---: | ---: | ---: |
| Perfil | Codo en el armado | 2/61 | 2/61 | 2/61 |
| Perfil | Codo estirado | 0/61 | 0/61 | 0/61 |
| Perfil | Flexión de rodilla | 0/61 | 0/61 | 0/61 |
| Atrás | Codo en el armado | 10/61 | 10/61 | 10/61 |
| Atrás | Codo estirado | 0/61 | 0/61 | 0/61 |
| Atrás | Flexión de rodilla | 0/61 | 0/61 | 0/61 |
| Atrás | Antebrazo alineado | 10/61 | 10/61 | 10/61 |
| Atrás | Codo cerca del cuerpo | 0/61 | 0/61 | 0/61 |

Los desacuerdos incluyen los casos en que un método propone corregir y el otro devuelve dentro de rango. Se dividen por la cantidad de tiros con ambos veredictos disponibles. El CSV de concordancia también cuenta cuando ambos métodos corrigen con mensajes diferentes.

| Vista | Chequeo | RTMW–Lite | RTMW–SPL | Lite–SPL |
| --- | --- | ---: | ---: | ---: |
| Perfil | Codo en el armado | 10/59 | 11/59 | 1/59 |
| Perfil | Codo estirado | 21/61 | 18/61 | 5/61 |
| Perfil | Flexión de rodilla | 4/61 | 6/61 | 2/61 |
| Atrás | Codo en el armado | 30/51 | 31/51 | 9/51 |
| Atrás | Codo estirado | 54/61 | 54/61 | 0/61 |
| Atrás | Flexión de rodilla | 40/61 | 33/61 | 17/61 |
| Atrás | Antebrazo alineado | 7/51 | 6/51 | 3/51 |
| Atrás | Codo cerca del cuerpo | 10/61 | 9/61 | 1/61 |

## Dos consignas deliberadas

Cada consigna se compara con los tiros normales del mismo tirador. La mediana se calcula entre lecturas disponibles. Los conteos muestran correcciones / veredictos disponibles, con el número de casos sin veredicto entre paréntesis.

| Vista y chequeo | Método | Tiros normales | Con consigna | Mediana normal | Mediana con consigna |
| --- | --- | ---: | ---: | ---: | ---: |
| Perfil, Flexión de rodilla | RTMW 2D | 0/10 (0) | 5/5 (0) | 119.4° | 151.5° |
| Perfil, Flexión de rodilla | MotionBERT Lite | 0/10 (0) | 5/5 (0) | 116.1° | 152.1° |
| Perfil, Flexión de rodilla | MotionBERT SPL | 0/10 (0) | 5/5 (0) | 114.4° | 151.1° |
| Atrás, Flexión de rodilla | RTMW 2D | 1/10 (0) | 5/5 (0) | 124.3° | 170.4° |
| Atrás, Flexión de rodilla | MotionBERT Lite | 0/10 (0) | 5/5 (0) | 112.4° | 157.5° |
| Atrás, Flexión de rodilla | MotionBERT SPL | 3/10 (0) | 5/5 (0) | 104.1° | 151.1° |
| Atrás, Codo cerca del cuerpo | RTMW 2D | 0/10 (0) | 5/5 (0) | 4.2° | 19.7° |
| Atrás, Codo cerca del cuerpo | MotionBERT Lite | 0/10 (0) | 5/5 (0) | 6.2° | 22.2° |
| Atrás, Codo cerca del cuerpo | MotionBERT SPL | 0/10 (0) | 5/5 (0) | 6.4° | 22.2° |

Para la [decisión sobre qué chequeos habilitar](https://github.com/lucafassio/TPF-CV/issues/32), la flexión de rodilla de perfil con RTMW es el candidato más simple que mostró separación en esta sesión. El codo abierto desde atrás también mostró separación con los tres métodos. Cada consigna se probó con un solo tirador.

La extensión del codo desde atrás necesita más evidencia antes de habilitarse. RTMW discrepó con ambas variantes 3D en 54 de 61 tiros y las variantes 3D coincidieron entre sí en los 61.

## Piloto sin pelota

Se reprocesaron los videos del primer piloto, con un cuadro de cada tres, y se volvió a triangular con la estabilización y el desfase de 0,6 s del [procedimiento del piloto](../triangulacion.md). Se usó el pico de velocidad de apertura del codo para aproximar la suelta. Los tres métodos y la triangulación dieron un veredicto en las 40 lecturas por método de los cinco gestos. La triangulación del piloto se ajusta al mismo esqueleto y sirve para verificar el flujo.

[Lecturas del piloto](piloto/por_tiro.csv) · [Resumen del piloto](piloto/por_chequeo.csv)

## Ángulo variable

La cámara de posición variable se informa aparte. Cada celda indica tiros **sin veredicto / total**.

| Posición | Chequeo | RTMW 2D | MotionBERT Lite | MotionBERT SPL |
| --- | --- | ---: | ---: | ---: |
| Desde una esquina de la cancha, plano abierto | Codo en el armado | 2/10 | 2/10 | 2/10 |
| Desde una esquina de la cancha, plano abierto | Codo estirado | 0/10 | 0/10 | 0/10 |
| Desde una esquina de la cancha, plano abierto | Flexión de rodilla | 0/10 | 0/10 | 0/10 |
| Lateral oblicua, edificio en cuadro | Codo en el armado | 1/11 | 1/11 | 1/11 |
| Lateral oblicua, edificio en cuadro | Codo estirado | 0/11 | 0/11 | 0/11 |
| Lateral oblicua, edificio en cuadro | Flexión de rodilla | 0/11 | 0/11 | 0/11 |
| Lateral oblicua, fondo de árboles | Codo en el armado | 0/10 | 0/10 | 0/10 |
| Lateral oblicua, fondo de árboles | Codo estirado | 1/10 | 1/10 | 1/10 |
| Lateral oblicua, fondo de árboles | Flexión de rodilla | 0/10 | 0/10 | 0/10 |
| Lateral opuesto a la vista de perfil principal, plano abierto | Codo en el armado | 1/30 | 1/30 | 1/30 |
| Lateral opuesto a la vista de perfil principal, plano abierto | Codo estirado | 1/30 | 1/30 | 1/30 |
| Lateral opuesto a la vista de perfil principal, plano abierto | Flexión de rodilla | 0/30 | 0/30 | 0/30 |

## Archivos y reproducción

- [Lecturas por tiro](por_tiro.csv)
- [Resumen por método, vista y chequeo](por_chequeo.csv)
- [Resumen por consigna](por_consigna.csv)
- [Concordancia de pares de métodos](concordancia.csv)
- [Preparación con el piloto y comandos](../prueba-una-camara.md)
