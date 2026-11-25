"""Compare the temporal network, Savitzky–Golay and linear interpolation."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch

import piloto_chequeos as ch
import piloto_common as pc
from entrenar_interpolacion import DEFAULT_OUTPUT, MODES, VIEWS, load_shots
from interpolar_esqueleto import (CONTEXT, JOINTS, LENGTHS, LINEAR_MAX, WRIST, SkeletonNetwork,
                                  body_length, gap_errors, hide_gap, interpolate,
                                  reconstruct, savitzky_golay)
from ruido_spl import build_body, measure_trial
from ruido_video import match_shots, measure_views
from spl_common import SPL

LAUNCH = 'evento_inicio_lanzamiento_ms'
ANGLE_CHECKS = {'tronco_quebrado', 'cuerpo_inclinado', 'brazo_final', 'antebrazo', 'codo_cuerpo',
                'brazo_aro', 'apertura_pies', 'apertura_lateral'}


def predictions(model, points, times, gap=0):
    filled = interpolate(points[:, JOINTS], times, max_gap=max(LENGTHS))
    sg = points.copy()
    sg[:, JOINTS] = savitzky_golay(filled)
    methods = {'red': reconstruct(model, points, times), 'sg9': sg}
    if gap == 0:
        methods['observado'] = points
    elif gap <= LINEAR_MAX:
        methods['lineal'] = interpolate(points, times, max_gap=LINEAR_MAX)
    return methods


def measure(views, times, release):
    try:
        return measure_trial(views, times, release)
    except ValueError as error:
        if 'All-NaN slice' not in str(error):
            raise
        return {}


def check_errors(clean, alternatives):
    for key, reference in clean.items():
        if not np.isfinite(reference):
            continue
        differences = {name: values.get(key, np.nan) - reference for name, values in alternatives.items()}
        if key in ANGLE_CHECKS:
            differences = {name: (value + 180) % 360 - 180 for name, value in differences.items()}
        if not all(np.isfinite(value) for value in differences.values()):
            yield key, {name: [] for name in differences}
        else:
            yield key, {name: [abs(value)] for name, value in differences.items()}


class Results:
    def __init__(self):
        self.values = defaultdict(list)
        self.eligible = defaultdict(int)

    def add(self, key, errors, eligible):
        for method, values in errors.items():
            row = (*key, method)
            if len(values):
                self.values[row].append(np.asarray(values))
            self.eligible[row] += eligible

    def write(self, output):
        with output.open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(['escenario', 'vista', 'hueco_cuadros', 'metrica', 'metodo', 'n_comun',
                             'n_elegible', 'media', 'mediana', 'p95', 'rmse'])
            for row, eligible in sorted(self.eligible.items()):
                chunks = self.values[row]
                if chunks:
                    errors = np.concatenate(chunks)
                    summary = [len(errors), eligible, errors.mean(), np.median(errors),
                               np.percentile(errors, 95), np.sqrt(np.mean(errors ** 2))]
                else:
                    summary = [0, eligible, '', '', '', '']
                writer.writerow([*row, *summary])


def evaluate_trial(model, shot, results):
    clean_checks = measure(shot.clean, shot.times, shot.release)
    scales = {view: body_length(shot.clean[view]) for view in VIEWS}
    anchors = [('liberacion', shot.release)]
    if LAUNCH in clean_checks:
        launch = int(np.argmin(abs(shot.times - clean_checks[LAUNCH] / 1000)))
        anchors.append(('inicio', launch))
    cases = [('sin_hueco', 0, 0, 'sin_hueco')]
    for mode in MODES:
        for length in LENGTHS:
            for around, anchor in anchors:
                start = int(np.clip(anchor - length // 2, CONTEXT, len(shot.times) - CONTEXT - length))
                cases.append((mode, start, length, around))

    for mode, start, length, around in cases:
        per_view = {}
        for view in VIEWS:
            clean, noisy = shot.clean[view], shot.noisy[view]
            if length:
                masked, hidden = hide_gap(noisy, start, length, MODES[mode])
                # Keep the nominal length exact. An existing gap cannot extend the injected gap.
                bracketed = np.isfinite(noisy[[start - 1, start + length]]).all(axis=(0, 2))
                hidden &= hidden[start:start + length].all(axis=0) & bracketed
            else:
                masked = noisy
                hidden = np.isfinite(noisy).all(axis=-1)
            fitted = predictions(model, masked, shot.times, length)
            per_view[view] = fitted
            errors, eligible = gap_errors(clean, hidden, fitted, scales[view])
            groups = [(mode, view), (mode, 'ambas')]
            if length:
                groups.append((f'{mode}_{around}', view))
            for group in groups:
                results.add((*group, length, 'punto_pct_cuerpo'), errors, eligible)

        checks = {method: measure({view: per_view[view][method] for view in VIEWS}, shot.times, shot.release)
                  for method in per_view['perfil']}
        for check, errors in check_errors(clean_checks, checks):
            results.add((mode, 'dos_vistas', length, check), errors, 1)
            if length:
                results.add((f'{mode}_{around}', 'dos_vistas', length, check), errors, 1)


def dense_body(path):
    body = pc.load_body_file(path)
    if len(body['frames']) < 9:
        raise ValueError(f'Se necesitan al menos nueve cuadros de cuerpo en {path}')
    if not np.isfinite(body['times']).all() or np.any(np.diff(body['times']) <= 0):
        raise ValueError(f'Los tiempos deben aumentar cuadro a cuadro en {path}')
    frames = np.arange(body['frames'][0], body['frames'][-1] + 1)
    times = np.interp(frames, body['frames'], body['times'])
    points = np.full((len(frames), 133, 2), np.nan)
    points[body['frames'] - frames[0]] = body['points']
    return points, times


def measure_pilot_variation(view, original, fitted, results):
    # Consecutive observed triplets common to all methods. Motion remains in this measure.
    visible = np.isfinite(original[:, JOINTS]).all(axis=-1)
    triplets = visible[:-2] & visible[1:-1] & visible[2:]
    wrist = JOINTS.index(WRIST)
    scale = 100 / body_length(original)
    for method, points in fitted.items():
        changes = np.linalg.norm(np.diff(points[:, JOINTS], n=2, axis=0), axis=-1) * scale
        results.add(('piloto', view, 0, 'segunda_diferencia_pct_cuerpo'),
                    {method: changes[triplets]}, int(triplets.sum()))
        wrist_triplets = triplets[:, wrist]
        results.add(('piloto', view, 0, 'segunda_diferencia_muneca_pct_cuerpo'),
                    {method: changes[wrist_triplets, wrist]}, int(wrist_triplets.sum()))


def evaluate_pilot(model, profile_path, back_path, offset, results):
    """Compare temporal variation and check drift on the original detections."""
    paths = {'perfil': profile_path}
    if back_path is not None:
        paths['atras'] = back_path
    bodies, hands, variants = {}, {}, {}
    for view, path in paths.items():
        points, times = dense_body(path)
        bodies[view], hands[view] = build_body(points, times)
        variants[view] = predictions(model, points, times)
        measure_pilot_variation(view, points, variants[view], results)

    profile_times = bodies['perfil']['times']
    if back_path is not None and offset is None:
        back_times = bodies['atras']['times']
        relative_profile, relative_back = profile_times - profile_times[0], back_times - back_times[0]
        if min(relative_profile[-1], relative_back[-1]) <= 2:
            raise ValueError('Usá --desfase-piloto para tomas de dos segundos o menos')
        offset, _ = ch.find_view_offset(ch.build_profile_series(bodies['perfil'], hands['perfil']),
                                        ch.build_back_series(bodies['atras'], hands['atras']),
                                        relative_profile, relative_back)
        offset += profile_times[0] - back_times[0]

    def measure_method(method):
        profile = {'points': variants['perfil'][method], 'times': profile_times}
        if back_path is not None:
            back = {'points': variants['atras'][method], 'times': bodies['atras']['times']}
            return measure_views(profile, hands['perfil'], back, hands['atras'], offset)
        series = ch.build_profile_series(profile, hands['perfil'])
        shots = ch.find_shots(series, profile_times)
        return shots, [ch.measure_profile_shot(shot, series, profile_times) for shot in shots]

    reference, base = measure_method('observado')
    comparisons = {}
    for method in ('red', 'sg9'):
        shots, values = measure_method(method)
        pairs = match_shots(reference, profile_times, shots, profile_times)
        comparisons[method] = []
        for index in pairs:
            if index is None:
                comparisons[method].append({})
            else:
                values[index][LAUNCH] = 1000 * profile_times[shots[index]['inicio_lanzamiento']]
                comparisons[method].append(values[index])
    view = 'dos_vistas' if back_path is not None else 'perfil'
    for index, (shot, values) in enumerate(zip(reference, base)):
        values[LAUNCH] = 1000 * profile_times[shot['inicio_lanzamiento']]
        alternatives = {method: measures[index] for method, measures in comparisons.items()}
        for check, errors in check_errors(values, alternatives):
            if check not in ('frente', 'llegada_coordinada_ms'):  # Requieren una liberación de la pelota.
                results.add(('piloto', view, 0, check), errors, 1)
    sync = f', desfase {offset:.3f} s' if back_path is not None else ''
    print(f'Piloto {view}: {len(reference)} gestos de referencia{sync}', flush=True)


def plot_curves(csv_path, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    with csv_path.open(newline='', encoding='utf-8') as stream:
        rows = list(csv.DictReader(stream))
    epochs = [int(row['epoca']) for row in rows]
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.4), layout='constrained')
    for axis, segment, title in zip(axes, ('huecos', 'observados'), ('Puntos ocultos', 'Puntos observados')):
        for split, label in [('entrena', 'Entrenamiento'), ('valida', 'Validación')]:
            axis.plot(epochs, [float(row[f'{split}_{segment}']) for row in rows], marker='o', label=label)
        axis.set(title=title, xlabel='Época', ylabel='RMSE (% de nariz a tobillos)', xticks=epochs)
        axis.grid(axis='y', alpha=0.3)
    axes[0].legend(frameon=False)
    figure.savefig(output, dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spl', type=Path, default=SPL)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument('--pesos', type=Path)
    parser.add_argument('--perfil-piloto', type=Path)
    parser.add_argument('--atras-piloto', type=Path)
    parser.add_argument('--desfase-piloto', type=float)
    parser.add_argument('--solo-piloto', action='store_true', help='omite la evaluación SPL')
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args()
    if (args.atras_piloto or args.solo_piloto) and not args.perfil_piloto:
        parser.error('indicá --perfil-piloto para evaluar video propio')
    if args.desfase_piloto is not None and not args.atras_piloto:
        parser.error('indicá las dos vistas para fijar su desfase')
    torch.set_num_threads(args.threads)
    weights = args.pesos or args.output / 'pesos.pt'
    checkpoint = torch.load(weights, map_location='cpu', weights_only=True)
    model = SkeletonNetwork(checkpoint['base']).eval()
    model.load_state_dict(checkpoint['modelo'])
    args.output.mkdir(parents=True, exist_ok=True)
    if args.perfil_piloto:
        pilot = Results()
        evaluate_pilot(model, args.perfil_piloto, args.atras_piloto, args.desfase_piloto, pilot)
        filename = 'control_piloto.csv' if args.atras_piloto else 'control_piloto_perfil.csv'
        pilot.write(args.output / filename)
    if args.solo_piloto:
        return
    test = checkpoint['split']['prueba']
    results = Results()
    count = 0
    for shot in load_shots(args.spl, 1, [test], checkpoint['seed']):
        evaluate_trial(model, shot, results)
        count += 1
    if not count:
        raise ValueError(f'Sin tiros SPL aptos para evaluar a {test}')
    results.write(args.output / 'resultados_spl.csv')
    print(f'SPL: {count} tiros de {test}, pesos de época {checkpoint["epoca"]}', flush=True)
    curves = weights.with_name('curvas.csv')
    if curves.exists():
        plot_curves(curves, args.output / 'curvas.png')


if __name__ == '__main__':
    main()
