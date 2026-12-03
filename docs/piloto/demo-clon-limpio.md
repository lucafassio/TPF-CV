# Correr el demo desde un clon limpio

Prueba del 3 de diciembre de 2026: se clono el repo en una carpeta nueva, se instalo
solo lo que pide la guia y se corrio el demo sobre cuatro tiros de la
[grabacion](../grabacion/README.md). Todo funciono sin tocar codigo.

## Pasos

1. Python 3.10 (probado con 3.10.11). Desde la raiz del clon:

   ```
   py -3.10 -m venv .venv
   .venv\Scripts\python -m pip install -r docs\piloto\requirements.txt
   ```

2. Bajar los clips de la carpeta compartida del equipo **CV TP final - Grabaciones**
   (tres subcarpetas) y poner todos los archivos juntos, sin subcarpetas, en
   `data\grabacion\clips\`. Drive entrega la carpeta partida en tres zips.
3. Correr el demo sobre el clip completo, con el segundo de suelta contado desde el
   inicio del archivo. No hace falta recortar. Los tiempos de suelta aproximados estan
   en `docs\grabacion\tiros.csv`.

   ```
   .venv\Scripts\python scripts\demo_perfil.py data\grabacion\clips\20261124_135939.mp4 --suelta 9.964346 --mano derecha --salida data\demo-defensa\T2-02-perfil.png
   .venv\Scripts\python scripts\demo_perfil.py data\grabacion\clips\IMG_2962.MOV --vista atras --mano derecha --suelta 2.6 --salida data\demo-defensa\T4-01-atras.png
   ```

La primera corrida necesita internet: baja YOLOX, RTMW y RTMPose-hand a
`data\modelos\` y comprueba sus hashes. Despues funciona sin red.

## Ejemplos

En CPU, sin placa NVIDIA (Intel Core Ultra 9, seis hilos). Cada tiempo es un proceso
nuevo e incluye cargar pesos, leer el clip, inferir la pose y guardar el PNG.

| Tiro | Consigna | Vista | Mano | Suelta (s) | Resultado | Tiempo |
| --- | --- | --- | --- | ---: | --- | ---: |
| T2-02 | Tiro normal | Perfil | Derecha | 9.964346 | Todo en rango; muneca en la carga sin veredicto | 56,6 s (con la descarga de pesos) |
| T5-04 | Sin flexionar las piernas | Perfil | Derecha | 26.4 | Flexiona poco (155,7°) y llegada coordinada a corregir | 40,2 s |
| T5-01 | Sin flexionar las piernas | Perfil | Derecha | 4.9 | Flexiona poco (143,4°) y hombro a corregir | 39,1 s |
| T4-01 | Abrir mucho el codo | Atras | Derecha | 2.6 | Codo abierto (33,9°) y antebrazo hacia adentro | 19,8 s |

Hay ejemplos en rango, con correccion y sin veredicto. Los PNG de respaldo quedan en
`data\demo-defensa\`, que no se sube al repo porque muestran a los tiradores.

## Para tener en cuenta

- `rtmlib` instala `opencv-contrib-python` 5.1 ademas del `opencv-python` 5.0 fijado, y
  Python termina usando la 5.1. El demo anda igual, pero la version de OpenCV no queda
  fija.
- `demo_perfil.py` no acepta `--tiempos`; esa opcion es solo de `demo_rodilla.py`. El
  tiempo total sale al final de la terminal.
- En la consola de Windows los acentos de la salida se ven rotos. El PNG se ve bien.
- Con una placa NVIDIA, la guia del [demo de rodilla](demo-rodilla.md#correr-en-una-gpu-nvidia)
  explica como pasar a `--dispositivo cuda`. En esta prueba no hubo GPU.
- El PNG muestra el cuadro de la suelta sin el esqueleto dibujado.
