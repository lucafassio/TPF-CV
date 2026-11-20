"""Plot the held-out MotionBERT experiment and its training curves."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def plot(directory):
    data = json.loads((directory / 'resumen.json').read_text(encoding='utf-8'))
    history = defaultdict(list)
    with (directory / 'curvas.csv').open(newline='', encoding='utf-8') as source:
        for row in csv.DictReader(source):
            history[row['held_out']].append((int(row['step']), float(row['train_rmse_cm'])))

    methods = ('2D actual', 'MotionBERT Lite', 'MotionBERT SPL')
    colors = ('#267862', '#77839f', '#3257aa')
    plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                         'text.color': '#20263a', 'axes.labelcolor': '#20263a'})
    fig = plt.figure(figsize=(12.5, 8), layout='constrained', facecolor='white')
    grid = fig.add_gridspec(2, 2)
    fig.suptitle(f"MotionBERT ajustado con SPL · {data['trials']} tiros",
                 fontsize=21, weight='bold')

    pose = fig.add_subplot(grid[0, 0])
    for ix, (name, color) in enumerate(zip(methods[1:], colors[1:])):
        bars = pose.bar(np.arange(2) + (ix - .5) * .32,
                        [data['results'][view]['pose'][name]['position_cm']
                         for view in ('perfil', 'atras')],
                        width=.30, color=color, label=name)
        pose.bar_label(bars, fmt='%.1f', padding=4)
    pose.set_xticks(range(2), ['Perfil', 'Atrás'])
    pose.margins(y=.23)
    pose.set_title('Error de posición en la prueba', loc='left', weight='bold')
    pose.set_ylabel('Error medio por articulación (cm)')
    pose.legend(loc='upper left', frameon=False)

    curves = fig.add_subplot(grid[0, 1])
    for shooter, track in sorted(history.items()):
        steps, errors = zip(*track)
        curves.plot(steps, errors, lw=2, label=shooter)
    curves.set_title('Pérdida de entrenamiento', loc='left', weight='bold')
    curves.set_xlabel('Paso de optimización')
    curves.set_ylabel('RMSE 3D (cm)')
    curves.legend(title='Tirador excluido', frameon=False, ncol=2, fontsize=9)

    checks = fig.add_subplot(grid[1, :])
    keys = ('codo_armado', 'codo_estirado', 'pierde_fuerza', 'antebrazo', 'codo_cuerpo')
    labels = ('Codo en el armado', 'Codo estirado', 'Flexión de rodilla',
              'Antebrazo alineado', 'Codo cerca del cuerpo')
    all_checks = {key: values for view in data['results'].values()
                  for key, values in view['checks'].items()}
    for i, (method, color) in enumerate(zip(methods, colors)):
        values = [all_checks[key][method] for key in keys]
        percent = [100 * row['flips'] / row['count'] for row in values]
        bars = checks.bar(np.arange(5) + (i - 1) * .24, percent, width=.22,
                          color=color, label=method)
        checks.bar_label(bars, [f"{row['flips']}/{row['count']}" for row in values],
                         padding=3, fontsize=9)
    checks.set_xticks(range(5), labels)
    checks.margins(y=.25)
    checks.set_title('Veredictos distintos de la referencia SPL', loc='left', weight='bold')
    checks.set_ylabel('% de veredictos distintos')
    checks.legend(loc='upper left', ncol=3, frameon=False)
    for axis in (pose, curves, checks):
        axis.grid(axis='y', alpha=.18)
        axis.set_axisbelow(True)
    fig.savefig(directory / 'ajuste-motionbert-spl.png', dpi=155)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    plot(parser.parse_args().directory)
