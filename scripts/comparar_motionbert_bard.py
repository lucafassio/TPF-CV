"""Compare BARD elbow angles at the same frames with the original and adapted MotionBERT."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from ajustar_motionbert_spl import ADJUSTED, ORIGINAL, model_input
from comparar_lifting_spl import (
    COCO_JOINTS, H36M_JOINTS, LAB, centered, limb_angle, load_models, resample, write_csv,
)

# Visual release bands documented in docs/baselines/README.md (source frames at 60 Hz).
RELEASE_BANDS = {'17': (328, 332), '18': (268, 272)}
METHODS = ('2D actual', ORIGINAL, ADJUSTED)
H36M_RIGHT_ARM = [9, 10, 11]
COCO_RIGHT_ARM = [6, 8, 10]


def load_clips(paths):
    clips = {}
    for path in paths:
        for row in json.loads(path.read_text(encoding='utf-8')):
            clip = str(row['clip'])
            if clip in RELEASE_BANDS:
                clips.setdefault(clip, []).append(row)
    if set(clips) != set(RELEASE_BANDS):
        raise ValueError('Se requieren las detecciones de los clips BARD 17 y 18')
    return {name: sorted(rows, key=lambda row: row['frame']) for name, rows in clips.items()}


def rerun_clip18(rows, assets):
    """Run the same RTMW model with 35% more box height above the shooter."""
    import cv2
    import onnxruntime as ort
    from rtmlib import RTMPose
    from unittest.mock import patch

    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    options.log_severity_level = 3
    Session = ort.InferenceSession
    with patch.object(ort, 'InferenceSession',
                      lambda *args, **kwargs: Session(*args, sess_options=options, **kwargs)):
        pose = RTMPose(str(assets / 'rtmw/end2end.onnx'), model_input_size=(192, 256),
                       backend='onnxruntime', device='cpu')
    video = assets / 'bkn-vs-det-0022400861_18.mp4'
    cap = cv2.VideoCapture(str(video))
    corrected = []
    try:
        for row in rows:
            cap.set(cv2.CAP_PROP_POS_FRAMES, row['frame'])
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f"No se pudo leer el cuadro {row['frame']} de {video.name}")
            box = row['bbox'].copy()
            box[1] = max(0, box[1] - 0.35 * (box[3] - box[1]))
            points, scores = pose(frame, bboxes=[box])
            corrected.append(dict(row, bbox=box,
                                  keypoints=points[0].tolist(), scores=scores[0].tolist()))
    finally:
        cap.release()
    return corrected


@torch.inference_mode()
def compare_clip(clip, rows, model, crop_scale, heads):
    frames = np.array([row['frame'] for row in rows])
    if np.any(np.diff(frames) != 4):
        raise ValueError(f'El clip {clip} debe tener una detección cada cuatro cuadros')
    times = frames / 60
    # Use the same anchor and input for both lifting heads.
    release = np.searchsorted(frames, RELEASE_BANDS[clip][1])
    points = np.asarray([row['keypoints'][:17] for row in rows], dtype=np.float32)
    scores = np.asarray([row['scores'][:17] for row in rows], dtype=np.float32)
    record = {'times': times, 'noisy': points, 'rel': release, 'ic': release, 'il': release}
    grid, inputs = model_input(record, crop_scale, 81)
    indices = np.abs(times[:, None] - grid).argmin(axis=0)
    conf = scores[indices]
    inputs[:, H36M_JOINTS, 2] = conf[:, COCO_JOINTS]
    inputs[:, 9, 2] = conf[:, 0]
    encoded = model.get_representation(torch.from_numpy(inputs[None]))[0, :, H36M_JOINTS]
    poses = [centered(model.head(encoded).numpy())]
    adapted = [centered((encoded @ weights.T).numpy()) for weights in heads]
    # These heads share the same encoder and output units. Average all five before measuring.
    poses.append(np.mean(adapted, axis=0))
    # Keep only timestamps supported by the model input instead of extrapolating a pose.
    plotted = (times >= grid[0]) & (times <= grid[-1])
    plots = {ORIGINAL: resample(poses[0], grid, times), ADJUSTED: resample(poses[1], grid, times)}
    arm = {METHODS[0]: (points, COCO_RIGHT_ARM),
           **{name: (value, H36M_RIGHT_ARM) for name, value in plots.items()}}
    angles = {name: limb_angle(pose, *joints) for name, (pose, joints) in arm.items()}
    valid = plotted & (scores[:, COCO_RIGHT_ARM].min(axis=1) >= 0.3)
    for values in angles.values():
        values[~valid] = np.nan
    votes = []
    for start in RELEASE_BANDS[clip]:
        follow = valid & (frames >= start) & (frames <= start + 12)
        if not follow.any():
            raise ValueError(f'No se pudo medir el seguimiento en {clip}')
        for name, values in angles.items():
            selected = np.flatnonzero(follow)
            idx = selected[np.argmax(values[selected])]
            peak = float(values[idx])
            votes.append({'clip': clip, 'release_frame': start, 'method': name,
                          'peak_frame': int(frames[idx]), 'angle_deg': round(peak, 2),
                          'verdict': 'alcanza 160°' if peak >= 160 else 'por debajo de 160°',
                          'frames_used': int(follow.sum())})
    return frames, points, scores, plots, angles, votes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('predictions', nargs=2, type=Path)
    parser.add_argument('--out', type=Path, default=LAB / 'bard-real')
    parser.add_argument('--pad-clip18', type=Path, metavar='ASSETS',
                        help='Repetir RTMW en clip 18 con margen arriba, desde ASSETS')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)
    models, crop_scale = load_models(LAB, names=(ORIGINAL,))
    paths = sorted((LAB / 'ajuste-spl').glob('head-sin-*.pt'))
    if len(paths) != 5:
        raise ValueError('Se requieren los cinco pesos ajustados de SPL')
    heads = [torch.load(path, map_location='cpu', weights_only=True)['weight'] for path in paths]
    clips = load_clips(args.predictions)
    if args.pad_clip18:
        clips['18'] = rerun_clip18(clips['18'], args.pad_clip18)
    votes = []
    for clip, rows in clips.items():
        frames, points, scores, plots, angles, readings = compare_clip(
            clip, rows, models[ORIGINAL], crop_scale, heads)
        votes.extend(readings)
        np.savez_compressed(
            args.out / f'clip-{clip}.npz', frames=frames, points=points, scores=scores,
            boxes=np.asarray([row['bbox'] for row in rows]),
            original=plots[ORIGINAL], adjusted=plots[ADJUSTED],
            angles=np.stack([angles[name] for name in METHODS], axis=1))
    write_csv(args.out / 'veredictos.csv', votes)
    print(json.dumps(votes, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
