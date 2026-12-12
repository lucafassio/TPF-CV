"""Analisis sin marcas: sigue al tirador, detecta el angulo de la camara y la suelta.

Las funciones de arriba son puras (reciben arrays) y las de abajo corren los modelos.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from demo_perfil import CHEQUEOS_POR_VISTA, CHEQUEOS_TRASEROS

VISTAS_DETECTADAS = ('perfil', 'oblicua', 'atras', 'frente')
CHEQUEOS_VISTA = dict(CHEQUEOS_POR_VISTA)
CHEQUEOS_VISTA['oblicua'] = CHEQUEOS_VISTA['perfil']
CHEQUEOS_VISTA['frente'] = CHEQUEOS_TRASEROS
CHEQUEOS_CON_SUELTA_CONFIRMADA = ('brazo-aro', 'codo-estirado', 'liberacion-frente')
MOTIVO_SUELTA_DE_RESPALDO = 'La suelta se estimó con un método de respaldo.'

# Medido en la grabacion: de perfil 0,16 a 0,33 y desde atras 0,41 a 0,54 (50 videos).
RAZON_PERFIL, RAZON_ANCHA = 0.35, 0.40
DISTANCIA_CON_PELOTA = 0.5  # Centro de la pelota a la caja agrandada, en altos de caja.
IOU_MINIMO = 0.2
CERCA, LEJOS = 2.5, 3.0  # Pelota a la muneca, en radios de la pelota.
SIN_VOLVER_S = 0.30
CLASE_PELOTA = 0
ESCANEO_HZ = 10
REFINAR_S = 0.25
MEMORIA_MAX_CUADROS_ESCANEO = 256 * 1024**2


# ---------------------------------------------------------------- funciones puras

def clasificar_vista(poses):
    poses = np.asarray(poses, dtype=float)
    if poses.ndim != 3 or poses.shape[1:] != (17, 2):
        raise ValueError('Las poses tienen que ser (n, 17, 2)')
    tronco = poses[:, [5, 6, 11, 12]]
    usables = np.isfinite(tronco).all(axis=(1, 2))
    if usables.sum() < 3:
        raise ValueError('No se ve el tronco del tirador en suficientes cuadros para saber el angulo de la camara')
    p = poses[usables]
    ancho = (np.abs(p[:, 5, 0] - p[:, 6, 0]) + np.abs(p[:, 11, 0] - p[:, 12, 0])) / 2
    torso = np.linalg.norm((p[:, 5] + p[:, 6]) / 2 - (p[:, 11] + p[:, 12]) / 2, axis=1)
    validos = torso > 0
    if validos.sum() < 3:
        raise ValueError('No se ve el tronco del tirador en suficientes cuadros para saber el angulo de la camara')
    razon = float(np.median(ancho[validos] / torso[validos]))
    if razon < RAZON_PERFIL:
        return 'perfil'
    if razon > RAZON_ANCHA:
        # Desde atras el lado derecho del cuerpo queda a la derecha de la imagen; de frente, al reves.
        # (La cara no sirve: el modelo ubica nariz y ojos aunque el tirador este de espaldas.)
        orden = np.sign(p[:, 6, 0] - p[:, 5, 0]) + np.sign(p[:, 12, 0] - p[:, 11, 0])
        return 'atras' if np.median(orden) > 0 else 'frente'
    return 'oblicua'


def chequeos_para(vista):
    if vista not in CHEQUEOS_VISTA:
        raise ValueError(f'Vista desconocida: {vista}')
    return CHEQUEOS_VISTA[vista]


def requiere_abstencion_suelta(clave, metodo):
    return clave in CHEQUEOS_CON_SUELTA_CONFIRMADA and metodo not in ('pelota-rfdetr', 'manual')


def vista_demo(vista):
    if vista in ('perfil', 'oblicua'):
        return 'perfil'
    if vista in ('atras', 'frente'):
        return 'atras'
    raise ValueError(f'Vista desconocida: {vista}')


def _iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    interseccion = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - interseccion
    return interseccion / union if union > 0 else 0.0


def _distancia_pelota(caja, pelota):
    ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
    if alto <= 0:
        return np.inf
    x1, y1 = caja[0] - 0.1 * ancho, caja[1] - 0.1 * alto
    x2, y2 = caja[2] + 0.1 * ancho, caja[3] + 0.1 * alto
    cx, cy = (pelota[0] + pelota[2]) / 2, (pelota[1] + pelota[3]) / 2
    dx = max(x1 - cx, 0.0, cx - x2)
    dy = max(y1 - cy, 0.0, cy - y2)
    return float(np.hypot(dx, dy) / alto)


def _area(caja):
    return float((caja[2] - caja[0]) * (caja[3] - caja[1]))


def seguir_tirador(personas, pelotas):
    if len(personas) != len(pelotas):
        raise ValueError('Hace falta una lista de pelotas por cuadro')
    cajas = [np.asarray(p, dtype=float).reshape(-1, 4) for p in personas]
    elegidas = [None] * len(cajas)
    semilla = None
    for i, (lista, pelota) in enumerate(zip(cajas, pelotas)):
        if pelota is None or not len(lista):
            continue
        candidatas = [(_distancia_pelota(c, pelota), -_area(c), k) for k, c in enumerate(lista)]
        distancia, _, k = min(candidatas)
        if distancia <= DISTANCIA_CON_PELOTA:
            semilla = (i, lista[k])
            break
    if semilla is None:
        for i, lista in enumerate(cajas):
            if len(lista):
                semilla = (i, lista[int(np.argmax([_area(c) for c in lista]))])
                break
    if semilla is None:
        return elegidas
    inicio, caja = semilla
    elegidas[inicio] = caja.copy()
    for rango in (range(inicio + 1, len(cajas)), range(inicio - 1, -1, -1)):
        ultima = caja
        for i in rango:
            if not len(cajas[i]):
                continue
            solapes = [_iou(ultima, c) for c in cajas[i]]
            k = int(np.argmax(solapes))
            if solapes[k] >= IOU_MINIMO:
                ultima = cajas[i][k]
                elegidas[i] = ultima.copy()
    return elegidas


def detectar_suelta(tiempos, munecas, pelotas, codos):
    tiempos = np.asarray(tiempos, dtype=float)
    munecas = np.asarray(munecas, dtype=float).reshape(-1, 2)
    codos = np.asarray(codos, dtype=float)
    n = len(tiempos)
    if len(munecas) != n or len(pelotas) != n or len(codos) != n:
        raise ValueError('Tiempos, munecas, pelotas y codos tienen que tener el mismo largo')
    distancias = np.full(n, np.nan)
    alturas = np.full(n, np.nan)
    for i, pelota in enumerate(pelotas):
        if pelota is None or not np.isfinite(munecas[i]).all():
            continue
        cx, cy, r = (float(v) for v in pelota)
        if r > 0:
            distancias[i] = np.hypot(cx - munecas[i, 0], cy - munecas[i, 1]) / r
            alturas[i] = cy
    candidatos = []
    for i in range(n):
        if not distancias[i] <= CERCA:
            continue
        separa = any(distancias[j] >= LEJOS and alturas[j] < alturas[i] for j in range(i + 1, min(i + 4, n)))
        if not separa:
            continue
        despues = (tiempos > tiempos[i]) & (tiempos <= tiempos[i] + SIN_VOLVER_S)
        if np.any(distancias[despues] <= CERCA):
            continue
        candidatos.append(i)
    if candidatos:
        return float(tiempos[candidatos[0]]), 'pelota'
    aumentos = np.diff(codos)
    if len(aumentos) and np.any(np.isfinite(aumentos)) and np.nanmax(aumentos) > 0:
        k = int(np.nanargmax(aumentos))
        return float(tiempos[k + 1]), 'pose'
    raise ValueError('No se pudo ubicar la suelta: no se ve la pelota ni el brazo de tiro')


# ---------------------------------------------------------------- con modelos

EBARD_URL = 'https://huggingface.co/GabrieleGiudici/E-BARD-detection-models/resolve/main/BODD_yolov8n_0001.pt'
EBARD_SHA256 = 'dfe3534d51bb21024d1a400c37f0c1fbf0c8b96ea9a56a5f3cb5454813bfd641'  # docs/baselines/environment.json


def _bajar_ebard(ruta):
    import hashlib

    import requests

    print('descargando ebard', flush=True)
    respuesta = requests.get(EBARD_URL, timeout=180)
    respuesta.raise_for_status()
    if hashlib.sha256(respuesta.content).hexdigest() != EBARD_SHA256:
        raise ValueError('Los pesos de E-BARD bajados no coinciden con el hash esperado')
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(respuesta.content)


def _cargar_pelota(modelos, dispositivo):
    from ultralytics import YOLO

    ruta = Path(modelos) / 'ebard.pt'
    if not ruta.is_file():
        _bajar_ebard(ruta)
    return YOLO(str(ruta)), ('cuda:0' if dispositivo == 'cuda' else 'cpu')


def _pelotas(modelo, imagen):
    yolo, dispositivo = modelo
    datos = yolo.predict(imagen, conf=0.25, imgsz=1280, device=dispositivo, verbose=False)[0].boxes.data
    datos = datos.cpu().numpy() if hasattr(datos, 'cpu') else np.asarray(datos)
    return [fila[:5] for fila in datos if int(fila[5]) == CLASE_PELOTA]


@dataclass(frozen=True)
class ModelosAnalisis:
    poses: tuple
    pelota: tuple
    pelota_mano: object


def preparar_modelos_analisis(modelos, hilos, dispositivo):
    from demo_rodilla import cargar_modelos

    poses = cargar_modelos(modelos, hilos, dispositivo, incluir_mano=True)
    pelota = _cargar_pelota(modelos, dispositivo)
    # Los chequeos de mano usan E-BARD en CPU incluso cuando el escaneo usa CUDA.
    pelota_mano, _ = _cargar_pelota(modelos, 'cpu')
    # Ultralytics inicializa el motor y mueve los pesos en la primera predicción.
    _pelotas(pelota, np.zeros((96, 54, 3), dtype=np.uint8))
    return ModelosAnalisis(poses, pelota, pelota_mano)


def _pelota_mas_cercana(lista, caja):
    if not lista:
        return None
    if caja is None:
        return max(lista, key=lambda b: b[4])[:4]
    return min(lista, key=lambda b: _distancia_pelota(caja, b[:4]))[:4]


def _centro_radio(caja):
    if caja is None:
        return None
    return ((caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2, (caja[2] - caja[0] + caja[3] - caja[1]) / 4)


def interpolar_cajas(cuadros, cajas):
    """Caja del tirador para cualquier cuadro, interpolando entre los seguidos."""
    puntos = [(c, np.asarray(b, dtype=float)) for c, b in zip(cuadros, cajas) if b is not None]
    if not puntos:
        return lambda cuadro: None
    marcas = np.array([c for c, _ in puntos], dtype=float)
    valores = np.stack([b for _, b in puntos])

    def caja_para(cuadro):
        caja = np.array([np.interp(cuadro, marcas, valores[:, k]) for k in range(4)])
        ancho, alto = caja[2] - caja[0], caja[3] - caja[1]
        # Margen para no cortar el brazo cuando sube entre dos cuadros seguidos.
        return caja + np.array([-0.08 * ancho, -0.12 * alto, 0.08 * ancho, 0.04 * alto])

    return caja_para


def _angulo_codo(pose, mano):
    hombro, codo, muneca = (6, 8, 10) if mano == 'derecha' else (5, 7, 9)
    a, b, c = pose[hombro], pose[codo], pose[muneca]
    if not (np.isfinite(a).all() and np.isfinite(b).all() and np.isfinite(c).all()):
        return np.nan
    u, v = a - b, c - b
    norma = np.linalg.norm(u) * np.linalg.norm(v)
    return float(np.degrees(np.arccos(np.clip(u @ v / norma, -1, 1)))) if norma else np.nan


def _refinar_suelta(captura, fps, total, suelta, metodo, mano, pelota, caja_para, pose_en):
    import cv2

    primero = max(0, round((suelta - REFINAR_S) * fps))
    ultimo = min(total - 1, round((suelta + REFINAR_S) * fps))
    muneca = 10 if mano == 'derecha' else 9
    finos_t, finos_m, finos_p, finos_c = [], [], [], []
    captura.set(cv2.CAP_PROP_POS_FRAMES, primero)
    for cuadro in range(primero, ultimo + 1):
        ok, imagen = captura.read()
        if not ok:
            break
        caja = caja_para(cuadro)
        if caja is None:
            continue
        pose = pose_en(imagen, caja)
        finos_t.append(cuadro / fps)
        finos_m.append(pose[muneca])
        finos_p.append(_centro_radio(_pelota_mas_cercana(_pelotas(pelota, imagen), caja)))
        finos_c.append(_angulo_codo(pose, mano))
    if finos_t:
        try:
            fina, metodo_fino = detectar_suelta(finos_t, finos_m, finos_p, finos_c)
        except ValueError:
            return suelta, metodo
        if metodo_fino == 'pelota' or metodo == 'pose':
            return fina, metodo_fino
    return suelta, metodo


def _leer_cuadros_escaneo(captura, cuadros):
    """Lee los índices crecientes y conserva la búsqueda puntual como respaldo."""
    import cv2

    siguiente = 0
    for cuadro in cuadros:
        ok = False
        for _ in range(siguiente, cuadro + 1):
            if not captura.grab():
                break
        else:
            if captura.get(cv2.CAP_PROP_POS_FRAMES) == cuadro + 1:
                ok, imagen = captura.retrieve()
        if not ok:
            captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
            ok, imagen = captura.read()
        if not ok:
            break
        siguiente = cuadro + 1
        yield cuadro, imagen


def analizar_video(video, mano, *, modelos, dispositivo='cpu', hilos=6, estimador_suelta=None,
                   cuadro_suelta=None, modelos_cargados=None):
    """Corre el producto completo sobre un video con un solo tiro."""
    import cv2

    from demo_perfil import analizar
    from demo_rodilla import cargar_modelos, puntos_visibles

    if modelos_cargados is None:
        detector, cuerpo, *_ = cargar_modelos(modelos, hilos, dispositivo, incluir_mano=False)
        pelota = _cargar_pelota(modelos, dispositivo)
        opciones = {}
    else:
        detector, cuerpo, *_ = modelos_cargados.poses
        pelota = modelos_cargados.pelota
        opciones = {'modelos_cargados': modelos_cargados.poses, 'pelota_mano': modelos_cargados.pelota_mano}
    captura = cv2.VideoCapture(str(video))
    try:
        fps = captura.get(cv2.CAP_PROP_FPS)
        total = int(captura.get(cv2.CAP_PROP_FRAME_COUNT))
        if not fps > 0 or total <= 0:
            raise ValueError('No se pudo leer la cadencia o la duracion del video')
        if cuadro_suelta is not None and (type(cuadro_suelta) is not int or not 0 <= cuadro_suelta < total):
            raise ValueError('El cuadro de suelta manual no pertenece al video')
        salto = max(1, round(fps / ESCANEO_HZ))
        cuadros = list(range(0, total, salto))

        # 1. Escaneo: personas y pelota en todo el video.
        personas, pelotas_crudas, tiempos = [], [], []
        # Reutilizar imágenes entre pasadas sin retener un video largo completo.
        imagenes = {}
        presupuesto = MEMORIA_MAX_CUADROS_ESCANEO
        for cuadro, imagen in _leer_cuadros_escaneo(captura, cuadros):
            if imagen.nbytes <= presupuesto:
                imagenes[cuadro] = imagen
                presupuesto -= imagen.nbytes
            tiempos.append(cuadro / fps)
            personas.append(np.asarray(detector(imagen)).reshape(-1, 4))
            pelotas_crudas.append(_pelotas(pelota, imagen))
        cuadros = cuadros[:len(tiempos)]
        if not cuadros:
            raise ValueError('El video no tiene cuadros legibles')
        mejores = [max(lista, key=lambda b: b[4])[:4] if lista else None for lista in pelotas_crudas]
        seguidas = seguir_tirador(personas, mejores)
        if all(c is None for c in seguidas):
            raise ValueError('No se encontro a ninguna persona en el video')
        caja_para = interpolar_cajas(cuadros, seguidas)

        def pose_en(imagen, caja):
            puntos, puntajes = cuerpo(imagen, bboxes=[caja])
            return puntos_visibles(puntos[0], puntajes[0], imagen.shape, list(range(17)))

        # 2. Pose del tirador seguido y pelota junto a el.
        poses, pelotas = [], []
        muneca = 10 if mano == 'derecha' else 9
        for cuadro, caja, pelotas_cuadro in zip(cuadros, seguidas, pelotas_crudas):
            if caja is None:
                poses.append(np.full((17, 2), np.nan))
                pelotas.append(None)
                continue
            imagen = imagenes.pop(cuadro, None)
            if imagen is None:
                captura.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
                ok, imagen = captura.read()
                if not ok:
                    imagen = None
            poses.append(pose_en(imagen, caja_para(cuadro)) if imagen is not None else np.full((17, 2), np.nan))
            pelotas.append(_centro_radio(_pelota_mas_cercana(pelotas_cuadro, caja)))
        imagenes.clear()
        poses = np.asarray(poses)
        # 3. La marca visual, cuando se proporciona, sirve de control de los avisos.
        if cuadro_suelta is not None:
            cuadro, metodo = cuadro_suelta, 'manual'
        else:
            cuadro = (estimador_suelta(captura, mano, caja_para, cuerpo, total)
                      if estimador_suelta is not None else None)
            metodo = 'pelota-rfdetr'
        if cuadro is None:
            codos = [_angulo_codo(p, mano) for p in poses]
            suelta, metodo = detectar_suelta(tiempos, poses[:, muneca], pelotas, codos)
            suelta, metodo = _refinar_suelta(captura, fps, total, suelta, metodo, mano, pelota, caja_para, pose_en)
        else:
            suelta = cuadro / fps

        # 4. Angulo de la camara con los cuadros antes de soltar.
        antes = np.asarray(tiempos) <= suelta
        vista = clasificar_vista(poses[antes] if antes.sum() >= 3 else poses)
    finally:
        captura.release()

    registro = {}
    _, resultados = analizar(Path(video), mano, suelta, chequeos_para(vista), modelos, hilos, dispositivo,
                             vista=vista_demo(vista), registro=registro, caja_para=caja_para,
                             llegada_con_rfdetr=(metodo == 'pelota-rfdetr' and vista == 'perfil'), **opciones)
    if vista == 'frente':
        resultados.update({clave: ('NA', None, 'Requiere una vista desde atrás')
                           for clave in CHEQUEOS_POR_VISTA['atras'] if clave not in resultados})
    for clave in resultados:
        if requiere_abstencion_suelta(clave, metodo):
            resultados[clave] = ('NA', None, MOTIVO_SUELTA_DE_RESPALDO)
    return {'vista': vista, 'suelta': round(suelta, 3), 'metodo_suelta': metodo,
            'resultados': resultados, 'registro': registro}
