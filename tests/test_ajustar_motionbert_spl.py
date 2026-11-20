import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from ajustar_motionbert_spl import fold_indices, model_input


class MotionBertSPLTests(unittest.TestCase):
    def test_all_views_and_sessions_of_held_out_shooter_stay_out_of_training(self):
        participants = ['a', 'b', 'a', 'c', 'b', 'a']
        fold = {'train': ['b', 'c'], 'test': 'a'}
        train, test = fold_indices(participants, fold)
        self.assertEqual(train.tolist(), [1, 3, 4])
        self.assertEqual(test.tolist(), [0, 2, 5])


    def test_input_window_covers_reference_onset_for_long_setups(self):
        times = np.arange(240) / 60
        points = np.zeros((240, 17, 2), dtype=np.float32)
        record = {'times': times, 'noisy': points, 'ic': '63', 'il': '170', 'rel': '180'}
        window, inputs = model_input(record, lambda data, _: data, frames=81)
        self.assertLessEqual(window[0], times[63])
        self.assertGreaterEqual(window[-1], times[180] + 0.2)
        self.assertEqual(inputs.shape, (len(window), 17, 3))
