'''Propaga sobre SPL el ruido real de RTMW y los errores de camara, usando las mismas cuentas que el piloto.'''
import json

import numpy as np

import piloto_chequeos as ch
import piloto_common as pc
from ruido_video import CROP_NAME, OUT_DIR, get_window_frames, measure_foot_opening
from spl_common import cameras, load, mirror, signed, trial_files
from spl_cobertura import release

SESSION = '2025-12-18'
REPEATS = 5
RELEASE_FRAMES = 2
SEED = 17
RESIDUAL_WINDOW = 9
MAPPED = {'NOSE': pc.NOSE, 'LEFT_EYE': pc.LEFT_EYE, 'RIGHT_EYE': pc.RIGHT_EYE, 'LEFT_SHOULDER': pc.LEFT_SHOULDER, 'RIGHT_SHOULDER': pc.RIGHT_SHOULDER, 'LEFT_ELBOW': pc.LEFT_ELBOW, 'RIGHT_ELBOW': pc.RIGHT_ELBOW, 'LEFT_WRIST': pc.LEFT_WRIST, 'RIGHT_WRIST': pc.RIGHT_WRIST, 'LEFT_HIP': pc.LEFT_HIP, 'RIGHT_HIP': pc.RIGHT_HIP, 'LEFT_KNEE': pc.LEFT_KNEE, 'RIGHT_KNEE': pc.RIGHT_KNEE, 'LEFT_ANKLE': pc.LEFT_ANKLE, 'RIGHT_ANKLE': pc.RIGHT_ANKLE, 'LEFT_BIG_TOE': pc.LEFT_BIG_TOE, 'LEFT_SMALL_TOE': pc.LEFT_SMALL_TOE, 'LEFT_HEEL': pc.LEFT_HEEL, 'RIGHT_BIG_TOE': pc.RIGHT_BIG_TOE, 'RIGHT_SMALL_TOE': pc.RIGHT_SMALL_TOE, 'RIGHT_HEEL': pc.RIGHT_HEEL}
MAPPED_INDICES = sorted(MAPPED.values())
# orbita: tirador o camara girados; rolido: camara torcida; cabeceo: camara mirando arriba o abajo
CAMERA_ERRORS = {'orbita_5': {'orbit': 5}, 'orbita_-5': {'orbit': -5}, 'orbita_10': {'orbit': 10}, 'orbita_-10': {'orbit': -10}, 'rolido_3': {'roll': 3}, 'rolido_-3': {'roll': -3}, 'cabeceo_5': {'tilt': 5}, 'cabeceo_-5': {'tilt': -5}, 'camara_a_3_m': {'dist': 10}, 'camara_a_8_m': {'dist': 25}, 'camara_a_0.6_m_de_alto': {'height': 2}, 'camara_a_1.8_m_de_alto': {'height': 6}}


def load_trials():
    '''
    Carga los tiros de la sesion a 60 fps con su liberacion, todos como tiro derecho.
        Returns:
            trials (list): diccionarios con tiempos, puntos, signo del aro y liberacion.
    '''
    trials = []

    for path in trial_files():
        if path.parts[-3] != SESSION:
            continue
        meta, times, ball, kp = load(path)
        event = release(times, ball, kp)
        if event is None:
            continue
        if event['left']:
            kp, ball = mirror(kp, ball)
        frame = event['rel_tip'] if event['rel_tip'] is not None else event['rel_palm']
        trials.append({'participant': meta['participant_id'], 'times': times, 'kp': kp, 'sign': 1 if np.nanmedian(kp['LEFT_HIP'][:, 0]) > 0 else -1, 'release': frame})
    return trials


def project(kp, sign, orbit=0, roll=0, tilt=0, dist=15.0, height=4.0):
    '''
    Proyecta el tirador a las dos camaras con errores de ubicacion.
        Args:
            kp (dict): puntos 3D por nombre.
            sign (int): signo del aro sobre x.
            orbit (float): grados de giro del tirador alrededor de sus pies.
            roll (float): grados de rolido de la camara.
            tilt (float): grados de cabeceo de la camara.
            dist (float): pies entre camara y tirador.
            height (float): pies de altura de la camara.
        Returns:
            views (dict): arrays de 133 puntos con y hacia abajo, en proporcion arbitraria, por vista.
    '''
    profile, back = cameras(kp, sign, dist, height)
    feet = np.nanmedian((kp['LEFT_ANKLE'] + kp['RIGHT_ANKLE']) / 2, 0)
    turn = np.radians(orbit)
    rotation = np.array([[np.cos(turn), -np.sin(turn), 0], [np.sin(turn), np.cos(turn), 0], [0, 0, 1]])
    views = {}

    for name, camera in [('perfil', profile), ('atras', back)]:
        pitch = np.radians(tilt)
        look = camera.l * np.cos(pitch) + camera.u * np.sin(pitch)
        up = camera.u * np.cos(pitch) - camera.l * np.sin(pitch)
        right = camera.r
        spin = np.radians(roll)
        right, up = right * np.cos(spin) + up * np.sin(spin), up * np.cos(spin) - right * np.sin(spin)
        length = len(kp['NOSE'])
        points = np.full((length, 133, 2), np.nan)

        for key, index in MAPPED.items():
            turned = (kp[key] - feet) @ rotation.T + feet
            delta = turned - camera.c
            depth = delta @ look
            points[:, index, 0] = delta @ right / depth
            points[:, index, 1] = -(delta @ up) / depth
        views[name] = points
    return views


def build_body(points, times):
    '''
    Arma el diccionario de poses y manos vacias que esperan las cuentas del piloto.
        Args:
            points (np.ndarray): puntos por cuadro.
            times (np.ndarray): tiempos.
        Returns:
            body (dict): poses.
            hands (dict): manos en NaN.
    '''
    empty = {'points': np.full((len(times), pc.HAND_POINTS, 2), np.nan), 'scores': np.full((len(times), pc.HAND_POINTS), np.nan), 'boxes': np.full((len(times), 4), np.nan)}
    return {'points': points, 'times': times}, {'left': empty, 'right': empty}


def find_events(profile, times, release_frame):
    '''
    Ubica los eventos con la liberacion conocida, igual que el piloto pero sin el reemplazo sin pelota.
        Args:
            profile (dict): series de perfil.
            times (np.ndarray): tiempos.
            release_frame (int): cuadro de liberacion.
        Returns:
            shot (dict): cuadro de cada evento.
    '''
    fps = 1 / np.median(np.diff(times))
    window = max(3, int(0.08 * fps) | 1)
    knee = ch.smooth(profile['rodilla'], window)
    follow = min(release_frame + int(ch.FOLLOW_S * fps), len(knee) - 1)
    start = max(release_frame - int(1.2 * fps), 0)
    bottom = start + int(np.nanargmin(knee[start:release_frame + 1]))
    concentric = ch.find_rise_start(profile['muneca_y'], max(bottom - int(0.6 * fps), 0), release_frame, fps)
    launch = ch.find_rise_start(profile['codo'], concentric, release_frame, fps)
    extended = release_frame + int(np.nanargmax(profile['codo'][release_frame:follow + 1]))
    leaning = profile['cuerpo_inclinado'][concentric:release_frame + 1]
    knee_top = bottom + int(np.nanargmax(knee[bottom:follow + 1]))
    return {'fondo': bottom, 'inicio_concentrico': concentric, 'inicio_lanzamiento': launch, 'liberacion_reemplazo': release_frame, 'brazo_extendido': extended, 'rodilla_maxima': knee_top, 'inclinacion_maxima': concentric + int(np.nanargmax(np.abs(leaning))), 'fin_seguimiento': follow}


def measure_trial(views, times, release_frame):
    '''
    Calcula todos los chequeos de un tiro sobre puntos 2D.
        Args:
            views (dict): puntos por vista.
            times (np.ndarray): tiempos.
            release_frame (int): cuadro de liberacion.
        Returns:
            values (dict): valor por chequeo.
    '''
    profile = ch.build_profile_series(*build_body(views['perfil'], times))
    back = ch.build_back_series(*build_body(views['atras'], times))
    shot = find_events(profile, times, release_frame)
    values = ch.measure_shot(shot, profile, back, times, times, 0.0)
    values['apertura_lateral'] = measure_foot_opening(views['perfil'], views['atras'], shot['fondo'], shot['fondo'])

    for event in ['fondo', 'inicio_concentrico', 'inicio_lanzamiento', 'brazo_extendido', 'rodilla_maxima']:
        values[f'evento_{event}_ms'] = 1000 * times[shot[event]]
    return values


def get_residuals(body, frames):
    '''
    Saca el ruido real de cada punto dentro del gesto: lo que queda despues de un ajuste local, en proporcion a nariz-tobillo.
        Args:
            body (dict): poses de una vista del piloto.
            frames (np.ndarray): cuadros que caen dentro de algun gesto.
        Returns:
            residuals (np.ndarray): residuos por cuadro, punto y eje, sin huecos.
    '''
    points = body['points']
    inside = np.isin(body['frames'], frames)
    length = np.nanmedian(np.linalg.norm(points[inside, pc.NOSE] - (points[inside, pc.LEFT_ANKLE] + points[inside, pc.RIGHT_ANKLE]) / 2, axis=1))
    half = RESIDUAL_WINDOW // 2
    design = np.vander(np.arange(-half, half + 1), 4, increasing=True)
    weights = np.linalg.pinv(design)[0]
    residuals = np.zeros_like(points)

    for index in MAPPED_INDICES:

        for axis in [0, 1]:
            residuals[:, index, axis] = points[:, index, axis] - np.convolve(points[:, index, axis], weights[::-1], 'same')
    inside[:half], inside[-half:] = False, False
    return residuals[inside] / length


def add_noise(points, residuals, generator, scale):
    '''
    Suma a los puntos ideales un tramo continuo de ruido real, para conservar como se mueve en el tiempo.
        Args:
            points (np.ndarray): puntos ideales.
            residuals (np.ndarray): residuos reales en proporcion a nariz-tobillo.
            generator (np.random.Generator): generador.
            scale (float): largo nariz-tobillo del tiro en sus unidades.
        Returns:
            noisy (np.ndarray): puntos con ruido.
    '''
    start = int(generator.integers(0, len(residuals) - len(points)))
    return points + scale * residuals[start:start + len(points)]


def get_scale(views):
    '''
    Mide el largo nariz-tobillo de cada vista en las unidades de la proyeccion.
        Args:
            views (dict): puntos por vista.
        Returns:
            scales (dict): largo mediano por vista.
    '''
    return {name: float(np.nanmedian(np.linalg.norm(points[:, pc.NOSE] - (points[:, pc.LEFT_ANKLE] + points[:, pc.RIGHT_ANKLE]) / 2, axis=1))) for name, points in views.items()}


def judge_all(values):
    '''
    Compara cada chequeo con su rango.
        Args:
            values (dict): valor por chequeo.
        Returns:
            states (dict): ok o corregir por chequeo, solo los que tienen rango.
    '''
    states = {}

    for rule in ch.CHECK_RULES:
        if 'na' not in rule:
            states[rule['key']] = ch.judge_check(rule, values)['state']
    states['llegada_coordinada_ms'] = 'ok' if np.isfinite(values['llegada_coordinada_ms']) and abs(values['llegada_coordinada_ms']) <= 100 else 'corregir'
    states['frente'] = 'ok' if values['frente'] > 0 else 'corregir'
    return states


def summarize_noise(clean, noisy, clean_states, noisy_states):
    '''
    Resume el error de cada chequeo contra el valor sin ruido y cuantos veredictos cambian.
        Args:
            clean (list): valores por tiro sin ruido.
            noisy (list): por tiro, lista de repeticiones.
            clean_states (list): veredictos sin ruido.
            noisy_states (list): por tiro, veredictos de cada repeticion.
        Returns:
            summary (dict): desvio, p95 del error absoluto y porcentaje de veredictos que cambian.
    '''
    summary = {}

    for name in clean[0]:
        errors = np.array([run[name] - base[name] for base, runs in zip(clean, noisy) for run in runs], float)
        finite = errors[np.isfinite(errors)]
        summary[name] = {'desvio': round(float(np.std(finite)), 2), 'mediana_abs': round(float(np.median(np.abs(finite))), 2), 'p95_abs': round(float(np.percentile(np.abs(finite), 95)), 2)}
        if name in clean_states[0]:
            flips = [run[name] != base[name] for base, runs in zip(clean_states, noisy_states) for run in runs]
            summary[name]['veredicto_cambia_pct'] = round(100 * float(np.mean(flips)), 1)
    return summary


def propagate_noise(trials, residuals, release_frames, generator):
    '''
    Corre todos los tiros con ruido real y compara contra los mismos tiros sin ruido.
        Args:
            trials (list): tiros de SPL.
            residuals (dict): residuos por vista.
            release_frames (int): error maximo de la liberacion en cuadros.
            generator (np.random.Generator): generador.
        Returns:
            summary (dict): resumen por chequeo.
    '''
    clean, noisy, clean_states, noisy_states = [], [], [], []

    for trial in trials:
        views = project(trial['kp'], trial['sign'])
        base = measure_trial(views, trial['times'], trial['release'])
        scales = get_scale(views)
        runs = []

        for _ in range(REPEATS):
            noisy_views = {name: add_noise(points, residuals[name], generator, scales[name]) for name, points in views.items()}
            shift = int(generator.integers(-release_frames, release_frames + 1)) if release_frames else 0
            runs.append(measure_trial(noisy_views, trial['times'], trial['release'] + shift))
        clean.append(base)
        noisy.append(runs)
        clean_states.append(judge_all(base))
        noisy_states.append([judge_all(run) for run in runs])
    return summarize_noise(clean, noisy, clean_states, noisy_states)


def measure_camera_errors(trials):
    '''
    Mide cuanto se corre cada chequeo con cada error de camara, sin ruido del modelo.
        Args:
            trials (list): tiros de SPL.
        Returns:
            result (dict): por error y chequeo, sesgo mediano y mediana del cambio absoluto.
    '''
    base = [measure_trial(project(trial['kp'], trial['sign']), trial['times'], trial['release']) for trial in trials]
    result = {}

    for name, error in CAMERA_ERRORS.items():
        changed = [measure_trial(project(trial['kp'], trial['sign'], **error), trial['times'], trial['release']) for trial in trials]
        result[name] = {}

        for check in base[0]:
            differences = np.array([after[check] - before[check] for before, after in zip(base, changed)], float)
            result[name][check] = {'sesgo': round(float(np.nanmedian(differences)), 2), 'mediana_abs': round(float(np.nanmedian(np.abs(differences))), 2)}
    return result


def measure_feet(trials):
    '''
    Compara la apertura y el adelanto medidos en 2D con los reales en 3D, por tiro en el fondo de la agachada.
        Args:
            trials (list): tiros de SPL.
        Returns:
            result (dict): valores 3D y 2D con su relacion.
    '''
    rows = []

    for trial in trials:
        kp, sign = trial['kp'], trial['sign']
        views = project(kp, sign)
        profile = ch.build_profile_series(*build_body(views['perfil'], trial['times']))
        back = ch.build_back_series(*build_body(views['atras'], trial['times']))
        bottom = find_events(profile, trial['times'], trial['release'])['fondo']
        forward = np.array([sign, 0.0])
        right_foot = (kp['RIGHT_BIG_TOE'] - kp['RIGHT_HEEL'])[bottom, :2]
        left_foot = (kp['LEFT_BIG_TOE'] - kp['LEFT_HEEL'])[bottom, :2]
        # positivo con la punta hacia afuera de cada pie; a la derecha del tirador se llega girando de adelante en sentido horario
        turn_right, turn_left = -signed(forward, right_foot), signed(forward, left_foot)
        ankle_gap = (kp['RIGHT_ANKLE'] - kp['LEFT_ANKLE'])[bottom]
        nose_ankle = np.linalg.norm(kp['NOSE'][bottom] - (kp['RIGHT_ANKLE'] + kp['LEFT_ANKLE'])[bottom] / 2)
        rows.append({'participant': trial['participant'], 'apertura_3d': (turn_right + turn_left) / 2, 'apertura_2d': float(back['apertura_pies'][bottom]), 'apertura_lateral': measure_foot_opening(views['perfil'], views['atras'], bottom, bottom), 'adelanto_3d_pct': 100 * float(ankle_gap[0] * sign) / nose_ankle, 'adelanto_2d_pct': float(profile['pie_adelantado'][bottom]), 'ancho_pies_pct': 100 * abs(float(ankle_gap[1])) / nose_ankle})
    opening_3d, opening_2d, opening_side = (np.array([row[key] for row in rows]) for key in ['apertura_3d', 'apertura_2d', 'apertura_lateral'])
    lead_3d, lead_2d = (np.array([row[key] for row in rows]) for key in ['adelanto_3d_pct', 'adelanto_2d_pct'])
    participants = sorted({row['participant'] for row in rows})
    return {
        'apertura_3d_mediana': round(float(np.nanmedian(opening_3d)), 1),
        'apertura_2d_mediana': round(float(np.nanmedian(opening_2d)), 1),
        'apertura_diferencia_mediana_abs': round(float(np.nanmedian(np.abs(opening_2d - opening_3d))), 1),
        'apertura_correlacion': round(float(np.corrcoef(opening_3d, opening_2d)[0, 1]), 2),
        'lateral_mediana': round(float(np.nanmedian(opening_side)), 1),
        'lateral_diferencia_mediana_abs': round(float(np.nanmedian(np.abs(opening_side - opening_3d))), 1),
        'lateral_correlacion': round(float(np.corrcoef(opening_3d, opening_side)[0, 1]), 2),
        'adelanto_diferencia_mediana_abs_pct': round(float(np.nanmedian(np.abs(lead_2d - lead_3d))), 2),
        'adelanto_correlacion': round(float(np.corrcoef(lead_3d, lead_2d)[0, 1]), 2),
        'ancho_pies_pct_mediana': round(float(np.nanmedian([row['ancho_pies_pct'] for row in rows])), 1),
        'por_tirador': {participant: {key: round(float(np.nanmedian([row[key] for row in rows if row['participant'] == participant])), 1) for key in ['apertura_3d', 'apertura_2d', 'apertura_lateral', 'adelanto_3d_pct', 'adelanto_2d_pct', 'ancho_pies_pct']} for participant in participants},
    }


def measure_spread(trials):
    '''
    Calcula los chequeos sin ruido, con la cuenta del piloto, para ver cuanto varian entre tiros y tiradores.
        Args:
            trials (list): tiros de SPL.
        Returns:
            result (dict): por chequeo, mediana, rango de medianas por tirador y desvio entre tiros de un tirador.
    '''
    rows = [(trial['participant'], measure_trial(project(trial['kp'], trial['sign']), trial['times'], trial['release'])) for trial in trials]
    result = {}

    for check in [name for name in rows[0][1] if not name.startswith('evento_')]:
        values = np.array([row[check] for _, row in rows], float)
        medians, spreads = [], []

        for participant in sorted({name for name, _ in rows}):
            own = np.array([row[check] for name, row in rows if name == participant], float)
            medians.append(np.nanmedian(own))
            spreads.append(np.nanstd(own))
        result[check] = {'mediana': round(float(np.nanmedian(values)), 2), 'tiradores': [round(float(min(medians)), 2), round(float(max(medians)), 2)], 'entre_tiros_mediana': round(float(np.median(spreads)), 2), 'na_pct': round(100 * float(np.mean(~np.isfinite(values))), 1)}
    return result


def main():
    '''
    Escribe docs/ruido-chequeos/spl.json.
    '''
    generator = np.random.default_rng(SEED)
    trials = load_trials()
    print(f'{len(trials)} tiros', flush=True)
    analysis = ch.analyze(CROP_NAME, 1)
    residuals = {'perfil': get_residuals(analysis['profile_body'], get_window_frames(analysis, 'perfil')), 'atras': get_residuals(analysis['back_body'], get_window_frames(analysis, 'atras'))}
    result = {'tiros': len(trials), 'repeticiones': REPEATS, 'ruido_por_vista_pct': {name: round(100 * float(np.nanstd(values[:, MAPPED_INDICES])), 3) for name, values in residuals.items()}}
    result['pies_3d_contra_2d'] = measure_feet(trials)
    print(json.dumps(result['pies_3d_contra_2d']), flush=True)
    result['sin_ruido'] = measure_spread(trials)
    result['ruido_real'] = propagate_noise(trials, residuals, 0, generator)
    result['ruido_real_y_liberacion_33_ms'] = propagate_noise(trials, residuals, RELEASE_FRAMES, generator)
    result['camara'] = measure_camera_errors(trials)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / 'spl.json').write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
