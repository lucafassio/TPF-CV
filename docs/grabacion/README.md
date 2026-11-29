# Sesión exploratoria de tiros libres

Se registraron **61 tiros de tres tiradores en seis tandas**. Los primeros 30 son tiros normales y los últimos 31 corresponden a consignas intencionales. Cada tanda tiene una vista de perfil del lado de la mano hábil, una vista trasera y una vista de ángulo variable. Los 18 clips utilizados rondan los 60 cuadros por segundo. El clip `IMG_5934.MOV` corresponde a la preparación.

## Camaras

| Vista | Celular | Modo de grabacion | Archivos |
| --- | --- | --- | --- |
| Perfil | Samsung Galaxy S24 | Full HD a 60 fps | `2026*.mp4` |
| Trasera | iPhone 17 Pro | HD a 60 fps | `IMG_29*.MOV` |
| Variable | iPhone 15 Plus | HD a 60 fps | `IMG_59*.MOV` |

## Archivos

- [Tandas](tandas.csv) identifica los tres clips de cada tanda, la posición de la cámara variable, un segmento de audio común y los desfases estimados.
- [Tiros](tiros.csv) registra el ID, el tirador, la consigna y el tiempo aproximado de suelta en cada archivo. Los tiempos están en segundos desde el inicio del archivo, con punto decimal.
- [Triangulacion](triangulacion.md) reconstruye el esqueleto 3D de los 61 tiros con las vistas de perfil y trasera. Es exploratoria.

Los originales están en la carpeta compartida del equipo **CV TP final - Grabaciones**. Para reproducir el análisis, usar los archivos de las tres subcarpetas y conservar sus nombres.

## Alineación y alcance

Se correlacionaron segmentos del audio de las cámaras y se cotejaron los tiros en las tres vistas. Los campos `inicio_audio_*` ubican el inicio de un mismo segmento de 2 s en cada clip. Para ubicar un evento en la vista trasera o variable, sumar el desfase correspondiente al tiempo en perfil. La alineación y la suelta son estimaciones para localizar cada tiro.

Las consignas se registraron después de grabar y describen el gesto intentado. La lista grabada incluye pelota muy alta y el tiro a una mano, y carece de tandas específicas de suelta a la altura del pecho o de final sin extender el brazo.

La sesión se hizo sin un patrón de calibración independiente y sin una distancia conocida para verificar la reconstrucción. La comparación de una cámara con estos videos es exploratoria. Una referencia 3D cuantitativa requiere documentar la calibración y su verificación.
