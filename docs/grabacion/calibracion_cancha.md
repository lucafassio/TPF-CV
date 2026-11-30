# Calibración de las dos cámaras con medidas de cancha

La calibración reconstruye en metros. Las tres distancias por el piso y las dos alturas
fijan el triángulo entre los celulares y el punto de tiro. Las marcas del punto de tiro en
ambas vistas ubican ese triángulo en las imágenes. Las articulaciones sincronizadas y
estabilizadas permiten ajustar la orientación y las focales dentro de 0,8 a 1,5 veces la
focal de ficha, convertida a píxeles para el tamaño de cada video.

El círculo blanco pintado justo delante de la línea de tiro libre se triangula con
las cámaras ya calibradas. La cinta da una comparación independiente para su distancia
al punto de tiro. Como el círculo está pintado sobre la cancha, su altura esperada es cero.
Tanto las marcas del círculo como esa distancia se reservan para la verificación.

## Entradas

1. Poné los clips originales de perfil y atrás en `data/grabacion/clips/` y seguí los pasos de
   [triangulación por tanda](triangulacion.md) hasta tener las poses y las homografías.
2. Tomá las cinco medidas de calibración que indica el kit. Para verificar, medí con
   la cinta por el piso desde el punto de tiro de cada tanda hasta el centro del círculo.
   Exportá la hoja `mediciones` como CSV UTF-8 y cargá esa distancia en una columna
   `tiro_circulo_cm`. El [CSV de ejemplo](mediciones_cancha_ejemplo.csv) muestra
   el formato. Se aceptan CSV separados por coma o punto y coma y decimales con punto o
   coma. Si una tanda aún no tiene esa distancia medida, dejá la celda vacía.
3. Usá las [marcas de la grabación](marcas_cancha.json) o creá un archivo con
   `marcar_cancha.py`. Las marcas se guardan desde el cuadro cero, en píxeles de la imagen
   original. El punto de tiro debe coincidir con la posición entre los pies que se va a
   medir en cancha. Para el círculo, marcá el centro de la pintura cuando esté visible
   completo. Es un punto fijo, así que se puede usar un cuadro distinto en cada vista.

```powershell
python scripts/marcar_cancha.py --tanda 1 --vista atras --marcas data/grabacion/marcas_cancha.json
```

Usá **T** para seleccionar el punto de tiro, **C** para seleccionar el círculo, un clic para
colocar la marca, **+/-** para acercar o alejar, **D** para borrar la marca seleccionada y
**S** para guardar. Si los dos puntos se ven mejor en cuadros distintos, abrí la misma vista
con `--cuadro` para marcar cada uno. La herramienta indica si el cuadro tiene homografía.

## Correr la calibración

```powershell
python scripts/triangulacion_tandas.py --fase calibrar --mediciones data/grabacion/mediciones.csv --marcas docs/grabacion/marcas_cancha.json --origen-mediciones cancha
```

Para una prueba con la grabación, pasá el CSV de ejemplo y `--origen-mediciones ejemplo`.
`--tandas 1 3` limita el informe a las tandas elegidas. El informe de la corrida queda en
`data/grabacion/calibracion-cancha/<origen>/verificacion.json`. Cada tanda guarda su
informe y su `esqueleto_3d.npz` debajo de esa carpeta. El NPZ conserva el contrato que lee
la prueba de una cámara. Los puntos están en metros, en los ejes de perfil. Para obtener
la altura sobre el piso, proyectá sobre el vector `arriba` y sumá `altura_perfil_m`.

## Criterio de verificación

Estos son los límites por tanda para la prueba en cancha.

- Altura reconstruida del círculo a **5 cm** o menos del nivel del piso.
- Diferencia absoluta de hasta **5 cm** entre la distancia por el piso reconstruida y
  la medida con cinta.
- Círculo delante de ambas cámaras, con error de reproyección en cada vista de hasta el
  **0,5 % de la diagonal** del video (11 px en 1080 × 1920).

El informe registra los valores esperados, los reconstruidos y su diferencia con signo.
Con medidas de cancha y los tres límites satisfechos, el informe identifica la tanda
como `cuantitativa_piso`. El resultado cubre la escala y el nivel del piso cerca del tiro.
La precisión de la reconstrucción a la altura del tirador se evalúa por separado.

## Estado de las seis tandas

La prueba sintética usa el CSV de ejemplo y pasa las seis tandas por el mismo lector, el
mismo ajuste y la misma verificación que se usan para la grabación. También comprueba que
alterar la distancia reservada modifica el veredicto sin cambiar las cámaras.

En la grabación se marcaron el punto de tiro y el círculo en ambas vistas de las seis
tandas. Una corrida con las medidas inventadas reconstruyó 250 cuadros de los 61 tiros y
no pasó la verificación. La verificación de la grabación requiere medir con cinta las
posiciones de las cámaras y la distancia al círculo.
