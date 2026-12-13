# Análisis biomecánico del tiro libre con un celular

Trabajo Práctico Final de Visión Artificial (I308), Universidad de San Andrés. Franco Needleman, Lautaro Garcia Conejero y Luca Fassio.

El demo analiza uno o dos videos de un tiro libre y emite medidas, avisos y motivos de abstención según la vista. El informe explica los 19 chequeos, la detección de la suelta, los experimentos de pose 3D y relleno temporal, y la evaluación de coordinación.

- [Informe final](docs/informe/informe.pdf)
- [Póster A0](<docs/poster/Poster_I308_A0_final (1).pdf>)
- [Protocolos y reproducción](docs/informe/Verificacion-y-reproduccion.md)

## Ejecutar el demo

En Windows, con Python 3.10, ejecutá desde la raíz del repositorio:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r docs/piloto/requirements.txt
.\.venv\Scripts\python.exe scripts/app_demo.py
```

La interfaz se abre en `http://127.0.0.1:8000/`. En **En vivo**, cargá uno o dos videos de un tiro e indicá la mano de tiro. La primera ejecución necesita internet para descargar los pesos. La [guía del demo](docs/piloto/interfaz-demo.md) documenta el uso de RF-DETR con CUDA, los videos de **Pruebas** y la instalación de modelos.

## Código y datos

- `app/` contiene la interfaz web y `scripts/` aloja el demo, las reglas y los scripts de entrenamiento y evaluación.
- `docs/` reúne protocolos y resultados guardados. Los registros de la grabación propia están en [docs/grabacion](docs/grabacion/README.md). Los videos propios y los pesos de los modelos se conservan por separado.
- [SPL Open Data](https://github.com/Sport-Performance-Lab/SPL-Open-Data/tree/main/basketball/freethrow) aporta las trayectorias de captura para el ajuste y la evaluación. [BARD](https://huggingface.co/datasets/GabrieleGiudici/BARD) aporta recortes de transmisiones para la inspección de pose.
