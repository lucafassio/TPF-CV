# ¿Se puede medir «mano firme» con una cámara de perfil?

**Dejamos «mano firme» fuera del demo.** Al reducir el recorte, RTMPose-hand siguió la muñeca de tiro en 83 de 84 cuadros revisados, frente a 72 con el recorte base. La mejora permite seguir probando la medición. Todavía hay saltos de ángulo en algunos cuadros y falta verificar si el ángulo en la imagen representa la estabilidad de la muñeca durante el gesto.

## Muestra y revisión

Se reutilizaron los seis tiros de perfil de la [prueba de pelota y suelta](pelota-suelta.md), con tres tiradores y una mano izquierda. Se procesaron 48 cuadros consecutivos por tiro a unos 60 fps, desde 750 ms antes del último contacto visible con la pelota hasta dos cuadros después. Se revisaron cuadro a cuadro dos ventanas de siete cuadros por tiro. La primera aproxima el armado, de −17 a −11 cuadros (unos −283 a −183 ms). La segunda va de −8 a −2 (unos −133 a −33 ms). Las dos ventanas se anclan en la marca visual de contacto. El inicio del latigazo no se anotó por separado.

YOLOX localizó al tirador y RTMW estimó el codo y la muñeca de tiro. RTMPose-hand preentrenado estimó 21 puntos en un recorte cuadrado centrado en esa muñeca. El lado base del recorte, antes del margen interno de RTMLib, es 1,6 veces el mayor valor entre la longitud proyectada del antebrazo y la mitad del tronco, con un mínimo de 60 píxeles. Se probó el 80 % y el 120 % de ese lado. Para medir la sensibilidad cerca del recorte más chico, se repitió también al 72 % y al 88 %, con el mismo centro.

La revisión visual compara el recorte original con el esqueleto. Un cuadro cuenta como seguido si la muñeca y la dirección aproximada de la palma corresponden a la mano de tiro. Un tiro tiene seguimiento continuo si los 14 cuadros revisados pasan ese criterio. Para aproximar el ángulo dorsal en la imagen se mide el ángulo codo–muñeca–centro de la palma, con la muñeca tomada de RTMPose-hand y el centro de la palma estimado con las bases del índice, medio y meñique. La medición es una proyección 2D. La auditoría fue de una sola pasada visual y carece de una referencia angular independiente.

## Resultados

| Tiro | Armado, base | Antes de la suelta, base | Armado, al 80 % | Antes de la suelta, al 80 % |
| --- | ---: | ---: | ---: | ---: |
| T1-02 | 7/7 | 4/7 | 7/7 | 7/7 |
| T2-02 | 7/7 | 7/7 | 7/7 | 7/7 |
| T3-02 | 7/7 | 2/7 | 7/7 | 7/7 |
| T5-01 | 7/7 | 7/7 | 7/7 | 7/7 |
| T5-04 | 7/7 | 7/7 | 7/7 | 7/7 |
| T6-06 | 3/7 | 7/7 | 6/7 | 7/7 |
| **Total** | **38/42** | **34/42** | **41/42** | **42/42** |

El seguimiento completo pasó de **3/6 a 5/6 tiros**. En el recorte base las 12 pérdidas fueron ubicaciones incorrectas de la mano aun con la muñeca de tiro distinguible. En T1-02 (818, 820 y 821), la muñeca estimada se fue hacia el hombro. En T3-02 (554–556 y 558–559), cayó en el brazo o cerca del otro antebrazo. En T6-06 (2315–2317 y 2319), cayó sobre la propia mano o el torso. El recorte chico recuperó 11 de esos 12 cuadros. En T6-06, cuadro 2315, siguió ubicando la muñeca en los dedos.

La pelota tapa parte de los dedos en la zona de contacto, por ejemplo en T3-02 (558). En T6-06 (2333), inmediatamente después de la suelta, el movimiento dificulta distinguir los dedos. Entre los 84 cuadros auditados hubo **0 pérdidas confirmadas por ocultación total de la muñeca, desenfoque o intercambio con la mano de apoyo**. El ensayo revisa la asociación con la muñeca de tiro y la palma aproximada. La lectura de cada dedo requiere una prueba propia.

### Estabilidad del ángulo

Con el recorte al 80 %, al variar el lado un 10 % en cada dirección sobre el mismo cuadro, el rango entre las tres lecturas tuvo una mediana de **2,8°** y un percentil 90 de **6,6°** en los 83 cuadros en los que el recorte al 80 % siguió la mano. El rango llegó a **10° o más en 5/83** y superó 100° en tres, por saltos de los puntos estimados. En T3-02 (558), por ejemplo, el ángulo fue **126° al 80 %** y **24° al 88 %**. El gesto es el mismo en ambas lecturas. En los tres tiros que siguieron la muñeca con ambos recortes, el ángulo con el recorte chico cambió entre 21° y 35° a lo largo de la ventana previa. Esa variación temporal puede incluir flexión real y cambios de orientación en la imagen.

![Ángulo proyectado de la muñeca en seis tiros. Los puntos muestran el recorte al 80 %, las barras su sensibilidad al tamaño y las cruces las pérdidas del recorte base.](angulo-muneca.png)

[Lecturas de los 84 cuadros auditados](auditoria-muneca.csv).

## Decisión para el demo

- Mantener «mano firme» pendiente. Usar el recorte al 80 % como punto de partida para la próxima evaluación de muñeca y pedir una referencia visual del inicio del latigazo y del eje de mano y antebrazo antes de fijar una tolerancia.
- Posponer el ajuste con FreiHAND. El modelo base ya incluye FreiHAND en su entrenamiento y el recorte más chico recuperó casi todas las pérdidas observadas. Un ajuste tendría sentido si, con la asociación de mano controlada, una prueba separada con tiros reales muestra errores sistemáticos de pose que el ajuste pueda reducir. [Configuración de entrenamiento de MMPose](https://github.com/open-mmlab/mmpose/blob/main/configs/hand_2d_keypoint/rtmpose/hand5/rtmpose-m_8xb256-210e_hand5-256x256.py#L184-L190).

## Reproducir

Instalá las [dependencias del piloto](requirements.txt) y prepará los originales y recortes siguiendo la [prueba de pelota y suelta](pelota-suelta.md). La primera corrida obtiene y verifica el peso ONNX de RTMPose-hand y los pesos de YOLOX y RTMW. Si ya existe la pose de la prueba anterior, podés reutilizarla con `--pose-guardada` apuntando al JSONL del mismo archivo de video.

```sh
python scripts/evaluar_muneca.py data/grabacion/clips/20261124_135737.mp4 --mano izquierda --contacto 823 --modelos data/modelos --salida data/muneca/T1-02
```

| Tiro | Archivo | Cuadro de contacto desde cero | Mano |
| --- | --- | ---: | --- |
| T1-02 | `20261124_135737.mp4` | 823 | Izquierda |
| T2-02 | `normal.mp4` | 117 | Derecha |
| T3-02 | `20261124_140137.mp4` | 562 | Derecha |
| T5-01 | `limite.mp4` | 106 | Derecha |
| T5-04 | `flexiona-poco.mp4` | 116 | Derecha |
| T6-06 | `20261124_141752.mp4` | 2332 | Derecha |

`cuadros.jsonl` conserva las cinco lecturas por cuadro. `vista-*.jpg` muestra el cuadro original junto a la pose del recorte base y `recorte-80-1.jpg` contiene las dos ventanas auditadas con el recorte chico. Los mosaicos quedan en `data/` con los videos. El gráfico y la tabla compartida se construyeron con los ángulos y la revisión visual de los 84 cuadros.
