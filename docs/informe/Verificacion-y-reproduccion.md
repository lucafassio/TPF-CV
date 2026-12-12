# Revisión puntual y reproducción · TPF I308

## Qué se verificó

- La ecuación (1) usa una mitad en cada término cuadrático. Su gradiente es $AW-B$, con $A=X^\top X+\lambda I$ y $B=X^\top Y+\lambda W_{\mathrm{ini}}$. El código usa las sumas del lote, $\lambda=0{,}5\,\mathrm{media}(\operatorname{diag}(X^\top X))$, 60 pasos y el inverso de la máxima suma absoluta por fila de $A$. La ecuación de momento reproduce $(k-1)/(k+2)$. La curva publicada es la RMSE de entrenamiento sin penalización. [Código del ajuste](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/scripts/ajustar_motionbert_spl.py)
- Se precisaron las 12 articulaciones bilaterales, el centrado en el punto medio de las caderas por cuadro, la evaluación en la rejilla original de SPL y la ventana hasta 200 ms después de la suelta. Se promedian primero las distancias válidas de cada tiro y luego se da igual peso a los tiros de la vista. No se ajusta rotación. La escala del contraste inicial y la escala usada para inicializar la cabeza se estiman con los tiradores de ajuste. [Evaluador del MPJPE](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/scripts/comparar_lifting_spl.py)
- No se localizaron curvas de aprendizaje de coordinación en GitHub ni en los resultados locales. El entrenador calcula la pérdida en cada época, pero su programa exporta resultados por tiro, resúmenes, errores temporales y sensibilidad. El SVG publicado muestra trayectorias articulares alrededor de la suelta. [Código y resultados de coordinación](https://github.com/lucafassio/TPF-CV/tree/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/piloto/llegada-temporal)
- Se recuperó la captura real de T5-04 del LaTeX original. La figura 7 muestra dos recortes para conservar visibles la pose y el aviso. Se revisaron visualmente las ocho páginas A4 en IEEEtran y se verificaron los destinos de las referencias internas.

## Obtener el código y los datos

La revisión de partida se fijó en [el commit 5e7ad55](https://github.com/lucafassio/TPF-CV/tree/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50). GitHub permitió leer ese repositorio con la cuenta conectada y reportó visibilidad privada. Queda sin verificar el permiso de las cuentas concretas de la cátedra. La comprobación del repositorio se hizo en lectura.

Con acceso concedido, ejecutar:

```sh
git clone https://github.com/lucafassio/TPF-CV.git
cd TPF-CV
git checkout 5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50
```

Desde esa raíz, seguir estos protocolos. Los comandos que ajustan modelos se indican para reproducir el trabajo original. La revisión editorial se hizo sin volver a ejecutarlos.

| Resultado | Insumos y comandos documentados | Archivos para contrastar |
|---|---|---|
| MotionBERT y contraste inicial | Descargar el subconjunto `basketball/freethrow` de SPL. Preparar pares 2D/3D y pliegues con `python scripts/spl_monocular.py --output data/spl_monocular`. Colocar las implementaciones oficiales de MotionBERT y VideoPose3D en `data/lifting` en las revisiones que indica el protocolo, y sus pesos en `data/lifting/modelos` con los nombres publicados. Para el contraste usar `scripts/comparar_lifting_spl.py`; para el ajuste, `scripts/ajustar_motionbert_spl.py`; para el control trasero, `scripts/chequear_spl_desde_atras.py` después de generar las cabezas. [Protocolo SPL, pesos y revisiones](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/spl/README.md) | `poses.csv` y `chequeos.csv` del directorio de cada corrida. `curvas.csv` y `resumen.json` para el ajuste. |
| Relleno | SPL y entorno del piloto. El protocolo documenta PyTorch 2.9.1 en CPU. `python scripts/entrenar_interpolacion.py` y `python scripts/evaluar_interpolacion.py` son la ruta de entrenamiento y evaluación. [Protocolo de relleno](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/interpolacion/README.md) | `docs/interpolacion/resultados_spl.csv` y `curvas.png` de referencia. La corrida genera `pesos.pt`, `curvas.csv` y resultados en `data/interpolacion`. |
| Postura, matriz por consigna | Videos originales con nombres de `tandas.csv`, marcas de `tiros.csv` y los pesos de YOLOX y RTMW. Repetir con `evaluar_estabilidad_demo.py`, usando las carpetas de perfil y trasera y el dispositivo documentado. Para auditar el conteo, filtrar `es_base=1` y agrupar por chequeo, consigna, estado y dirección. [Protocolo y CSV de postura](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/piloto/estabilidad-demo/README.md) | `docs/piloto/estabilidad-demo/por-corrida.csv` y registro de consignas. |
| Suelta, 12/33 frente a 32/33 | Usar originales, planilla `muestra.csv`, anotaciones visuales y los pesos de E-BARD y RF-DETR Small. El protocolo del banco documenta `rfdetr==1.13.0`, PyTorch con CUDA y ONNX Runtime GPU. `scripts/validar_avisos_suelta.py --help` lista las rutas de videos, recortes, salida y pesos requeridas. El siguiente paso usa `scripts/resumir_avisos_suelta.py` y `gesto.csv`. Para auditar el resultado del informe a partir del CSV, excluir las cinco filas con supresión y contar errores absolutos de hasta un cuadro. [Protocolo, datos y arnés de suelta](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/piloto/avisos-suelta/README.md) | `por-toma.csv` y `avisos.csv` de la carpeta del experimento. El primero permite verificar las cifras sin volver a correr inferencia. |
| Coordinación | En el protocolo manual, `extraer.py` usa el caché de poses y las marcas visuales; `temporal.py` ejecuta el contraste por tirador. En el protocolo automático se requieren además los videos originales de perfil, pesos con CUDA e `imageio-ffmpeg`. Ejecutar `python docs/piloto/llegada-automatica/adquirir.py --videos data/grabacion/videos` y luego `python docs/piloto/llegada-automatica/evaluar.py --modelo scripts/llegada_modelada.json`. [Protocolo manual](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/piloto/llegada-temporal/README.md) · [Protocolo automático](https://github.com/lucafassio/TPF-CV/blob/5e7ad55f4a70b9dd4a15c83dc32a5c2b8b4c9e50/docs/piloto/llegada-automatica/README.md) | Totales y resultados por tiro. Usar el protocolo y subconjunto correctos para reconstruir cada mitad de la tabla VI. |

## Límites de verificación

- Los videos propios, algunos cachés y los pesos de gran tamaño están fuera del repositorio. Consultar los CSV publicados permite auditar los conteos, pero volver a ejecutar el flujo sobre los videos propios exige disponer de las tomas originales. No se verificó la ejecución de punta a punta desde una máquina limpia.
- La salida de la app usa un ajuste con 44 trayectorias, mientras que los resultados de coordinación se obtuvieron reservando un tirador por pliegue.
- Los enlaces públicos de datos, pesos y bibliografía se contrastaron con sus páginas de proyecto o registros. Varios destinos editoriales bloquearon la apertura automatizada directa pese a figurar indexados. En esos casos se verificaron los datos bibliográficos por registros alternativos. Tampoco se verificó una descarga completa de los pesos.
- Siguen pendientes el detalle por corrida de las permutaciones y la constancia formal de aprobación del tema, señalados en la auditoría anterior.
