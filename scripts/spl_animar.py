"""Animate SPL trials as seen by the virtual profile and back cameras (GIF).

Usage: python scripts/spl_animar.py [P0002 T0011 ...]  (default: first 2025 trial per shooter)
Needs docs/spl/chequeos_por_tiro.csv (run spl_cobertura.py first) for the events.
"""
import csv
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from spl_common import ROOT, BALL_R, trial_files, load, mirror, cameras

OUT = ROOT / 'docs/spl/animaciones'
BODY = [('NECK', 'NOSE'), ('LEFT_EAR', 'RIGHT_EAR'), ('LEFT_SHOULDER', 'RIGHT_SHOULDER'), ('LEFT_HIP', 'RIGHT_HIP'),
        ('LEFT_SHOULDER', 'LEFT_HIP'), ('RIGHT_SHOULDER', 'RIGHT_HIP')]
for s in ['LEFT', 'RIGHT']:
    BODY += [(f'{s}_SHOULDER', f'{s}_ELBOW'), (f'{s}_ELBOW', f'{s}_WRIST'), (f'{s}_HIP', f'{s}_KNEE'),
             (f'{s}_KNEE', f'{s}_ANKLE'), (f'{s}_ANKLE', f'{s}_HEEL'), (f'{s}_ANKLE', f'{s}_BIG_TOE'),
             (f'{s}_WRIST', f'{s}_THUMB'), (f'{s}_WRIST', f'{s}_PINKY')]
    for fg in ['SECOND', 'THIRD', 'FOURTH', 'FIFTH']:
        j = [f'{s}_{fg}_FINGER_{p}' for p in ['MCP', 'PIP', 'DIP', 'DISTAL']]
        BODY += [(f'{s}_WRIST', j[0])] + list(zip(j[:-1], j[1:]))
PHASES = [('preparatoria', '#888888'), ('concentrica', '#1f77b4'), ('lanzamiento', '#d62728'), ('seguimiento', '#2ca02c')]


def animate(path, row):
    m, t, ball, kp = load(path)
    if row['zurdo'] == 'True':
        kp, ball = mirror(kp, ball)
    s = 1 if np.nanmedian(kp['LEFT_HIP'][:, 0]) > 0 else -1
    views = cameras(kp, s)
    ic, il, rel = int(row['ic']), int(row['il']), int(row['rel'])
    fps = m['sampling_rate']
    frames = range(max(ic - int(0.6 * fps), 0), min(rel + int(0.8 * fps), len(t)), max(fps // 30, 1))
    fig, axes = plt.subplots(1, 2, figsize=(8, 6.4))
    proj = [{n: v.project(x) for n, x in kp.items()} for v in views]
    pball = [v.project(ball) for v in views]
    for ax, P, title in zip(axes, proj, ['perfil (aro a la derecha)', 'atras (mirando al aro)']):
        allp = np.concatenate([P[n] for n in P])
        lo, hi = np.nanmin(allp, 0), np.nanmax(allp, 0)
        c, r = (lo + hi) / 2, (hi - lo)[1] / 2 * 1.15
        ax.set_xlim(c[0] - 0.8 * r, c[0] + 0.8 * r)
        ax.set_ylim(c[1] - r, c[1] + r)
        ax.set_aspect('equal')
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(title)
    lines = [[ax.plot([], [], '-', lw=2, color='#333')[0] for _ in BODY] for ax in axes]
    balls = [plt.Circle((0, 0), 0, color='#e8711a', alpha=0.8) for _ in axes]
    for ax, b in zip(axes, balls):
        ax.add_patch(b)
    label = fig.suptitle('')

    def draw(k):
        phase = 0 if k < ic else 1 if k < il else 2 if k <= rel else 3
        name, col = PHASES[phase]
        for P, pb, ls, b, v in zip(proj, pball, lines, balls, views):
            for ln, (a, bb) in zip(ls, BODY):
                ln.set_data([P[a][k, 0], P[bb][k, 0]], [P[a][k, 1], P[bb][k, 1]])
                ln.set_color('#d62728' if a.startswith('RIGHT') and bb.startswith('RIGHT') and 'ELBOW' in a + bb else '#333')
            b.center = pb[k]
            rad = v.project(ball[k] + np.array([0, 0, BALL_R]))[1] - pb[k, 1]
            b.set_radius(abs(rad) if np.isfinite(rad) else 0)
        ev = ' | liberacion' if k == rel else ' | inicio concentrico' if k == ic else ' | inicio de lanzamiento' if k == il else ''
        label.set_text(f"{m['participant_id']} {m['trial_id']} ({m['session']}, {fps} fps)  t={t[k] - t[rel]:+.2f} s  fase: {name}{ev}")
        label.set_color(col)

    anim = FuncAnimation(fig, draw, frames=list(frames))
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{m['participant_id']}_{m['trial_id']}_{m['session'][:4]}.gif"
    anim.save(out, writer=PillowWriter(fps=15))
    plt.close(fig)
    return out


if __name__ == '__main__':
    rows = list(csv.DictReader((ROOT / 'docs/spl/chequeos_por_tiro.csv').open()))
    want = list(zip(sys.argv[1::2], sys.argv[2::2])) or \
        [(p, next(r['trial'] for r in rows if r['participant'] == p and r['session'] == '2025-12-18'))
         for p in ['P0001', 'P0002', 'P0003', 'P0004', 'P0005']]
    for p, tr in want:
        f = next(f for f in trial_files() if f.stem == f'BB_FT_{p}_{tr}' and '2025' in str(f))
        row = next(r for r in rows if r['participant'] == p and r['trial'] == tr and r['session'] == '2025-12-18')
        print(animate(f, row))
