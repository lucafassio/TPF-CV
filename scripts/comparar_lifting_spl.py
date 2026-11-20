"""Compare two pretrained pose lifters on a matched sample of SPL free throws."""
import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from piloto_chequeos import CHECK_RULES, judge_check
from spl_common import ROOT, angle, signed

LAB = ROOT / 'data' / 'lifting'
SPL_EXAMPLES = ROOT / 'data' / 'spl_monocular'
MODELS = ('MotionBERT Lite', 'VideoPose3D COCO')
COCO_JOINTS = [12, 14, 16, 11, 13, 15, 5, 7, 9, 6, 8, 10]
H36M_JOINTS = [1, 2, 3, 4, 5, 6, 11, 12, 13, 14, 15, 16]
COCO_FLIP = [0, 2, 1, 4, 3, 6, 5, 8, 7, 10, 9, 12, 11, 14, 13, 16, 15]
H36M_FLIP = [0, 4, 5, 6, 1, 2, 3, 7, 8, 9, 10, 14, 15, 16, 11, 12, 13]
RULES = {rule['key']: rule for rule in CHECK_RULES}
VIEW_CHECKS = {
    'perfil': ('codo_armado', 'codo_estirado', 'pierde_fuerza'),
    'atras': ('antebrazo', 'codo_cuerpo'),
}
CHECKPOINTS = {
    MODELS[0]: ('motionbert-lite.bin', '9811155371db4ca5d20f31a36a232d41012e12e1333882888a564d741861148f'),
    MODELS[1]: ('videopose3d-coco.bin', 'd3219e005b50591f694da5cbaf6849f060d6b2cf895864a779f8a992ac63a232'),
}


def load_models(lab, names=MODELS):
    sys.path[:0] = [str(lab / 'MotionBERT'), str(lab / 'VideoPose3D')]
    from lib.model.DSTformer import DSTformer
    from lib.utils.utils_data import crop_scale
    models = {MODELS[0]: DSTformer()}
    if MODELS[1] in names:
        from common.model import TemporalModel

        models[MODELS[1]] = TemporalModel(17, 2, 17, [3, 3, 3, 3, 3])
    for name, model in models.items():
        filename, expected_digest = CHECKPOINTS[name]
        checkpoint = lab / 'modelos' / filename
        with checkpoint.open('rb') as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != expected_digest:
            raise ValueError(f'El SHA-256 de {filename} no coincide')
        state = torch.load(checkpoint, map_location='cpu', weights_only=True)['model_pos']
        model.load_state_dict({key.removeprefix('module.'): value for key, value in state.items()})
        model.eval()
    return models, crop_scale


def resample(values, before, after):
    """Interpolate finite observations in time, padding with the nearest valid value."""
    result = np.empty((len(after), *values.shape[1:]), dtype=np.float32)
    for joint in range(values.shape[1]):
        valid = np.isfinite(values[:, joint]).all(axis=-1)
        if not valid.any():
            result[:, joint] = np.nan
            continue
        for axis in range(values.shape[2]):
            result[:, joint, axis] = np.interp(after, before[valid], values[valid, joint, axis])
    return result


def motionbert_input(points, confidence):
    h36m = np.empty((len(points), 17, 3), dtype=np.float32)
    h36m[:, H36M_JOINTS, :2] = points[:, COCO_JOINTS]
    h36m[:, H36M_JOINTS, 2] = confidence[:, COCO_JOINTS]
    hips = points[:, [11, 12]].mean(axis=1)
    shoulders = points[:, [5, 6]].mean(axis=1)
    eyes = points[:, [1, 2]].mean(axis=1)
    neck = shoulders + 0.2 * (points[:, 0] - shoulders)
    h36m[:, 0, :2] = hips
    h36m[:, 7, :2] = (hips + neck) / 2
    h36m[:, 8, :2] = neck
    h36m[:, 9, :2] = points[:, 0]
    h36m[:, 10, :2] = eyes + 0.45 * (eyes - shoulders)
    h36m[:, [0, 7, 8, 10], 2] = 0.5
    h36m[:, 9, 2] = confidence[:, 0]
    return h36m


@torch.inference_mode()
def predict(model_name, model, points, confidence, crop_scale):
    if model_name == MODELS[0]:
        inputs = crop_scale(motionbert_input(points, confidence), [1, 1])
        order = H36M_FLIP
    else:
        inputs = points.copy()
        # SPL has no ears. Estimate their inputs with the corresponding eye and nose.
        inputs[:, [3, 4]] = points[:, [1, 2]] + 0.7 * (points[:, [1, 2]] - points[:, [0]])
        inputs *= 2 * 1.145  # virtual camera with focal=1145 px and width=1000 px
        radius = (model.receptive_field() - 1) // 2
        inputs = np.pad(inputs, ((radius, radius), (0, 0), (0, 0)), mode='edge')
        order = COCO_FLIP

    flipped = inputs[:, order].copy()
    flipped[..., 0] *= -1
    result, mirrored = model(torch.from_numpy(np.stack((inputs, flipped)))).numpy()
    mirrored[..., 0] *= -1
    result = (result + mirrored[:, H36M_FLIP]) / 2
    return result - result[:, :1]


def selected_trials(per_group):
    groups = defaultdict(list)
    with (ROOT / 'docs' / 'spl' / 'chequeos_por_tiro.csv').open(newline='', encoding='utf-8') as stream:
        for row in csv.DictReader(stream):
            if row['zurdo'] == 'False' and row['il'].isdigit() and row['rel'].isdigit():
                groups[row['session'], row['participant']].append(row)
    for group in sorted(groups):
        rows = sorted(groups[group], key=lambda row: row['trial'])
        indices = np.linspace(0, len(rows) - 1, min(per_group, len(rows)), dtype=int)
        yield from (rows[index] for index in indices)


def load_trial_record(trial, view, variant=0):
    session, participant, trial_id = (trial[key] for key in ('session', 'participant', 'trial'))
    filename = f'{session}_BB_FT_{participant}_{trial_id}_{view}_{variant:02d}.npz'
    path = SPL_EXAMPLES / participant / filename
    with np.load(path, allow_pickle=False) as sample:
        times = sample['time_s']
        noisy = sample['points_2d'][:, :17]
        truth = sample['pose_3d_camera_cm'][:, COCO_JOINTS]
    return dict(trial, view=view, times=times, noisy=noisy, truth=truth)


def collect(models, crop_scale, per_group):
    for trial in selected_trials(per_group):
        session, participant, trial_id = (trial[key] for key in ('session', 'participant', 'trial'))
        for view in ('perfil', 'atras'):
            record = load_trial_record(trial, view)
            times, noisy = record['times'], record['noisy']
            release = int(trial['rel'])
            # Both models see the same 50 Hz sequence and up to four seconds of context.
            window = times[release] + np.arange(-135, 66) / 50
            window = window[(window >= times[0]) & (window <= times[-1])]
            model_points = resample(noisy, times, window)
            necessary = [0, 1, 2, *COCO_JOINTS]
            if not np.isfinite(model_points[:, necessary]).all():
                raise ValueError(f'Falta una articulación necesaria en toda la secuencia: {participant} {session} {trial_id} {view}')
            closest = np.abs(times[:, None] - window).argmin(axis=0)
            confidence = np.where(np.isfinite(noisy[closest]).all(axis=-1), 1., 0.25)
            poses, durations = {}, {}
            for name, model in models.items():
                started = perf_counter()
                lifted = predict(name, model, model_points, confidence, crop_scale)
                durations[name] = perf_counter() - started
                poses[name] = resample(lifted[:, H36M_JOINTS], window, times)
            print(f'{participant} {session} {trial_id} {view}: '
                  + ' / '.join(f'{duration:.2f}s' for duration in durations.values()), flush=True)
            yield dict(record, noisy=noisy[:, COCO_JOINTS], poses=poses, durations=durations)


def centered(points):
    return points - points[:, [0, 3]].mean(axis=1, keepdims=True)


def gesture(record):
    times = record['times']
    release = int(record['rel'])
    start = min(int(record['ic']), int(record['il']), release)
    return (times >= times[start]) & (times <= times[release] + 0.2 + 1e-6)


def limb_angle(points, a, pivot, b):
    return angle(points[..., a, :] - points[..., pivot, :],
                 points[..., b, :] - points[..., pivot, :])


def window_frames(record):
    reference = record['truth']
    times = record['times']
    launch, release = int(record['il']), int(record['rel'])
    arm_window = np.flatnonzero((times >= times[release]) & (times <= times[release] + 0.2 + 1e-6))
    knee_window = np.flatnonzero((times >= times[release] - 1.2) & (times <= times[release]))
    knee_bottom = knee_window[np.nanargmin(limb_angle(reference[knee_window], 0, 1, 2))]
    return launch, arm_window, knee_bottom


def measure_flexion(points, frames):
    launch, arm_window, knee_bottom = frames
    elbow = limb_angle(points, 9, 10, 11)
    stretch = elbow[arm_window]
    return {
        'codo_armado': elbow[launch],
        'codo_estirado': np.nanmax(stretch) if np.isfinite(stretch).any() else np.nan,
        'pierde_fuerza': limb_angle(points[knee_bottom], 0, 1, 2),
    }


def measures(points, record, frames):
    if record['view'] == 'perfil':
        return measure_flexion(points, frames)

    launch = frames[0]
    plane = points[..., :2]
    shoulder = plane[:, [6, 9]].mean(axis=1)
    hip = plane[:, [0, 3]].mean(axis=1)
    axis = shoulder - hip
    start = int(record['ic'])
    return {
        'antebrazo': signed(axis[launch], (plane[:, 11] - plane[:, 10])[launch]),
        'codo_cuerpo': -signed(-axis[start], (plane[:, 10] - plane[:, 9])[start]),
    }


def scale_by_shooter(records):
    """Fit one positive scale per model and held-out shooter, using the other shooters."""
    statistics = defaultdict(lambda: np.zeros(2))
    for record in records:
        keep = gesture(record)
        gt = centered(record['truth'][keep])
        for name, pose in record['poses'].items():
            prediction = centered(pose[keep])
            valid = np.isfinite(gt).all(axis=-1)
            statistics[name, record['participant']] += [
                np.sum(gt[valid] * prediction[valid]), np.sum(prediction[valid] ** 2)
            ]
    return {
        (name, person): float(numerator / denominator)
        for name, person in statistics
        for numerator, denominator in [sum(
            (pair for (model, other), pair in statistics.items() if model == name and other != person),
            start=np.zeros(2)
        )]
    }


def evaluate(records, scales):
    checks, positions, examples = [], [], []
    for record in records:
        shooter = record['participant']
        identity = {key: record[key] for key in ('participant', 'session', 'trial', 'view')}
        gt = record['truth']
        keep = gesture(record)
        frames = window_frames(record)
        true_values = measures(gt, record, frames)
        predictions = {name: centered(value) * scales[name, shooter]
                       for name, value in record['poses'].items()}
        plot_frame = frames[0]
        examples.append((identity, plot_frame, centered(gt), predictions, record['noisy']))
        for name, pose in predictions.items():
            difference = (pose - centered(gt))[keep]
            valid = np.isfinite(difference).all(axis=-1)
            positions.append(dict(identity, method=name,
                                  position_cm=float(np.linalg.norm(difference[valid], axis=-1).mean()),
                                  depth_cm=float(np.abs(difference[..., 2][valid]).mean()),
                                  wrist_cm=float(np.nanmean(np.linalg.norm(difference[:, 11], axis=-1))),
                                  seconds=record['durations'][name]))
        for name, pose in {'2D actual': record['noisy'], **predictions}.items():
            for check, value in measures(pose, record, frames).items():
                truth = true_values[check]
                expected = judge_check(RULES[check], {check: truth})['state']
                observed = judge_check(RULES[check], {check: value})['state']
                checks.append(dict(identity, method=name, check=check,
                                   target_deg=float(truth), estimate_deg=float(value),
                                   error_deg=float(abs(value - truth)),
                                   expected=expected, observed=observed,
                                   flip=int(expected != observed) if 'NA' not in (expected, observed) else None))
    return checks, positions, examples


def summarize(checks, positions, models=MODELS):
    output = {}
    for view, view_checks in VIEW_CHECKS.items():
        output[view] = {'pose': {}, 'checks': {}}
        for model in models:
            rows = [row for row in positions if row['view'] == view and row['method'] == model]
            output[view]['pose'][model] = {
                key: round(float(np.mean([row[key] for row in rows])), 2)
                for key in ('position_cm', 'depth_cm', 'wrist_cm', 'seconds')
                if rows and key in rows[0]
            }
        for check in view_checks:
            methods = {}
            for model in ('2D actual', *models):
                rows = [row for row in checks if row['view'] == view and row['method'] == model
                        and row['check'] == check and row['flip'] is not None]
                methods[model] = dict(error_deg=round(float(np.mean([r['error_deg'] for r in rows])), 2) if rows else None,
                                      flips=sum(r['flip'] for r in rows), count=len(rows))
            output[view]['checks'][check] = methods
    return output


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=Path, default=LAB)
    parser.add_argument('--out', type=Path, default=LAB / 'comparacion')
    parser.add_argument('--per-group', type=int, default=4)
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args()
    if args.per_group < 1:
        parser.error('--per-group debe ser positivo')
    torch.set_num_threads(args.threads)
    models, crop_scale = load_models(args.lab)
    records = list(collect(models, crop_scale, args.per_group))
    scales = scale_by_shooter(records)
    if any(not np.isfinite(value) or value <= 0 for value in scales.values()):
        raise ValueError('La escala de al menos una partición no es válida')
    checks, positions, examples = evaluate(records, scales)
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / 'chequeos.csv', checks)
    write_csv(args.out / 'poses.csv', positions)
    summary = summarize(checks, positions)
    (args.out / 'resumen.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    for identity, frame, reference, predictions, noisy in examples:
        filename = '_'.join(identity.values())
        np.savez_compressed(
            args.out / f'{filename}.npz', frame=frame, reference=reference, noisy=noisy,
            motionbert=predictions[MODELS[0]], videopose3d=predictions[MODELS[1]]
        )
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
