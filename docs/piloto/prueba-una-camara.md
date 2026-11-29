# Prueba de una cámara

[Prueba de una cámara: RTMW 2D y estimación 3D](https://github.com/lucafassio/TPF-CV/issues/28)

## Qué mide

Por separado para perfil y atrás: codo en el armado, codo estirado y flexión de
rodilla. Desde atrás se agregan antebrazo alineado y codo cerca del cuerpo. Se
usan las reglas y márgenes del catálogo. El seguimiento ocupa los primeros
200 ms después de la liberación y la flexión de rodilla se busca entre medio
segundo antes del inicio concéntrico y la liberación.

Las corridas usan **eventos comunes** sobre el reloj de perfil, para aislar el
efecto de la reconstrucción. En la tanda con pelota hay que pasar los eventos
del tiro sincronizado, incluida la liberación real si se pudo localizar. En el
piloto, el resumen guardado trae un sustituto de la liberación basado en el
codo. Las mediciones del piloto sirven para preparar la comparación.

Cada variante recibe solo los puntos de una vista. MotionBERT Lite y la variante
ajustada comparten la entrada a 50 Hz, tomada de RTMW, y la variante ajustada
promedia las cinco capas de salida de SPL. Se vuelven a medir en los tiempos
observados. En ambos métodos se ocultan las articulaciones para las que RTMW
dio confianza menor a 0,5 (`--confianza`). Un extremo exige que la captura
cubra la ventana y que haya al menos dos observaciones válidas dentro de ella.
Los ángulos internos se miden en 3D cuando la reconstrucción lo permite. Los
ángulos con signo se miden en el plano de atrás, incluso para la referencia 3D.

## Correr con el piloto

Con las dependencias de [triangulación](triangulacion.md) y
[MotionBERT Lite](../spl/README.md#ajuste-de-la-salida-de-motionbert-lite),
ejecutar desde la raíz del repo. Usar la carpeta `data/lifting` que contiene
el repositorio del modelo, el checkpoint original y las cinco capas ajustadas.

```powershell
python scripts/prueba_una_camara.py `
  --eventos data/piloto/revision/resumen_ajustado.json `
  --perfil data/piloto/test1_perfil/cuerpo.jsonl `
  --atras data/piloto/test1_trasera/cuerpo.jsonl `
  --desfase-s 0.6 `
  --triangulacion data/piloto/test1_3d/esqueleto_3d.npz `
  --lifting data/lifting `
  --out data/piloto/prueba-una-camara
```

`--desfase-s` indica cuánto hay que sumar a los tiempos locales de atrás
para llevarlos al reloj de perfil. Se puede ejecutar una sola vista para
diagnóstico. Al omitir `--lifting`, el script usa las detecciones 2D guardadas.
El resumen del piloto se genera con `scripts/piloto_chequeos.py` y el NPZ,
con `scripts/piloto_triangulacion.py`.

Para la comparación corta de SAM 3D Body, correr el modelo solo sobre el video
de atrás y pasar sus reconstrucciones con `--sam-atras archivo.npz`. El NPZ
debe contener `times` en segundos locales de atrás y `points` de forma
`(cuadros, 17, 3)` en orden COCO, con la x hacia la derecha y la y hacia abajo.
Representar las articulaciones que no se pudieron reconstruir con `NaN`.

## Tanda con pelota

[Resultados de la sesión exploratoria y del piloto](monocular-exploratoria/README.md).

Para evaluar la sesión exploratoria completa, usar el registro de
`docs/grabacion/` de la rama principal. Copiar `tandas.csv` y `tiros.csv` a
`data/grabacion/` y los clips originales a `data/grabacion/clips/`.
Crear un JSON con la mano de tiro observada para cada identificador de
tirador. Ejecutar desde la raíz del repositorio:

```powershell
python scripts/extraer_grabacion_rtmw.py data/grabacion
python scripts/evaluar_grabacion_monocular.py data/grabacion `
  --manos data/grabacion/manos.json --lifting data/lifting `
  --out data/grabacion/evaluacion
```

La extracción usa uno de cada cuatro cuadros, entre 1,75 s antes y 0,55 s
después de la suelta registrada. La mano observada, la consigna y los tiempos
de los eventos se conservan en `por_tiro.csv`. Para ejecutar solamente RTMW,
omitir `--lifting`. Si están disponibles los pesos originales de MotionBERT
Lite, usar `--lifting data/lifting --solo-original` para compararlos con RTMW.
El archivo `concordancia.csv` cuenta desacuerdos entre veredictos disponibles
en ambos métodos, por vista y chequeo. `por_consigna.csv` conserva los conteos
de veredictos por consigna. En ángulo libre, se informan los tres chequeos de
ángulos internos y se agrupan por posición de cámara.

La suelta es la aproximación del registro de grabación. Se estima el inicio
concéntrico con la subida de la muñeca y el inicio del lanzamiento con la
apertura del codo, ambos sobre RTMW de perfil. Se trasladan a las otras
vistas usando los tiempos anotados para ese tiro. Cada método estima la pose
con una vista. Los eventos se comparten para aislar la comparación de pose.

Para generar solo las detecciones corporales, colocar los videos de trabajo
en `videos/` en formato MP4. Conservar la cadencia y el inicio de cada clip
al convertir los originales. Usar el nombre sin extensión para cada vista.

```powershell
python scripts/piloto_inferencia.py --only-body --views tanda01_perfil tanda01_atras
```

Pasar los `cuerpo.jsonl` que quedan en `data/piloto/<vista>/` a la evaluación.
Si el registro de sincronización expresa el desfase como tiempo de atrás
menos tiempo de perfil, invertir su signo para `--desfase-s`.

Cambiar `--eventos` por un JSON como el siguiente. Los tiempos son ejemplos.
Incluir la consigna registrada para cada tiro. Usar `null` en los eventos que
no se pudieron ubicar.

```json
{
  "referencia": {
    "tipo": "exploratoria"
  },
  "tiros": [
    {
      "id": "tiro-01",
      "mano": "derecha",
      "consigna": "Codo abierto hacia afuera",
      "eventos": {
        "inicio_concentrico": 4.15,
        "inicio_lanzamiento": 4.39,
        "liberacion": 4.58
      }
    }
  ]
}
```

Para declarar `"tipo": "cuantitativa"`, incluir
`calibracion_independiente` con el registro de calibración y un objeto
`verificacion` con `registro`, `unidad`, `distancia_real` y
`distancia_reconstruida`. La distancia debe haberse reservado para verificar
la reconstrucción en el lugar del tiro. El informe registra la diferencia
absoluta. Pasar el NPZ de la tanda con el mismo contrato que el del piloto
(`times` en tiempos de perfil, `points` 3D en orden COCO, máscara `valid` y
rotación `R` de perfil a atrás).

## Leer el informe

- `por_tiro.csv` conserva el valor, veredicto, consigna y, cuando se pudo
  calcular, el valor y veredicto de la reconstrucción de dos cámaras. Si la
  referencia es exploratoria, esas columnas permiten revisar discrepancias.
- `por_chequeo.csv` agrupa por método, vista y chequeo. Para una referencia
  cuantitativa informa el error absoluto medio de los pares con medición en la
  unidad del chequeo y el porcentaje medio de su margen. La base de las
  correcciones falsas son pares con ambos veredictos y referencia dentro de
  rango. La base de las omitidas son pares con ambos veredictos y referencia
  fuera de rango. Los casos sin veredicto del método y de la referencia se
  cuentan sobre el total de tiros del grupo.
- `referencia.json` registra la calidad de la referencia de la corrida.

## Verificación de la preparación

Se volcaron al formato del informe las 25 lecturas 2D ya publicadas en
[`piloto-test1.html`](../../piloto-test1.html). Corresponden a cinco gestos sin
pelota y cinco chequeos, cada uno con la vista del informe original.

Se probó el flujo con un tiro de SPL proyectado a las dos vistas virtuales.
Produjo 24 filas para los tres métodos, con mediciones y veredictos de la
referencia de la prueba en las 24. Los campos reservados para una referencia
cuantitativa quedaron vacíos. La corrida completa con los videos propios y
la prueba de SAM 3D Body requieren las reconstrucciones de la toma.
