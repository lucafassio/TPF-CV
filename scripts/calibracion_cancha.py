'''Calibración métrica con medidas de cancha y verificación independiente en el piso.'''

import csv
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import cv2
import numpy as np
from scipy.optimize import least_squares

import triangulacion as tr


VISTAS = ('perfil', 'atras')
CAMPOS_CALIBRACION = (
    'perfil_tiro_cm', 'trasera_tiro_cm', 'perfil_trasera_cm',
    'altura_perfil_cm', 'altura_trasera_cm',
)
CAMPO_DISTANCIA = 'tiro_circulo_cm'
TOLERANCIAS_CM = {'altura_circulo_cm': 5.0, CAMPO_DISTANCIA: 5.0}
ERROR_MARCA_DIAGONAL = 0.005
INCLINACION_MAXIMA_RAD = np.radians(30)


def leer_mediciones(path):
    '''Lee las cinco medidas de calibración y, cuando está cargada, la distancia al círculo.'''
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        try:
            dialect = csv.Sniffer().sniff(source.readline(), delimiters=',;')
        except csv.Error:
            raise ValueError('el CSV de mediciones necesita un encabezado separado por coma o punto y coma') from None
        source.seek(0)
        reader = csv.DictReader(source, dialect=dialect)
        campos = (*CAMPOS_CALIBRACION, CAMPO_DISTANCIA)
        if not reader.fieldnames or not {'tanda', *CAMPOS_CALIBRACION}.issubset(reader.fieldnames):
            raise ValueError('faltan columnas de la hoja mediciones en el CSV')
        medidas = {}
        for row in reader:
            tanda = int(row['tanda'])
            if tanda < 1 or tanda in medidas:
                raise ValueError(f'tanda inválida o repetida: {tanda}')
            medidas[tanda] = {}
            for campo in campos:
                value = (row.get(campo) or '').strip().replace(',', '.')
                if not value and campo == CAMPO_DISTANCIA:
                    continue
                try:
                    value = float(value)
                except ValueError:
                    raise ValueError(f'tanda {tanda}: {campo} debe ser un número positivo en cm') from None
                if not np.isfinite(value) or value <= 0:
                    raise ValueError(f'tanda {tanda}: {campo} debe ser un número positivo en cm')
                medidas[tanda][campo] = value
    return medidas


def geometria_cancha(medidas):
    '''Ubica los lentes y el punto de tiro en metros, con el piso en z = 0.'''
    perfil, atras, base, h_perfil, h_atras = [medidas[campo] / 100 for campo in CAMPOS_CALIBRACION]
    if not abs(perfil - atras) < base < perfil + atras:
        raise ValueError('las tres distancias de piso no forman un triángulo')
    x = (perfil**2 + base**2 - atras**2) / (2 * base)
    y = np.sqrt(max(0, perfil**2 - x**2))
    if y <= 0.001 * base:
        raise ValueError('las dos cámaras y el punto de tiro casi forman una recta')
    return np.array([[0, 0, h_perfil], [base, 0, h_atras]]), np.array([x, y, 0])


def punto_estabilizado(marca, archivo_homografias):
    '''Pasa una marca en píxeles del video original al cuadro de referencia de la tanda.'''
    xy = np.asarray(marca['xy'], float)
    cuadro = marca['cuadro']
    if xy.shape != (2,) or not np.isfinite(xy).all() or type(cuadro) is not int or cuadro < 0:
        raise ValueError('la marca debe tener un cuadro entero y dos coordenadas finitas')
    with np.load(archivo_homografias) as cache:
        k = np.searchsorted(cache['frames'], cuadro)
        if k == len(cache['frames']) or cache['frames'][k] != cuadro:
            raise ValueError(f'el cuadro {cuadro} no tiene homografía guardada')
        if (xy < 0).any() or (xy >= cache['size']).any():
            raise ValueError(f'la marca del cuadro {cuadro} queda fuera de la imagen')
        H = cache['homographies'][k:k + 1]
    punto = tr.apply_homographies(xy.reshape(1, 1, 2), H)[0, 0]
    if not np.isfinite(punto).all():
        raise ValueError(f'no se pudo estabilizar la marca del cuadro {cuadro}')
    return punto


def orientacion(centro, tiro, rayo, giro):
    '''Alinea el rayo observado con el punto de tiro y ajusta el giro alrededor de ese rayo.'''
    frente = tiro - centro
    frente /= np.linalg.norm(frente)
    derecha = np.cross(frente, [0, 0, 1])
    derecha /= np.linalg.norm(derecha)
    base = np.stack([derecha, np.cross(frente, derecha), frente])
    eje = np.array([-rayo[1], rayo[0], 0])
    norma = np.linalg.norm(eje)
    inclinacion = eje * (np.arctan(norma) / norma) if norma else eje
    return cv2.Rodrigues(inclinacion)[0] @ cv2.Rodrigues(np.array([0., 0., giro]))[0] @ base


def camaras(parametros, centros, tiro, marcas_tiro, tamanos):
    focales = np.exp(parametros[:2])
    K1, K2 = [tr.intrinsics(focal, *size) for focal, size in zip(focales, tamanos)]
    Q1, Q2 = [orientacion(centro, tiro, np.linalg.solve(K, [*marca, 1]), giro)
              for centro, marca, K, giro in zip(centros, marcas_tiro, (K1, K2), parametros[2:])]
    R = Q2 @ Q1.T
    t = Q2 @ (centros[0] - centros[1])
    return {
        'K1': K1, 'K2': K2, 'R': R, 't': t,
        'P1': tr.projection_matrix(K1, np.eye(3), np.zeros(3)),
        'P2': tr.projection_matrix(K2, R, t),
        'focal1': focales[0], 'focal2': focales[1],
        'arriba': Q1[:, 2], 'altura_perfil_m': centros[0, 2],
        'tiro_3d': Q1 @ (tiro - centros[0]),
    }


def residuo_epipolar(parametros, centros, tiro, marcas_tiro, tamanos, puntos1, puntos2):
    cal = camaras(parametros, centros, tiro, marcas_tiro, tamanos)
    x, y, z = cal['t']
    cruz = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    F = np.linalg.inv(cal['K2']).T @ cruz @ cal['R'] @ np.linalg.inv(cal['K1'])
    lineas2, lineas1 = puntos1 @ F.T, puntos2 @ F
    numerador = np.sum(puntos2 * lineas2, axis=1)
    norma = np.sqrt(np.sum(lineas1[:, :2]**2 + lineas2[:, :2]**2, axis=1))
    return numerador / norma.clip(1e-12)


def calibrar(pares, medidas, marcas_tiro, focales_ficha, rango_focal):
    '''Ajusta focales y orientación, manteniendo fijos los centros y la escala medidos.'''
    centros, tiro = geometria_cancha(medidas)
    tamanos = (pares['size1'], pares['size2'])
    x1, x2, valid = tr.usable(pares['x1'], pares['x2'], pares['valid'])
    indices = np.linspace(0, len(x1) - 1, min(len(x1), tr.CALIBRATION_FRAMES), dtype=int)
    x1, x2 = x1[indices][valid[indices]], x2[indices][valid[indices]]
    if len(x1) < 20:
        raise ValueError('faltan correspondencias 2D para ajustar las cámaras')
    puntos1, puntos2 = [np.column_stack([x, np.ones(len(x))]) for x in (x1, x2)]
    focales_ficha = np.asarray(focales_ficha)
    limite_inferior = [*np.log(rango_focal[0] * focales_ficha), -INCLINACION_MAXIMA_RAD, -INCLINACION_MAXIMA_RAD]
    limite_superior = [*np.log(rango_focal[1] * focales_ficha), INCLINACION_MAXIMA_RAD, INCLINACION_MAXIMA_RAD]
    inicio = [*np.log(focales_ficha), 0, 0]
    candidatos = []
    for lado in (1, -1):
        posicion_tiro = tiro * [1, lado, 1]
        ajuste = least_squares(
            residuo_epipolar, inicio, bounds=(limite_inferior, limite_superior), loss='soft_l1', f_scale=tr.ROBUST_SCALE_PX,
            args=(centros, posicion_tiro, marcas_tiro, tamanos, puntos1, puntos2), x_scale='jac',
        )
        if not ajuste.success or np.linalg.matrix_rank(ajuste.jac) < len(inicio):
            continue
        cal = camaras(ajuste.x, centros, posicion_tiro, marcas_tiro, tamanos)
        puntos = tr.triangulate(cal['P1'], cal['P2'], x1, x2)
        frente = (puntos[:, 2] > 0) & ((puntos @ cal['R'].T + cal['t'])[:, 2] > 0)
        if frente.mean() >= 0.95:
            cal['cost'] = float(ajuste.cost)
            candidatos.append(cal)
    if not candidatos:
        raise ValueError('no se pudo ajustar una geometría con los puntos delante de las dos cámaras')
    return min(candidatos, key=lambda cal: cal['cost'])


def verificar_circulo(calibracion, medidas, marcas_circulo, tamanos):
    '''Triangula el círculo con las cámaras fijadas y lo compara con el piso y la cinta.'''
    faltantes = [vista for vista, marca in zip(VISTAS, marcas_circulo) if marca is None]
    valores_de_cancha = {'altura_circulo_cm': 0.0, CAMPO_DISTANCIA: medidas.get(CAMPO_DISTANCIA)}
    resultado = {
        'estado': 'sin_verificar', 'vistas_sin_circulo': faltantes,
        'tolerancias_cm': TOLERANCIAS_CM,
        'tolerancia_reproyeccion_px': {vista: ERROR_MARCA_DIAGONAL * np.hypot(*size)
                                     for vista, size in zip(VISTAS, tamanos)},
        'medidas': {campo: {'esperada_cm': valor, 'reconstruida_cm': None, 'diferencia_cm': None}
                    for campo, valor in valores_de_cancha.items()},
    }
    if faltantes:
        return resultado
    circulo = tr.triangulate(calibracion['P1'], calibracion['P2'], *marcas_circulo)[0]
    circulo_atras = calibracion['R'] @ circulo + calibracion['t']
    if not np.isfinite(circulo).all() or min(circulo[2], circulo_atras[2]) <= 0:
        resultado['estado'] = 'geometria_circulo_invalida'
        return resultado
    arriba = calibracion['arriba']
    diferencia = circulo - calibracion['tiro_3d']
    altura_cm = 100 * (circulo @ arriba + calibracion['altura_perfil_m'])
    distancia_cm = 100 * np.linalg.norm(diferencia - (diferencia @ arriba) * arriba)
    reproyeccion = {
        vista: float(tr.reprojection_errors(calibracion[f'P{i}'], circulo[None], marca)[0])
        for i, (vista, marca) in enumerate(zip(VISTAS, marcas_circulo), 1)
    }
    resultado['reproyeccion_px'] = reproyeccion
    dentro_de_tolerancia = all(reproyeccion[v] <= resultado['tolerancia_reproyeccion_px'][v] for v in VISTAS)
    for campo, reconstruida in zip(valores_de_cancha, (altura_cm, distancia_cm)):
        entrada = resultado['medidas'][campo]
        entrada['reconstruida_cm'] = float(reconstruida)
        if entrada['esperada_cm'] is not None:
            entrada['diferencia_cm'] = float(reconstruida - entrada['esperada_cm'])
            dentro_de_tolerancia &= abs(entrada['diferencia_cm']) <= TOLERANCIAS_CM[campo]
    if CAMPO_DISTANCIA in medidas:
        resultado['estado'] = 'aceptada' if dentro_de_tolerancia else 'rechazada'
    return resultado


def escribir_json(path, contenido):
    '''Reemplaza un JSON completo, incluso cuando se interrumpe la escritura.'''
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    archivo = NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False)
    temporal = Path(archivo.name)
    try:
        with archivo:
            json.dump(contenido, archivo, indent=2, ensure_ascii=False)
            archivo.write('\n')
        temporal.replace(path)
    finally:
        temporal.unlink(missing_ok=True)
