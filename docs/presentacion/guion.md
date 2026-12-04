# Guion de la presentación web

Para la defensa (unos 15 minutos más preguntas). Se recorre `index.html` de arriba hacia abajo; cada bloque es una sección de la página. Los números salen de `datos/pruebas.json`, de [la evaluación de los 19 chequeos](../piloto/evaluacion-19.md) y de [la auditoría de la suelta](../piloto/suelta-impacto/README.md).

Para abrirla: `python -m http.server` dentro de `docs/presentacion` y entrar a `http://127.0.0.1:8000`. Si algo falla, `clasica.html` tiene el mismo contenido sin el recorrido animado.

---

## 1 · El recorrido (inicio, ~2 min)

Bajar despacio; cada parada tiene su texto a la izquierda.

- **La pregunta.** «¿Qué tengo que corregir de mi tiro libre?» es lo que contesta el sistema.
- **El video.** Un celular fijo filma el tiro, de perfil o desde atrás.
- **El tirador.** YOLOX encuentra a las personas; el tirador es el que tiene la pelota.
- **El esqueleto.** RTMW ubica 133 puntos del cuerpo.
- **En 3D.** Con las dos cámaras se puede reconstruir en 3D; el demo trabaja en 2D (se explica más abajo por qué).
- **La medida.** Al bajar, el tiro avanza: se ven la rodilla y el codo cambiando, y en la línea de tiempo el fondo de la carga y la suelta, que el sistema encuentra solo.
- **El veredicto.** Las 19 filas de un tiro normal (T2-05) con la suelta automática. Decir que en un tiro normal también aparecen avisos: por eso medimos cuántos da.
- **Los 61 tiros.** El mismo camino para todo lo que grabamos: 30 normales y 31 con un error pedido.

## 2 · Objetivo y alcance (~1 min)

- Entra uno o dos videos y la mano de tiro; sale qué corregir, en palabras.
- Fuera de alcance: saltos, defensa y si el tiro entra.
- Las tres hipótesis y cómo terminaron: la de una cámara se cumplió en rodilla y codo (10 de 10) pero no en los tiempos; las dos de redes propias no se cumplieron.

## 3 · Estado del arte (~1 min)

- Los modelos para ver el cuerpo existen (RTMW, YOLOX, MotionBERT) y la biomecánica del tiro está escrita. Lo que no existe es un corrector, ni un dataset de video con la técnica anotada.

## 4 · Datos (~1 min)

- SPL Open Data: 583 tiros de 5 tiradores con captura de movimiento, sin video; los proyectamos a cámaras virtuales para entrenar.
- 61 tiros propios, 6 tandas, 3 tiradores, dos celulares a la vez. Nunca entrenan: son solo evaluación.
- 51 clips de la NBA, solo para mirar el esqueleto en transmisión.
- Separamos por tirador y no al azar, para no evaluar con repeticiones de alguien que ya se vio al entrenar.

## 5 · Redes que entrenamos (~2 min)

- **MotionBERT ajustado.** El error por articulación bajó de 13,6 a 8,1 cm desde atrás y de 8,9 a 6,9 cm de perfil. Pero discrepa con SPL en 197 de 2840 chequeos, contra 107 del 2D. Menos centímetros no es mejor corrección: el demo sigue en 2D.
- **Red de relleno desde cero.** 55.978 parámetros, huecos de 1 a 9 cuadros. Valida mucho peor de lo que entrena y el filtro de Savitzky–Golay le ganó en los 8 escenarios. Lo contamos como resultado negativo.
- Mostrar las curvas: son las curvas de entrenamiento que pide la consigna.

## 6 · Reconstrucción con dos cámaras (~1 min)

- 5094 cuadros, error de reproyección de 2 a 7 px.
- Con las medidas de la cancha, el control del piso pasa en 2 de 6 tandas.
- No sabemos todavía cuánto erran los ángulos: sirve para ver que las dos vistas cuentan lo mismo, no como patrón.

## 7 · Evaluación (~3 min)

- **Idea.** Le pedimos al tirador errores a propósito: la consigna es la etiqueta. No hizo falta anotar ángulos a mano.
- **Números de arriba.** 15 de 20 errores pedidos detectados; 28 % de los chequeos en tiros normales piden corregir algo; 13 de 21 sueltas automáticas caen a un cuadro o menos de la revisada.
- **Matrices** (son las matrices de confusión que pide la consigna). «Marcó» exige el aviso en la dirección pedida.

  | Error pedido | Detectados | Avisos en normales |
  | --- | ---: | ---: |
  | Sin flexionar las piernas | 5 de 5 | 0 de 28 |
  | Abrir mucho el codo | 5 de 5 | 4 de 21 |
  | Soltar antes de terminar de subir | 5 de 5 | 14 de 29 |
  | Soltar después de subir | 0 de 5 | 0 de 29 |

- **Cada punto es un tiro.** En rodilla y codo los grupos quedan separados; en la llegada se mezclan.
- **Los 19 chequeos.** 2 con corrección respaldada (rodilla de perfil y codo desde atrás), 16 que se miden pero son experimentales y 1 pendiente (apertura de pies, sin veredicto). El informe muestra siempre las 19 filas, con el valor o con el motivo.

## 8 · Casos (~1,5 min)

- Fotos: rodilla normal (114°) contra sin flexionar (153°); codo normal contra abierto (31°).
- **Codo:** los 4 avisos en normales son del mismo tirador, el zurdo. Sospechamos del espejo para zurdos.
- **T5-07:** la suelta automática cayó 14 cuadros antes y midió el brazo en la carga: aviso falso de «brazo corto». Con la suelta revisada da 176°.
- **T6-02:** soltó tarde y no lo vio (+67 ms, en rango). La rodilla queda extendida varios cuadros y elegir el pico cambia el resultado.

## 9 · Demo (~1 min, o en vivo)

- 19 chequeos en el informe. En la computadora de la defensa, solo CPU: unos 20 s por tiro desde atrás, entre 50 y 99 s de perfil.
- La suelta automática queda a 17 ms de la revisada en la mediana.
- Si se muestra en vivo, usar un tiro desde atrás (T4-01, codo abierto) porque tarda menos. Las imágenes de respaldo están en la computadora de la defensa.

## 10 · Aprendizajes, límites y futuro (~1,5 min)

- No hay un ángulo ideal: comparamos contra la técnica enseñada.
- Una postura se ve; un instante, no tanto.
- La suelta decide muchas devoluciones: cambiaron 25 de 237 resultados, 5 eran errores confirmados.
- Límites: la mano y los dedos, los tiempos finos, pocos tiradores y un solo tirador por error pedido.
- Futuro: rangos ajustados con datos, grabar a más cuadros con una referencia real y sumar tiradores distintos.

---

## Preguntas probables

- **¿Dónde está la red propia?** Ajustamos MotionBERT con validación dejando afuera a un tirador y entrenamos desde cero la red de relleno. Las dos tienen curvas y ninguna mejoró los veredictos.
- **¿Por qué no un 70/10/20?** Los 61 tiros propios son solo evaluación. Las redes se entrenan en SPL separando por tirador, más estricto que partir al azar.
- **¿Los 14 avisos de llegada en normales son falsas alarmas?** No necesariamente: un tiro normal puede tener un desvío real. Lo que sí muestra es que con 30 fps un cuadro (33 ms) es un tercio del margen.
- **¿Por qué «soltar después» da 0 de 5?** Los cinco usaron la suelta aproximada del registro y la rodilla queda extendida una meseta de varios cuadros; falta marcar ese instante con precisión.
- **¿La rodilla no tiene falsas alarmas?** No de «flexiona poco». Sí marca «baja mucho» en 4 tiros normales de un tirador que flexiona más que el rango.
- **¿Qué tan bien está el esqueleto?** Con dos cámaras y medidas de cancha, el control del piso pasó en 2 de 6 tandas. Contra marcas a ojo, los ángulos difieren entre 1,3° y 16,8°.
