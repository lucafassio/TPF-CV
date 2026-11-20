"""Prepare single-view 2D and matched metric 3D examples from SPL."""
import argparse
import json
from pathlib import Path

import numpy as np

import piloto_common as pc
from spl_common import ROOT, SPL, load, mid
from spl_wholebody import MAPPED, camera_poses, project_pose, wholebody

FEET_TO_CM = 30.48
PILOT_NOISE = ROOT / 'docs' / 'ruido-chequeos' / 'video.json'
NOISE_JOINTS = {
    'NOSE': 'nariz',
    'EYE': 'nariz',
    'SHOULDER': 'hombro',
    'ELBOW': 'codo',
    'WRIST': 'muneca',
    'HIP': 'cadera',
    'KNEE': 'rodilla',
    'ANKLE': 'tobillo',
    'HEEL': 'talon',
    'BIG_TOE': 'punta',
    'SMALL_TOE': 'punta',
}


def pilot_noise():
    measurements = json.loads(PILOT_NOISE.read_text(encoding='utf-8'))['puntos']
    fractions = {}
    for view, joints in measurements.items():
        per_joint = np.zeros((133, 1))
        for name, index in MAPPED.items():
            joint = name.removeprefix('LEFT_').removeprefix('RIGHT_')
            per_joint[index] = joints[NOISE_JOINTS[joint]]['ruido_pct'] / 100
        fractions[view] = per_joint
    return fractions


def add_noise(points, fractions, rng):
    feet = (points[:, pc.LEFT_ANKLE] + points[:, pc.RIGHT_ANKLE]) / 2
    lengths = np.linalg.norm(points[:, pc.NOSE] - feet, axis=1)
    lengths = lengths[np.isfinite(lengths) & (lengths > 0)]
    if not lengths.size:
        raise ValueError('No se pudo medir la distancia nariz-tobillo')
    sigma = np.median(lengths) * fractions
    return points + rng.normal(size=points.shape) * sigma


def generate_dataset(source, output, repeats=3, seed=17):
    """Export paired poses, with one view and trial per example."""
    paths = sorted(source.glob('*/*/*.json'))
    if not paths:
        raise ValueError(f'No se encontraron tiros SPL en {source}')
    if repeats < 1:
        raise ValueError('Se requiere al menos una proyección por vista')

    if output.exists() and any(output.iterdir()):
        raise ValueError(f'Usá una carpeta de salida vacía: {output}')
    rng = np.random.default_rng(seed)
    fractions = pilot_noise()
    participants = set()
    count = 0
    for path in paths:
        meta, time_s, ball, keypoints = load(path)
        participant = meta['participant_id']
        participants.add(participant)
        directory = output / participant
        directory.mkdir(parents=True, exist_ok=True)
        feet = mid(keypoints, 'LEFT_ANKLE', 'RIGHT_ANKLE')
        hoop_sign = 1 if np.nanmedian(feet[:, 0]) > 0 else -1
        world_cm = (wholebody(keypoints) * FEET_TO_CM).astype(np.float32)

        for repeat in range(repeats):
            if repeat == 0:
                orbit, distance, height = 0.0, 15.0, 4.0
            else:
                orbit = rng.uniform(-5, 5)
                distance = rng.uniform(10, 25)
                height = rng.uniform(2, 6)
            poses = camera_poses(keypoints, hoop_sign, orbit=orbit, dist=distance, height=height)
            for view, pose in poses.items():
                target = directory / f"{meta['session']}_{path.stem}_{view}_{repeat:02d}.npz"
                clean = project_pose(pose)
                noisy = add_noise(clean, fractions[view], rng)
                np.savez_compressed(
                    target, participant=participant, session=meta['session'], trial=path.stem,
                    view=view, time_s=time_s, ball_3d_world_cm=(ball * FEET_TO_CM).astype(np.float32),
                    points_2d=noisy.astype(np.float32),
                    points_2d_clean=clean.astype(np.float32),
                    pose_3d_camera_cm=(pose * FEET_TO_CM).astype(np.float32),
                    pose_3d_world_cm=world_cm, orbit_deg=orbit, distance_ft=distance,
                    height_ft=height, hoop_sign=hoop_sign, repeat=repeat,
                )
                count += 1
    participants = sorted(participants)
    folds = [{'train': [name for name in participants if name != test], 'test': test}
             for test in participants]
    (output / 'folds.json').write_text(json.dumps(folds, indent=2) + '\n', encoding='utf-8')
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spl', type=Path, default=SPL)
    parser.add_argument('--output', type=Path, default=ROOT / 'data' / 'spl_monocular')
    parser.add_argument('--repeats', type=int, default=3, help='Proyecciones por tiro y vista')
    parser.add_argument('--seed', type=int, default=17)
    args = parser.parse_args()
    count = generate_dataset(args.spl, args.output, args.repeats, args.seed)
    print(f'{count} ejemplos escritos en {args.output}')


if __name__ == '__main__':
    main()
