"""Fit MotionBERT Lite's output layer on SPL, holding out one shooter at a time."""
import argparse
import json
import os
from pathlib import Path

import numpy as np
import torch

from comparar_lifting_spl import (
    COCO_JOINTS, H36M_JOINTS, LAB, SPL_EXAMPLES, centered, evaluate, gesture,
    load_models, load_trial_record, motionbert_input, resample, selected_trials,
    summarize, write_csv,
)

ORIGINAL = 'MotionBERT Lite'
ADJUSTED = 'MotionBERT SPL'
REQUIRED = [0, 1, 2, *COCO_JOINTS]
TRAIN_STEPS = 60
REGULARIZATION = 0.5


def fold_indices(participants, fold):
    people = np.asarray(participants)
    train = np.isin(people, fold['train'])
    test = people == fold['test']
    if not train.any() or not test.any() or (train == test).any():
        raise ValueError(f'Partición SPL inválida: {fold}')
    return np.flatnonzero(train), np.flatnonzero(test)


def model_input(record, crop_scale, frames):
    times, points = record['times'], record['noisy']
    release = times[int(record['rel'])]
    start = min(int(record['ic']), int(record['il']), int(record['rel']))
    onset_frames = int(np.ceil((release - times[start]) * 50 - 1e-6))
    before = max(frames - 16, onset_frames)
    window = release + np.arange(-before, 16) / 50
    window = window[(times[0] <= window) & (window <= times[-1])]
    sampled = resample(points, times, window)
    if not np.isfinite(sampled[:, REQUIRED]).all():
        raise ValueError('Falta una articulación necesaria para inferencia')
    nearest = np.abs(times[:, None] - window).argmin(axis=0)
    confidence = np.where(np.isfinite(points[nearest]).all(axis=-1), 1., 0.25)
    return window, crop_scale(motionbert_input(sampled, confidence), [1, 1])


@torch.inference_mode()
def feature_batches(trials, variants, model, crop_scale, frames, device, out):
    """Persist encodings without labels. A fold never changes the frozen encoder."""
    cache = out / f'features-{frames}-v1'
    cache.mkdir(parents=True, exist_ok=True)
    for index, trial in enumerate(trials, 1):
        for view in ('perfil', 'atras'):
            for variant in range(variants):
                record = load_trial_record(trial, view, variant)
                window, inputs = model_input(record, crop_scale, frames)
                name = '_'.join(record[key] for key in ('participant', 'session', 'trial', 'view'))
                release = record['times'][int(record['rel'])]
                extension = '-extendido' if release - window[0] > (frames - 16) / 50 + 1e-6 else ''
                path = cache / f'{name}_{variant:02d}{extension}.npy'
                if path.exists():
                    encoded = np.load(path, allow_pickle=False)
                else:
                    tensor = torch.from_numpy(inputs[None]).to(device)
                    encoded = model.get_representation(tensor)[0, :, H36M_JOINTS].cpu().numpy()
                    encoded = centered(encoded).astype(np.float16)
                    temp = path.with_name(f'.{path.stem}-{os.getpid()}.tmp.npy')
                    np.save(temp, encoded, allow_pickle=False)
                    temp.replace(path)
                yield record, variant, window, encoded
        if index == 1 or index % 20 == 0 or index == len(trials):
            print(f'Representaciones y estadísticas: {index}/{len(trials)} tiros', flush=True)


class Statistics:
    """Sufficient statistics for fitting one shared linear layer."""
    def __init__(self, width, device):
        self.gram = torch.zeros((width, width), dtype=torch.float32, device=device)
        self.cross = torch.zeros((width, 3), dtype=torch.float32, device=device)
        self.target_energy = 0.0
        self.count = 0

    def add(self, x, y):
        self.gram.addmm_(x.T, x)
        self.cross.addmm_(x.T, y)
        self.target_energy += float(y.square().sum())
        self.count += len(x)

    def merge(self, other):
        self.gram += other.gram
        self.cross += other.cross
        self.target_energy += other.target_energy
        self.count += other.count

    def rmse(self, weights):
        sse = self.target_energy - 2 * torch.sum(weights * self.cross)
        sse += torch.sum(weights * (self.gram @ weights))
        return float((sse / self.count).clamp_min(0).sqrt())


def training_arrays(record, window, encoded, device):
    keep = gesture(record)
    times = record['times'][keep]
    # Interpolate features back to the original frame grid, where truth is observed.
    x = resample(encoded, window, times)
    y = centered(record['truth'][keep])
    valid = np.isfinite(y).all(axis=-1)
    return torch.from_numpy(x[valid]).to(device), torch.from_numpy(y[valid]).to(device)


def fit(stats, initial):
    # Fit only the head, with a ridge penalty toward the scaled original weights.
    # Accelerated gradient uses a bound on the curvature and a fixed step count.
    ridge = float(stats.gram.diag().mean()) * REGULARIZATION
    matrix = stats.gram + ridge * torch.eye(len(initial), device=initial.device)
    target = stats.cross + ridge * initial
    bound = float(torch.linalg.matrix_norm(matrix, ord=float('inf')))
    weights = initial.clone()
    momentum = weights
    history = [stats.rmse(initial)]
    for step in range(1, TRAIN_STEPS + 1):
        update = momentum + (target - matrix @ momentum) / bound
        momentum = update + ((step - 1) / (step + 2)) * (update - weights)
        weights = update
        history.append(stats.rmse(weights))
    return weights, history


def run(args):
    trials = list(selected_trials(args.per_group))
    folds = json.loads((SPL_EXAMPLES / 'folds.json').read_text(encoding='utf-8'))
    people = [trial['participant'] for trial in trials]
    splits = [fold_indices(people, fold) for fold in folds]
    args.out.mkdir(parents=True, exist_ok=True)
    models, crop_scale = load_models(LAB, names=(ORIGINAL,))
    device = torch.device(args.device)
    model = models[ORIGINAL].to(device)
    original = model.head.weight.detach().T.contiguous()
    width = len(original)
    train_stats = {name: Statistics(width, device) for name in set(people)}
    clean_stats = {name: Statistics(width, device) for name in set(people)}

    for record, variant, window, encoded in feature_batches(
            trials, args.variants, model, crop_scale, args.frames, device, args.out):
        person = record['participant']
        x, y = training_arrays(record, window, encoded, device)
        stats = clean_stats[person] if variant == 0 else train_stats[person]
        stats.add(x, y)
    for person in clean_stats:
        train_stats[person].merge(clean_stats[person])

    checkpoints = {}
    curves = []
    for (train, test), fold in zip(splits, folds):
        shooter = fold['test']
        stats = Statistics(width, device)
        nominal = Statistics(width, device)
        for person in sorted({people[index] for index in train}):
            stats.merge(train_stats[person])
            nominal.merge(clean_stats[person])
        scale = float((original * nominal.cross).sum() /
                      (original * (nominal.gram @ original)).sum())
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError(f'Escala inválida para {shooter}')
        fitted, history = fit(stats, original * scale)
        checkpoints[shooter] = (original * scale, fitted)
        torch.save({'weight': fitted.T.cpu().contiguous(), 'bias': torch.zeros(3)},
                   args.out / f'head-sin-{shooter}.pt')
        curves.extend(dict(held_out=shooter, step=step, train_rmse_cm=rmse)
                      for step, rmse in enumerate(history))
        print(f'{shooter}: {len(train)} tiros de entrenamiento, {len(test)} de prueba; '
              f'RMSE de entrenamiento {history[0]:.2f} a {history[-1]:.2f} cm', flush=True)

    checks, positions = [], []
    # Every nominal example is evaluated exactly once by the head that never saw its shooter.
    for record, _, window, encoded in feature_batches(
            trials, 1, model, crop_scale, args.frames, device, args.out):
        raw_weights, tuned_weights = checkpoints[record['participant']]
        x = torch.from_numpy(encoded.astype(np.float32)).to(device)
        poses = {
            name: resample((x @ weights).cpu().numpy(), window, record['times'])
            for name, weights in ((ORIGINAL, raw_weights), (ADJUSTED, tuned_weights))
        }
        record['noisy'] = record['noisy'][:, COCO_JOINTS]
        record['poses'] = poses
        record['durations'] = {name: float('nan') for name in poses}
        scale = {(name, record['participant']): 1 for name in poses}
        errors, measures, _ = evaluate([record], scale)
        checks.extend(errors)
        for row in measures:
            del row['seconds']
        positions.extend(measures)

    write_csv(args.out / 'curvas.csv', curves)
    write_csv(args.out / 'chequeos.csv', checks)
    write_csv(args.out / 'poses.csv', positions)
    summary = summarize(checks, positions, (ORIGINAL, ADJUSTED))
    payload = {'trials': len(trials), 'variants_train': args.variants,
               'frames_at_50hz': args.frames, 'split': folds, 'results': summary}
    (args.out / 'resumen.json').write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    print(json.dumps(payload, indent=2, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=LAB / 'ajuste-spl')
    parser.add_argument('--per-group', type=int, default=1000)
    parser.add_argument('--variants', type=int, choices=(1, 2, 3), default=2)
    parser.add_argument('--frames', type=int, default=81)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--device', choices=('cpu', 'cuda'),
                        default='cuda' if torch.cuda.is_available() else 'cpu')
    args = parser.parse_args()
    if not 21 <= args.frames <= 243 or args.per_group < 1:
        parser.error('Indicar entre 21 y 243 cuadros y al menos un tiro por grupo')
    torch.set_num_threads(args.threads)
    run(args)


if __name__ == '__main__':
    main()
