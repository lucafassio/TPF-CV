"""Load SPL Open Data free throws and project them to virtual profile/back cameras."""
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SPL = ROOT / 'data/SPL-Open-Data/basketball/freethrow/data'
HOOP_X = 41.75  # ft, hoop center from court center (NBA)
HOOP_Z = 10.0
BALL_R = 4.7 / 12  # ft


def trial_files():
    return sorted(SPL.glob('*/*/*.json'))


def load(path):
    """Return meta, t (s), ball (T,3) and kp {name: (T,3)}; nulls become nan."""
    d = json.loads(Path(path).read_text().replace('null', 'NaN'))
    tr = d.pop('tracking')
    names = list(tr[0]['data']['player'])
    kp = np.array([[f['data']['player'][n] for n in names] for f in tr], float)
    ball = np.array([f['data']['ball'] for f in tr], float)
    t = np.array([f['time'] for f in tr], float) / 1000
    d['session'] = Path(path).parts[-3]
    return d, t, ball, {n: kp[:, i] for i, n in enumerate(names)}


def mirror(kp, ball):
    """Mirror a left-handed shot across the shooting line (y -> -y) and swap sides."""
    flip = np.array([1, -1, 1])
    swap = lambda n: n.replace('LEFT', 'TMP').replace('RIGHT', 'LEFT').replace('TMP', 'RIGHT')
    return {swap(n): v * flip for n, v in kp.items()}, ball * flip


def mid(kp, a, b):
    return (kp[a] + kp[b]) / 2


def hand(kp, side='RIGHT'):
    """Hand center from thumb and pinky bases (present in both sessions)."""
    return mid(kp, f'{side}_THUMB', f'{side}_PINKY')


class Camera:
    """Level pinhole camera; u to image right, v up. dist=None means orthographic."""

    def __init__(self, center, look, dist):
        self.c, self.l, self.dist = np.asarray(center, float), np.asarray(look, float), dist
        self.r = np.cross(self.l, [0, 0, 1])
        self.u = np.array([0, 0, 1.0])

    def project(self, x):
        d = x - self.c
        if self.dist is None:
            return np.stack([d @ self.r, d @ self.u], -1)
        z = d @ self.l
        return np.stack([d @ self.r / z, d @ self.u / z], -1)


def cameras(kp, s, dist=15.0, height=4.0):
    """Profile (shooting-hand side) and back (on the hoop line) cameras for one trial.

    s is +1/-1, the sign of the hoop on x. The shooter faces +s*x, so the right
    side is -s*y. Cameras sit `dist` ft from the shooter, at `height` ft.
    """
    feet = np.nanmedian(mid(kp, 'LEFT_ANKLE', 'RIGHT_ANKLE'), 0)
    f = np.array([s, 0, 0.0])
    r = np.array([0, -s, 0.0])
    d = 1e6 if dist is None else dist
    prof = Camera([feet[0], feet[1] + r[1] * d, height], -r, dist)
    back = Camera([feet[0] - s * d, 0, height], f, dist)
    return prof, back


def angle(a, b):
    """Unsigned angle in degrees between 2D (or 3D) vectors, last axis."""
    c = np.sum(a * b, -1) / (np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1))
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def signed(a, b):
    """Signed 2D angle in degrees from a to b, counterclockwise positive."""
    cross = a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    return np.degrees(np.arctan2(cross, np.sum(a * b, -1)))
