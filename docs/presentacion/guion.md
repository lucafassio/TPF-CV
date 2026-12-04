# Guion de la presentación web

Para la defensa (unos 15 minutos más preguntas). Se recorre `index.html` de arriba hacia abajo; cada bloque es una sección de la página. Los números salen de `datos/pruebas.json`, de [la evaluación de los 19 chequeos](../piloto/evaluacion-19.md) y de [la auditoría de la suelta](../piloto/suelta-impacto/README.md).

Para abrirla: doble clic en `presentacion.html`, que trae todo adentro y no necesita servidor ni internet (sin internet solo cambia la tipografía). Si se cambia algo de la carpeta, volver a armarla con `python scripts/empaquetar_presentacion.py`. `index.html` y `clasica.html` son las versiones por partes, para servir la carpeta con `python -m http.server`.

---

## 1 · El recorrido (inicio, ~2 min)

Bajar despacio; cada parada tiene su texto a la izquierda.

- **La pregunta.** «¿Qué tengo que corregir de mi tiro libre?» es lo que contesta el sistema.
- **El video.** Un celular fijo filma el tiro, de perfil o desde atrás.
- **El tirador.** YOLOX encuentra a las personas; el tirador es el que tiene la pelota.
- **El esqueleto.** RTMW ubica 133 puntos del cuerpo.
- **En 3D.** Con las dos cámaras se puede reconstruir en 3D; el demo trabaja en 2D (se explica más abajo por qué). Desde acá la etiqueta abajo a la derecha aclara que el esqueleto es de T2-01 y que la pelota es ilustrativa.
- **La medida.** Al bajar, el tiro avanza: se ven la rodilla y el codo cambiando, y en la línea de tiempo el fondo de la carga y la suelta, que el sistema encuentra solo.
- **El veredicto.** Las 19 filas de otro tiro normal, T2-05, analizado de perfil con la suelta automática. Decir que en un tiro normal también aparecen avisos: pueden ser un error no forzado del tirador o una falsa alarma del sistema.
- **Los 61 tiros.** El mismo camino para todo lo que grabamos: 30 normales y 31 con un error pedido.

## 2 · Objetivo y alcance (~1 min)

- Entra uno o dos videos y la mano de tiro; sale qué corregir, en palabras.
- Fuera de alcance: saltos, defensa y si el tiro entra.
- Las tres hipótesis: la principal se cumplió: en la corrida base, el sistema marcó poca flexión en 5 de 5 intentos y codo abierto en 5 de 5. Las otras dos dieron que no hace falta 3D ni una red de relleno: en SPL, el 2D coincidió más con los veredictos de referencia, y el filtro clásico alcanza.

## 3 · Estado del arte (~1 min)

- Los modelos para ver el cuerpo existen (RTMW, YOLOX, MotionBERT) y la biomecánica del tiro está escrita.
- Ya hay sistemas de feedback para el tiro: con anteojos de realidad aumentada (Lin y otros, CHI 2021) o con un reloj inteligente (Miyazawa y otros, 2025). Nuestro aporte: trabaja con el video de un celular y explica qué observó, desde qué vista y cuándo no tiene evidencia para avisar.
- Tampoco encontramos videos de tiro libre con la técnica anotada.

## 4 · Datos (~1 min)

- SPL Open Data: 583 tiros de 5 tiradores con captura de movimiento, sin video; los proyectamos a cámaras virtuales para entrenar.
- 61 tiros propios, 6 tandas, 3 tiradores, dos celulares a la vez, para evaluar. Los resultados de MotionBERT que mostramos son de SPL; también hicimos un ajuste exploratorio con los tiros propios, reservando tiradores para evaluarlo.
- 51 clips de la NBA, solo para mirar el esqueleto en transmisión.
- Separamos por tirador y no al azar, para no evaluar con repeticiones de alguien que ya se vio al entrenar.

## 5 · Redes que entrenamos (~2 min)

- **MotionBERT ajustado.** Validación en SPL dejando afuera a un tirador por vez (568 tiros). El error por articulación bajó de 13,6 a 8,1 cm desde atrás y de 8,9 a 6,9 cm de perfil, pero las discrepancias con los veredictos de referencia subieron: 197 de 2840 chequeos, contra 107 del 2D. Menos centímetros no es mejor corrección: el demo usa las mediciones 2D. Aparte hicimos un ajuste exploratorio con los tiros propios, reservando tiradores.
- En la figura, el gráfico de pérdida está por paso de optimización, no por época.
- **Red de relleno desde cero.** 55.978 parámetros, huecos de 1 a 9 cuadros. Valida mucho peor de lo que entrena y el filtro de Savitzky–Golay le ganó en los 8 escenarios. Lo contamos como resultado negativo.
- Mostrar las curvas: son las curvas de entrenamiento que pide la consigna.

## 6 · Reconstrucción con dos cámaras (~1 min)

- 5094 cuadros, error de reproyección de 2 a 7 px.
- Con las medidas de la cancha, el control del piso pasa en 2 de 6 tandas.
- No sabemos todavía cuánto erran los ángulos: sirve para ver que las dos vistas cuentan lo mismo, no como patrón.

## 7 · Evaluación (~3 min)

- **Idea.** Le pedimos al tirador errores a propósito: la consigna es la etiqueta. No hizo falta anotar ángulos a mano.
- **Corrida base.** Los 61 tiros se midieron con la suelta registrada o revisada a ojo. Ahí: rodilla 5 de 5 y codo 5 de 5, cada error repetido por un solo tirador.
- **Números de arriba.** 15 de 20 errores pedidos detectados; 22 de 78 chequeos con veredicto en tiros normales dieron un aviso (28 %).
- **Prueba aparte, suelta automática.** 13 de 21 tomas a un cuadro o menos de la revisión, mediana 17 ms. Usarla en vez de la revisada cambió 25 de 237 veredictos; 5 de esos cambios eran devoluciones erróneas confirmadas.
- **Matrices** (son las matrices de confusión que pide la consigna). «Marcó» exige el aviso en la dirección pedida.

  | Error pedido | Detectados | Error no forzado / falsa alarma en normales |
  | --- | ---: | ---: |
  | Sin flexionar las piernas | 5 de 5 | 0 de 28 |
  | Abrir mucho el codo | 5 de 5 | 4 de 21 |
  | Soltar antes de terminar de subir | 5 de 5 | 14 de 29 |
  | Soltar después de subir | 0 de 5 | 0 de 29 |

- **Tres chequeos en los 61 tiros.** Rodilla y llegada de perfil, codo desde atrás. Cada punto es un tiro: en rodilla y codo los grupos quedan separados; en la llegada se mezclan. Ahí los círculos son «soltar antes» y los triángulos «soltar después».
- **Los 19 chequeos.** 2 con corrección respaldada (rodilla de perfil y codo desde atrás), 16 que se miden pero son experimentales y 1 pendiente (apertura de pies, sin veredicto). El informe muestra siempre las 19 filas, con el valor o con el motivo.

## 8 · Casos (~1,5 min)

- Fotos: rodilla normal (114°) contra sin flexionar (153°); codo normal contra abierto (31°).
- **Codo:** los 4 avisos en normales son del mismo tirador, el zurdo. Puede ser su forma de tirar o el espejo que usamos para zurdos.
- **T5-07:** el sistema ubicó la suelta un cuarto de segundo antes, con el tirador todavía cargando; midió el brazo doblado (75,4°) y pidió estirarlo. Con la suelta revisada da 176,5°. Muestra por qué la suelta automática es la pieza más importante.
- **T6-02:** le pedimos que soltara tarde. El sistema dio +67 ms, dentro del rango; en el video queda por confirmar si cruzó el umbral. La rodilla queda extendida varios cuadros y elegir el pico cambia el resultado.

## 9 · Demo (~1 min, o en vivo)

- La captura es la pestaña Pruebas del demo con T5-04 (sin flexionar las piernas a propósito): las dos cámaras sincronizadas con el esqueleto y los chequeos al costado. Arriba de la lista, «Flexión de rodilla 155,5° · Flexiona poco · Este es el error que se hizo a propósito».
- **T5-04 de punta a punta**, el mismo tiro en los tres paneles: el video de perfil, el esqueleto en el mismo instante (tirador y suelta encontrados solos) y la devolución.
- En la computadora de la defensa, solo CPU: unos 20 s por tiro desde atrás, entre 50 y 99 s de perfil. Son tiempos del informe con la suelta indicada de antemano. La suelta automática queda a 17 ms de la revisada en la mediana.
- En vivo: abrir `python scripts/app_demo.py`, ir a Pruebas y elegir T5-04, que es el de la captura. Para un tiro nuevo, usar uno desde atrás porque tarda menos. Si algo falla, están las imágenes de respaldo de la computadora de la defensa.

## 10 · Aprendizajes, límites y futuro (~1,5 min)

- No hay un ángulo ideal: comparamos contra la técnica enseñada.
- Una postura se ve; un instante, no tanto.
- La suelta decide muchas devoluciones: cambiaron 25 de 237 resultados, 5 eran errores confirmados.
- Límites, en positivo: una cámara alcanza para la postura, que es lo que más se enseña. Quedan por afinar la mano y los dedos (toma más cercana), los tiempos finos (cámara lenta) y confirmar con más tiradores.
- Futuro: rangos ajustados con datos; grabar a más cuadros con una referencia real; **la consistencia de cada tirador** (si alguien tira siempre igual, su «error» es su técnica y la corrección podría ser personal, contra su propio mejor tiro); **tiros en movimiento** (en suspensión y en juego); y más tiradores.

---

## Preguntas probables

- **¿Funcionó? ¿Alcanza con una cámara?** Sí. El sistema está pensado para una sola cámara: cada chequeo usa una vista (12 de perfil, 7 desde atrás). Con una cámara se obtienen los chequeos de esa vista; la segunda la usamos para evaluar y para la reconstrucción 3D.

- **¿Dónde está la red propia?** Ajustamos MotionBERT con validación dejando afuera a un tirador y entrenamos desde cero la red de relleno. Las dos tienen curvas y ninguna mejoró los veredictos.
- **¿Por qué no un 70/10/20?** Los 61 tiros propios son para evaluar (salvo un ajuste exploratorio de MotionBERT que reservó tiradores). Las redes se entrenan en SPL separando por tirador, más estricto que partir al azar.
- **¿Los 14 avisos de llegada en normales son falsas alarmas?** No necesariamente: pueden ser errores no forzados del tirador. Lo que sí muestra es que con 30 fps un cuadro (33 ms) es un tercio del margen.
- **¿Por qué «soltar después» da 0 de 5?** Los cinco usaron la suelta aproximada del registro y la rodilla queda extendida una meseta de varios cuadros; falta marcar ese instante con precisión.
- **¿La rodilla no da avisos de más?** No de «flexiona poco». Sí marca «baja mucho» en 4 tiros normales de un tirador que flexiona más que el rango.
- **¿Qué tan bien está el esqueleto?** Con dos cámaras y medidas de cancha, el control del piso pasó en 2 de 6 tandas. Contra marcas a ojo, los ángulos difieren entre 1,3° y 16,8°.
