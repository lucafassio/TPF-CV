"""COCO-WholeBody coordinates for the virtual SPL cameras."""
import numpy as np

import piloto_common as pc
from spl_common import cameras, mid

MAPPED = {
    'NOSE': pc.NOSE,
    'LEFT_EYE': pc.LEFT_EYE,
    'RIGHT_EYE': pc.RIGHT_EYE,
    'LEFT_SHOULDER': pc.LEFT_SHOULDER,
    'RIGHT_SHOULDER': pc.RIGHT_SHOULDER,
    'LEFT_ELBOW': pc.LEFT_ELBOW,
    'RIGHT_ELBOW': pc.RIGHT_ELBOW,
    'LEFT_WRIST': pc.LEFT_WRIST,
    'RIGHT_WRIST': pc.RIGHT_WRIST,
    'LEFT_HIP': pc.LEFT_HIP,
    'RIGHT_HIP': pc.RIGHT_HIP,
    'LEFT_KNEE': pc.LEFT_KNEE,
    'RIGHT_KNEE': pc.RIGHT_KNEE,
    'LEFT_ANKLE': pc.LEFT_ANKLE,
    'RIGHT_ANKLE': pc.RIGHT_ANKLE,
    'LEFT_BIG_TOE': pc.LEFT_BIG_TOE,
    'LEFT_SMALL_TOE': pc.LEFT_SMALL_TOE,
    'LEFT_HEEL': pc.LEFT_HEEL,
    'RIGHT_BIG_TOE': pc.RIGHT_BIG_TOE,
    'RIGHT_SMALL_TOE': pc.RIGHT_SMALL_TOE,
    'RIGHT_HEEL': pc.RIGHT_HEEL,
}


def wholebody(kp):
    points = np.full((len(kp['NOSE']), 133, 3), np.nan)
    for name, index in MAPPED.items():
        if name in kp:
            points[:, index] = kp[name]
    return points


def camera_poses(kp, sign, orbit=0, roll=0, tilt=0, dist=15.0, height=4.0):
    """Return feet in camera coordinates: right, down and forward."""
    profile, back = cameras(kp, sign, dist, height)
    feet = np.nanmedian(mid(kp, 'LEFT_ANKLE', 'RIGHT_ANKLE'), axis=0)
    turn = np.radians(orbit)
    rotation = np.array([
        [np.cos(turn), -np.sin(turn), 0],
        [np.sin(turn), np.cos(turn), 0],
        [0, 0, 1],
    ])
    turned = (wholebody(kp) - feet) @ rotation.T + feet
    pitch = np.radians(tilt)
    spin = np.radians(roll)
    views = {}
    for name, camera in [('perfil', profile), ('atras', back)]:
        look = camera.l * np.cos(pitch) + camera.u * np.sin(pitch)
        up = camera.u * np.cos(pitch) - camera.l * np.sin(pitch)
        right = camera.r * np.cos(spin) + up * np.sin(spin)
        up = up * np.cos(spin) - camera.r * np.sin(spin)
        views[name] = (turned - camera.c) @ np.stack((right, -up, look), axis=1)
    return views


def project_pose(pose):
    depth = pose[..., 2:]
    return np.divide(pose[..., :2], depth, out=np.full_like(pose[..., :2], np.nan),
                     where=depth > 0)


def project(kp, sign, orbit=0, roll=0, tilt=0, dist=15.0, height=4.0):
    """Project to COCO-WholeBody 2D with y down and focal length 1."""
    poses = camera_poses(kp, sign, orbit, roll, tilt, dist, height)
    return {view: project_pose(pose) for view, pose in poses.items()}
