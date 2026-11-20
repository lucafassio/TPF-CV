"""Evaluate profile flexion checks using only the simulated SPL back camera."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import torch

from ajustar_motionbert_spl import ADJUSTED, ORIGINAL, feature_batches
from comparar_lifting_spl import (
    COCO_JOINTS, LAB, RULES, judge_check, load_models, measure_flexion,
    resample, selected_trials, window_frames, write_csv,
)

BACK_2D = '2D desde atrás'
PROFILE_2D = '2D de perfil'
METHODS = (BACK_2D, ORIGINAL, ADJUSTED, PROFILE_2D)
FLEXION = ('codo_armado', 'codo_estirado', 'pierde_fuerza')
LABELS = ('Codo en el armado', 'Codo estirado', 'Flexión de rodilla')


def measure(trials, fit_dir):
    models, crop_scale = load_models(LAB, names=(ORIGINAL,))
    model = models[ORIGINAL]
    summary = json.loads((fit_dir / 'resumen.json').read_text(encoding='utf-8'))
    heads = {}
    for fold in summary['split']:
        name = fold['test']
        if name in fold['train']:
            raise ValueError(f'El tirador {name} aparece en su propia partición de entrenamiento')
        weights = torch.load(fit_dir / f'head-sin-{name}.pt', weights_only=True, map_location='cpu')
        heads[name] = weights['weight'].numpy()
    original = model.head.weight.detach().numpy()
    with (fit_dir / 'chequeos.csv').open(newline='', encoding='utf-8') as source:
        profiles = {(row['session'], row['participant'], row['trial'], row['check']): row
                    for row in csv.DictReader(source)
                    if row['view'] == 'perfil' and row['method'] == '2D actual'}
    for record, _, window, encoded in feature_batches(
            trials, 1, model, crop_scale, summary['frames_at_50hz'], 'cpu', fit_dir):
        if record['view'] != 'atras':
            continue
        identity = {key: record[key] for key in ('session', 'participant', 'trial')}
        frames = window_frames(record)
        targets = measure_flexion(record['truth'], frames)
        feature = encoded.astype(np.float32)
        poses = {
            BACK_2D: record['noisy'][:, COCO_JOINTS],
            ORIGINAL: resample(feature @ original.T, window, record['times']),
            ADJUSTED: resample(feature @ heads[identity['participant']].T, window, record['times']),
        }
        for method in METHODS:
            if method == PROFILE_2D:
                # Show the already measured profile-only 2D outcome on these same shots.
                values = {check: float(profiles[(*identity.values(), check)]['estimate_deg'])
                          for check in FLEXION}
            else:
                values = measure_flexion(poses[method], frames)
            for check, estimate in values.items():
                target = float(targets[check])
                # With finite poses, the original 3D angles are rotation invariant across views.
                expected = judge_check(RULES[check], {check: target})['state']
                observed = judge_check(RULES[check], {check: float(estimate)})['state']
                yield dict(identity, method=method, check=check, target_deg=target,
                           estimate_deg=float(estimate), error_deg=float(abs(estimate - target)),
                           expected=expected, observed=observed,
                           flip=int(expected != observed) if 'NA' not in (expected, observed) else None)


def aggregate(rows):
    summary = {}
    for check in FLEXION:
        summary[check] = {}
        for method in METHODS:
            pairs = [row for row in rows if row['check'] == check and row['method'] == method]
            measured = [row for row in pairs if row['flip'] is not None]
            summary[check][method] = {
                'error_deg': round(float(np.mean([row['error_deg'] for row in measured])), 2),
                'flips': sum(row['flip'] for row in measured),
                'false_corrections': sum(
                    row['expected'] == 'ok' and row['observed'] == 'corregir' for row in measured
                ),
                'missed_corrections': sum(
                    row['expected'] == 'corregir' and row['observed'] == 'ok' for row in measured
                ),
                'n': len(measured),
                'available': len(pairs),
            }
    return summary


def plot(summary, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(11.5, 8), layout='constrained', sharex=True)
    fig.suptitle('¿Alcanza una cámara desde atrás?', fontsize=21, weight='bold')
    colors = ('#527294', '#8b697d', '#1c866e', '#c4974b')
    x = np.arange(len(FLEXION))
    legends = (BACK_2D, 'MotionBERT original · atrás', 'MotionBERT ajustado · atrás', PROFILE_2D)
    for index, (name, color, label) in enumerate(zip(METHODS, colors, legends)):
        values = [summary[check][name] for check in FLEXION]
        positions = x + (index - 1.5) * .2
        bars = axes[0].bar(positions, [value['error_deg'] for value in values],
                           width=.18, color=color, label=label)
        axes[0].bar_label(bars, fmt='%.1f°', padding=2, fontsize=10)
        bars = axes[1].bar(positions, [100*value['flips']/value['n'] for value in values],
                           width=.18, color=color, label=label)
        axes[1].bar_label(bars, [f"{value['flips']}/{value['n']}" for value in values],
                          padding=2, fontsize=9)
    axes[0].set_ylabel('Error angular medio (°)')
    axes[0].set_title('Ángulos contra el 3D de SPL', loc='left', weight='bold')
    axes[1].set_ylabel('% de veredictos distintos de SPL')
    axes[1].set_title('Veredictos · dentro o fuera del rango', loc='left', weight='bold')
    axes[1].set_xticks(x, LABELS)
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=.22)
        ax.spines[['top', 'right']].set_visible(False)
        ax.margins(y=.29)
    axes[1].set_ylim(0, 106)
    axes[0].legend(loc='upper left', ncol=2, frameon=False, fontsize=9)
    fig.savefig(output, dpi=150)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit', type=Path, default=LAB / 'ajuste-spl')
    parser.add_argument('--out', type=Path, default=LAB / 'chequeos-desde-atras')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    trials = list(selected_trials(1000))
    rows = list(measure(trials, args.fit))
    summary = aggregate(rows)
    write_csv(args.out / 'chequeos.csv', rows)
    (args.out / 'resumen.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                          encoding='utf-8')
    plot(summary, args.out / 'chequeos-desde-atras.png')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
