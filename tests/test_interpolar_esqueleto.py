import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from evaluar_interpolacion import Results, dense_body, evaluate_pilot
from interpolar_esqueleto import SkeletonNetwork, gap_errors, hide_gap, interpolate, savitzky_golay


class GapTests(unittest.TestCase):
    def test_hides_only_requested_points_and_keeps_existing_missing_values(self):
        points = np.arange(24, dtype=float).reshape(6, 2, 2)
        points[1, 0] = np.nan
        original = points.copy()

        masked, hidden = hide_gap(points, start=1, length=3, joints=(0,))

        assert_array_equal(hidden[:, 0], [False, False, True, True, False, False])
        self.assertFalse(hidden[:, 1].any())
        self.assertTrue(np.isnan(masked[1:4, 0]).all())
        assert_array_equal(masked[:, 1], points[:, 1])
        assert_array_equal(points, original)


class EvaluationTests(unittest.TestCase):
    def test_scores_only_hidden_points_valid_for_all_comparable_methods(self):
        clean = np.zeros((4, 1, 2))
        hidden = np.array([[False], [True], [True], [False]])
        network = np.array([[[50, 50]], [[3, 4]], [[100, 0]], [[20, 0]]])
        linear = np.array([[[0, 0]], [[0, 2]], [[np.nan, np.nan]], [[0, 0]]])

        errors, eligible = gap_errors(clean, hidden, {'red': network, 'lineal': linear}, 10)

        self.assertEqual(eligible, 2)
        assert_array_equal(errors['red'], [50])
        assert_array_equal(errors['lineal'], [20])

    def test_linear_baseline_respects_timestamps_and_bracketed_short_gaps(self):
        times = np.array([0, 1, 2, 5, 6, 8, 9, 12, 13], dtype=float)
        points = np.column_stack((times, -times))[:, None, :]
        points[[0, 2, 4, 5, 6, 8]] = np.nan

        result = interpolate(points, times, max_gap=2)

        assert_allclose(result[2, 0], [2, -2])
        self.assertTrue(np.isnan(result[[0, 4, 5, 6, 8]]).all())
        assert_allclose(result[[1, 3, 7]], points[[1, 3, 7]])

    def test_savitzky_golay_preserves_cubic_motion_and_leaves_missing_edges(self):
        values = np.arange(12, dtype=float)
        points = np.stack((values ** 3, -values ** 2), axis=-1)[:, None, :]
        points[[0, 11]] = np.nan

        assert_allclose(savitzky_golay(points), points, atol=1e-9)

    def test_pilot_input_counts_an_omitted_detection_as_a_missing_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cuerpo.jsonl'
            with path.open('w', encoding='utf-8') as stream:
                for frame in (0, 1, 2, 3, 5, 6, 7, 8, 9):
                    row = {'frame': frame, 'time_s': frame / 60, 'box': [0, 0, 10, 10],
                           'points': [[frame, 1]] * 133, 'scores': [1] * 133}
                    stream.write(json.dumps(row) + '\n')

            points, times = dense_body(path)

        self.assertEqual(points.shape, (10, 133, 2))
        self.assertTrue(np.isnan(points[4]).all())
        self.assertAlmostEqual(times[4], 4 / 60)
        assert_array_equal(points[5, 0], [5, 1])

    def test_pilot_reports_profile_stability_without_a_rear_video(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'cuerpo.jsonl'
            output = path.with_suffix('.csv')
            with path.open('w', encoding='utf-8') as stream:
                for frame in range(9):
                    row = {'frame': frame, 'time_s': frame / 60, 'box': [0, 0, 100, 100],
                           'points': [[3 * joint + frame, 4 * joint] for joint in range(133)],
                           'scores': [1] * 133}
                    stream.write(json.dumps(row) + '\n')
            results = Results()
            evaluate_pilot(SkeletonNetwork().eval(), path, None, None, results)
            results.write(output)
            with output.open(encoding='utf-8', newline='') as stream:
                body = [row for row in csv.DictReader(stream)
                        if row['metrica'] == 'segunda_diferencia_pct_cuerpo']

        self.assertEqual({row['vista'] for row in body}, {'perfil'})
        self.assertEqual({row['metodo'] for row in body}, {'observado', 'red', 'sg9'})
        self.assertEqual({row['n_comun'] for row in body}, {'147'})
