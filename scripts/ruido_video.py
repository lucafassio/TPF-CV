'''Mide cuanto se repite cada chequeo sobre el video del piloto: cuadros pares contra impares, otro instante y otra entrada al modelo.'''
import argparse
import json

import cv2
import numpy as np

import piloto_chequeos as ch
import piloto_common as pc

OUT_DIR = pc.ROOT / 'docs' / 'ruido-chequeos'
RUNS_DIR = pc.PILOT_DIR / 'ruido'
CROP_NAME = 'ajustado'
WINDOW_BEFORE_S = 1.2
WINDOW_AFTER_S = 0.5
PERTURBATIONS = {'caja_chica': {'scale': 0.94}, 'caja_grande': {'scale': 1.06}, 'caja_corrida': {'shift': (0.03, 0.02)}, 'mitad_resolucion': {'resize': 0.5}}
INSTANT_FRAMES = [2, 6]
# serie, vista y evento de cada chequeo que se lee en un instante
INSTANT_CHECKS = {'hombro_90': ('axila', 'perfil', 'inicio_lanzamiento'), 'codo_armado': ('codo', 'perfil', 'inicio_lanzamiento'), 'tronco_quebrado': ('tronco_quebrado', 'perfil', 'rodilla_maxima'), 'cuerpo_inclinado': ('cuerpo_inclinado', 'perfil', 'inclinacion_maxima'), 'brazo_final': ('brazo_horizontal', 'perfil', 'brazo_extendido'), 'pierde_fuerza': ('rodilla', 'perfil', 'fondo'), 'frente': ('frente', 'perfil', 'liberacion_reemplazo'), 'pie_adelantado': ('pie_adelantado', 'perfil', 'fondo'), 'antebrazo': ('antebrazo', 'atras', 'inicio_lanzamiento'), 'codo_cuerpo': ('codo_cuerpo', 'atras', 'inicio_concentrico'), 'brazo_aro': ('brazo_aro', 'atras', 'brazo_extendido'), 'apertura_pies': ('apertura_pies', 'atras', 'fondo')}
KEYPOINTS = {'nariz': pc.NOSE, 'hombro': pc.RIGHT_SHOULDER, 'codo': pc.RIGHT_ELBOW, 'muneca': pc.RIGHT_WRIST, 'cadera': pc.RIGHT_HIP, 'rodilla': pc.RIGHT_KNEE, 'tobillo': pc.RIGHT_ANKLE, 'talon': pc.RIGHT_HEEL, 'punta': pc.RIGHT_BIG_TOE}


def pick_frames(body, hands, keep):
    '''
    Se queda con un subconjunto de cuadros de una vista.
        Args:
            body (dict): poses de cuerpo.
            hands (dict): puntos de mano.
            keep (np.ndarray): mascara de cuadros a conservar.
        Returns:
            body (dict): poses filtradas.
            hands (dict): puntos de mano filtrados.
    '''
    return {key: values[keep] for key, values in body.items()}, {'frames': hands['frames'][keep], 'left': {key: values[keep] for key, values in hands['left'].items()}, 'right': {key: values[keep] for key, values in hands['right'].items()}}


def measure_foot_opening(profile_points, back_points, profile_frame, back_frame):
    '''
    Estima la apertura sin depender de la altura de la camara: el corrimiento lateral de la punta desde atras contra el largo del pie desde perfil.
        Args:
            profile_points (np.ndarray): puntos de perfil por cuadro.
            back_points (np.ndarray): puntos de atras por cuadro.
            profile_frame (int): indice del instante en perfil.
            back_frame (int): indice del instante en atras.
        Returns:
            opening (float): grados promedio de los dos pies, positivo con la punta hacia afuera.
    '''
    def length(points):
        return np.linalg.norm(points[pc.NOSE] - (points[pc.LEFT_ANKLE] + points[pc.RIGHT_ANKLE]) / 2)

    profile, back = profile_points[profile_frame], back_points[back_frame]
    foot = np.linalg.norm(profile[pc.RIGHT_BIG_TOE] - profile[pc.RIGHT_HEEL]) / length(profile)
    right = (back[pc.RIGHT_BIG_TOE, 0] - back[pc.RIGHT_HEEL, 0]) / length(back)
    left = (back[pc.LEFT_HEEL, 0] - back[pc.LEFT_BIG_TOE, 0]) / length(back)
    return float(np.degrees(np.mean(np.arcsin(np.clip(np.array([right, left]) / foot, -1, 1)))))


def measure_views(profile_body, profile_hands, back_body, back_hands, offset_s):
    '''
    Corre eventos y chequeos sobre dos vistas ya cargadas, con el desfase fijo.
        Args:
            profile_body (dict): poses de perfil.
            profile_hands (dict): manos de perfil.
            back_body (dict): poses de atras.
            back_hands (dict): manos de atras.
            offset_s (float): segundos a restar en perfil para llegar a atras.
        Returns:
            shots (list): eventos por tiro.
            measures (list): valores por tiro.
    '''
    profile = ch.build_profile_series(profile_body, profile_hands)
    back = ch.build_back_series(back_body, back_hands)
    shots = ch.find_shots(profile, profile_body['times'])
    measures = []

    for shot in shots:
        values = ch.measure_shot(shot, profile, back, profile_body['times'], back_body['times'], offset_s)
        back_frame = int(np.argmin(np.abs(back_body['times'] - (profile_body['times'][shot['fondo']] - offset_s))))
        values['apertura_lateral'] = measure_foot_opening(profile_body['points'], back_body['points'], shot['fondo'], back_frame)
        measures.append(values)
    return shots, measures


def match_shots(reference, reference_times, shots, times):
    '''
    Empareja tiros de dos corridas por el tiempo del fondo de la agachada.
        Args:
            reference (list): tiros de referencia.
            reference_times (np.ndarray): tiempos de la referencia.
            shots (list): tiros de la otra corrida.
            times (np.ndarray): tiempos de la otra corrida.
        Returns:
            pairs (list): indice de la otra corrida para cada tiro de referencia, o None.
    '''
    pairs = []

    for shot in reference:
        gaps = [abs(times[other['fondo']] - reference_times[shot['fondo']]) for other in shots]
        best = int(np.argmin(gaps)) if gaps else None
        pairs.append(best if best is not None and gaps[best] < 0.5 else None)
    return pairs


def summarize_differences(differences):
    '''
    Resume diferencias entre dos mediciones del mismo tiro.
        Args:
            differences (np.ndarray): diferencia por tiro.
        Returns:
            summary (dict): por tiro, desvio del ruido de una medicion y maximo.
    '''
    finite = differences[np.isfinite(differences)]
    return {'por_tiro': np.round(differences, 2).tolist(), 'ruido': round(float(np.sqrt(np.mean(finite ** 2) / 2)), 2), 'max_abs': round(float(np.max(np.abs(finite))), 2)}


def measure_pairs(analysis):
    '''
    Mide cada chequeo con los cuadros pares y con los impares, que el modelo ve por separado.
        Args:
            analysis (dict): resultado de piloto_chequeos.analyze.
        Returns:
            result (dict): resumen por chequeo.
    '''
    runs = []

    for parity in [0, 1]:
        profile_body, profile_hands = pick_frames(analysis['profile_body'], analysis['profile_hands'], analysis['profile_body']['frames'] % 2 == parity)
        back_body, back_hands = pick_frames(analysis['back_body'], analysis['back_hands'], analysis['back_body']['frames'] % 2 == parity)
        shots, measures = measure_views(profile_body, profile_hands, back_body, back_hands, analysis['offset_s'])
        runs.append((shots, measures, profile_body['times']))

    pairs = match_shots(runs[0][0], runs[0][2], runs[1][0], runs[1][2])
    result = {'tiros_pares': len(runs[0][0]), 'tiros_impares': len(runs[1][0])}

    for name in runs[0][1][0]:
        differences = np.array([np.nan if other is None else runs[0][1][index][name] - runs[1][1][other][name] for index, other in enumerate(pairs)], float)
        result[name] = summarize_differences(differences)
    return result


def measure_instant(analysis):
    '''
    Mide cuanto cambia cada numero si el evento o el desfase entre vistas se corre unos cuadros.
        Args:
            analysis (dict): resultado de piloto_chequeos.analyze.
        Returns:
            result (dict): por chequeo y corrimiento, mediana del cambio absoluto.
    '''
    result = {}

    for name, (series_name, view, event) in INSTANT_CHECKS.items():
        result[name] = {}

        for frames in INSTANT_FRAMES:
            changes = []

            for shot in analysis['shots']:
                center = shot[event]
                source, times = analysis['profile'], analysis['profile_times']
                if view == 'atras':
                    source, times = analysis['back'], analysis['back_times']
                    center = int(np.argmin(np.abs(times - (analysis['profile_times'][center] - analysis['offset_s']))))
                values = source[series_name]
                changes += [abs(values[min(center + frames, len(values) - 1)] - values[center]), abs(values[max(center - frames, 0)] - values[center])]
            result[name][f'{round(1000 * frames / 60)}_ms'] = round(float(np.nanmedian(changes)), 2)
    return result


def measure_keypoints(analysis):
    '''
    Resume el ruido cuadro a cuadro de cada punto dentro del gesto, en proporcion a nariz-tobillo.
        Args:
            analysis (dict): resultado de piloto_chequeos.analyze.
        Returns:
            result (dict): por vista y punto, ruido en porcentaje del largo y score.
    '''
    result = {}

    for view, body, hands, times, shift in [('perfil', analysis['profile_body'], analysis['profile_hands'], analysis['profile_times'], 0), ('atras', analysis['back_body'], analysis['back_hands'], analysis['back_times'], analysis['offset_s'])]:
        inside = np.zeros(len(times), bool)

        for shot in analysis['shots']:
            inside |= (times >= analysis['profile_times'][shot['fondo']] - WINDOW_BEFORE_S / 2 - shift) & (times <= analysis['profile_times'][shot['fin_seguimiento']] - shift)
        points = body['points']
        length = np.nanmedian(np.linalg.norm(points[inside, pc.NOSE] - (points[inside, pc.LEFT_ANKLE] + points[inside, pc.RIGHT_ANKLE]) / 2, axis=1))
        result[view] = {'largo_nariz_tobillo_px': round(float(length), 1)}

        def noise(series):
            return float(np.mean([ch.estimate_jitter(series[:, axis], times) for axis in [0, 1]]))

        for name, index in KEYPOINTS.items():
            result[view][name] = {'ruido_pct': round(100 * noise(points[:, index]) / length, 3), 'ruido_px': round(noise(points[:, index]), 2), 'score_mediana': round(float(np.nanmedian(body['scores'][inside, index])), 2), 'score_p5': round(float(np.nanpercentile(body['scores'][inside, index], 5)), 2)}
        result[view]['muneca_modelo_mano'] = {'ruido_pct': round(100 * noise(hands['right']['points'][:, 0]) / length, 3), 'ruido_px': round(noise(hands['right']['points'][:, 0]), 2)}
    result['atras']['pie_visible_px_mediana'] = round(float(np.nanmedian(analysis['back']['largo_pie_der'])), 1)
    return result


def get_window_frames(analysis, view):
    '''
    Lista los cuadros de la vista que caen dentro de algun gesto, con margen para los eventos.
        Args:
            analysis (dict): resultado de piloto_chequeos.analyze.
            view (str): perfil o atras.
        Returns:
            frames (np.ndarray): numeros de cuadro a procesar.
    '''
    body, shift = (analysis['profile_body'], 0) if view == 'perfil' else (analysis['back_body'], analysis['offset_s'])
    inside = np.zeros(len(body['times']), bool)

    for shot in analysis['shots']:
        inside |= (body['times'] >= analysis['profile_times'][shot['fondo']] - WINDOW_BEFORE_S - shift) & (body['times'] <= analysis['profile_times'][shot['fin_seguimiento']] + WINDOW_AFTER_S - shift)
    return body['frames'][inside]


def perturb_input(image, box, perturbation):
    '''
    Arma la entrada alterada del modelo de cuerpo para un cuadro.
        Args:
            image (np.ndarray): cuadro.
            box (np.ndarray): caja del tirador.
            perturbation (dict): escala o corrimiento de caja, o escala de imagen.
        Returns:
            image (np.ndarray): imagen de entrada.
            box (np.ndarray): caja de entrada.
            factor (float): por cuanto multiplicar los puntos para volver al cuadro original.
    '''
    center, size = (box[:2] + box[2:]) / 2, box[2:] - box[:2]
    if 'scale' in perturbation:
        size = size * perturbation['scale']
    if 'shift' in perturbation:
        center = center + size * np.array(perturbation['shift'])
    box = np.concatenate([center - size / 2, center + size / 2])
    if 'resize' not in perturbation:
        return image, box, 1.0
    factor = perturbation['resize']
    return cv2.resize(image, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA), box * factor, 1 / factor


def run_perturbations(analysis, threads):
    '''
    Vuelve a correr el modelo de cuerpo con cada entrada alterada y guarda los puntos; retoma lo que falte.
        Args:
            analysis (dict): resultado de piloto_chequeos.analyze.
            threads (int): hilos de onnx.
    '''
    from rtmlib import RTMPose

    import piloto_inferencia as inf

    inf.load_expected_hashes()
    inf.limit_threads(threads)
    pose = RTMPose(str(inf.get_model_path('rtmw')), model_input_size=(192, 256), backend='onnxruntime', device='cpu')
    RUNS_DIR.mkdir(parents=True, exist_ok=True)

    for name, perturbation in PERTURBATIONS.items():

        for view, video, body in [('perfil', ch.PROFILE_VIEW, analysis['profile_body']), ('atras', ch.BACK_VIEW, analysis['back_body'])]:
            out_path = RUNS_DIR / f'{name}_{view}.jsonl'
            pending = set(int(frame) for frame in get_window_frames(analysis, view)) - set(pc.read_jsonl(out_path))
            print(f'{name} {view}: faltan {len(pending)} cuadros', flush=True)
            box_by_frame = dict(zip(body['frames'].tolist(), body['boxes']))

            with out_path.open('a', encoding='utf-8') as out:

                for frame, _, image in inf.iterate_frames(pc.VIDEOS_DIR / f'{video}.mp4', pending):
                    source, box, factor = perturb_input(image, box_by_frame[frame], perturbation)
                    points, scores = pose(source, bboxes=[box])
                    out.write(json.dumps({'frame': frame, 'points': np.round(points[0] * factor, 2).tolist(), 'scores': np.round(scores[0], 3).tolist()}) + '\n')
                    out.flush()


def replace_points(body, path):
    '''
    Copia una vista reemplazando los puntos de los cuadros que se volvieron a correr.
        Args:
            body (dict): poses originales.
            path (Path): corrida alterada.
        Returns:
            changed (dict): poses con los puntos nuevos.
    '''
    rows = pc.read_jsonl(path)
    changed = dict(body, points=body['points'].copy(), scores=body['scores'].copy())
    positions = {frame: index for index, frame in enumerate(body['frames'].tolist())}

    for frame, row in rows.items():
        changed['points'][positions[frame]] = row['points']
        changed['scores'][positions[frame]] = row['scores']
    return changed


def measure_perturbations(analysis):
    '''
    Compara cada chequeo con entrada alterada contra el original, en los mismos cuadros.
        Args:
            analysis (dict): resultado de piloto_chequeos.analyze.
        Returns:
            result (dict): por alteracion y chequeo, desvio de la diferencia y maximo.
    '''
    result = {}
    _, originals = measure_views(analysis['profile_body'], analysis['profile_hands'], analysis['back_body'], analysis['back_hands'], analysis['offset_s'])

    for name in PERTURBATIONS:
        profile_path, back_path = RUNS_DIR / f'{name}_perfil.jsonl', RUNS_DIR / f'{name}_atras.jsonl'
        if not (profile_path.exists() and back_path.exists()):
            continue
        shots, measures = measure_views(replace_points(analysis['profile_body'], profile_path), analysis['profile_hands'], replace_points(analysis['back_body'], back_path), analysis['back_hands'], analysis['offset_s'])
        pairs = match_shots(analysis['shots'], analysis['profile_times'], shots, analysis['profile_times'])
        result[name] = {'tiros': len(shots)}

        for check in measures[0]:
            differences = np.array([np.nan if other is None else measures[other][check] - originals[index][check] for index, other in enumerate(pairs)], float)
            finite = differences[np.isfinite(differences)]
            result[name][check] = {'por_tiro': np.round(differences, 2).tolist(), 'desvio': round(float(np.sqrt(np.mean(finite ** 2))), 2), 'max_abs': round(float(np.max(np.abs(finite))), 2)}
    return result


def main():
    '''
    Escribe docs/ruido-chequeos/video.json; con --correr vuelve a pasar el modelo con las entradas alteradas.
    '''
    parser = argparse.ArgumentParser()
    parser.add_argument('--correr', action='store_true')
    parser.add_argument('--threads', type=int, default=6)
    args = parser.parse_args()
    analysis = ch.analyze(CROP_NAME, 1)
    if args.correr:
        run_perturbations(analysis, args.threads)
        return
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    _, originals = measure_views(analysis['profile_body'], analysis['profile_hands'], analysis['back_body'], analysis['back_hands'], analysis['offset_s'])
    result = {'pares_impares': measure_pairs(analysis), 'instante': measure_instant(analysis), 'puntos': measure_keypoints(analysis), 'entrada_alterada': measure_perturbations(analysis), 'valores': {name: np.round([measure[name] for measure in originals], 2).tolist() for name in originals[0]}}
    (OUT_DIR / 'video.json').write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
