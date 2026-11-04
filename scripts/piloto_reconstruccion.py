'''Arma un video de revision con las dos vistas sincronizadas, los puntos detectados y cada chequeo al costado.'''
import argparse
import subprocess

import cv2
import imageio_ffmpeg
import numpy as np

import piloto_chequeos as checks
import piloto_common as pc

HEIGHT = 850
PANEL_WIDTH = 460
FREEZE_S = 2.5
SUMMARY_S = 6
GREEN, RED, GRAY, YELLOW, WHITE, MAGENTA = (80, 200, 80), (70, 70, 235), (150, 150, 150), (0, 220, 255), (240, 240, 240), (230, 90, 220)
STATE_COLORS = {'ok': GREEN, 'corregir': RED, 'NA': GRAY}
FREEZE_EVENTS = {'inicio_concentrico': 'inicio concentrico', 'fondo': 'fondo de la agachada', 'inicio_lanzamiento': 'inicio de lanzamiento', 'rodilla_maxima': 'maxima extension de rodilla', 'inclinacion_maxima': 'mayor inclinacion', 'brazo_extendido': 'brazo extendido'}
SHORT_NAMES = {'hombro_90': 'Axila', 'codo_armado': 'Codo', 'antebrazo': 'Antebrazo', 'codo_cuerpo': 'Codo-cuerpo', 'tronco_quebrado': 'Tronco', 'cuerpo_inclinado': 'Inclinacion', 'brazo_final': 'Brazo final', 'brazo_aro': 'Brazo al aro', 'pierde_fuerza': 'Rodilla', 'codo_estirado': 'Codo', 'apertura_pies': 'Pies', 'pie_adelantado': 'Pie %'}

# como dibujar cada chequeo de angulo: referencia y sentido salen de las formulas de piloto_chequeos; sentido None es un angulo interno
ANGLE_SPECS = {
    'hombro_90': [{'vertex': pc.RIGHT_SHOULDER, 'reference': (checks.MID_SHOULDER, checks.MID_HIP), 'sign': 1, 'target': pc.RIGHT_ELBOW}],
    'codo_armado': [{'vertex': pc.RIGHT_ELBOW, 'reference': (pc.RIGHT_ELBOW, pc.RIGHT_SHOULDER), 'sign': None, 'target': pc.RIGHT_WRIST}],
    'codo_estirado': [{'vertex': pc.RIGHT_ELBOW, 'reference': (pc.RIGHT_ELBOW, pc.RIGHT_SHOULDER), 'sign': None, 'target': pc.RIGHT_WRIST}],
    'antebrazo': [{'vertex': pc.RIGHT_ELBOW, 'reference': (checks.MID_HIP, checks.MID_SHOULDER), 'sign': -1, 'target': pc.RIGHT_WRIST}],
    'codo_cuerpo': [{'vertex': pc.RIGHT_SHOULDER, 'reference': (checks.MID_SHOULDER, checks.MID_HIP), 'sign': 1, 'target': pc.RIGHT_ELBOW}],
    'tronco_quebrado': [{'vertex': checks.MID_HIP, 'reference': (checks.MID_ANKLE, checks.MID_HIP), 'sign': -1, 'target': checks.MID_SHOULDER}],
    'cuerpo_inclinado': [{'vertex': checks.MID_ANKLE, 'reference': 90, 'sign': -1, 'target': checks.MID_SHOULDER}],
    'brazo_final': [{'vertex': pc.RIGHT_SHOULDER, 'reference': 0, 'sign': 1, 'target': pc.RIGHT_WRIST}],
    'brazo_aro': [{'vertex': pc.RIGHT_SHOULDER, 'reference': (checks.MID_HIP, checks.MID_SHOULDER), 'sign': -1, 'target': pc.RIGHT_WRIST}],
    'pierde_fuerza': [{'vertex': pc.RIGHT_KNEE, 'reference': (pc.RIGHT_KNEE, pc.RIGHT_HIP), 'sign': None, 'target': pc.RIGHT_ANKLE}],
    'apertura_pies': [{'vertex': pc.RIGHT_HEEL, 'reference': 90, 'sign': -1, 'target': pc.RIGHT_BIG_TOE}, {'vertex': pc.LEFT_HEEL, 'reference': 90, 'sign': 1, 'target': pc.LEFT_BIG_TOE}],
}


def advance_capture(capture, state, target):
    '''
    Lee el cuadro pedido avanzando en orden, sin volver a decodificar lo anterior.
        Args:
            capture (cv2.VideoCapture): video abierto.
            state (dict): proximo cuadro a leer y ultima imagen leida.
            target (int): cuadro pedido.
        Returns:
            image (np.ndarray): imagen del cuadro.
    '''
    if target < state['next']:
        return state['image']

    for _ in range(target - state['next']):
        capture.grab()
    ok, image = capture.read()
    if not ok:
        raise ValueError(f'no se pudo leer el cuadro {target}')
    state['next'], state['image'] = target + 1, image
    return image


def hide_face(image, points):
    '''
    Pixela la cara con los puntos del modelo, porque el video se comparte y el repo se publica.
        Args:
            image (np.ndarray): cuadro original.
            points (np.ndarray): puntos del cuerpo en el cuadro.
        Returns:
            hidden (np.ndarray): copia del cuadro con la cara tapada.
    '''
    hidden = image.copy()
    face = np.vstack([points[:5], points[23:91]])
    if not np.isfinite(face).all():
        return hidden
    center = face.mean(axis=0)

    # el margen cubre orejas y frente, que no tienen puntos propios
    half_side = max(0.8 * float(np.max(face.max(axis=0) - face.min(axis=0))), 30)
    height, width = image.shape[:2]
    x1, x2 = max(int(center[0] - half_side), 0), min(int(center[0] + half_side), width)
    y1, y2 = max(int(center[1] - half_side), 0), min(int(center[1] + half_side), height)
    if x2 <= x1 or y2 <= y1:
        return hidden
    small = cv2.resize(hidden[y1:y2, x1:x2], (7, 7), interpolation=cv2.INTER_AREA)
    hidden[y1:y2, x1:x2] = cv2.resize(small, (x2 - x1, y2 - y1), interpolation=cv2.INTER_NEAREST)
    return hidden


def draw_view(image, body, hands, index, title):
    '''
    Dibuja cuerpo y manos de una vista, reescalada a la altura comun.
        Args:
            image (np.ndarray): cuadro original.
            body (dict): poses de cuerpo.
            hands (dict): puntos de mano.
            index (int): posicion del cuadro en los resultados.
            title (str): nombre de la vista.
        Returns:
            canvas (np.ndarray): cuadro reescalado y dibujado.
            scale (float): factor de escala aplicado.
    '''
    scale = HEIGHT / image.shape[0]
    canvas = cv2.resize(image, (int(round(image.shape[1] * scale)), HEIGHT))
    points, scores = body['points'][index] * scale, body['scores'][index]
    cv2.putText(canvas, title, (10, 28), 0, 0.7, YELLOW, 2, cv2.LINE_AA)
    if not np.isfinite(points).all():
        return canvas, scale

    for a, b in checks.BODY_LINES:
        cv2.line(canvas, tuple(points[a].astype(int)), tuple(points[b].astype(int)), (255, 200, 0), 2, cv2.LINE_AA)

    for point in sorted({point for line in checks.BODY_LINES for point in line}):
        cv2.circle(canvas, tuple(points[point].astype(int)), 3, GREEN if scores[point] >= 0.3 else RED, -1, cv2.LINE_AA)

    for side, wrist, elbow, color in [('right', pc.RIGHT_WRIST, pc.RIGHT_ELBOW, GREEN), ('left', pc.LEFT_WRIST, pc.LEFT_ELBOW, MAGENTA)]:
        hand_points = hands[side]['points'][index] * scale

        # si el modelo de mano salto a otra cosa no se dibuja: el video muestra lo que se usaria
        forearm_length = np.linalg.norm(points[wrist] - points[elbow])
        if not np.isfinite(hand_points).all() or np.linalg.norm(hand_points[0] - points[wrist]) > 0.35 * forearm_length:
            continue

        for finger in checks.FINGERS:

            for a, b in zip(finger[:-1], finger[1:]):
                cv2.line(canvas, tuple(hand_points[a].astype(int)), tuple(hand_points[b].astype(int)), color, 1, cv2.LINE_AA)
    return canvas, scale


def get_wedge_geometry(spec, up_points, low, high):
    '''
    Calcula donde cae la zona aceptada de un chequeo de angulo, con y hacia arriba.
        Args:
            spec (dict): vertice, referencia, sentido y punto medido.
            up_points (np.ndarray): puntos con y hacia arriba.
            low (float): limite inferior del rango.
            high (float): limite superior del rango.
        Returns:
            geometry (dict): vertice, punto medido, angulo de referencia, arco y radio.
    '''
    vertex, target = up_points[spec['vertex']], up_points[spec['target']]
    reference = spec['reference']
    if isinstance(reference, tuple):
        reference_vector = up_points[reference[1]] - up_points[reference[0]]
    else:
        reference_vector = np.array([np.cos(np.radians(reference)), np.sin(np.radians(reference))])
    reference_angle = np.degrees(np.arctan2(reference_vector[1], reference_vector[0]))

    # los angulos internos no tienen sentido fijo: se abren hacia donde este el punto medido
    target_vector = target - vertex
    cross = reference_vector[0] * target_vector[1] - reference_vector[1] * target_vector[0]
    sign = spec['sign'] if spec['sign'] is not None else (1 if cross >= 0 else -1)
    radius = max(1.1 * float(np.linalg.norm(target_vector)), 45)
    angles = np.radians(reference_angle + sign * np.linspace(low, high, 30))
    arc = vertex + radius * np.column_stack([np.cos(angles), np.sin(angles)])
    return {'vertex': vertex, 'target': target, 'reference_angle': reference_angle, 'sign': sign, 'arc': arc, 'radius': radius}


def draw_outlined_text(canvas, text, position):
    '''
    Escribe texto con borde oscuro para que se lea sobre cualquier fondo, sin salirse del cuadro.
        Args:
            canvas (np.ndarray): cuadro.
            text (str): texto a escribir.
            position (np.ndarray): posicion deseada.
    '''
    (width, _), _ = cv2.getTextSize(text, 0, 0.5, 1)
    x = int(np.clip(position[0], 4, canvas.shape[1] - width - 4))
    y = int(np.clip(position[1], 18, canvas.shape[0] - 6))
    cv2.putText(canvas, text, (x, y), 0, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(canvas, text, (x, y), 0, 0.5, WHITE, 1, cv2.LINE_AA)


def get_range_text(rule, verdict):
    '''
    Arma la etiqueta de un chequeo con su valor y el rango aceptado.
        Args:
            rule (dict): regla del chequeo.
            verdict (dict): veredicto del tiro.
        Returns:
            text (str): nombre corto, valor y rango.
    '''
    low, high = rule.get('low'), rule.get('high', 180)
    decimals = 1 if rule['unit'] == '% largo' else 0
    return f'{SHORT_NAMES[rule["key"]]} {verdict["value"]:.{decimals}f} ({low:g} a {high:g})'


def draw_range_overlay(canvas, points, scale, verdicts, events, view):
    '''
    Dibuja la zona aceptada y la linea medida de los chequeos de este instante.
        Args:
            canvas (np.ndarray): cuadro ya dibujado, se modifica.
            points (np.ndarray): puntos del cuerpo en el cuadro original.
            scale (float): factor de escala de la vista.
            verdicts (dict): veredictos del tiro.
            events (list): eventos en pausa.
            view (str): perfil o atras.
    '''
    scaled = points * scale
    midpoints = [(scaled[pc.LEFT_SHOULDER] + scaled[pc.RIGHT_SHOULDER]) / 2, (scaled[pc.LEFT_HIP] + scaled[pc.RIGHT_HIP]) / 2, (scaled[pc.LEFT_ANKLE] + scaled[pc.RIGHT_ANKLE]) / 2]
    scaled = np.vstack([scaled, midpoints])
    up_points = scaled * [1, -1]
    # arranque coordinado es un tiempo: no tiene zona para dibujar y queda solo en el panel
    drawable_keys = set(ANGLE_SPECS) | {'pie_adelantado'}
    rules = [rule for rule in checks.CHECK_RULES if rule.get('event') in events and rule.get('view') == view and rule['key'] in drawable_keys and verdicts[rule['key']]['state'] != 'NA']
    zones = canvas.copy()
    pending_lines = []

    # primero todas las zonas, asi la transparencia no tapa ninguna linea
    for rule in rules:
        color = STATE_COLORS[verdicts[rule['key']]['state']]
        if rule['key'] == 'pie_adelantado':
            left, right = scaled[pc.LEFT_ANKLE], scaled[pc.RIGHT_ANKLE]
            length = np.linalg.norm(scaled[pc.NOSE] - scaled[checks.MID_ANKLE])
            band_low, band_high = left[0] + rule['low'] / 100 * length, left[0] + rule['high'] / 100 * length
            cv2.rectangle(zones, (int(band_low), int(right[1] - 16)), (int(band_high), int(right[1] + 16)), GREEN, -1)
            pending_lines.append({'kind': 'pie', 'left': left, 'right': right, 'color': color, 'label': get_range_text(rule, verdicts[rule['key']])})
            continue

        for number, spec in zip(range(len(ANGLE_SPECS[rule['key']])), ANGLE_SPECS[rule['key']]):
            geometry = get_wedge_geometry(spec, up_points, rule.get('low'), rule.get('high', 180))
            polygon = np.vstack([geometry['vertex'], geometry['arc']]) * [1, -1]
            cv2.fillPoly(zones, [polygon.astype(np.int32)], GREEN)
            label = get_range_text(rule, verdicts[rule['key']]) if number == 0 else None
            pending_lines.append({'kind': 'angulo', 'geometry': geometry, 'color': color, 'label': label})
    cv2.addWeighted(zones, 0.4, canvas, 0.6, 0, canvas)
    used_positions = []

    for line in pending_lines:
        if line['kind'] == 'pie':
            right, left = line['right'], line['left']
            cv2.line(canvas, (int(left[0]), int(left[1] - 22)), (int(left[0]), int(left[1] + 22)), WHITE, 2, cv2.LINE_AA)
            cv2.line(canvas, (int(right[0]), int(right[1] - 22)), (int(right[0]), int(right[1] + 22)), line['color'], 4, cv2.LINE_AA)
            draw_outlined_text(canvas, line['label'], right + [10, 40])
            continue
        geometry = line['geometry']
        direction = np.radians(geometry['reference_angle'])
        reference_end = geometry['vertex'] + geometry['radius'] * np.array([np.cos(direction), np.sin(direction)])
        vertex, target, reference_end = geometry['vertex'] * [1, -1], geometry['target'] * [1, -1], reference_end * [1, -1]
        cv2.line(canvas, tuple(vertex.astype(int)), tuple(reference_end.astype(int)), WHITE, 1, cv2.LINE_AA)
        cv2.line(canvas, tuple(vertex.astype(int)), tuple(target.astype(int)), line['color'], 4, cv2.LINE_AA)
        if line['label']:
            position = target + [10, -8]

            # dos chequeos pueden terminar en el mismo punto: se apilan para que se lean
            while any(np.abs(position - used).max() < 18 for used in used_positions):
                position = position + [0, 20]
            used_positions.append(position)
            draw_outlined_text(canvas, line['label'], position)


def format_value(rule, verdict):
    '''
    Arma el texto del valor de un chequeo para el panel.
        Args:
            rule (dict): regla del chequeo.
            verdict (dict): veredicto del tiro.
        Returns:
            text (str): valor con unidad, o NA.
    '''
    if verdict['state'] == 'NA':
        return 'NA'
    unit = {'grados': 'g', 'ms': ' ms', '% largo': '%'}[rule['unit']]
    return f'{verdict["value"]:.0f}{unit}' if rule['unit'] != '% largo' else f'{verdict["value"]:.1f}{unit}'


def draw_panel(shot_number, shot_total, phase, verdicts, events):
    '''
    Dibuja el panel con la lista de chequeos del tiro actual.
        Args:
            shot_number (int): numero de tiro, 0 antes del primero.
            shot_total (int): cantidad de tiros.
            phase (str): fase actual.
            verdicts (dict): veredictos del tiro, o None si no hay tiro todavia.
            events (list): eventos en pausa, vacia si no hay pausa.
        Returns:
            panel (np.ndarray): imagen del panel.
    '''
    panel = np.full((HEIGHT, PANEL_WIDTH, 3), 30, np.uint8)
    title = f'Tiro {shot_number} de {shot_total}' if shot_number else 'Antes del primer tiro'
    cv2.putText(panel, title, (14, 34), 0, 0.8, WHITE, 2, cv2.LINE_AA)
    cv2.putText(panel, phase, (14, 62), 0, 0.6, YELLOW, 1, cv2.LINE_AA)
    if events:
        cv2.putText(panel, 'PAUSA: ' + ', '.join(FREEZE_EVENTS[event] for event in events), (14, 88), 0, 0.55, YELLOW, 1, cv2.LINE_AA)
    y = 118

    for rule in checks.CHECK_RULES:
        verdict = verdicts[rule['key']] if verdicts else {'state': 'NA', 'value': None, 'text': '', 'weight': None}
        color = STATE_COLORS[verdict['state']] if verdicts else GRAY
        is_measured_now = rule.get('event') in events
        if is_measured_now:
            cv2.rectangle(panel, (8, y - 16), (PANEL_WIDTH - 8, y + 6), (70, 70, 70), -1)
        cv2.circle(panel, (20, y - 5), 6, color, -1, cv2.LINE_AA)
        cv2.putText(panel, rule['name'], (34, y), 0, 0.46, WHITE, 1, cv2.LINE_AA)
        value = format_value(rule, verdict) if verdicts else ''
        cv2.putText(panel, value, (PANEL_WIDTH - 88, y), 0, 0.5, color, 1, cv2.LINE_AA)
        y += 24
        if verdict['state'] == 'corregir':
            cv2.putText(panel, f'{verdict["text"]} ({verdict["weight"]})', (34, y - 4), 0, 0.42, RED, 1, cv2.LINE_AA)
            y += 18
    cv2.putText(panel, 'Sin pelota: mediciones orientativas', (14, HEIGHT - 16), 0, 0.46, GRAY, 1, cv2.LINE_AA)
    return panel


def draw_summary(verdicts, size):
    '''
    Dibuja la pantalla final con el resultado de cada chequeo en todos los tiros.
        Args:
            verdicts (list): veredictos por tiro.
            size (tuple): ancho y alto del video.
        Returns:
            image (np.ndarray): pantalla final.
    '''
    image = np.full((size[1], size[0], 3), 30, np.uint8)
    cv2.putText(image, 'Resumen de los tiros: verde bien, rojo corregir, gris NA', (40, 50), 0, 0.85, WHITE, 2, cv2.LINE_AA)
    y = 100
    x = 420

    for number in range(1, len(verdicts) + 1):
        cv2.putText(image, f'Tiro {number}', (x, y), 0, 0.6, YELLOW, 1, cv2.LINE_AA)
        x += 110
    y += 36

    for rule in checks.CHECK_RULES:
        cv2.putText(image, rule['name'], (40, y), 0, 0.6, WHITE, 1, cv2.LINE_AA)
        x = 420

        for verdict in [shot[rule['key']] for shot in verdicts]:
            cv2.putText(image, format_value(rule, verdict), (x, y), 0, 0.6, STATE_COLORS[verdict['state']], 1, cv2.LINE_AA)
            x += 110
        y += 34
    return image


def find_phase(profile_times, frame_index, shots):
    '''
    Ubica en que tiro y fase cae un cuadro de perfil.
        Args:
            profile_times (np.ndarray): tiempos de perfil.
            frame_index (int): posicion del cuadro.
            shots (list): eventos de cada tiro.
        Returns:
            shot_number (int): numero de tiro, 0 antes del primero.
            phase (str): nombre de la fase.
    '''
    shot_number, phase = 0, 'reposo'
    lead = int(round(0.6 / np.median(np.diff(profile_times))))

    for number, shot in zip(range(1, len(shots) + 1), shots):
        if frame_index < shot['inicio_concentrico'] - lead:
            break
        shot_number = number
        if frame_index < shot['inicio_concentrico']:
            phase = 'preparatoria'
        elif frame_index < shot['inicio_lanzamiento']:
            phase = 'concentrica'
        elif frame_index < shot['liberacion_reemplazo']:
            phase = 'lanzamiento'
        elif frame_index <= shot['fin_seguimiento']:
            phase = 'seguimiento'
        else:
            phase = 'reposo'
    return shot_number, phase


def main():
    '''
    Escribe el video de revision en data/piloto/revision.
    '''
    parser = argparse.ArgumentParser()
    parser.add_argument('--stride', type=int, default=1)
    parser.add_argument('--crop-name', default='ajustado')
    parser.add_argument('--out', default='reconstruccion_test1.mp4')
    parser.add_argument('--hide-face', action='store_true')
    parser.add_argument('--crf', default='20')
    args = parser.parse_args()
    analysis = checks.analyze(args.crop_name, args.stride)
    profile_body, profile_hands, back_body, back_hands = analysis['profile_body'], analysis['profile_hands'], analysis['back_body'], analysis['back_hands']
    profile_times, back_times, offset_s, shots, verdicts = analysis['profile_times'], analysis['back_times'], analysis['offset_s'], analysis['shots'], analysis['verdicts']

    profile_capture = cv2.VideoCapture(str(pc.VIDEOS_DIR / f'{checks.PROFILE_VIEW}.mp4'))
    back_capture = cv2.VideoCapture(str(pc.VIDEOS_DIR / f'{checks.BACK_VIEW}.mp4'))
    profile_state, back_state = {'next': 0, 'image': None}, {'next': 0, 'image': None}
    events_by_index = {}

    for shot in shots:

        for event, index in shot.items():
            if event in FREEZE_EVENTS:
                events_by_index.setdefault(index, []).append(event)

    # el video va a mitad de velocidad para poder seguir el gesto
    source_fps = 1 / np.median(np.diff(profile_times))
    out_fps = source_fps / 2
    ffmpeg_process, size = None, None
    out_path = checks.OUT_DIR / args.out
    checks.OUT_DIR.mkdir(parents=True, exist_ok=True)

    for index in range(len(profile_times)):
        back_time = profile_times[index] - offset_s
        if back_time < 0 or back_time > back_times[-1]:
            continue
        back_index = int(np.argmin(np.abs(back_times - back_time)))
        profile_image = advance_capture(profile_capture, profile_state, int(profile_body['frames'][index]))
        back_image = advance_capture(back_capture, back_state, int(back_body['frames'][back_index]))
        shot_number, phase = find_phase(profile_times, index, shots)
        shot_verdicts = verdicts[shot_number - 1] if shot_number else None
        events = events_by_index.get(index, [])
        if args.hide_face:
            profile_image = hide_face(profile_image, profile_body['points'][index])
            back_image = hide_face(back_image, back_body['points'][back_index])

        profile_canvas, profile_scale = draw_view(profile_image, profile_body, profile_hands, index, 'Perfil')
        back_canvas, back_scale = draw_view(back_image, back_body, back_hands, back_index, 'Atras')
        if events:
            draw_range_overlay(profile_canvas, profile_body['points'][index], profile_scale, shot_verdicts, events, 'perfil')
            draw_range_overlay(back_canvas, back_body['points'][back_index], back_scale, shot_verdicts, events, 'atras')
        panel = draw_panel(shot_number, len(shots), phase, shot_verdicts, events)
        frame = np.hstack([profile_canvas, back_canvas, panel])
        frame = frame[:, :frame.shape[1] - frame.shape[1] % 2]

        if ffmpeg_process is None:
            size = (frame.shape[1], frame.shape[0])
            command = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{size[0]}x{size[1]}', '-r', f'{out_fps:.3f}', '-i', '-', '-c:v', 'libx264', '-crf', args.crf, '-pix_fmt', 'yuv420p', str(out_path)]
            ffmpeg_process = subprocess.Popen(command, stdin=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)

        for _ in range(int(FREEZE_S * out_fps) if events else 1):
            ffmpeg_process.stdin.write(frame.tobytes())

    summary = draw_summary(verdicts, size)

    for _ in range(int(SUMMARY_S * out_fps)):
        ffmpeg_process.stdin.write(summary.tobytes())
    ffmpeg_process.stdin.close()
    ffmpeg_process.wait()
    profile_capture.release()
    back_capture.release()
    if ffmpeg_process.returncode != 0:
        raise ValueError(f'ffmpeg termino con error {ffmpeg_process.returncode}')
    print(out_path)


if __name__ == '__main__':
    main()
