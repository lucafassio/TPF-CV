import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from spl_monocular import generate_dataset


def write_trial(root, participant, trial='T0001', session='sesion'):
    path = root / session / participant / f'{trial}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    player = {
        'NOSE': [20, 0, 6],
        'LEFT_ANKLE': [20, 0.5, 0],
        'RIGHT_ANKLE': [20, -0.5, 0],
        'RIGHT_WRIST': [21, -1, 7],
    }
    payload = {
        'participant_id': participant,
        'tracking': [
            {'time': 0, 'data': {'player': player, 'ball': [21, -1, 7]}},
            {'time': 20, 'data': {
                'player': dict(player, RIGHT_WRIST=[None, None, None]),
                'ball': [22, -1, 8],
            }},
        ],
    }
    path.write_text(json.dumps(payload), encoding='utf-8')


class MonocularDatasetTests(unittest.TestCase):
    def test_exports_separate_views_aligned_to_world_and_camera_pose(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source, output = base / 'spl', base / 'examples'
            write_trial(source, 'P0001')
            write_trial(source, 'P0002')
            generate_dataset(source, output, repeats=1)

            files = sorted((output / 'P0001').glob('*.npz'))
            self.assertEqual(len(files), 2)
            expected = {'perfil': [1 / 14, -3 / 14], 'atras': [1 / 16, -3 / 16]}
            for path in files:
                with np.load(path) as example:
                    points = example['points_2d_clean']
                    self.assertEqual(points.shape, (2, 133, 2))
                    view = example['view'].item()
                    assert_allclose(points[0, 10], expected[view])
                    assert_allclose(example['pose_3d_camera_cm'][0, 10, :2],
                                    [30.48, -91.44])
                    assert_allclose(example['pose_3d_world_cm'][0, 10],
                                    [640.08, -30.48, 213.36])
                    assert_array_equal(example['time_s'], [0, 0.02])
                    self.assertTrue(np.isnan(points[1, 10]).all())
                    self.assertTrue(np.isnan(points[:, 3]).all())
                    self.assertEqual(example['participant'].item(), 'P0001')


    def test_folds_keep_all_views_sessions_and_repeats_of_a_shooter_together(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source, output = base / 'spl', base / 'examples'
            for participant in ('P0001', 'P0002', 'P0003'):
                write_trial(source, participant)
            write_trial(source, 'P0001', trial='T0002', session='otra_sesion')
            self.assertEqual(generate_dataset(source, output, repeats=2), 16)
            folds = json.loads((output / 'folds.json').read_text(encoding='utf-8'))
            self.assertEqual(folds, [
                {'train': ['P0002', 'P0003'], 'test': 'P0001'},
                {'train': ['P0001', 'P0003'], 'test': 'P0002'},
                {'train': ['P0001', 'P0002'], 'test': 'P0003'},
            ])
            self.assertEqual(len(list((output / 'P0001').glob('*.npz'))), 8)


    def test_adds_seeded_pilot_noise_without_filling_unobserved_points(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            source = base / 'spl'
            write_trial(source, 'P0001')
            for dest in ('first', 'same', 'different'):
                generate_dataset(source, base / dest, repeats=1,
                                 seed=6 if dest == 'different' else 5)
            relative = Path('P0001/sesion_T0001_perfil_00.npz')
            with (np.load(base / 'first' / relative) as first,
                  np.load(base / 'same' / relative) as same,
                  np.load(base / 'different' / relative) as different):
                noisy = first['points_2d']
                clean = first['points_2d_clean']
                self.assertFalse(np.allclose(noisy[0, 10], clean[0, 10]))
                self.assertFalse(np.allclose(noisy[0, 10], different['points_2d'][0, 10]))
                assert_array_equal(noisy, same['points_2d'])
                assert_array_equal(np.isnan(noisy), np.isnan(clean))
