"""Train a temporal network to reconstruct and stabilize 2D SPL skeletons."""

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset

from interpolar_esqueleto import CONTEXT, JOINTS, LENGTHS, WRIST, SkeletonNetwork, features, hide_gap
from spl_cobertura import release
from spl_common import ROOT, SPL, load, mid, mirror
from spl_monocular import add_noise, pilot_noise
from spl_wholebody import project

SESSION = '2025-12-18'  # 60 fps; nine frames represent the same time for every shot.
DEFAULT_OUTPUT = ROOT / 'data' / 'interpolacion'
VIEWS = ('perfil', 'atras')
MODES = {'cuerpo': JOINTS, 'muneca': (WRIST,)}
WINDOW_BEFORE_S = 1.6
WINDOW_AFTER_S = 0.4


@dataclass
class Shot:
    participant: str
    trial: str
    times: np.ndarray
    release: int
    clean: dict
    noisy: dict


def load_shots(source, repeats, participants, seed):
    """Use the original SPL release and the same camera/noise model as SPL monocular."""
    fractions = pilot_noise()
    for path in sorted(source.glob(f'{SESSION}/*/*.json')):
        if path.parent.name not in participants:
            continue
        meta, times, ball, points = load(path)
        event = release(times, ball, points)
        if event is None:
            continue
        frame = event['rel_tip'] if event['rel_tip'] is not None else event['rel_palm']
        window = slice(np.searchsorted(times, times[frame] - WINDOW_BEFORE_S),
                       np.searchsorted(times, times[frame] + WINDOW_AFTER_S, side='right'))
        if window.stop - window.start < 2 * CONTEXT + max(LENGTHS):
            continue
        if event['left']:
            points, _ = mirror(points, ball)
        sign = 1 if np.nanmedian(mid(points, 'LEFT_ANKLE', 'RIGHT_ANKLE')[:, 0]) > 0 else -1
        rng = np.random.default_rng(np.random.SeedSequence([seed, *path.stem.encode()]))
        for repeat in range(repeats):
            camera = {} if repeat == 0 else {'orbit': rng.uniform(-5, 5), 'dist': rng.uniform(10, 25),
                                             'height': rng.uniform(2, 6)}
            clean = {view: points[window].astype(np.float32)
                     for view, points in project(points, sign, **camera).items()}
            noisy = {view: add_noise(values, fractions[view], rng).astype(np.float32)
                     for view, values in clean.items()}
            yield Shot(meta['participant_id'], path.stem, times[window], frame - window.start, clean, noisy)


class TrainingWindows(Dataset):
    def __init__(self, shots, rng, base_filter):
        self.examples = [(shot, view) for shot in shots for view in VIEWS]
        self.frames = max(len(shot.times) for shot in shots)
        self.rng = rng
        self.base_filter = base_filter

    def __len__(self):
        return len(self.examples)

    def __getitem__(self, index):
        shot, view = self.examples[index]
        noisy, clean = shot.noisy[view], shot.clean[view][:, JOINTS]
        length = int(self.rng.choice((0, *LENGTHS)))
        if length:
            joints = MODES[self.rng.choice(tuple(MODES))]
            start = int(self.rng.integers(CONTEXT, len(noisy) - CONTEXT - length + 1))
            noisy, hidden = hide_gap(noisy, start, length, joints)
        else:
            hidden = np.zeros(noisy.shape[:2], dtype=bool)

        inputs, valid, center, scale = features(noisy, shot.times, self.base_filter)
        valid &= np.isfinite(clean).all(axis=-1)
        target = np.where(valid[..., None], (clean - center) / scale, 0).astype(np.float32)
        weights = np.where(valid, np.where(hidden[:, JOINTS], 4, 1), 0).astype(np.float32)
        pad = self.frames - len(noisy)
        return (np.pad(inputs, ((0, 0), (0, pad))), np.pad(target, ((0, pad), (0, 0), (0, 0))),
                np.pad(weights, ((0, pad), (0, 0))))


def run_epoch(model, dataset, batch_size, device, optimizer=None):
    model.train(optimizer is not None)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=optimizer is not None)
    totals = np.zeros(4)
    with torch.set_grad_enabled(optimizer is not None):
        for inputs, target, weights in loader:
            inputs, target, weights = (tensor.to(device) for tensor in (inputs, target, weights))
            errors = (model(inputs) - target).square().sum(dim=-1)
            loss = (errors * weights).sum() / weights.sum()
            if optimizer is not None:
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            hidden, observed = weights == 4, weights == 1
            totals += [errors[hidden].sum().item(), hidden.sum().item(),
                       errors[observed].sum().item(), observed.sum().item()]
    return 100 * np.sqrt(totals[0] / totals[1]), 100 * np.sqrt(totals[2] / totals[3])


def split_participants(source, validation, test):
    participants = {path.parent.name for path in source.glob(f'{SESSION}/*/*.json')}
    train = participants - {validation, test}
    if validation == test or not {validation, test} <= participants or not train:
        raise ValueError('Se necesitan tiradores distintos para entrenamiento, validación y prueba')
    return {'entrena': sorted(train), 'valida': validation, 'prueba': test}


def train(args):
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    split = split_participants(args.spl, args.validation, args.test)
    training = list(load_shots(args.spl, args.repeats, split['entrena'], args.seed))
    validation = list(load_shots(args.spl, 1, [args.validation], args.seed))
    if not training or not validation:
        raise ValueError('Entrenamiento y validación requieren tiros con liberación y contexto')
    print(f'Proyecciones de tiros: {len(training)} entrenamiento, {len(validation)} validación', flush=True)
    model = SkeletonNetwork(args.base).to(args.device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    dataset = TrainingWindows(training, np.random.default_rng(args.seed), args.base)
    args.output.mkdir(parents=True, exist_ok=True)
    best = float('inf')
    columns = ['epoca', 'entrena_huecos', 'entrena_observados', 'valida_huecos', 'valida_observados']
    with (args.output / 'curvas.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        for epoch in range(1, args.epochs + 1):
            train_scores = run_epoch(model, dataset, args.batch, args.device, optimizer)
            fixed = TrainingWindows(validation, np.random.default_rng(args.seed + 1), args.base)
            scores = run_epoch(model, fixed, args.batch, args.device)
            writer.writerow([epoch, *train_scores, *scores])
            stream.flush()
            print(f'{epoch}/{args.epochs} validación RMSE %: huecos {scores[0]:.3f}, observados {scores[1]:.3f}', flush=True)
            criterion = scores[0] ** 2 + scores[1] ** 2
            if criterion < best:
                best = criterion
                checkpoint = args.output / 'pesos.pt'
                temporary = checkpoint.with_suffix('.tmp')
                torch.save({'modelo': model.state_dict(), 'epoca': epoch, 'seed': args.seed,
                            'repeats': args.repeats, 'split': split, 'base': args.base}, temporary)
                temporary.replace(checkpoint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spl', type=Path, default=SPL)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument('--validation', default='P0004')
    parser.add_argument('--test', default='P0005')
    parser.add_argument('--epochs', type=int, default=12)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--batch', type=int, default=32)
    parser.add_argument('--threads', type=int, default=4)
    parser.add_argument('--seed', type=int, default=24)
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--base', choices=['sg9', 'lineal'], default='sg9')
    args = parser.parse_args()
    if min(args.epochs, args.repeats, args.batch, args.threads) < 1:
        parser.error('épocas, repeticiones, tamaño de lote e hilos deben ser positivos')
    train(args)


if __name__ == '__main__':
    main()
