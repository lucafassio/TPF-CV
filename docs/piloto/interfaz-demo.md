# Interfaz del demo

Pagina local para mostrar el corrector en la muestra. Corre en la compu, sin internet
una vez bajados los pesos de los modelos, y se abre en el navegador.

```
.venv\Scripts\python -m pip install -r docs\piloto\requirements.txt
.venv\Scripts\python scripts\app_demo.py
```

Abre `http://127.0.0.1:8000/`. Opciones: `--puerto`, `--dispositivo cuda` (con placa
NVIDIA, ver la [guia del demo](demo-rodilla.md#correr-en-una-gpu-nvidia)) y `--no-abrir`.
La primera corrida baja YOLOX, RTMW, RTMPose-hand y E-BARD a `data\modelos\` y comprueba
sus hashes.

## Opción de suelta con RF-DETR en GPU

En el entorno CUDA del demo, instalá `rfdetr==1.13.0` y guardá el archivo
`rfdetr_ball_rim_v1.pth` en `data\modelos\`. [Pesos de ArcVision y SHA-256](https://github.com/rish-mishra/ArcVision/releases/tag/model-v1)

```powershell
.venv\Scripts\python -m pip install rfdetr==1.13.0
.venv\Scripts\python scripts\app_demo.py --dispositivo cuda --rfdetr-suelta data\modelos\rfdetr_ball_rim_v1.pth
```

La opción se activa para los videos de En vivo. Si RF-DETR encuentra una separación
respaldada por el vuelo de la pelota, el JSON indica `pelota-rfdetr` en `metodo_suelta`.
Si se abstiene, el demo usa el estimador habitual e indica `pelota` o `pose` según la
señal usada. Cuando ambas señales son insuficientes, el demo informa el error y no
genera devoluciones para ese análisis. La ejecución sin `--rfdetr-suelta` usa el modo habitual.

Brazo al aro, Codo estirado y Altura de liberación solo dan veredicto cuando la suelta
proviene de RF-DETR o de una marca manual. Con `pelota` o `pose`, cada fila aplicable
muestra «Sin veredicto» y aclara que la suelta se estimó con un método de respaldo.
El demo sigue evaluando los demás chequeos con la suelta disponible. La pestaña
Pruebas aplica la misma regla cuando muestra análisis guardados.

La verificación del 8 de diciembre de 2026 usó una RTX 4060 y el flujo En vivo.

| Toma | Origen de la suelta | Resultado |
| --- | --- | --- |
| T5-08 de perfil, pelota visible | RF-DETR | Codo estirado y Altura de liberación conservaron sus valores y veredictos. |
| Copia de T5-08 de perfil con la pelota oculta | Pose | Codo estirado y Altura de liberación mostraron «Sin veredicto» y el motivo. Flexión de rodilla conservó su veredicto. |
| T3-07 desde atrás, pelota visible | RF-DETR | Brazo al aro dio el veredicto «Brazo termina hacia adentro». |

La comparación de consistencia se volvió a ejecutar con sus marcas de referencia.
Coincidieron todos los valores y recuentos de las tablas por tiro y por tirador,
y las posiciones y rótulos de la figura. [Datos de la comparación](consistencia-tirador/catalogo.md)

En vivo aplica la nueva Llegada coordinada en tomas de perfil con una marca de RF-DETR.
La trayectoria de la rodilla ayuda a detectar una suelta temprana, y el fin de la subida de la pelvis ayuda a detectar una tardía.
Si faltan puntos o las dos referencias indican sentidos opuestos, el chequeo muestra «Sin veredicto».
El pico de rodilla es la referencia de la marca manual, las vistas oblicuas y la suelta de respaldo.
[Validación por tiro](llegada-automatica/README.md)

## Que hace el producto

Recibe uno o dos videos de un tiro y la mano de tiro, y devuelve las correcciones. No hay
que marcar nada:

- **Tirador.** YOLOX encuentra a las personas y E-BARD la pelota. El tirador es la persona
  que tiene la pelota y despues se lo sigue por solapamiento de cajas, asi el esqueleto no
  salta a un companero mas grande o mas cerca de la camara.
- **Angulo de la camara.** Con el ancho aparente de hombros y caderas respecto del tronco
  se decide si filma de perfil, en diagonal, desde atras o de frente. De perfil y en
  diagonal se corren los chequeos de perfil. De frente se conservan los chequeos de codo,
  antebrazo y brazo al aro; la mano, los dedos y la apertura de pies requieren una toma desde atrás.
  Se recomienda grabar de perfil del lado de la mano de tiro o desde atrás.
- **Suelta.** Es el ultimo cuadro con la pelota pegada a la muneca antes de que se aleje
  hacia arriba. Primero se busca en un barrido a 10 cuadros por segundo y despues se
  ajusta cuadro a cuadro. Si no se ve la pelota, se usa el momento en que el codo se
  estira mas rapido.

## Pestanas

La pagina no scrollea: encabezado y monitor quedan fijos y, si la pantalla es chica, solo
scrollea la lista de la derecha. Esa lista dice "Esperando un tiro" hasta que hay un
resultado; despues muestra tres secciones: **Correcciones** (cruz roja), **Notas** (tick
verde, lo que esta bien) y **Sin confirmar** (sin veredicto, experimental o falta esa camara).
Cada fila indica si sale de la camara lateral o de la trasera.

**Video.** Monitor grande (con bordes negros si el video no tiene su forma) y debajo la
configuracion: una o dos camaras, mano de tiro, Camara 1 y Camara 2 de la compu para
grabar, grabar, subir (tambien se pueden arrastrar los videos), analizar y cancelar. Con
dos camaras se graba o se sube un video por camara y se ven lado a lado, sincronizados por
la suelta.

**Pruebas.** El monitor muestra el tiro elegido con la camara lateral y la trasera a la
vez, sincronizadas, con el esqueleto. Debajo, en dos columnas, las seis tandas de la
[grabacion](../grabacion/README.md) con el nombre de quien tiro; el error hecho a
proposito queda resaltado en la lista.

| Error a proposito | Chequeo que deberia marcarlo |
| --- | --- |
| Sin flexionar las piernas | Flexion de rodilla, de perfil |
| Abrir mucho el codo | Codo cerca del cuerpo, desde atras |
| Soltar antes de terminar de subir | Llegada coordinada, de perfil |
| Soltar despues de subir el cuerpo | Llegada coordinada, de perfil |

Las otras consignas (sin cargar el tiro, pelota muy alta, una sola mano) no tienen un
chequeo asociado.

Esta pestana lee resultados calculados de antemano. Cada tiro se recorta (3 s antes y
1,5 s despues de la suelta registrada) y el recorte se analiza como si alguien lo hubiera
subido. En CPU tarda unos dos minutos por video; con placa de video, mucho menos:

```
.venv\Scripts\python scripts\app_demo.py precalcular --dispositivo cuda
```

Necesita los clips en `data\grabacion\clips\` y guarda en `data\app\pruebas\` un JSON y un
tramo de video por tiro y camara. Se puede cortar y retomar. `--ids` y `--vistas` limitan
la corrida, `--rehacer` recalcula y `--hilos` fija los hilos de CPU (corre con prioridad
baja para no trabar la compu). Para pasar los resultados a otra compu alcanza con copiar
esa carpeta.

## Donde queda cada cosa

- `scripts/analisis_auto.py`: seguimiento del tirador, angulo de la camara y suelta.
- `scripts/app_demo.py`: servidor (biblioteca estandar de Python) y precalculo.
- `app/`: la pagina (`index.html`, `app.css`, `app.js`), sin dependencias externas.
- `data/app/`: videos subidos, resultados y pruebas. No se sube al repo.

Los videos se convierten a H.264 con el ffmpeg de `imageio-ffmpeg` para que cualquier
navegador los reproduzca. Las grabaciones del navegador se pasan a 30 cuadros por segundo
fijos antes de analizarlas.
