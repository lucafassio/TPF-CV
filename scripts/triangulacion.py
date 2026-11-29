'''Referencia de dos camaras: estabiliza cada vista con el fondo, calibra con el propio esqueleto y triangula cuadro por cuadro.'''
import cv2
import numpy as np
from scipy.optimize import least_squares

# camara principal de un telefono: 26 mm equivalentes sobre la diagonal de 43,27 mm del formato completo
PHONE_FOCAL_RATIO = 26 / 43.27
# peso de la variacion de largo de huesos frente al error de reproyeccion: 1% de cambio pesa como 0,3 px
BONE_WEIGHT = 30
# escala de la perdida robusta, en px: errores mayores pesan cada vez menos
ROBUST_SCALE_PX = 3.0
CALIBRATION_FRAMES = 300
# multiplos de la focal inicial desde los que se arranca el ajuste
FOCAL_STARTS = [1.0, 0.6, 1.7, 2.8]
# rango permitido para la focal, en multiplos de la inicial: de gran angular a zoom 3x de telefono.
# el esqueleto solo casi no distingue focales (ver docs/piloto/triangulacion.md), sin limite se va a valores absurdos
FOCAL_RANGE = (0.5, 3.0)
BOX_MARGIN_PX = 20


def pair_frames(times_a, times_b, offset_s, tolerance_s=None):
    '''
    Empareja cada cuadro de A con el cuadro de B mas cercano en el tiempo, corrido por el desfase.
        Args:
            times_a (np.ndarray): tiempos de los cuadros de A en segundos.
            times_b (np.ndarray): tiempos de los cuadros de B en segundos, crecientes.
            offset_s (float): segundos a restar en A para llegar a B.
            tolerance_s (float): diferencia maxima aceptada; None usa medio paso de B.
        Returns:
            idx_a (np.ndarray): indices de A que tienen pareja.
            idx_b (np.ndarray): indice de B emparejado con cada uno.
    '''
    times_a, times_b = np.asarray(times_a, float), np.asarray(times_b, float)
    if len(times_a) == 0 or len(times_b) == 0:
        return np.zeros(0, int), np.zeros(0, int)
    if tolerance_s is None:
        tolerance_s = np.median(np.diff(times_b)) / 2 if len(times_b) > 1 else 0.0
    target = times_a - offset_s
    right = np.searchsorted(times_b, target).clip(0, len(times_b) - 1)
    left = (right - 1).clip(0)
    nearest = np.where(np.abs(times_b[left] - target) <= np.abs(times_b[right] - target), left, right)
    # margen minimo para que un empate exacto con la tolerancia no dependa del redondeo
    keep = np.abs(times_b[nearest] - target) <= tolerance_s + 1e-9
    return np.flatnonzero(keep), nearest[keep]


def apply_homographies(points, homographies):
    '''
    Lleva los puntos de cada cuadro al sistema de la referencia con la homografia de ese cuadro.
        Args:
            points (np.ndarray): puntos (F, N, 2).
            homographies (np.ndarray): homografia por cuadro (F, 3, 3).
        Returns:
            mapped (np.ndarray): puntos (F, N, 2) en coordenadas de la referencia.
    '''
    points, homographies = np.asarray(points, float), np.asarray(homographies, float)
    homogeneous = np.concatenate([points, np.ones(points.shape[:-1] + (1,))], -1) @ np.swapaxes(homographies, 1, 2)
    mapped = homogeneous[..., :2] / homogeneous[..., 2:]
    # una homografia incompleta invalida el cuadro entero, aunque algun termino nulo no propague el NaN
    mapped[~np.isfinite(homographies).all(axis=(1, 2))] = np.nan
    return mapped


def background_features(detector, frame, box):
    '''
    Detecta rasgos del fondo tapando la caja de la persona.
        Args:
            detector (cv2.ORB): detector de rasgos.
            frame (np.ndarray): imagen en gris.
            box (np.ndarray): caja de la persona [x0, y0, x1, y1], NaN si no hay.
        Returns:
            keypoints (np.ndarray): posiciones (N, 2).
            descriptors (np.ndarray): descriptores, None si no hubo rasgos.
    '''
    mask = np.full(frame.shape[:2], 255, np.uint8)
    if np.isfinite(box).all():
        x0, y0, x1, y1 = np.round(box).astype(int)
        mask[max(y0 - BOX_MARGIN_PX, 0):max(y1 + BOX_MARGIN_PX, 0), max(x0 - BOX_MARGIN_PX, 0):max(x1 + BOX_MARGIN_PX, 0)] = 0
    keypoints, descriptors = detector.detectAndCompute(frame, mask)
    return np.float32([keypoint.pt for keypoint in keypoints]).reshape(-1, 2), descriptors


def match_homography(matcher, source, target):
    '''
    Estima la homografia que lleva los rasgos de un cuadro a los de otro.
        Args:
            matcher (cv2.BFMatcher): emparejador de descriptores.
            source (tuple): posiciones y descriptores del cuadro a llevar.
            target (tuple): posiciones y descriptores del cuadro destino.
        Returns:
            homography (np.ndarray): homografia 3x3, None si no se pudo estimar.
            inliers (int): correspondencias que la sostienen.
    '''
    if source[1] is None or target[1] is None:
        return None, 0
    matches = matcher.match(source[1], target[1])
    if len(matches) < 4:
        return None, 0
    src = source[0][[match.queryIdx for match in matches]]
    dst = target[0][[match.trainIdx for match in matches]]
    homography, mask = cv2.findHomography(src, dst, cv2.RANSAC, 2.0)
    if homography is None:
        return None, 0
    return homography, int(mask.sum())


def background_homographies(frames, boxes, reference, min_inliers=15):
    '''
    Estima por cuadro la homografia al cuadro de referencia con rasgos del fondo, para compensar que la camara se mueva.
        Args:
            frames (list): imagenes en gris del video.
            boxes (np.ndarray): caja de la persona por cuadro (F, 4), NaN si no hay.
            reference (int): indice del cuadro de referencia.
            min_inliers (int): correspondencias minimas para aceptar una homografia.
        Returns:
            homographies (np.ndarray): homografia de cada cuadro a la referencia (F, 3, 3), NaN si fallo.
            inliers (np.ndarray): correspondencias que sostienen cada una.
    '''
    detector = cv2.ORB_create(2000)
    matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    boxes = np.asarray(boxes, float)
    homographies = np.full((len(frames), 3, 3), np.nan)
    inliers = np.zeros(len(frames), int)
    target = background_features(detector, frames[reference], boxes[reference])
    # la referencia se empareja consigo misma: todos sus rasgos son correspondencias
    homographies[reference], inliers[reference] = np.eye(3), len(target[0])

    # se recorre desde la referencia hacia cada punta, asi el cuadro previo siempre queda entre el actual y la referencia
    for order in [range(reference + 1, len(frames)), range(reference - 1, -1, -1)]:
        previous = target

        for i in order:
            neighbor = i - 1 if i > reference else i + 1
            features = background_features(detector, frames[i], boxes[i])
            homography, count = match_homography(matcher, features, target)
            if homography is not None and count >= min_inliers:
                homographies[i], inliers[i] = homography, count
            elif np.isfinite(homographies[neighbor]).all():
                # sin suficiente fondo en comun con la referencia: se encadena con el cuadro previo
                link, count = match_homography(matcher, features, previous)
                inliers[i] = count
                if link is not None and count >= min_inliers:
                    homographies[i] = homographies[neighbor] @ link
            else:
                inliers[i] = count
            previous = features
    return homographies, inliers


def intrinsics(focal, width, height):
    '''
    Arma la matriz de una camara pinhole con el centro optico en el centro de la imagen.
        Args:
            focal (float): focal en px.
            width (int): ancho de la imagen en px.
            height (int): alto de la imagen en px.
        Returns:
            K (np.ndarray): matriz 3x3.
    '''
    return np.array([[focal, 0, width / 2], [0, focal, height / 2], [0, 0, 1]], float)


def projection_matrix(K, R, t):
    '''
    Arma la matriz de proyeccion K [R | t].
        Args:
            K (np.ndarray): matriz de la camara.
            R (np.ndarray): rotacion 3x3.
            t (np.ndarray): traslacion de 3 elementos.
        Returns:
            P (np.ndarray): matriz 3x4.
    '''
    return np.asarray(K, float) @ np.hstack([np.asarray(R, float), np.asarray(t, float).reshape(3, 1)])


def project(P, X):
    '''
    Proyecta puntos 3D a la imagen.
        Args:
            P (np.ndarray): matriz de proyeccion 3x4.
            X (np.ndarray): puntos (N, 3).
        Returns:
            x (np.ndarray): puntos de imagen (N, 2).
    '''
    homogeneous = np.asarray(X, float) @ P[:, :3].T + P[:, 3]
    return homogeneous[:, :2] / homogeneous[:, 2:]


def triangulate(P1, P2, x1, x2):
    '''
    Triangula correspondencias con el metodo lineal (DLT).
        Args:
            P1 (np.ndarray): proyeccion de la camara 1.
            P2 (np.ndarray): proyeccion de la camara 2.
            x1 (np.ndarray): puntos en la camara 1 (N, 2).
            x2 (np.ndarray): puntos en la camara 2 (N, 2).
        Returns:
            X (np.ndarray): puntos 3D (N, 3), NaN si falta alguna vista.
    '''
    x1, x2 = np.asarray(x1, float).reshape(-1, 2), np.asarray(x2, float).reshape(-1, 2)
    missing = ~(np.isfinite(x1).all(1) & np.isfinite(x2).all(1))
    x1, x2 = np.where(missing[:, None], 0, x1), np.where(missing[:, None], 0, x2)
    A = np.stack([x1[:, :1] * P1[2] - P1[0], x1[:, 1:] * P1[2] - P1[1], x2[:, :1] * P2[2] - P2[0], x2[:, 1:] * P2[2] - P2[1]], 1)
    # cada fila se normaliza para que las dos camaras pesen igual sin importar la escala de P
    A = A / np.linalg.norm(A, axis=2, keepdims=True).clip(1e-12)
    homogeneous = np.linalg.svd(A)[2][:, -1]
    X = homogeneous[:, :3] / homogeneous[:, 3:]
    X[missing] = np.nan
    return X


def reprojection_errors(P, X, x):
    '''
    Mide la distancia en px entre cada punto observado y la proyeccion de su punto 3D.
        Args:
            P (np.ndarray): matriz de proyeccion.
            X (np.ndarray): puntos 3D (N, 3).
            x (np.ndarray): puntos observados (N, 2).
        Returns:
            errors (np.ndarray): error por punto (N,).
    '''
    return np.linalg.norm(project(P, X) - np.asarray(x, float), axis=1)


def bone_lengths(X, bones):
    '''
    Calcula el largo de cada hueso en cada cuadro.
        Args:
            X (np.ndarray): articulaciones 3D (F, J, 3).
            bones (list): pares de indices de articulaciones.
        Returns:
            lengths (np.ndarray): largos (F, B).
    '''
    X = np.asarray(X, float)
    return np.stack([np.linalg.norm(X[:, a] - X[:, b], axis=1) for a, b in bones], 1)


def bone_variation(lengths):
    '''
    Mide cuanto varia cada hueso a lo largo del video, robusto a cuadros malos.
        Args:
            lengths (np.ndarray): largos (F, B).
        Returns:
            variation (np.ndarray): rango intercuartil sobre 1,349 medianas, en porcentaje (B,).
    '''
    lengths = np.asarray(lengths, float)
    variation = np.full(lengths.shape[1], np.nan)

    for bone in range(lengths.shape[1]):
        values = lengths[np.isfinite(lengths[:, bone]), bone]
        if len(values) < 2:
            continue
        low, median, high = np.percentile(values, [25, 50, 75])
        variation[bone] = 100 * (high - low) / (1.349 * median)
    return variation


def unpack(params, focal1, focal2, size1, size2, refine_focal):
    '''
    Convierte el vector que ajusta el optimizador en las dos camaras.
        Args:
            params (np.ndarray): log de focales (si se ajustan), rotacion de Rodrigues y direccion de t en angulos.
            focal1 (float): focal fija de la camara 1 si no se ajusta.
            focal2 (float): focal fija de la camara 2 si no se ajusta.
            size1 (tuple): ancho y alto de la camara 1.
            size2 (tuple): ancho y alto de la camara 2.
            refine_focal (bool): si las focales estan en params.
        Returns:
            cameras (dict): K1, K2, R, t, P1, P2.
    '''
    if refine_focal:
        focal1, focal2, params = np.exp(params[0]), np.exp(params[1]), params[2:]
    R = cv2.Rodrigues(np.asarray(params[:3], float))[0]
    azimuth, elevation = params[3], params[4]
    t = np.array([np.cos(elevation) * np.cos(azimuth), np.sin(elevation), np.cos(elevation) * np.sin(azimuth)])
    K1, K2 = intrinsics(focal1, *size1), intrinsics(focal2, *size2)
    return {'K1': K1, 'K2': K2, 'R': R, 't': t, 'P1': projection_matrix(K1, np.eye(3), np.zeros(3)), 'P2': projection_matrix(K2, R, t)}


def calibration_residuals(params, x1, x2, valid, bones, fixed):
    '''
    Residuos de la calibracion: error de reproyeccion en px y variacion relativa del largo de cada hueso.
        Args:
            params (np.ndarray): vector que ajusta el optimizador.
            x1 (np.ndarray): puntos de la camara 1 (F, J, 2).
            x2 (np.ndarray): puntos de la camara 2 (F, J, 2).
            valid (np.ndarray): observaciones usables (F, J).
            bones (list): huesos de largo constante.
            fixed (dict): focales, tamanos y si se ajustan las focales.
        Returns:
            residuals (np.ndarray): residuos concatenados.
    '''
    cameras = unpack(params, **fixed)
    X = triangulate(cameras['P1'], cameras['P2'], x1[valid], x2[valid])
    residuals = [(project(cameras['P1'], X) - x1[valid]).ravel(), (project(cameras['P2'], X) - x2[valid]).ravel()]
    points = np.full(x1.shape[:2] + (3,), np.nan)
    points[valid] = X
    lengths = bone_lengths(points, bones)

    for bone in range(lengths.shape[1]):
        values = lengths[np.isfinite(lengths[:, bone]), bone]
        if len(values) > 1:
            residuals.append(BONE_WEIGHT * np.log(np.abs(values) / np.median(np.abs(values)) + 1e-12))
    return np.concatenate(residuals)


def initial_pose(x1, x2, K1, K2):
    '''
    Estima rotacion y direccion de la camara 2 con la matriz esencial, como punto de partida.
        Args:
            x1 (np.ndarray): puntos de la camara 1 (N, 2).
            x2 (np.ndarray): puntos de la camara 2 (N, 2).
            K1 (np.ndarray): matriz de la camara 1.
            K2 (np.ndarray): matriz de la camara 2.
        Returns:
            rotation (np.ndarray): vector de Rodrigues.
            direction (np.ndarray): azimut y elevacion de t.
    '''
    n1 = cv2.undistortPoints(x1.reshape(-1, 1, 2), K1, None).reshape(-1, 2)
    n2 = cv2.undistortPoints(x2.reshape(-1, 1, 2), K2, None).reshape(-1, 2)
    E, mask = cv2.findEssentialMat(n1, n2, np.eye(3), cv2.RANSAC, 0.999, 3.0 / K1[0, 0])
    if E is None:
        raise ValueError('no se pudo estimar la pose inicial: faltan correspondencias entre las vistas')
    _, R, t, _ = cv2.recoverPose(E[:3], n1, n2, np.eye(3), mask=mask)
    t = t.ravel() / np.linalg.norm(t)
    return cv2.Rodrigues(R)[0].ravel(), np.array([np.arctan2(t[2], t[0]), np.arcsin(np.clip(t[1], -1, 1))])


def usable(x1, x2, valid):
    '''
    Convierte las observaciones a arrays y descarta las que tienen NaN en alguna vista.
        Args:
            x1 (np.ndarray): puntos de la camara 1 (F, J, 2).
            x2 (np.ndarray): puntos de la camara 2 (F, J, 2).
            valid (np.ndarray): observaciones marcadas como usables (F, J).
        Returns:
            x1 (np.ndarray): puntos de la camara 1 como float.
            x2 (np.ndarray): puntos de la camara 2 como float.
            valid (np.ndarray): observaciones usables y completas en las dos vistas.
    '''
    x1, x2 = np.asarray(x1, float), np.asarray(x2, float)
    return x1, x2, np.asarray(valid, bool) & np.isfinite(x1).all(-1) & np.isfinite(x2).all(-1)


def calibrate(x1, x2, valid, size1, size2, bones, focal_guess=None, refine_focal=True, focal_range=None):
    '''
    Calibra las dos camaras con el esqueleto: las mismas articulaciones en las dos vistas y huesos de largo constante.
        Args:
            x1 (np.ndarray): puntos de la camara 1 (F, J, 2), cuadros ya emparejados.
            x2 (np.ndarray): puntos de la camara 2 (F, J, 2).
            valid (np.ndarray): observaciones usables (F, J).
            size1 (tuple): ancho y alto de la camara 1.
            size2 (tuple): ancho y alto de la camara 2.
            bones (list): pares de articulaciones de largo constante.
            focal_guess (float | tuple): focal inicial en px, comun a las dos camaras o un par (focal1, focal2); None usa la de un telefono.
            refine_focal (bool): si se ajustan las focales o quedan en focal_guess.
            focal_range (tuple): limites de la focal en multiplos de la inicial de cada camara; None usa FOCAL_RANGE.
        Returns:
            calibration (dict): K1, K2, R, t (|t| = 1), P1, P2, focales y costo final.
    '''
    x1, x2, valid = usable(x1, x2, valid)
    # se usan a lo sumo CALIBRATION_FRAMES cuadros repartidos en todo el video para que el ajuste sea rapido
    keep = np.unique(np.linspace(0, len(x1) - 1, min(len(x1), CALIBRATION_FRAMES)).round().astype(int))
    x1, x2, valid = x1[keep], x2[keep], valid[keep]
    if focal_guess is None:
        focal1, focal2 = PHONE_FOCAL_RATIO * np.hypot(*size1), PHONE_FOCAL_RATIO * np.hypot(*size2)
    else:
        focal1, focal2 = np.broadcast_to(np.asarray(focal_guess, float), 2)
    focal_range = FOCAL_RANGE if focal_range is None else focal_range
    fixed = {'focal1': focal1, 'focal2': focal2, 'size1': size1, 'size2': size2, 'refine_focal': refine_focal}
    best = None
    bounds = (-np.inf, np.inf)
    if refine_focal:
        low, high = np.full(7, -np.inf), np.full(7, np.inf)
        low[:2], high[:2] = np.log(focal_range[0] * np.array([focal1, focal2])), np.log(focal_range[1] * np.array([focal1, focal2]))
        bounds = (low, high)

    # el costo tiene minimos locales segun de donde arranca la pose: se prueban varias focales iniciales y queda la de menor costo.
    # los arranques se llevan apenas adentro del rango, porque el optimizador no acepta empezar afuera
    starts = list(dict.fromkeys(np.clip(FOCAL_STARTS, focal_range[0] * (1 + 1e-6), focal_range[1] * (1 - 1e-6)))) if refine_focal else [1.0]

    for factor in starts:
        rotation, direction = initial_pose(x1[valid], x2[valid], intrinsics(factor * focal1, *size1), intrinsics(factor * focal2, *size2))
        start = np.concatenate([[np.log(factor * focal1), np.log(factor * focal2)] if refine_focal else [], rotation, direction])
        fit = least_squares(calibration_residuals, start, args=(x1, x2, valid, bones, fixed), bounds=bounds, loss='soft_l1', f_scale=ROBUST_SCALE_PX, x_scale='jac')
        if best is None or fit.cost < best.cost:
            best = fit
    fit = best
    calibration = unpack(fit.x, **fixed)
    calibration.update({'focal1': calibration['K1'][0, 0], 'focal2': calibration['K2'][0, 0], 'cost': float(fit.cost)})
    return calibration


def triangulate_sequence(calibration, x1, x2, valid):
    '''
    Triangula todas las articulaciones de todos los cuadros y mide el error de reproyeccion en cada vista.
        Args:
            calibration (dict): resultado de calibrate.
            x1 (np.ndarray): puntos de la camara 1 (F, J, 2).
            x2 (np.ndarray): puntos de la camara 2 (F, J, 2).
            valid (np.ndarray): observaciones usables (F, J).
        Returns:
            sequence (dict): points (F, J, 3), error1 y error2 (F, J) en px; NaN donde no hay dato.
    '''
    x1, x2, valid = usable(x1, x2, valid)
    points = np.full(x1.shape[:2] + (3,), np.nan)
    error1, error2 = np.full(x1.shape[:2], np.nan), np.full(x1.shape[:2], np.nan)
    X = triangulate(calibration['P1'], calibration['P2'], x1[valid], x2[valid])
    points[valid] = X
    error1[valid] = reprojection_errors(calibration['P1'], X, x1[valid])
    error2[valid] = reprojection_errors(calibration['P2'], X, x2[valid])
    return {'points': points, 'error1': error1, 'error2': error2}
