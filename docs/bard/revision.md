# Revisión local de la reconstrucción 2D de BARD

La página abre los recortes del equipo y permite revisar si el esqueleto sigue al tirador. La revisión visual y los puntos marcados se guardan en el navegador.

## Preparar los recortes

A cada copia del repo se le agrega el lote por separado. `data/` está en `.gitignore`.

1. Colocar los 51 MP4 de [los recortes de tiros libres de BARD](https://github.com/lucafassio/TPF-CV/issues/22) en `data/bard/recortes/`. Si están disponibles, conservar `lista.csv` en esa carpeta y `data/bard/estado/` al lado. El generador usa la lista para verificar el lote y el estado del recorte para identificar al tirador.
2. Desde la raíz del repositorio, instalar las dependencias y precalcular la reconstrucción.

   ```sh
   python -m pip install -r docs/piloto/requirements.txt
   python scripts/revision_bard.py preparar
   ```

   La primera corrida descarga YOLOX y RTMW si faltan. Para reutilizar una carpeta que ya contiene `yolox/end2end.onnx` y `rtmw/end2end.onnx`, usar `--modelos RUTA`. Las corridas siguientes reutilizan los clips que siguen iguales. Los resultados quedan en `data/bard/revision/`. Los videos, pesos y resultados generados quedan fuera de Git.

3. Arrancar el servidor y abrir [Revisión de tiros libres](http://127.0.0.1:8765/).

   ```sh
   python scripts/revision_bard.py servir
   ```

   Ambos comandos aceptan `--recortes RUTA` y `--salida RUTA` si los datos están en otra carpeta. Para una prueba con un lote más chico, indicar `--cantidad N` al preparar y usar una carpeta de salida separada.

## Revisar y exportar

- Elegir un recorte y recorrerlo con el deslizador o los botones de un cuadro. Los cuadros se numeran desde cero. Si un cuadro clave falta o se detectó mal, pausar en el cuadro correcto y elegirlo. La liberación automática usa la apertura del codo como aproximación.
- Registrar la vista, la visibilidad, el esqueleto utilizable y los fallos, o excluir el recorte con un motivo. Pulsar **Guardar revisión**. Los campos vacíos quedan como **Sin registrar**.
- Solo en la muestra elegida para medir el error, pausar en un cuadro clave y abrir **Marcar articulaciones en la muestra**. Seleccionar una articulación y hacer clic sobre ella en la imagen. Se puede ocultar el esqueleto antes de marcar. Repetir un clic para la misma articulación y cuadro reemplaza esa marca.
- **Exportar revisión** descarga un JSON con el total y el desglose por vista, las observaciones y exclusiones, los eventos y las marcas. El listado de articulaciones permite identificar cada índice exportado. Cada marca conserva sus coordenadas manuales y estimadas en píxeles del video original.

El error es la distancia euclidiana media de las marcas que tienen estimación 2D en el mismo cuadro, excluyendo los recortes descartados. El resumen cuenta por separado los clips y cuadros marcados, las marcas totales y las comparables. Mientras no haya puntos comparables, la media queda vacía. Mantener el mismo navegador, perfil y la dirección `127.0.0.1:8765` para seguir con los datos guardados.

## Pruebas

```sh
node --test tests/revision_guardado.test.mjs tests/revision_resumen.test.mjs
```
