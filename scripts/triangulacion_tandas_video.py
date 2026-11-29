'''Video de revision de cada tanda: las dos camaras con el 2D detectado y el 3D proyectado, y al costado el 3D girando.'''
import json
import subprocess

import cv2
import imageio_ffmpeg
import numpy as np

import piloto_common as pc
import piloto_triangulacion as pt
import piloto_triangulacion_video as pv
import triangulacion as tr
import triangulacion_tandas as tt

REVISION_DIR = pc.ROOT / 'data' / 'grabacion' / 'revision'
# la pose va a 30 cuadros por segundo: 15 deja el tiro a mitad de velocidad, como el video del piloto
OUT_FPS = 15


def frame_at(capture, state, wanted):
    '''
    Avanza un video hasta el cuadro pedido sin decodificar los intermedios; si se repite el cuadro anterior lo reutiliza.
        Args:
            capture (cv2.VideoCapture): video abierto.
            state (dict): ultimo cuadro leido ('cursor') y su imagen ('image').
            wanted (int): cuadro a devolver.
        Returns:
            image (np.ndarray): cuadro pedido.
    '''
    if wanted < state['cursor']:
        raise ValueError(f'los cuadros tienen que pedirse en orden: {wanted} despues de {state["cursor"]}')
    if wanted == state['cursor']:
        return state['image']

    while state['cursor'] < wanted - 1:
        if not capture.grab():
            raise ValueError(f'el video termino antes del cuadro {wanted}')
        state['cursor'] += 1
    ok, image = capture.read()
    if not ok:
        raise ValueError(f'no se pudo leer el cuadro {wanted}')
    state.update(cursor=wanted, image=image)
    return image


def shot_of(times, sueltas):
    '''Numero de tiro de cada cuadro: el de la suelta mas cercana.'''
    return 1 + np.argmin(np.abs(np.asarray(times)[:, None] - np.asarray(sueltas)[None]), axis=1)


def write_video(session):
    '''
    Escribe el video de revision de una tanda en data/grabacion/revision.
        Args:
            session (dict): tanda de leer_tandas, ya triangulada.
        Returns:
            path (str): ruta del video relativa al repo.
    '''
    saved = np.load(tt.OUT_DIR / str(session['tanda']) / 'esqueleto_3d.npz')
    pairs = tt.paired_views(session)
    if pairs['times'].shape != saved['times'].shape or not np.allclose(pairs['times'], saved['times']):
        raise ValueError(f'la tanda {session["tanda"]} cambio desde que se triangulo: correr --fase triangular')
    points = saved['points']
    P1 = tr.projection_matrix(saved['K1'], np.eye(3), np.zeros(3))
    P2 = tr.projection_matrix(saved['K2'], saved['R'], saved['t'])
    projected = [pv.reprojected(points, P1, pairs['h1']), pv.reprojected(points, P2, pairs['h2'])]
    detected = [pairs['raw1'], pairs['raw2']]
    errors = [saved['error_perfil'], saved['error_atras']]
    upright = pt.upright(points)
    scale = 0.66 * pv.PANEL_HEIGHT / np.nanmedian(np.nanmax(upright[..., 2], axis=1))
    center = np.nanmedian(upright.reshape(-1, 3), axis=0) * np.array([1, 1, 0])
    shots = shot_of(saved['times'], session['sueltas_perfil_s'])
    if not len(points):
        raise ValueError(f'la tanda {session["tanda"]} no tiene cuadros triangulados')
    kind = json.loads(tt.RESUMEN_PATH.read_text(encoding='utf-8'))['tandas'][str(session['tanda'])]['calibracion']['referencia']
    wanted = [pairs['frames1'], pairs['frames2']]
    REVISION_DIR.mkdir(parents=True, exist_ok=True)
    path = REVISION_DIR / f'tanda_{session["tanda"]}.mp4'
    captures = [cv2.VideoCapture(str(tt.clip_path(session[view]))) for view in tt.VISTAS]
    states = [{'cursor': -1, 'image': None} for _ in captures]
    writer = None

    try:
        for i in range(len(points)):
            panels = []

            for v, (view, capture) in enumerate(zip(tt.VISTAS, captures)):
                image = frame_at(capture, states[v], int(wanted[v][i]))
                # los videos son de 1080x1920: se achican al alto del panel y los puntos con ellos
                factor = pv.PANEL_HEIGHT / image.shape[0]
                image = cv2.resize(image, (round(image.shape[1] * factor), pv.PANEL_HEIGHT), interpolation=cv2.INTER_AREA)
                panels.append(pv.camera_panel(image, factor * detected[v][i], factor * projected[v][i], errors[v][i], view))
            panels.append(pv.view_panel(upright[i], 360 * i / (OUT_FPS * pv.TURN_S), scale, center))
            frame = np.hstack(panels)
            pv.label(frame, [f'tanda {session["tanda"]}, tiro {shots[i]}   |   perfil {saved["times"][i]:.2f} s   |   rojo: puntos que detecto el modelo   |   verde: esqueleto 3D proyectado   |   referencia {kind}'], (8, pv.PANEL_HEIGHT - 30))
            if writer is None:
                command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{frame.shape[1]}x{frame.shape[0]}', '-r', str(OUT_FPS), '-i', '-', '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', str(path)]
                writer = subprocess.Popen(command, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
            writer.stdin.write(frame.tobytes())
    finally:
        for capture in captures:
            capture.release()
        # ffmpeg se cierra aunque falle a mitad, para no dejar el proceso colgado
        if writer is not None:
            writer.stdin.close()
            writer.wait()
    if writer.returncode != 0:
        raise ValueError(f'ffmpeg termino con error {writer.returncode}')
    return str(path.relative_to(pc.ROOT))
