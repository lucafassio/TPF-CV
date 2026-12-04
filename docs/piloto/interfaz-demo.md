# Interfaz del demo

Pagina local para mostrar el corrector en la muestra. Corre en la compu, sin internet
(una vez bajados los pesos de los modelos), y se abre en el navegador.

```
.venv\Scripts\python scripts\app_demo.py
```

Abre `http://127.0.0.1:8000/`. Opciones: `--puerto`, `--dispositivo cuda` (con placa
NVIDIA, ver la [guia del demo](demo-rodilla.md#correr-en-una-gpu-nvidia)) y `--no-abrir`.

## Pestanas

**En vivo.** Para filmar a alguien en el momento.

1. Grabar con la camara de la compu (o una camara USB) o subir un video. Tambien se puede
   arrastrar el archivo sobre el recuadro.
2. Marcar la suelta: frenar el video en el cuadro en que la pelota deja la mano. Las
   flechas mueven un cuadro (con Shift, diez) y la tecla S marca.
3. Elegir camara (de perfil o desde atras) y mano de tiro, y analizar.

El resultado repite el tiro en camara lenta con el esqueleto encima (el lado de tiro en
naranja) y lista las devoluciones: para corregir, en rango y sin veredicto.

**Pruebas.** Muestra como le fue al sistema con los 61 tiros de la
[grabacion](../grabacion/README.md): cuantos tiros de cada error hecho a proposito marco y
cuantas correcciones dio en los 30 tiros normales. Cada tiro se puede abrir para ver su
video con el esqueleto y lo que devolvio.

| Error a proposito | Chequeo que deberia marcarlo |
| --- | --- |
| Sin flexionar las piernas | Flexion de rodilla, de perfil |
| Abrir mucho el codo | Codo cerca del cuerpo, desde atras |
| Soltar antes de terminar de subir | Llegada coordinada, de perfil |
| Soltar despues de subir el cuerpo | Llegada coordinada, de perfil |

Las otras consignas (sin cargar el tiro, pelota muy alta, una sola mano) no tienen un
chequeo asociado y se muestran sin esa comparacion.

Esta pestana lee resultados calculados de antemano, porque analizar los 122 videos tarda
mas de una hora en CPU. Se calculan una sola vez (y se retoman si se cortan):

```
.venv\Scripts\python scripts\app_demo.py precalcular
```

Necesita los clips en `data\grabacion\clips\` y usa las sueltas aproximadas de
`docs\grabacion\tiros.csv`. Guarda en `data\app\pruebas\` un JSON y un tramo de video por
tiro y camara. `--ids` y `--vistas` limitan la corrida y `--rehacer` recalcula.

## Donde queda cada cosa

- `scripts/app_demo.py`: servidor (biblioteca estandar de Python) y precalculo.
- `app/`: la pagina (`index.html`, `app.css`, `app.js`), sin dependencias externas.
- `data/app/`: videos subidos, resultados y pruebas. No se sube al repo.

Los videos se convierten a H.264 con el ffmpeg de `imageio-ffmpeg` para que cualquier
navegador los reproduzca (los originales de los celulares son HEVC). El analisis usa el
video original; las grabaciones del navegador se pasan antes a 30 cuadros por segundo
fijos.
