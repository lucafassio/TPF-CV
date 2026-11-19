'''Triangula el primer test con las dos camaras: estabiliza cada vista, calibra con el esqueleto, arma el esqueleto 3D y mide su calidad.'''
import argparse
import json

import cv2
import matplotlib
import numpy as np

import piloto_common as pc
import triangulacion as tr

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

PROFILE_VIEW = 'test1_perfil'
BACK_VIEW = 'test1_trasera'
# desfase de piloto_chequeos.find_view_offset con la altura de la muneca: 36 pasos de 1/60 s, perfil arranco despues que atras
OFFSET_S = 0.6
MIN_SCORE = 0.5
OUT_DIR = pc.PILOT_DIR / 'test1_3d'
DOCS_DIR = pc.ROOT / 'docs' / 'piloto'
# focales fijas con las que se prueba cuan determinada queda la calibracion
SWEEP_FOCALS = [500, 700, 900, 1100, 1400, 1800]

JOINT_NAMES = ['nariz', 'ojo_izq', 'ojo_der', 'oreja_izq', 'oreja_der', 'hombro_izq', 'hombro_der', 'codo_izq', 'codo_der', 'muneca_izq', 'muneca_der', 'cadera_izq', 'cadera_der', 'rodilla_izq', 'rodilla_der', 'tobillo_izq', 'tobillo_der', 'dedo_gordo_izq', 'dedo_chico_izq', 'talon_izq', 'dedo_gordo_der', 'dedo_chico_der', 'talon_der']
JOINTS = len(JOINT_NAMES)
# huesos con los que se calibra: piernas, tronco y cabeza
CALIBRATION_BONES = {
    'muslo_izq': (pc.LEFT_HIP, pc.LEFT_KNEE), 'pierna_izq': (pc.LEFT_KNEE, pc.LEFT_ANKLE),
    'muslo_der': (pc.RIGHT_HIP, pc.RIGHT_KNEE), 'pierna_der': (pc.RIGHT_KNEE, pc.RIGHT_ANKLE),
    'hombros': (pc.LEFT_SHOULDER, pc.RIGHT_SHOULDER), 'caderas': (pc.LEFT_HIP, pc.RIGHT_HIP),
    'costado_izq': (pc.LEFT_SHOULDER, pc.LEFT_HIP), 'costado_der': (pc.RIGHT_SHOULDER, pc.RIGHT_HIP),
    'orejas': (pc.LEFT_EAR, pc.RIGHT_EAR),
}
# huesos de control: no entran en la calibracion, asi su estabilidad es una verificacion y no algo forzado por el ajuste
CONTROL_BONES = {
    'brazo_izq': (pc.LEFT_SHOULDER, pc.LEFT_ELBOW), 'antebrazo_izq': (pc.LEFT_ELBOW, pc.LEFT_WRIST),
    'brazo_der': (pc.RIGHT_SHOULDER, pc.RIGHT_ELBOW), 'antebrazo_der': (pc.RIGHT_ELBOW, pc.RIGHT_WRIST),
    'pie_izq': (pc.LEFT_HEEL, pc.LEFT_BIG_TOE), 'pie_der': (pc.RIGHT_HEEL, pc.RIGHT_BIG_TOE),
}
BONES = {**CALIBRATION_BONES, **CONTROL_BONES}
SKELETON_LINES = list(BONES.values()) + [(pc.NOSE, pc.LEFT_EYE), (pc.NOSE, pc.RIGHT_EYE), (pc.LEFT_ANKLE, pc.LEFT_HEEL), (pc.RIGHT_ANKLE, pc.RIGHT_HEEL)]


def read_gray_frames(view):
    '''
    Lee todos los cuadros de un video en gris.
        Args:
            view (str): nombre del video sin extension.
        Returns:
            frames (list): imagenes en gris.
            size (tuple): ancho y alto.
    '''
    path = pc.VIDEOS_DIR / f'{view}.mp4'
    capture = cv2.VideoCapture(str(path))
    frames = []

    while True:
        ok, frame = capture.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    capture.release()
    if not frames:
        raise FileNotFoundError(f'no se pudo leer {path.relative_to(pc.ROOT)}: hace falta el video propio en videos/')
    return frames, (frames[0].shape[1], frames[0].shape[0])


def view_homographies(view, body, refresh):
    '''
    Calcula o recupera las homografias de fondo de una vista, que compensan el movimiento de la camara.
        Args:
            view (str): nombre del video sin extension.
            body (dict): poses de cuerpo de la vista.
            refresh (bool): recalcular aunque esten guardadas.
        Returns:
            homographies (np.ndarray): homografia de cada cuadro del video a la referencia.
            inliers (np.ndarray): correspondencias que sostienen cada una.
            size (tuple): ancho y alto del video.
    '''
    path = pc.PILOT_DIR / view / 'homografias.npz'
    if path.exists() and not refresh:
        saved = np.load(path)
        return saved['homographies'], saved['inliers'], tuple(int(v) for v in saved['size'])
    frames, size = read_gray_frames(view)
    boxes = np.full((len(frames), 4), np.nan)
    inside = body['frames'] < len(frames)
    boxes[body['frames'][inside]] = body['boxes'][inside]
    # referencia en el medio del video: es el cuadro con mas fondo en comun con el resto
    homographies, inliers = tr.background_homographies(frames, boxes, len(frames) // 2)
    np.savez(path, homographies=homographies, inliers=inliers, size=np.array(size))
    return homographies, inliers, size


def prepare_view(view, stabilize, refresh):
    '''
    Carga los puntos de cuerpo y pies de una vista, estabilizados si corresponde.
        Args:
            view (str): nombre del video sin extension.
            stabilize (bool): llevar los puntos al cuadro de referencia de la camara.
            refresh (bool): recalcular las homografias.
        Returns:
            data (dict): times, points (F, 23, 2), scores (F, 23) y size.
    '''
    body = pc.load_body(view)
    homographies, _, size = view_homographies(view, body, refresh)
    points = body['points'][:, :JOINTS]
    if stabilize:
        # un cuadro con pose pero fuera del video leido queda sin homografia y por lo tanto sin puntos
        per_frame = np.full((len(points), 3, 3), np.nan)
        inside = body['frames'] < len(homographies)
        per_frame[inside] = homographies[body['frames'][inside]]
        points = tr.apply_homographies(points, per_frame)
    return {'times': body['times'], 'points': points, 'scores': body['scores'][:, :JOINTS], 'size': size}


def paired_views(stabilize, refresh=False):
    '''
    Empareja los cuadros de las dos vistas con el desfase medido.
        Args:
            stabilize (bool): compensar el movimiento de las camaras con el fondo.
            refresh (bool): recalcular las homografias.
        Returns:
            pairs (dict): x1, x2 (F, 23, 2), valid (F, 23), tiempos de perfil y tamanos de cada video.
    '''
    profile, back = prepare_view(PROFILE_VIEW, stabilize, refresh), prepare_view(BACK_VIEW, stabilize, refresh)
    idx_profile, idx_back = tr.pair_frames(profile['times'], back['times'], OFFSET_S)
    valid = (profile['scores'][idx_profile] >= MIN_SCORE) & (back['scores'][idx_back] >= MIN_SCORE)
    return {'x1': profile['points'][idx_profile], 'x2': back['points'][idx_back], 'valid': valid, 'times': profile['times'][idx_profile], 'size1': profile['size'], 'size2': back['size']}


def reconstruct(pairs, focal_guess=None, refine_focal=True):
    '''
    Calibra con los huesos de calibracion y triangula todos los cuadros.
        Args:
            pairs (dict): salida de paired_views.
            focal_guess (float): focal inicial, None usa la de un telefono.
            refine_focal (bool): si se ajustan las focales.
        Returns:
            result (dict): calibracion, secuencia triangulada, tiempos de perfil, largos de huesos y observaciones usadas.
    '''
    calibration = tr.calibrate(pairs['x1'], pairs['x2'], pairs['valid'], pairs['size1'], pairs['size2'], list(CALIBRATION_BONES.values()), focal_guess, refine_focal)
    sequence = tr.triangulate_sequence(calibration, pairs['x1'], pairs['x2'], pairs['valid'])
    lengths = tr.bone_lengths(sequence['points'], list(BONES.values()))
    return {'calibration': calibration, 'sequence': sequence, 'times': pairs['times'], 'lengths': lengths, 'valid': pairs['valid'], 'x1': pairs['x1']}


def camera_angle(calibration):
    '''
    Angulo de la rotacion entre las dos camaras.
        Args:
            calibration (dict): salida de calibrate.
        Returns:
            angle (float): grados.
    '''
    return float(np.degrees(np.linalg.norm(cv2.Rodrigues(calibration['R'])[0])))


def summarize(result):
    '''
    Resume la calidad de la referencia: error de reproyeccion por vista y estabilidad de huesos.
        Args:
            result (dict): salida de reconstruct.
        Returns:
            summary (dict): numeros redondeados para guardar en json.
    '''
    calibration, sequence = result['calibration'], result['sequence']
    summary = {
        'cuadros_emparejados': int(len(result['times'])),
        'observaciones_usadas_pct': round(float(100 * result['valid'].mean()), 1),
        'focal_perfil_px': round(float(calibration['focal1']), 1),
        'focal_atras_px': round(float(calibration['focal2']), 1),
        'angulo_entre_camaras_grados': round(camera_angle(calibration), 1),
        'costo_calibracion': round(calibration['cost']),
        'reproyeccion_px': {},
        'reproyeccion_mediana_por_articulacion_px': {},
        'variacion_huesos_calibracion_pct': {},
        'variacion_huesos_control_pct': {},
    }

    for name, errors in [('perfil', sequence['error1']), ('atras', sequence['error2'])]:
        per_frame = np.nanmedian(errors, axis=1)
        summary['reproyeccion_px'][name] = {'mediana': round(float(np.nanmedian(errors)), 2), 'p90': round(float(np.nanpercentile(errors, 90)), 2), 'peor_cuadro_mediana': round(float(np.nanmax(per_frame)), 2)}
    worst = np.fmax(sequence['error1'], sequence['error2'])

    for joint, name in enumerate(JOINT_NAMES):
        summary['reproyeccion_mediana_por_articulacion_px'][name] = round(float(np.nanmedian(worst[:, joint])), 1)
    # si el desfase entre camaras fuera el problema, las articulaciones rapidas errarian mas
    speed = np.linalg.norm(np.gradient(result['x1'], axis=0), axis=-1)
    usable = np.isfinite(speed) & np.isfinite(worst)
    summary['correlacion_error_velocidad'] = round(float(np.corrcoef(speed[usable], worst[usable])[0, 1]), 2)
    variation = dict(zip(BONES, tr.bone_variation(result['lengths'])))

    for name, value in variation.items():
        group = 'variacion_huesos_calibracion_pct' if name in CALIBRATION_BONES else 'variacion_huesos_control_pct'
        summary[group][name] = round(float(value), 1)
    return summary


def focal_sweep(pairs):
    '''
    Calibra con focales fijas para ver cuanto cambia el ajuste: un costo parejo indica que el esqueleto no fija la focal.
        Args:
            pairs (dict): salida de paired_views estabilizada.
        Returns:
            sweep (list): focal, costo, angulo entre camaras, reproyeccion mediana y variacion de los huesos de control.
    '''
    sweep = []

    for focal in SWEEP_FOCALS:
        result = reconstruct(pairs, focal, refine_focal=False)
        control = tr.bone_variation(result['lengths'])[len(CALIBRATION_BONES):]
        sweep.append({'focal_px': focal, 'costo': round(result['calibration']['cost']), 'angulo_grados': round(camera_angle(result['calibration']), 1), 'reproyeccion_mediana_px': round(float(np.nanmedian(np.fmax(result['sequence']['error1'], result['sequence']['error2']))), 2), 'variacion_control_mediana_pct': round(float(np.nanmedian(control)), 1)})
    return sweep


def upright(points):
    '''
    Rota el esqueleto para que la vertical apunte hacia arriba, solo para dibujar.
        Args:
            points (np.ndarray): articulaciones 3D (F, J, 3) en el sistema de la camara de perfil.
        Returns:
            rotated (np.ndarray): articulaciones con z hacia arriba y el piso cerca de z = 0.
    '''
    mid_shoulder = (points[:, pc.LEFT_SHOULDER] + points[:, pc.RIGHT_SHOULDER]) / 2
    mid_ankle = (points[:, pc.LEFT_ANKLE] + points[:, pc.RIGHT_ANKLE]) / 2
    up = np.nanmedian(mid_shoulder - mid_ankle, axis=0)
    up /= np.linalg.norm(up)
    # el eje optico de la camara de perfil, sin su parte vertical, queda como profundidad
    depth = np.array([0, 0, 1.0]) - up * up[2]
    depth /= np.linalg.norm(depth)
    rotation = np.stack([np.cross(up, depth), depth, up])
    rotated = points @ rotation.T
    # piso con la mediana del punto mas bajo de cada cuadro, para que un cuadro mal triangulado no lo mueva
    return rotated - np.array([0, 0, np.nanmedian(np.nanmin(rotated[..., 2], axis=1))])


def plot(result, raw, shot_times, path):
    '''
    Dibuja el esqueleto 3D en momentos del primer tiro, el error de reproyeccion en el tiempo y los largos de huesos.
        Args:
            result (dict): salida de reconstruct con estabilizacion.
            raw (dict): salida de reconstruct sin estabilizacion, para comparar.
            shot_times (list): segundos de perfil a dibujar.
            path (Path): imagen de salida.
    '''
    points = upright(result['sequence']['points'])
    # medio cubo de la altura tipica del esqueleto, sin que un cuadro malo agrande la escala
    span = 0.55 * np.nanmedian(np.nanmax(points[..., 2], axis=1))
    figure = plt.figure(figsize=(16, 11))
    grid = figure.add_gridspec(2, 2 * len(shot_times), height_ratios=[1.5, 1])

    for i, moment in enumerate(shot_times):
        axis = figure.add_subplot(grid[0, 2 * i:2 * i + 2], projection='3d')
        frame = int(np.argmin(np.abs(result['times'] - moment)))

        for a, b in SKELETON_LINES:
            axis.plot(*points[frame, [a, b]].T, color='tab:blue')
        axis.scatter(*points[frame].T, s=8, color='tab:red')
        center = np.nanmedian(points[frame], axis=0)
        axis.set_xlim(center[0] - span, center[0] + span)
        axis.set_ylim(center[1] - span, center[1] + span)
        axis.set_zlim(0, 2 * span)
        axis.set_box_aspect((1, 1, 1))
        axis.view_init(elev=10, azim=-60)
        axis.set_proj_type('ortho')
        axis.set_title(f'perfil {moment:.2f} s')
        axis.set_xticklabels([]), axis.set_yticklabels([]), axis.set_zticklabels([])
    axis = figure.add_subplot(grid[1, :len(shot_times)])

    for label, run, key, style in [('perfil, estabilizado', result, 'error1', '-'), ('atras, estabilizado', result, 'error2', '-'), ('atras, sin estabilizar', raw, 'error2', ':')]:
        axis.plot(run['times'], np.nanmedian(run['sequence'][key], axis=1), style, label=label, lw=0.9)
    axis.set_xlabel('tiempo de perfil (s)')
    axis.set_ylabel('error de reproyeccion mediano (px)')
    axis.set_ylim(0, 30)
    axis.legend()
    axis = figure.add_subplot(grid[1, len(shot_times):])
    lengths = result['lengths'] / np.nanmedian(result['lengths'], axis=0)

    for name in ['brazo_der', 'antebrazo_der', 'muslo_der', 'pierna_der', 'hombros']:
        axis.plot(result['times'], lengths[:, list(BONES).index(name)], label=name, lw=0.8)
    axis.set_xlabel('tiempo de perfil (s)')
    axis.set_ylabel('largo / mediana')
    axis.set_ylim(0.6, 1.4)
    axis.legend(ncol=3)
    figure.subplots_adjust(left=0.05, right=0.98, top=0.96, bottom=0.06, hspace=0.12, wspace=0.8)
    figure.savefig(path, dpi=90)
    plt.close(figure)


def main():
    '''
    Corre la referencia con y sin estabilizar, guarda el esqueleto 3D en data/ y el resumen e imagen en docs/.
    '''
    parser = argparse.ArgumentParser()
    parser.add_argument('--rehacer-homografias', action='store_true', help='recalcula el movimiento de las camaras aunque este guardado')
    args = parser.parse_args()
    pairs = paired_views(True, args.rehacer_homografias)
    result, raw = reconstruct(pairs), reconstruct(paired_views(False))
    summary = {
        'estabilizado': summarize(result), 'sin_estabilizar': summarize(raw), 'barrido_focal_fija': focal_sweep(pairs),
        'desfase_vistas_s': OFFSET_S, 'puntaje_minimo': MIN_SCORE, 'unidad_3d': 'distancia entre camaras = 1; ejes de la camara de perfil',
        'huesos_calibracion': list(CALIBRATION_BONES), 'huesos_control': list(CONTROL_BONES),
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    calibration = result['calibration']
    np.savez(OUT_DIR / 'esqueleto_3d.npz', times=result['times'], points=result['sequence']['points'], error_perfil=result['sequence']['error1'], error_atras=result['sequence']['error2'], valid=result['valid'], joint_names=np.array(JOINT_NAMES), **{key: calibration[key] for key in ['K1', 'K2', 'R', 't']})
    (DOCS_DIR / 'triangulacion_test1.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    # momentos del primer tiro segun piloto_chequeos: antes del armado, fondo, inicio del lanzamiento y brazo extendido
    plot(result, raw, [3.0, 4.13, 4.4, 4.67], DOCS_DIR / 'triangulacion_test1.png')
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == '__main__':
    main()
