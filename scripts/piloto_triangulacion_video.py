'''Video para revisar a ojo el esqueleto 3D: lo proyecta sobre las dos camaras y lo muestra girando desde vistas que ninguna camara tiene.'''
import subprocess

import cv2
import imageio_ffmpeg
import numpy as np

import piloto_common as pc
import piloto_triangulacion as pt
import triangulacion as tr

OUT_PATH = pc.PILOT_DIR / 'revision' / 'triangulacion_test1.mp4'
# mitad de velocidad: el tiro dura menos de un segundo
OUT_FPS = 30
PANEL_HEIGHT = 850
VIEW_WIDTH = 620
# vuelta completa del esqueleto cada tantos segundos de video
TURN_S = 12
ELEVATION_DEG = 12
GREEN, RED, WHITE, GRAY = (80, 220, 80), (60, 60, 230), (255, 255, 255), (90, 90, 90)


def reprojected(points, P, homographies):
    '''
    Proyecta el esqueleto 3D a una camara y lo devuelve a las coordenadas del cuadro original, deshaciendo la estabilizacion.
        Args:
            points (np.ndarray): articulaciones 3D (F, J, 3).
            P (np.ndarray): proyeccion de la camara.
            homographies (np.ndarray): homografia de cada cuadro a la referencia (F, 3, 3).
        Returns:
            image_points (np.ndarray): puntos (F, J, 2) en el cuadro original.
    '''
    flat = tr.project(P, points.reshape(-1, 3)).reshape(points.shape[:2] + (2,))
    inverse = np.full(homographies.shape, np.nan)
    good = np.isfinite(homographies).all(axis=(1, 2))
    inverse[good] = np.linalg.inv(homographies[good])
    return tr.apply_homographies(flat, inverse)


def draw_skeleton(image, points, color, thickness, radius):
    '''
    Dibuja las lineas del esqueleto y sus puntos, salteando los que faltan.
        Args:
            image (np.ndarray): imagen donde dibujar.
            points (np.ndarray): puntos (J, 2) en px.
            color (tuple): color BGR.
            thickness (int): grosor de las lineas, 0 para no dibujarlas.
            radius (int): radio de los puntos.
    '''
    if thickness:

        for a, b in pt.SKELETON_LINES:
            if np.isfinite(points[[a, b]]).all():
                cv2.line(image, tuple(np.round(points[a]).astype(int)), tuple(np.round(points[b]).astype(int)), color, thickness, cv2.LINE_AA)

    for point in points:
        if np.isfinite(point).all():
            cv2.circle(image, tuple(np.round(point).astype(int)), radius, color, -1, cv2.LINE_AA)


def label(image, lines, origin):
    '''
    Escribe texto con fondo oscuro para que se lea sobre el video.
        Args:
            image (np.ndarray): imagen donde escribir.
            lines (list): renglones de texto.
            origin (tuple): esquina superior izquierda.
    '''
    x, y = origin

    for text in lines:
        (width, height), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        cv2.rectangle(image, (x - 3, y - 3), (x + width + 3, y + height + 5), (0, 0, 0), -1)
        cv2.putText(image, text, (x, y + height), cv2.FONT_HERSHEY_SIMPLEX, 0.5, WHITE, 1, cv2.LINE_AA)
        y += height + 10


def camera_panel(frame, detected, projected, error, title):
    '''
    Arma el panel de una camara: el cuadro original, lo que detecto el modelo y el esqueleto 3D proyectado.
        Args:
            frame (np.ndarray): cuadro original.
            detected (np.ndarray): puntos 2D del modelo (J, 2).
            projected (np.ndarray): esqueleto 3D proyectado (J, 2).
            error (np.ndarray): error de reproyeccion por articulacion en px.
            title (str): nombre de la vista.
        Returns:
            panel (np.ndarray): imagen de alto PANEL_HEIGHT.
    '''
    panel = frame.copy()
    draw_skeleton(panel, projected, GREEN, 2, 3)
    draw_skeleton(panel, detected, RED, 0, 3)
    median = np.nanmedian(error) if np.isfinite(error).any() else np.nan
    label(panel, [title, f'diferencia mediana: {median:.1f} px'], (8, 8))
    return cv2.copyMakeBorder(panel, 0, PANEL_HEIGHT - panel.shape[0], 0, 0, cv2.BORDER_CONSTANT)


def view_panel(points, azimuth_deg, scale, center):
    '''
    Dibuja el esqueleto 3D visto desde un angulo cualquiera, con el piso como referencia.
        Args:
            points (np.ndarray): articulaciones (J, 3) con z hacia arriba y piso en z = 0.
            azimuth_deg (float): angulo de giro alrededor de la vertical.
            scale (float): px por unidad del mundo.
            center (np.ndarray): punto del piso que queda en el centro del panel.
        Returns:
            panel (np.ndarray): imagen VIEW_WIDTH x PANEL_HEIGHT.
    '''
    panel = np.full((PANEL_HEIGHT, VIEW_WIDTH, 3), 25, np.uint8)
    azimuth, elevation = np.radians(azimuth_deg), np.radians(ELEVATION_DEG)

    def to_screen(world):
        local = world - center
        x = np.cos(azimuth) * local[..., 0] + np.sin(azimuth) * local[..., 1]
        depth = -np.sin(azimuth) * local[..., 0] + np.cos(azimuth) * local[..., 1]
        height = np.cos(elevation) * local[..., 2] - np.sin(elevation) * depth
        return np.stack([VIEW_WIDTH / 2 + scale * x, 0.88 * PANEL_HEIGHT - scale * height], -1)

    # grilla del piso alrededor de los pies
    ticks = np.linspace(-1, 1, 9) * 0.6 * VIEW_WIDTH / scale

    for tick in ticks:
        for start, end in [([tick, ticks[0], 0], [tick, ticks[-1], 0]), ([ticks[0], tick, 0], [ticks[-1], tick, 0])]:
            a, b = to_screen(center + np.array(start)), to_screen(center + np.array(end))
            cv2.line(panel, tuple(np.round(a).astype(int)), tuple(np.round(b).astype(int)), GRAY, 1, cv2.LINE_AA)
    draw_skeleton(panel, to_screen(points), GREEN, 3, 4)
    label(panel, ['esqueleto 3D girando', 'vistas que ninguna camara tiene'], (8, 8))
    return panel


def main():
    '''
    Escribe el video de revision en data/piloto/revision.
    '''
    saved = np.load(pt.OUT_DIR / 'esqueleto_3d.npz')
    points = saved['points']
    P1 = tr.projection_matrix(saved['K1'], np.eye(3), np.zeros(3))
    P2 = tr.projection_matrix(saved['K2'], saved['R'], saved['t'])
    profile_body, back_body = pc.load_body(pt.PROFILE_VIEW), pc.load_body(pt.BACK_VIEW)
    idx_profile, idx_back = tr.pair_frames(profile_body['times'], back_body['times'], pt.OFFSET_S)
    profile_frames, back_frames = profile_body['frames'][idx_profile], back_body['frames'][idx_back]
    profile_h = pt.view_homographies(pt.PROFILE_VIEW, profile_body, False)[0][profile_frames]
    back_h = pt.view_homographies(pt.BACK_VIEW, back_body, False)[0][back_frames]
    projected1, projected2 = reprojected(points, P1, profile_h), reprojected(points, P2, back_h)
    detected1 = profile_body['points'][idx_profile, :pt.JOINTS]
    detected2 = back_body['points'][idx_back, :pt.JOINTS]
    upright = pt.upright(points)
    # escala fija para todo el video: la altura tipica ocupa dos tercios del panel
    scale = 0.66 * PANEL_HEIGHT / np.nanmedian(np.nanmax(upright[..., 2], axis=1))
    center = np.nanmedian(upright.reshape(-1, 3), axis=0) * np.array([1, 1, 0])
    captures = {'profile': cv2.VideoCapture(str(pc.VIDEOS_DIR / f'{pt.PROFILE_VIEW}.mp4')), 'back': cv2.VideoCapture(str(pc.VIDEOS_DIR / f'{pt.BACK_VIEW}.mp4'))}
    cursors, current = {'profile': -1, 'back': -1}, {}
    writer = None

    for i in range(len(points)):

        # los dos videos se leen en orden, avanzando cada uno hasta el cuadro emparejado
        for name, wanted in [('profile', profile_frames[i]), ('back', back_frames[i])]:
            while cursors[name] < wanted:
                ok, current[name] = captures[name].read()
                if not ok:
                    raise ValueError(f'el video de {name} termino antes del cuadro {wanted}')
                cursors[name] += 1
        frame = np.hstack([
            camera_panel(current['profile'], detected1[i], projected1[i], saved['error_perfil'][i], 'perfil'),
            camera_panel(current['back'], detected2[i], projected2[i], saved['error_atras'][i], 'atras'),
            view_panel(upright[i], 360 * i / (OUT_FPS * TURN_S), scale, center),
        ])
        label(frame, [f'perfil {saved["times"][i]:.2f} s   |   rojo: puntos que detecto el modelo en cada video   |   verde: esqueleto 3D proyectado a esa camara'], (8, PANEL_HEIGHT - 30))
        if writer is None:
            command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{frame.shape[1]}x{frame.shape[0]}', '-r', str(OUT_FPS), '-i', '-', '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', str(OUT_PATH)]
            writer = subprocess.Popen(command, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        writer.stdin.write(frame.tobytes())
    writer.stdin.close()
    writer.wait()

    for capture in captures.values():
        capture.release()
    if writer.returncode != 0:
        raise ValueError(f'ffmpeg termino con error {writer.returncode}')
    print(OUT_PATH.relative_to(pc.ROOT))


if __name__ == '__main__':
    main()
