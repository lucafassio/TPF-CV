"""Fill gaps in a 2D skeleton and compare reconstruction on the same gaps."""

import numpy as np
import torch
from scipy.signal import savgol_filter
from torch import nn

import piloto_common as pc
from spl_wholebody import MAPPED

JOINTS = tuple(sorted(set(MAPPED.values())))
WRIST = pc.RIGHT_WRIST
CONTEXT = 15
LENGTHS = (1, 3, 5, 9)
LINEAR_MAX = 5
SG_WINDOW = 9


def hide_gap(points, start, length, joints):
    """Return the masked input and the finite observations actually removed."""
    if length < 1 or start < 0 or start + length > len(points):
        raise ValueError('El hueco debe quedar dentro de la secuencia')
    hidden = np.zeros(points.shape[:2], dtype=bool)
    hidden[start:start + length, list(joints)] = True
    hidden &= np.isfinite(points).all(axis=-1)
    masked = points.copy()
    masked[hidden] = np.nan
    return masked, hidden


def gap_errors(clean, selection, predictions, scale):
    """Euclidean errors as % of body length on the same points for each method."""
    eligible = selection & np.isfinite(clean).all(axis=-1)
    common = eligible.copy()
    for points in predictions.values():
        common &= np.isfinite(points).all(axis=-1)
    return {name: np.linalg.norm(points[common] - clean[common], axis=-1) * (100 / scale)
            for name, points in predictions.items()}, int(eligible.sum())


def interpolate(points, times, max_gap=None):
    """Interpolate between observed points, preserving endpoints and longer gaps."""
    visible = np.isfinite(points).all(axis=-1)
    indices = np.arange(len(points))[:, None]
    left = np.maximum.accumulate(np.where(visible, indices, -1), axis=0)
    right = np.minimum.accumulate(np.where(visible, indices, len(points))[::-1], axis=0)[::-1]
    fill = ~visible & (left >= 0) & (right < len(points))
    if max_gap is not None:
        fill &= right - left - 1 <= max_gap
    frame, joint = np.nonzero(fill)
    before, after = left[fill], right[fill]
    fraction = ((times[frame] - times[before]) / (times[after] - times[before]))[:, None]
    result = points.copy()
    result[~visible] = np.nan
    result[fill] = points[before, joint] + fraction * (points[after, joint] - points[before, joint])
    return result


def savitzky_golay(filled):
    """Smooth finite runs with nine frames and a cubic polynomial."""
    if len(filled) < SG_WINDOW:
        return filled.copy()
    valid = np.isfinite(filled).all(axis=-1)
    if valid.all():
        return savgol_filter(filled, SG_WINDOW, 3, axis=0)
    result = filled.copy()
    for joint in range(filled.shape[1]):
        edges = np.flatnonzero(np.diff(valid[:, joint], prepend=False, append=False))
        for start, stop in edges.reshape(-1, 2):
            if stop - start >= SG_WINDOW:
                result[start:stop, joint] = savgol_filter(filled[start:stop, joint], SG_WINDOW, 3, axis=0)
    return result


def body_length(points):
    ankles = (points[:, pc.LEFT_ANKLE] + points[:, pc.RIGHT_ANKLE]) / 2
    lengths = np.linalg.norm(points[:, pc.NOSE] - ankles, axis=-1)
    valid = lengths[np.isfinite(lengths) & (lengths > 0)]
    return float(np.median(valid)) if len(valid) else np.nan


def features(points, times, base_filter):
    """Use only input observations to center and scale the interpolated sequence."""
    filled = interpolate(points[:, JOINTS], times, max_gap=max(LENGTHS))
    visible = np.isfinite(points[:, JOINTS]).all(axis=-1)
    valid = np.isfinite(filled).all(axis=-1)
    scale = body_length(points)
    if not visible.any() or not np.isfinite(scale):
        raise ValueError('La secuencia necesita observaciones de nariz y ambos tobillos')
    center = np.median(filled[visible], axis=0)
    if base_filter == 'sg9':
        filled = np.where(visible[..., None], savitzky_golay(filled), filled)
    base = np.where(valid[..., None], (filled - center) / scale, 0)
    inputs = np.concatenate((base, visible[..., None], valid[..., None]), axis=-1)
    return inputs.reshape(len(points), -1).T.astype(np.float32), valid, center, scale


class SkeletonNetwork(nn.Module):
    """A small temporal convolution network that corrects a linear starting point."""

    def __init__(self, base_filter='sg9'):
        super().__init__()
        self.base_filter = base_filter
        layers = []
        channels = len(JOINTS) * 4
        for dilation in (1, 2, 4, 8):
            layers.extend((nn.Conv1d(channels, 64, 3, padding=dilation, dilation=dilation), nn.GELU()))
            channels = 64
        last = nn.Conv1d(channels, len(JOINTS) * 2, 1)
        nn.init.zeros_(last.weight)
        nn.init.zeros_(last.bias)
        self.temporal = nn.Sequential(*layers, last)

    def forward(self, inputs):
        correction = self.temporal(inputs).transpose(1, 2).reshape(len(inputs), -1, len(JOINTS), 2)
        baseline = inputs.transpose(1, 2).reshape(len(inputs), -1, len(JOINTS), 4)[..., :2]
        return baseline + correction


@torch.inference_mode()
def reconstruct(model, points, times):
    """Refine supported joints and leave gaps without nearby anchors unresolved."""
    inputs, valid, center, scale = features(points, times, model.base_filter)
    device = next(model.parameters()).device
    predicted = model(torch.from_numpy(inputs[None]).to(device))[0].cpu().numpy()
    result = points.copy()
    result[:, JOINTS] = np.where(valid[..., None], predicted * scale + center, np.nan)
    return result
