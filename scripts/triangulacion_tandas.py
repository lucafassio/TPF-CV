'''Triangula cada tanda de la grabacion con las vistas de perfil y atras: pose 2D cerca de cada suelta, estabilizacion con el fondo, calibracion con el esqueleto y esqueleto 3D por cuadro.'''
import argparse
import csv
import json
from pathlib import Path

import cv2
import numpy as np

import calibracion_cancha as cc
import piloto_common as pc
import piloto_triangulacion as pt
import triangulacion as tr

GRABACION_DOCS = pc.ROOT / 'docs' / 'grabacion'
CLIPS_DIR = pc.ROOT / 'data' / 'grabacion' / 'clips'
OUT_DIR = pc.ROOT / 'data' / 'grabacion' / 'triangulacion'
RESUMEN_PATH = GRABACION_DOCS / 'triangulacion.json'
CALIBRACION_DIR = pc.ROOT / 'data' / 'grabacion' / 'calibracion-cancha'
VISTAS = ('perfil', 'atras')
# ventana de cada tiro alrededor de la suelta de perfil: armado completo antes y seguimiento despues
ANTES_SUELTA_S = 2.0
DESPUES_SUELTA_S = 0.8
# uno de cada dos cuadros: 30 por segundo alcanzan para el tiro y la pose en CPU tarda la mitad
STRIDE = 2
# camara principal de cada celular segun su ficha: Samsung Galaxy S24 (perfil) y iPhone 17 Pro (atras), ambas de 24 mm equivalentes
FOCAL_EQUIVALENTE_MM = {'perfil': 24.0, 'atras': 24.0}
# la estabilizacion del video recorta la imagen y alarga la focal; un poco de margen para abajo por la ficha
RANGO_FOCAL_FICHA = (0.8, 1.5)
# lado largo de una imagen 4:3 con la diagonal de 43,27 mm del formato completo: el video 16:9 usa todo ese lado del sensor
LADO_LARGO_EQUIVALENTE_MM = 34.616


def focal_ficha(focal_equivalente_mm, size):
    '''
    Convierte la focal equivalente de la ficha del celular a px para un video de ese tamano.
        Args:
            focal_equivalente_mm (float): focal en mm equivalentes al formato completo.
            size (tuple): ancho y alto del video en px.
        Returns:
            focal (float): focal en px.
    '''
    values = np.array([focal_equivalente_mm, *size], float)
    if not np.isfinite(values).all() or (values <= 0).any():
        raise ValueError('la focal y el tamano del video tienen que ser positivos')
    return float(focal_equivalente_mm / LADO_LARGO_EQUIVALENTE_MM * max(size))


def leer_csv(path):
    '''
    Lee un csv de la grabacion como lista de filas.
        Args:
            path (Path): archivo csv, con o sin BOM.
        Returns:
            rows (list): diccionarios por fila.
    '''
    with Path(path).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


def numero_finito(value, what):
    '''
    Convierte un campo a float y exige que sea finito.
        Args:
            value (str): campo del csv.
            what (str): nombre del campo para el mensaje de error.
        Returns:
            number (float): valor numerico.
    '''
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f'{what} no es un numero: {value!r}') from None
    if not np.isfinite(number):
        raise ValueError(f'{what} no es finito: {value!r}')
    return number


def leer_tandas(tandas_csv, tiros_csv, tandas=None):
    '''
    Arma por tanda los archivos de perfil y atras, el desfase entre ellos y las sueltas en el reloj de perfil.
        Args:
            tandas_csv (Path): docs/grabacion/tandas.csv.
            tiros_csv (Path): docs/grabacion/tiros.csv.
            tandas (list): numeros de tanda a devolver, None para todas.
        Returns:
            sessions (list): dicts con tanda, perfil, atras, desfase_atras_s y sueltas_perfil_s, por numero de tanda.
    '''
    rows = {int(row['tanda']): row for row in leer_csv(tandas_csv)}
    shots = {number: [] for number in rows}

    for shot in leer_csv(tiros_csv):
        number = int(shot['tanda'])
        if number not in rows:
            raise ValueError(f'el tiro {shot.get("id", "")} es de la tanda {number}, que no esta en tandas.csv')
        shots[number].append(numero_finito(shot['suelta_perfil_s'], f'suelta de {shot.get("id", "")}'))
    sessions = []

    for number in sorted(rows):
        if tandas is not None and number not in tandas:
            continue
        if not shots[number]:
            raise ValueError(f'la tanda {number} no tiene tiros')
        row = rows[number]
        sessions.append({
            'tanda': number, 'perfil': row['archivo_perfil'], 'atras': row['archivo_trasera'],
            'desfase_atras_s': numero_finito(row['desfase_trasera_s'], f'desfase de la tanda {number}'),
            'sueltas_perfil_s': sorted(shots[number]),
        })
    return sessions


def ventanas_perfil(sueltas_s, antes_s=ANTES_SUELTA_S, despues_s=DESPUES_SUELTA_S):
    '''
    Arma la ventana de cada tiro en el reloj de perfil, fusionando las que se pisan.
        Args:
            sueltas_s (list): sueltas en segundos de perfil.
            antes_s (float): segundos antes de la suelta.
            despues_s (float): segundos despues de la suelta.
        Returns:
            windows (list): pares (inicio, fin) ordenados y sin solaparse.
    '''
    windows = []

    for release in sorted(sueltas_s):
        start, end = max(release - antes_s, 0.0), release + despues_s
        if windows and start <= windows[-1][1]:
            windows[-1] = (windows[-1][0], max(windows[-1][1], end))
        else:
            windows.append((start, end))
    return windows


def ventanas_atras(ventanas, desfase_atras_s):
    '''
    Pasa las ventanas al reloj de la camara de atras: para ubicar en atras un instante de perfil se suma el desfase.
        Args:
            ventanas (list): pares (inicio, fin) en segundos de perfil.
            desfase_atras_s (float): desfase de la tanda.
        Returns:
            windows (list): pares en segundos de atras; las que quedan antes del inicio del video se descartan.
    '''
    shifted = [(start + desfase_atras_s, end + desfase_atras_s) for start, end in ventanas]
    return [(max(start, 0.0), end) for start, end in shifted if end > 0]


def emparejar(times_perfil, times_atras, desfase_atras_s):
    '''
    Empareja cada cuadro de perfil con el de atras mas cercano al mismo instante.
        Args:
            times_perfil (np.ndarray): tiempos de perfil en segundos.
            times_atras (np.ndarray): tiempos de atras en segundos, crecientes.
            desfase_atras_s (float): segundos que se suman al reloj de perfil para llegar al de atras.
        Returns:
            idx_perfil (np.ndarray): cuadros de perfil con pareja.
            idx_atras (np.ndarray): cuadro de atras de cada uno.
    '''
    return tr.pair_frames(times_perfil, times_atras, -desfase_atras_s)


def componer_homografias(locales, enlaces, ventana):
    '''
    Lleva cada cuadro a la referencia de la tanda: primero a la referencia de su ventana y de ahi a la de la tanda.
        Args:
            locales (np.ndarray): homografia de cada cuadro a la referencia de su ventana (F, 3, 3).
            enlaces (np.ndarray): homografia de la referencia de cada ventana a la de la tanda (W, 3, 3).
            ventana (np.ndarray): ventana de cada cuadro (F,), -1 si no tiene.
        Returns:
            homographies (np.ndarray): homografia de cada cuadro a la referencia de la tanda (F, 3, 3), NaN si falta algo.
    '''
    locales, enlaces, ventana = np.asarray(locales, float), np.asarray(enlaces, float), np.asarray(ventana, int)
    homographies = np.full(locales.shape, np.nan)
    inside = ventana >= 0
    combined = enlaces[ventana[inside]] @ locales[inside]
    # un NaN en un termino que multiplica a cero no se propaga solo: se invalida el cuadro entero
    combined[~np.isfinite(combined).all(axis=(1, 2))] = np.nan
    homographies[inside] = combined
    return homographies


def guardar_esqueleto(path, times, points, valid, calibration, errors_perfil, errors_atras):
    '''
    Guarda el esqueleto 3D de la tanda con el contrato que lee prueba_una_camara.cargar_referencia.
        Args:
            path (Path): archivo npz.
            times (np.ndarray): tiempos en el reloj de perfil (F,).
            points (np.ndarray): articulaciones COCO con pies (F, 23, 3), en ejes de la camara de perfil.
            valid (np.ndarray): observaciones usadas (F, 23).
            calibration (dict): K1, K2, R y t de la calibracion.
            errors_perfil (np.ndarray): error de reproyeccion en perfil (F, 23).
            errors_atras (np.ndarray): error de reproyeccion en atras (F, 23).
    '''
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    metadatos = {}
    if 'arriba' in calibration:
        metadatos = {'unidad_3d': 'm', 'arriba': calibration['arriba'],
                     'altura_perfil_m': calibration['altura_perfil_m'],
                     'referencia': calibration['descripcion']['referencia']}
    np.savez(path, times=np.asarray(times, float), points=np.asarray(points, float), valid=np.asarray(valid, bool), error_perfil=np.asarray(errors_perfil, float), error_atras=np.asarray(errors_atras, float), joint_names=np.array(pt.JOINT_NAMES), **{key: np.asarray(calibration[key], float) for key in ['K1', 'K2', 'R', 't']}, **metadatos)


def clip_path(name):
    '''
    Ruta local de un clip de la grabacion.
        Args:
            name (str): nombre del archivo segun tandas.csv.
        Returns:
            path (Path): ruta en data/grabacion/clips.
    '''
    path = CLIPS_DIR / name
    if not path.exists():
        raise FileNotFoundError(f'falta {path.relative_to(pc.ROOT)}: copiar los clips de la carpeta compartida de la grabacion')
    return path


def view_dir(session, view):
    '''Carpeta de resultados de una vista de la tanda.'''
    return OUT_DIR / str(session['tanda']) / view


def view_windows(session):
    '''Ventanas de cada vista en su propio reloj.'''
    profile = ventanas_perfil(session['sueltas_perfil_s'])
    return {'perfil': profile, 'atras': ventanas_atras(profile, session['desfase_atras_s'])}


def run_pose(sessions, threads):
    '''
    Corre persona y cuerpo en las ventanas de cada tiro de las dos vistas; retoma lo que ya este guardado.
        Args:
            sessions (list): salida de leer_tandas.
            threads (int): hilos de onnx.
    '''
    import piloto_inferencia as inference

    inference.load_expected_hashes()
    inference.limit_threads(threads)
    detector = inference.YOLOX(str(inference.get_model_path('yolox')), model_input_size=(640, 640), backend='onnxruntime', device='cpu')
    pose = inference.RTMPose(str(inference.get_model_path('rtmw')), model_input_size=(192, 256), backend='onnxruntime', device='cpu')

    for session in sessions:
        windows = view_windows(session)

        for view in VISTAS:
            out = view_dir(session, view)
            out.mkdir(parents=True, exist_ok=True)
            inference.run_body(clip_path(session[view]), out, STRIDE, detector, pose, ventanas=windows[view])


def window_of(times, windows):
    '''
    Indica en que ventana cae cada tiempo.
        Args:
            times (np.ndarray): tiempos en segundos.
            windows (list): pares (inicio, fin).
        Returns:
            index (np.ndarray): ventana de cada tiempo, -1 si ninguna.
    '''
    index = np.full(len(times), -1)

    for i, (start, end) in enumerate(windows):
        index[(times >= start - 1e-6) & (times <= end + 1e-6)] = i
    return index


def window_frames(path, frames, window):
    '''
    Recorre el video una vez y entrega en gris los cuadros pedidos agrupados por ventana, para no tener toda la tanda en memoria.
        Args:
            path (Path): video.
            frames (np.ndarray): numeros de cuadro crecientes.
            window (np.ndarray): ventana de cada cuadro, -1 si ninguna.
        Returns:
            generator: tuplas de ventana, posiciones en frames e imagenes en gris.
    '''
    from piloto_inferencia import iterate_frames

    position = {int(frame): i for i, frame in enumerate(frames) if window[i] >= 0}
    current, members, images = None, [], []

    for frame, _, image in iterate_frames(path, set(position)):
        i = position[frame]
        if current is not None and window[i] != current:
            yield current, np.array(members), images
            members, images = [], []
        current = window[i]
        members.append(i)
        images.append(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    if members:
        yield current, np.array(members), images


def view_homographies(session, view, body, refresh):
    '''
    Estima el movimiento de la camara en la tanda: cada cuadro con pose se lleva a la referencia de su ventana con el fondo, y cada referencia de ventana a la de la tanda.
        Args:
            session (dict): tanda.
            view (str): perfil o atras.
            body (dict): poses guardadas de la vista.
            refresh (bool): recalcular aunque esten guardadas.
        Returns:
            homographies (np.ndarray): homografia de cada cuadro con pose a la referencia de la tanda (F, 3, 3).
            size (tuple): ancho y alto del video.
    '''
    path = view_dir(session, view) / 'homografias.npz'
    if path.exists() and not refresh:
        saved = np.load(path)
        if np.array_equal(saved['frames'], body['frames']):
            return saved['homographies'], tuple(int(v) for v in saved['size'])
    window = window_of(body['times'], view_windows(session)[view])
    locales = np.full((len(body['frames']), 3, 3), np.nan)
    used, mids, mid_boxes = [], [], []

    for w, members, images in window_frames(clip_path(session[view]), body['frames'], window):
        middle = len(members) // 2
        locales[members] = tr.background_homographies(images, body['boxes'][members], middle)[0]
        used.append(w)
        mids.append(images[middle])
        mid_boxes.append(body['boxes'][members[middle]])
    if not mids:
        raise ValueError(f'la tanda {session["tanda"]} no tiene cuadros con pose dentro de las ventanas en {view}')
    size = (mids[0].shape[1], mids[0].shape[0])
    # la referencia de la tanda es la ventana del medio; las otras se enganchan a ella o, si no alcanza el fondo comun, a la vecina
    enlaces = np.full((int(window.max()) + 1, 3, 3), np.nan)
    enlaces[used] = tr.background_homographies(mids, np.array(mid_boxes), len(mids) // 2)[0]
    homographies = componer_homografias(locales, enlaces, window)
    np.savez(path, homographies=homographies, frames=body['frames'], size=np.array(size), enlaces=enlaces)
    return homographies, size


def prepare_view(session, view, refresh):
    '''
    Carga los puntos de cuerpo y pies de una vista, estabilizados a la referencia de la tanda.
        Args:
            session (dict): tanda.
            view (str): perfil o atras.
            refresh (bool): recalcular las homografias.
        Returns:
            data (dict): frames, times, points (F, 23, 2) estabilizados, raw (F, 23, 2), scores, homographies y size.
    '''
    body = pc.load_body_file(view_dir(session, view) / 'cuerpo.jsonl')
    if not len(body['frames']):
        raise FileNotFoundError(f'no hay poses de la tanda {session["tanda"]} en {view}: correr primero --fase pose')
    homographies, size = view_homographies(session, view, body, refresh)
    raw = body['points'][:, :pt.JOINTS]
    return {'frames': body['frames'], 'times': body['times'], 'points': tr.apply_homographies(raw, homographies), 'raw': raw, 'scores': body['scores'][:, :pt.JOINTS], 'homographies': homographies, 'size': size}


def paired_views(session, refresh=False):
    '''
    Empareja los cuadros de perfil y atras de la tanda con su desfase.
        Args:
            session (dict): tanda.
            refresh (bool): recalcular las homografias.
        Returns:
            pairs (dict): x1, x2 (F, 23, 2) estabilizados, valid, tiempos de perfil, tamanos y lo necesario para el video.
    '''
    profile, back = prepare_view(session, 'perfil', refresh), prepare_view(session, 'atras', refresh)
    idx_profile, idx_back = emparejar(profile['times'], back['times'], session['desfase_atras_s'])
    valid = (profile['scores'][idx_profile] >= pt.MIN_SCORE) & (back['scores'][idx_back] >= pt.MIN_SCORE)
    return {
        'x1': profile['points'][idx_profile], 'x2': back['points'][idx_back], 'valid': valid, 'times': profile['times'][idx_profile],
        'size1': profile['size'], 'size2': back['size'],
        'frames1': profile['frames'][idx_profile], 'frames2': back['frames'][idx_back],
        'raw1': profile['raw'][idx_profile], 'raw2': back['raw'][idx_back],
        'h1': profile['homographies'][idx_profile], 'h2': back['homographies'][idx_back],
    }


def calibrar(pairs):
    '''
    Calibra las dos camaras de forma exploratoria con el esqueleto y las focales de ficha.
        Args:
            pairs (dict): salida de paired_views.
        Returns:
            calibration (dict): K1, K2, R, t, P1, P2, focales y costo, en ejes de la camara de perfil, y en 'descripcion' como se calibro y que tipo de referencia resulta.
    '''
    guess = (focal_ficha(FOCAL_EQUIVALENTE_MM['perfil'], pairs['size1']), focal_ficha(FOCAL_EQUIVALENTE_MM['atras'], pairs['size2']))
    calibration = tr.calibrate(pairs['x1'], pairs['x2'], pairs['valid'], pairs['size1'], pairs['size2'], list(pt.CALIBRATION_BONES.values()), focal_guess=guess, refine_focal=True, focal_range=RANGO_FOCAL_FICHA)
    calibration['descripcion'] = {
        'referencia': 'exploratoria', 'metodo': 'esqueleto',
        'nota': 'calibrada con el propio esqueleto y la focal de ficha de cada celular, sin medidas de cancha: no es una referencia cuantitativa',
        'focal_equivalente_mm': FOCAL_EQUIVALENTE_MM, 'focal_ficha_px': {view: round(focal, 1) for view, focal in zip(VISTAS, guess)}, 'rango_focal_ficha': list(RANGO_FOCAL_FICHA),
    }
    return calibration


def reconstruct(pairs, calibration=None):
    '''
    Calibra y triangula todos los cuadros emparejados de la tanda.
        Args:
            pairs (dict): salida de paired_views.
            calibration (dict): cámaras ya ajustadas, si corresponde.
        Returns:
            result (dict): mismo formato que piloto_triangulacion.reconstruct.
    '''
    if calibration is None:
        calibration = calibrar(pairs)
    sequence = tr.triangulate_sequence(calibration, pairs['x1'], pairs['x2'], pairs['valid'])
    valid = pairs['valid']
    if 'arriba' in calibration:
        points = sequence['points']
        valid = (points[..., 2] > 0) & ((points @ calibration['R'].T + calibration['t'])[..., 2] > 0)
        for values in sequence.values():
            values[~valid] = np.nan
    lengths = tr.bone_lengths(sequence['points'], list(pt.BONES.values()))
    return {'calibration': calibration, 'sequence': sequence, 'times': pairs['times'], 'lengths': lengths, 'valid': valid, 'x1': pairs['x1']}


def summarize(session, result):
    '''
    Resume la calidad de la tanda con las mismas medidas que el piloto, mas lo que la ubica.
        Args:
            session (dict): tanda.
            result (dict): salida de reconstruct.
        Returns:
            summary (dict): numeros redondeados para el json.
    '''
    # los parametros van en cada tanda: una corrida de algunas tandas no cambia como se calcularon las otras
    parameters = {'ventana_s': {'antes_suelta': ANTES_SUELTA_S, 'despues_suelta': DESPUES_SUELTA_S}, 'stride': STRIDE, 'puntaje_minimo': pt.MIN_SCORE}
    return {'tanda': session['tanda'], 'tiros': len(session['sueltas_perfil_s']), 'desfase_atras_s': session['desfase_atras_s'], 'calibracion': result['calibration']['descripcion'], **parameters, **pt.summarize(result)}


def run_triangulation(sessions, refresh):
    '''
    Triangula cada tanda, guarda su esqueleto 3D en data/ y el resumen de todas en docs/grabacion.
        Args:
            sessions (list): salida de leer_tandas.
            refresh (bool): recalcular las homografias.
    '''
    summaries = json.loads(RESUMEN_PATH.read_text(encoding='utf-8'))['tandas'] if RESUMEN_PATH.exists() else {}

    for session in sessions:
        pairs = paired_views(session, refresh)
        result = reconstruct(pairs)
        sequence = result['sequence']
        guardar_esqueleto(OUT_DIR / str(session['tanda']) / 'esqueleto_3d.npz', result['times'], sequence['points'], result['valid'], result['calibration'], sequence['error1'], sequence['error2'])
        summaries[str(session['tanda'])] = summarize(session, result)
        print(json.dumps(summaries[str(session['tanda'])]['reproyeccion_px'], ensure_ascii=False), flush=True)
    kinds = {entry['calibracion']['referencia'] for entry in summaries.values()}
    summary = {
        # la referencia del conjunto es tan buena como su peor tanda
        'referencia': 'exploratoria' if 'exploratoria' in kinds else kinds.pop(),
        'unidad_3d': 'distancia entre camaras = 1; ejes de la camara de perfil',
        'huesos_calibracion': list(pt.CALIBRATION_BONES), 'huesos_control': list(pt.CONTROL_BONES),
        'tandas': dict(sorted(summaries.items(), key=lambda item: int(item[0]))),
    }
    RESUMEN_PATH.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')


def ejecutar_calibracion(sessions, refresh, mediciones_path, marcas_path, origen):
    '''Calibra por tanda y guarda la verificación y el esqueleto métrico en una carpeta propia.'''
    mediciones = cc.leer_mediciones(mediciones_path)
    marcas = json.loads(Path(marcas_path).read_text(encoding='utf-8-sig'))
    faltan = [s['tanda'] for s in sessions if s['tanda'] not in mediciones or str(s['tanda']) not in marcas]
    if faltan:
        raise ValueError(f'faltan mediciones o marcas para las tandas {faltan}')
    out = CALIBRACION_DIR / origen
    informes = {}
    for session in sessions:
        tanda = session['tanda']
        pairs = paired_views(session, refresh)
        tamanos = (pairs['size1'], pairs['size2'])
        estabilizadas = {'tiro': [], 'circulo': []}
        for vista in VISTAS:
            observaciones = marcas[str(tanda)].get(vista, {})
            if observaciones.get('tiro') is None:
                raise ValueError(f'tanda {tanda}, {vista}: falta la marca del punto de tiro')
            for punto, lista in estabilizadas.items():
                marca = observaciones.get(punto)
                try:
                    lista.append(cc.punto_estabilizado(marca, view_dir(session, vista) / 'homografias.npz')
                                 if marca is not None else None)
                except (KeyError, ValueError) as error:
                    raise ValueError(f'tanda {tanda}, {vista}, {punto}: {error}') from error
        focales = [focal_ficha(FOCAL_EQUIVALENTE_MM[vista], size) for vista, size in zip(VISTAS, tamanos)]
        medidas = mediciones[tanda]
        cal = cc.calibrar(pairs, medidas, estabilizadas['tiro'], focales, RANGO_FOCAL_FICHA)
        verificacion = cc.verificar_circulo(cal, medidas, estabilizadas['circulo'], tamanos)
        referencia = 'cuantitativa_piso' if origen == 'cancha' and verificacion['estado'] == 'aceptada' else 'exploratoria'
        cal['descripcion'] = {'referencia': referencia, 'metodo': 'medidas_cancha', 'origen_mediciones': origen}
        result = reconstruct(pairs, cal)
        sequence = result['sequence']
        guardar_esqueleto(out / str(tanda) / 'esqueleto_3d.npz', result['times'], sequence['points'],
                          result['valid'], cal, sequence['error1'], sequence['error2'])
        rayo_perfil = cal['tiro_3d']
        rayo_atras = rayo_perfil + cal['R'].T @ cal['t']
        coseno = (rayo_perfil @ rayo_atras) / (np.linalg.norm(rayo_perfil) * np.linalg.norm(rayo_atras))
        informe = {
            'calibracion': cal['descripcion'], 'tiros': len(session['sueltas_perfil_s']),
            'cuadros_emparejados': len(result['times']), 'base_m': float(np.linalg.norm(cal['t'])),
            'focal_px': dict(zip(VISTAS, (cal['focal1'], cal['focal2']))),
            'focal_ficha_px': dict(zip(VISTAS, focales)),
            'angulo_ejes_opticos_grados': float(np.degrees(np.arccos(np.clip(cal['R'][2, 2], -1, 1)))),
            'angulo_desde_tiro_grados': float(np.degrees(np.arccos(np.clip(coseno, -1, 1)))),
            'verificacion': verificacion,
        }
        cc.escribir_json(out / str(tanda) / 'verificacion.json', informe)
        informes[str(tanda)] = informe
        print(f'Tanda {tanda}: {verificacion["estado"]} ({referencia})', flush=True)
    cc.escribir_json(out / 'verificacion.json', {'origen_mediciones': origen, 'unidad_3d': 'm', 'tandas': informes})


def main():
    '''
    Corre la pose 2D, la triangulacion o el video de revision de las tandas pedidas.
    '''
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fase', choices=('pose', 'triangular', 'video', 'todo', 'calibrar'), default='todo')
    parser.add_argument('--tandas', nargs='+', type=int, help='numeros de tanda, por defecto todas')
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--rehacer-homografias', action='store_true', help='recalcula el movimiento de las camaras aunque este guardado')
    parser.add_argument('--mediciones', type=Path, help='CSV UTF-8 exportado de la hoja mediciones')
    parser.add_argument('--marcas', type=Path, help='JSON creado con marcar_cancha.py')
    parser.add_argument('--origen-mediciones', choices=('ejemplo', 'cancha'))
    args = parser.parse_args()
    entradas_cancha = (args.mediciones, args.marcas, args.origen_mediciones)
    if args.fase == 'calibrar' and not all(entradas_cancha):
        parser.error('--fase calibrar requiere --mediciones, --marcas y --origen-mediciones')
    if args.fase != 'calibrar' and any(entradas_cancha):
        parser.error('las medidas y marcas se usan con --fase calibrar')
    sessions = leer_tandas(GRABACION_DOCS / 'tandas.csv', GRABACION_DOCS / 'tiros.csv', args.tandas)
    if not sessions:
        parser.error('ninguna de las tandas pedidas figura en tandas.csv')
    if args.fase == 'calibrar':
        ejecutar_calibracion(sessions, args.rehacer_homografias, *entradas_cancha)
    if args.fase in ('pose', 'todo'):
        run_pose(sessions, args.threads)
    if args.fase in ('triangular', 'todo'):
        run_triangulation(sessions, args.rehacer_homografias)
    if args.fase in ('video', 'todo'):
        import triangulacion_tandas_video
        for session in sessions:
            print(triangulacion_tandas_video.write_video(session), flush=True)


if __name__ == '__main__':
    main()
