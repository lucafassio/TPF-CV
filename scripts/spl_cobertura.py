"""Coverage of the corrections catalog v1 on SPL Open Data.

Marks events in 3D, projects each trial to virtual profile and back cameras and
computes every catalog check as a 2D number. Writes per-trial values and summaries
to docs/spl/. Data: clone SPL-Open-Data into data/ (see docs/spl/README.md).
"""
import csv
import json
import sys
import numpy as np
from spl_common import (ROOT, HOOP_X, HOOP_Z, BALL_R, trial_files, load, mirror, mid, hand,
                        cameras, angle, signed)

OUT = ROOT / 'docs/spl'
FOLLOW = 0.2  # s, follow-through margin (Fases del tiro)
G = 32.17  # ft/s^2
CHECKS = ['a1', 'a2', 'b', 'c1', 'c2', 'c2_il', 'e1', 'e2', 'n', 'n_max', 'f', 'g', 'i', 'i_aro', 'h', 'j', 'k', 'l']


def smooth(x, w=3):
    return np.convolve(np.pad(x, w // 2, mode='edge'), np.ones(w) / w, 'valid')


def rise_start(x, lo, hi, frac=0.1):
    """Start of the last rise of x in [lo, hi]: walk back from its fastest rise while the
    speed stays above frac of it. A flat hold before the rise does not count as rising."""
    v = np.gradient(smooth(x, 5))
    i = lo + int(np.nanargmax(v[lo:hi + 1]))
    thr = frac * v[i]
    while i > lo and (np.isnan(v[i - 1]) or v[i - 1] >= thr):
        i -= 1
    return i


def release(t, ball, kp):
    """Release from the ball/hand distance in 3D: palm (both sessions) and middle fingertip."""
    dR = np.linalg.norm(ball - hand(kp, 'RIGHT'), axis=1)
    dL = np.linalg.norm(ball - hand(kp, 'LEFT'), axis=1)
    dm = np.fmin(dR, dL)
    head = np.nanmax(kp['NOSE'][:, 2])
    up = np.where((dm > 1.5) & (ball[:, 2] > head))[0]
    if not len(up):
        return None
    tf = int(up[0])
    left = bool(dL[tf] < dR[tf])  # last hand on the ball shoots
    side = 'LEFT' if left else 'RIGHT'
    d = dL if left else dR
    # Palm: last frame before flight within 0.2 ft of the local holding distance.
    lo = max(tf - int(0.5 / np.diff(t).mean()), 0)
    rel_palm = lo + int(np.where(d[lo:tf] <= np.nanmin(d[lo:tf]) + 0.2)[0][-1])
    tip = f'{side}_THIRD_FINGER_DISTAL'
    rel_tip = None
    if not np.isnan(kp[tip][lo:tf]).all():
        ok = np.where(np.linalg.norm(ball - kp[tip], axis=1)[lo:tf] <= BALL_R + 0.15)[0]
        rel_tip = lo + int(ok[-1]) if len(ok) else None
    return dict(tf=tf, rel_palm=rel_palm, rel_tip=rel_tip, left=left, dm=dm)


def phases(t, ball, kp, ev):
    """Concentric start (lowest ball, hand as backup) and launch start (elbow opens)."""
    rel, dm = ev['rel'], ev['dm']
    # Holding segment: ball within 1 ft of a hand, gaps of up to 3 missing frames.
    start, gap = rel, 0
    for i in range(rel, -1, -1):
        if np.isnan(dm[i]):
            gap += 1
            if gap > 3:
                break
            continue
        if dm[i] > 1.0:
            break
        gap, start = 0, i
    bz = ball[:, 2]
    ic_ball = rise_start(bz, start, rel) if np.isfinite(bz[start:rel + 1]).mean() > 0.8 else None
    ic_hand = rise_start(kp['RIGHT_WRIST'][:, 2], start, rel)
    ic = ic_ball if ic_ball is not None else ic_hand
    el = angle(kp['RIGHT_SHOULDER'] - kp['RIGHT_ELBOW'], kp['RIGHT_WRIST'] - kp['RIGHT_ELBOW'])
    il = rise_start(el, ic, rel)
    knee = angle(kp['RIGHT_HIP'] - kp['RIGHT_KNEE'], kp['RIGHT_ANKLE'] - kp['RIGHT_KNEE'])
    knee_min = start + int(np.nanargmin(knee[start:rel + 1]))
    return dict(start=start, ic=ic, ic_ball=ic_ball, ic_hand=ic_hand, il=il, knee_min=knee_min,
                ball_ok=float(np.isfinite(bz[start:rel + 1]).mean()))


def onset(x, ic, rel, frac=0.2):
    v = np.gradient(smooth(x))
    seg = v[ic:rel + 1]
    if not np.isfinite(seg).any() or np.nanmax(seg) <= 0:
        return None
    return ic + int(np.where(seg >= frac * np.nanmax(seg))[0][0])


def checks(m, t, ball, kp, ev, dist):
    """One 2D number per catalog check. Shooting hand is RIGHT after mirroring."""
    s = 1 if np.nanmedian(kp['LEFT_HIP'][:, 0]) > 0 else -1
    prof, back = cameras(kp, s, dist)
    P = {n: prof.project(v) for n, v in kp.items()}
    B = {n: back.project(v) for n, v in kp.items()}
    pb, bb = prof.project(ball), back.project(ball)
    ic, il, rel = ev['ic'], ev['il'], ev['rel']
    fps = 1 / np.diff(t).mean()
    ms = 1000 / fps
    fol = min(rel + int(round(FOLLOW * fps)), len(t) - 1)
    out = {}

    def axis(V):
        return mid(V, 'LEFT_SHOULDER', 'RIGHT_SHOULDER') - mid(V, 'LEFT_HIP', 'RIGHT_HIP')

    # Back view: outward (shooter's right) is +u; both angles positive outward.
    out['a1'] = signed(-axis(B)[ic], (B['RIGHT_ELBOW'] - B['RIGHT_SHOULDER'])[ic])
    # Visible fraction of the upper arm in the back view (short when it points at the camera).
    up3 = np.linalg.norm(kp['RIGHT_ELBOW'][ic] - kp['RIGHT_SHOULDER'][ic])
    out['a1_visible'] = np.linalg.norm(B['RIGHT_ELBOW'][ic] - B['RIGHT_SHOULDER'][ic]) / (back.project(
        kp['RIGHT_SHOULDER'][ic] + np.array([0, 0, up3]))[1] - B['RIGHT_SHOULDER'][ic, 1])
    out['a2'] = -signed(axis(B)[il], (B['RIGHT_WRIST'] - B['RIGHT_ELBOW'])[il])
    out['b'] = angle(axis(P)[il], (P['RIGHT_ELBOW'] - P['RIGHT_SHOULDER'])[il])
    w = slice(ic, rel + 1)
    sh, hp, an = mid(P, 'LEFT_SHOULDER', 'RIGHT_SHOULDER'), mid(P, 'LEFT_HIP', 'RIGHT_HIP'), mid(P, 'LEFT_ANKLE', 'RIGHT_ANKLE')
    # Profile view: forward is +u, so clockwise from vertical leans forward.
    c1 = -signed(np.array([0, 1.0]), (sh - an)[w])
    c2 = -signed((hp - an)[w], (sh - hp)[w])
    out['c1'] = c1[np.nanargmax(np.abs(c1))]
    out['c2'] = c2[np.nanargmax(np.abs(c2))]
    out['c2_il'] = c2[il - ic]
    knee = angle(P['RIGHT_HIP'] - P['RIGHT_KNEE'], P['RIGHT_ANKLE'] - P['RIGHT_KNEE'])
    trunk = angle(sh - hp, mid(P, 'LEFT_KNEE', 'RIGHT_KNEE') - hp)
    arm = 180 - angle(axis(P), P['RIGHT_ELBOW'] - P['RIGHT_SHOULDER'])  # elevation
    ons = [onset(x, ic, rel) for x in (knee, trunk, arm)]
    out['e1'] = (max(ons) - min(ons)) * ms if None not in ons else np.nan
    out['e1_first'] = 'rodilla tronco brazo'.split()[int(np.argmin(ons))] if None not in ons else ''
    # Maximum extension after the deepest knee bend, up to the end of the follow-through.
    kmin = ic + int(np.nanargmin(knee[ic:rel + 1]))
    out['e2'] = (kmin + int(np.nanargmax(knee[kmin:fol + 1])) - il) * ms
    narm = angle(axis(P), P['RIGHT_WRIST'] - P['RIGHT_SHOULDER'])
    out['n'], out['n_max'] = narm[rel], np.nanmax(narm[rel:fol + 1])
    # Dorsal angle: 180 minus wrist extension (hand rotated back from the forearm).
    dors = 180 - signed(P['RIGHT_WRIST'] - P['RIGHT_ELBOW'], hand(P) - P['RIGHT_WRIST'])
    vd = np.gradient(smooth(dors))
    pk = il + int(np.nanargmax(vd[il:fol + 1]))
    lat = pk
    while lat > ic and vd[lat - 1] >= 0.2 * vd[pk]:
        lat -= 1
    out['f'] = np.nanstd(dors[ic:lat]) if lat - ic > 2 else np.nan
    out['f_level'] = np.nanmedian(dors[ic:lat]) if lat - ic > 2 else np.nan
    out['latigazo_ms'] = (lat - rel) * ms
    out['g'] = np.nanmin(knee[max(ic - int(0.5 * fps), 0):rel + 1])
    # Ball after release, back view: inclination from vertical, + to the right.
    fl = np.arange(rel + 1, len(t))
    fl = fl[np.isfinite(ball[fl, 2]) & (ball[fl, 0] * s < HOOP_X - 1)]
    asc = fl[np.r_[True, np.diff(ball[fl, 2]) > 0]][:int(0.3 * fps)]
    out['i_n'] = len(asc)
    if len(asc) >= 3:
        out['i'] = np.degrees(np.arctan(np.polyfit(bb[asc, 1], bb[asc, 0], 1)[0]))
    else:
        out['i'] = np.nan
    # Hoop variant: ball lateral position in the back image where it crosses the hoop depth.
    x = ball[:, 0] * s
    cross = np.where((x[:-1] < HOOP_X) & (x[1:] >= HOOP_X))[0]
    out['i_aro'] = np.nan
    if len(cross):
        k = cross[0]
        a = (HOOP_X - x[k]) / (x[k + 1] - x[k])
        bx = ball[k] + a * (ball[k + 1] - ball[k])
        hu = back.project(np.array([s * HOOP_X, 0, HOOP_Z]))
        rim = back.project(np.array([s * HOOP_X, -s * 0.75, HOOP_Z]))[0] - hu[0]
        out['i_aro'] = (back.project(bx)[0] - hu[0]) / rim  # in rim radii, |x| < 1 - r/R inside
    # Arc: parabola fitted to the ascending/descending flight in the profile image.
    fly = fl[:int(1.2 * fps)]
    out['h_n'] = len(fly)
    out['h'] = out['h3d'] = out['launch'] = np.nan
    if len(fly) >= 5:
        tt = t[fly] - t[rel]
        c = np.polyfit(tt, ball[fly, 2], 2)
        if c[0] < 0:
            out['h3d'] = c[2] - c[1] ** 2 / (4 * c[0])
        vz = np.polyfit(tt[:5], ball[fly[:5], 2], 1)[0]
        vx = np.polyfit(tt[:5], ball[fly[:5], 0] * s, 1)[0]
        out['launch'] = np.degrees(np.arctan2(vz, vx))
        cv = np.polyfit(tt, pb[fly, 1], 2)
        stat = (P['NOSE'][ic, 1] - an[ic, 1])
        if cv[0] < 0 and stat > 0:
            apex = cv[2] - cv[1] ** 2 / (4 * cv[0])
            out['h'] = (apex - pb[rel, 1]) / stat  # apex above release, in nose-ankle lengths
    # Conditional hand checks (fingers only in the 60 fps session).
    tip = 'RIGHT_THIRD_FINGER_DISTAL'
    if np.isfinite(kp[tip][il]).all() and np.isfinite(ball[il]).all():
        r_img = back.project(ball[il] + np.array([0, -s * BALL_R, 0]))[0] - bb[il, 0]
        out['j'] = (B[tip][il, 0] - bb[il, 0]) / r_img
        gv = B['LEFT_THIRD_FINGER_MCP'][il] - B['LEFT_WRIST'][il]
        out['k'] = angle(gv, np.array([0, 1.0]))
        out['l'] = angle(kp['RIGHT_SECOND_FINGER_DISTAL'][il] - kp['RIGHT_SECOND_FINGER_MCP'][il],
                         kp['RIGHT_FIFTH_FINGER_DISTAL'][il] - kp['RIGHT_FIFTH_FINGER_MCP'][il])
    else:
        out['j'] = out['k'] = out['l'] = np.nan
    return out


def run(dists=(15.0, 10.0, 25.0, None)):
    trials = []
    for f in trial_files():
        m, t, ball, kp = load(f)
        ev = release(t, ball, kp)
        if ev is not None and ev['left']:
            kp, ball = mirror(kp, ball)
        trials.append((m, t, ball, kp, ev))
    # Without fingers (30 fps session) the palm release is shifted by the fingertip lag
    # measured where both exist.
    lag = np.median([(t[ev['rel_tip']] - t[ev['rel_palm']]) for m, t, _, _, ev in trials
                     if ev and ev['rel_tip'] is not None])
    rows = []
    for m, t, ball, kp, ev in trials:
        row = dict(session=m['session'], participant=m['participant_id'], trial=m['trial_id'],
                   fps=m['sampling_rate'], landing_x=m['landing_x'], landing_y=m['landing_y'],
                   entry_angle=m['entry_angle'])
        if ev is None:
            rows.append({**row, 'fallo': 'sin vuelo detectado'})
            continue
        ms = 1000 * np.diff(t).mean()
        ev['rel'] = ev['rel_tip'] if ev['rel_tip'] is not None else ev['rel_palm'] + int(round(lag * 1000 / ms))
        ev.update(phases(t, ball, kp, ev))
        row.update(rel=ev['rel'], ic=ev['ic'], il=ev['il'], zurdo=ev['left'], ball_ok=ev['ball_ok'],
                   rel_por_dedo=ev['rel_tip'] is not None, ic_sin_pelota=ev['ic_ball'] is None,
                   ic_mano_vs_pelota_ms=(ev['ic_hand'] - ev['ic_ball']) * ms if ev['ic_ball'] is not None else np.nan,
                   rel_dedo_vs_palma_ms=(ev['rel_tip'] - ev['rel_palm']) * ms if ev['rel_tip'] is not None else np.nan,
                   conc_ms=(ev['il'] - ev['ic']) * ms, lanz_ms=(ev['rel'] - ev['il']) * ms,
                   rodilla_min_vs_ic_ms=(ev['knee_min'] - ev['ic']) * ms)
        for dist in dists:
            tag = '' if dist == dists[0] else f'@{"orto" if dist is None else int(dist)}'
            c = checks(m, t, ball, kp, ev, dist)
            if tag:
                c = {k + tag: v for k, v in c.items() if k in CHECKS}
            row.update(c)
        rows.append(row)
    return rows


def summarize(rows):
    ok = [r for r in rows if 'rel' in r]
    groups = sorted({(r['session'], r['participant']) for r in ok})
    summ = {}
    for c in CHECKS + ['a1_visible', 'f_level', 'latigazo_ms', 'h3d', 'launch', 'conc_ms', 'lanz_ms',
                       'ic_mano_vs_pelota_ms', 'rel_dedo_vs_palma_ms', 'rodilla_min_vs_ic_ms']:
        x = np.array([r.get(c, np.nan) for r in ok], float)
        v = x[np.isfinite(x)]
        if not len(v):
            summ[c] = {'n': 0}
            continue
        per = {}
        for g in groups:
            xg = np.array([r.get(c, np.nan) for r in ok if (r['session'], r['participant']) == g], float)
            xg = xg[np.isfinite(xg)]
            if len(xg):
                per[f'{g[1]} {g[0][:4]}'] = [len(xg), *np.round(np.percentile(xg, [25, 50, 75]), 2).tolist()]
        meds = [p[2] for p in per.values()]
        within = np.median([(p[3] - p[1]) for p in per.values()]) if per else np.nan
        s = {'n': int(len(v)), 'p5': np.percentile(v, 5), 'p25': np.percentile(v, 25), 'p50': np.median(v),
             'p75': np.percentile(v, 75), 'p95': np.percentile(v, 95),
             'rango_medianas_tiradores': float(max(meds) - min(meds)), 'iqr_intra_mediana': float(within),
             'por_tirador': per}
        # Sensitivity: median |difference| against the 15 ft camera.
        for tag in ['@10', '@25', '@orto']:
            y = np.array([r.get(c + tag, np.nan) for r in ok], float)
            dd = np.abs(y - x)[np.isfinite(y - x)]
            if len(dd):
                s['dif_mediana' + tag] = float(np.median(dd))
        summ[c] = {k: (round(float(v), 2) if isinstance(v, (float, np.floating)) else v) for k, v in s.items()}
    # Measurement sanity: does the back-view inclination follow the lateral landing?
    def corr(a, b):
        x = np.array([[r.get(a, np.nan), r.get(b, np.nan)] for r in ok], float)
        x = x[np.isfinite(x).all(1)]
        if len(x) < 10:
            return None
        rk = lambda v: np.argsort(np.argsort(v))
        return {'n': len(x), 'spearman': round(float(np.corrcoef(rk(x[:, 0]), rk(x[:, 1]))[0, 1]), 2)}
    summ['_validacion'] = {'i_vs_landing_x': corr('i', 'landing_x'), 'i_aro_vs_landing_x': corr('i_aro', 'landing_x'),
                           'h3d_vs_entry_angle': corr('h3d', 'entry_angle'), 'h_vs_entry_angle': corr('h', 'entry_angle'),
                           'launch_vs_entry_angle': corr('launch', 'entry_angle')}
    summ['_ensayos'] = {'total': len(rows), 'con_eventos': len(ok),
                        'fallos': [f"{r['participant']} {r['trial']} {r['session']}: {r['fallo']}" for r in rows if 'fallo' in r]}
    return summ


if __name__ == '__main__':
    rows = run()
    OUT.mkdir(exist_ok=True)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with (OUT / 'chequeos_por_tiro.csv').open('w', newline='') as fh:
        wr = csv.DictWriter(fh, keys)
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (round(v, 3) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})
    summ = summarize(rows)
    (OUT / 'resumen.json').write_text(json.dumps(summ, indent=1, default=float))
    json.dump({k: v for k, v in summ.items() if not k.startswith('_')} | {'_validacion': summ['_validacion']},
              sys.stdout, indent=1, default=float)
