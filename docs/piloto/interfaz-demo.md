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

**Video.** Monitor grande (con bordes negros si el video no tiene su forma) y debajo la
configuracion: una o dos camaras, mano de tiro, camara de la compu para grabar, grabar,
subir (tambien se pueden arrastrar los videos), analizar, y sacar el video para empezar
de nuevo. Con dos camaras se graba o se sube un video por camara y se ven lado a lado,
sincronizados por la suelta. A la derecha se muestran las 19 filas, agrupadas por vista.
El arranque coordinado y las nuevas mediciones de mano y dedos se indican como experimentales.
Cuando falta una vista o no se distinguen los puntos, la lista explica el motivo. La apertura
de pies queda sin veredicto con las tomas probadas.

**Pruebas.** El monitor muestra el tiro elegido de perfil y desde atras a la vez,
sincronizados, con el esqueleto. Debajo, los 61 tiros de la
[grabacion](../grabacion/README.md) para elegir; a la derecha, los chequeos de las dos
camaras con el error hecho a proposito resaltado. Abajo de todo, como le fue al sistema:
cuantos errores a proposito marco, cuantas correcciones dio en tiros normales y que tan
cerca de la marca a mano quedo la suelta detectada sola.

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
