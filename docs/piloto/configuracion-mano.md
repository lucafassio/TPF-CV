# Configuración de RTMPose-hand para tiros reales

El piloto usa cuadros a resolución original y los pesos ONNX preentrenados. RTMPose-hand recibe el recorte a 256 × 256. La configuración de medición depende de la vista.

| Medición | Vista | Configuración |
| --- | --- | --- |
| Giro de la muñeca cerca del latigazo | Perfil | Recorte al 80 % con el centro adelantado un 20 % en la dirección del antebrazo |
| Separación entre índice, medio y anular | Atrás | Recorte ajustado a los puntos de mano de RTMW con 15 % de margen |
| Desplazamiento del dedo medio alrededor del centro de la pelota | Atrás | Mismo recorte ajustado con 15 % de margen. Medir en radios de pelota cuando se ve la punta y hay pelota asociada |

## Comandos

Para un clip de perfil, usar el [auditor de muñeca](../../scripts/evaluar_muneca.py) con el cuadro de último contacto numerado desde cero y la mano de tiro correspondiente. La segunda entrada de `manos` en cada línea de `cuadros.jsonl` corresponde al 80 %. Para calcular el ángulo orientado se usan los vectores muñeca–codo y muñeca–base del medio, con el codo y los puntos 0 y 9 de la mano.

```sh
python scripts/evaluar_muneca.py videos/clip_perfil.mp4 --mano derecha --contacto 117 --modelos data/modelos --salida data/muneca/clip_perfil --centrado adelantado
```

Para atrás, guardar el video como `videos/clip_trasero.mp4` conservando la resolución original. El [piloto](../../scripts/piloto_inferencia.py) escribe `data/piloto/clip_trasero/mano_ajustado-margen-15.jsonl` con ambos lados y los puntajes. Si ya se calculó `cuerpo.jsonl` para el mismo video, se puede agregar `--only-hands`.

```sh
python scripts/piloto_inferencia.py --views clip_trasero --crop-name ajustado-margen-15
```

## Resumen de la validación

El [script de resumen](../../scripts/resumir_entrega_mano.py) genera `resumen.json` a partir de los JSON de la validación del equipo. La carpeta de atrás contiene `atras-ampliacion.json`, `atras-verificacion.json`, `pelota-ampliacion.json` y `pelota-verificacion.json`. La reserva de perfil contiene `predicciones-latigazo.json`, `resultado-latigazo.json` y, en `lectura-visual-calibrada/`, `seleccion.json` y `resultado-carga-base.json`.

```sh
python scripts/resumir_entrega_mano.py ruta/entrega-mano --reserva ruta/reserva-mano
```

## Evidencia y alcance

En seis tiros reservados de perfil, el recorte adelantado conservó 76/77 cuadros con continuidad y desacuerdo. El error mediano del giro desde la carga bajó de 7,68° a 6,78°, con una lectura en 6/6 tiros y un error máximo de 14,50°. El recorte base confundió la mano de tiro con la de apoyo en un cuadro alrededor del latigazo. En ese cuadro el adelantado produjo una lectura que el filtro también descartó.

Se conservan los pesos preentrenados. En el ajuste exploratorio de las dos proyecciones SimCC con imágenes de FreiHAND degradadas, el P90 en los 97 pares previos al latigazo pasó de 8,61° a 8,48°. En los seis tiros reservados, el P90 al entrar al latigazo pasó de 5,02° a 6,56°. Desde atrás, el recorte con margen incluyó 41/41 puntas visibles en 21 tiros, frente a 39/41 con el ajustado estándar. El error mediano de separación fue 1,60 px en 26 distancias con margen y 1,40 px con el ajustado estándar. Se eligió el margen por la cobertura de puntas. En 11/21 tiros se pudieron medir ambas separaciones y en 4/21 se pudo medir una.

Para la pelota, se probó E-BARD a 1280, con prioridad a una detección cercana con confianza de 0,25. Si falta, se usa 0,05, se reintenta con un reflejo horizontal y finalmente se busca un borde naranja cerca de la muñeca. En la muestra de esta grabación se ubicó la pelota en 21/21 cuadros del comienzo y no hubo asociaciones cercanas en 21 controles posteriores. La punta del medio y la pelota pudieron medirse juntas en 15/21. Los ajustes de prioridad y borde se hicieron durante esta prueba y quedan como candidatos de la vista de atrás para pelotas naranjas.

Una corrección automática requiere el margen técnico del chequeo, la cobertura mínima aceptable y la opción de devolver «sin veredicto» con puntos tapados o ambiguos. [Trabajo de mano y dedos](https://github.com/lucafassio/TPF-CV/issues/49) · [Validación de muñeca de perfil](https://github.com/lucafassio/TPF-CV/issues/48) · [Validación de dedos desde atrás](https://github.com/lucafassio/TPF-CV/issues/50).
