import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import triangulacion
from tests.test_triangulacion_calibracion import _make_scene, _project_points


class TestFocalFichaCalibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = _make_scene()
        cls.points = cls.scene['points'][::12].copy()
        cls.size1 = cls.scene['size']
        cls.size2 = (960, 540)
        cls.focals = (850., 1250.)
        cls.valid = np.ones(cls.points.shape[:2], dtype=bool)
        cls.observations = []

        for index, (focal, size) in enumerate(zip(cls.focals, (cls.size1, cls.size2))):
            intrinsic = np.array([
                [focal, 0., size[0] / 2],
                [0., focal, size[1] / 2], [0., 0., 1.],
            ])
            extrinsic = (
                np.column_stack((np.eye(3), np.zeros(3))) if index == 0
                else np.column_stack((cls.scene['calibration']['R'], cls.scene['calibration']['t']))
            )
            cls.observations.append(_project_points(intrinsic @ extrinsic, cls.points))

    def _calibrate(self, focal_guess, **options):
        cv2.setRNGSeed(26)
        return triangulacion.calibrate(
            self.observations[0].copy(), self.observations[1].copy(),
            self.valid.copy(), self.size1, self.size2, self.scene['bones'],
            focal_guess=focal_guess, **options,
        )

    def _assert_focal_bounds(self, calibration, guesses, focal_range):

        for key, guess in zip(('focal1', 'focal2'), guesses):
            focal = calibration[key]
            self.assertTrue(np.isfinite(focal), key)
            self.assertGreaterEqual(focal, focal_range[0] * guess * (1. - 1e-6), key)
            self.assertLessEqual(focal, focal_range[1] * guess * (1. + 1e-6), key)

    def test_fixed_pair_preserves_each_focal_exactly(self):
        calibration = self._calibrate(self.focals, refine_focal=False)
        self.assertEqual(calibration['focal1'], self.focals[0])
        self.assertEqual(calibration['focal2'], self.focals[1])

        for key, focal, size in zip(('K1', 'K2'), self.focals, (self.size1, self.size2)):
            expected = [[focal, 0., size[0] / 2], [0., focal, size[1] / 2], [0., 0., 1.]]
            np.testing.assert_allclose(calibration[key], expected, atol=1e-9)

    def test_scalar_guess_remains_compatible_without_new_arguments(self):
        calibration = self._calibrate(1000., refine_focal=False)
        self.assertEqual(calibration['focal1'], 1000.)
        self.assertEqual(calibration['focal2'], 1000.)

    def test_pair_uses_default_range_when_none(self):
        calibration = self._calibrate(self.focals, refine_focal=True, focal_range=None)
        self._assert_focal_bounds(calibration, self.focals, triangulacion.FOCAL_RANGE)

    def test_refined_pair_stays_in_individual_ranges_despite_truth_outside(self):
        # las focales verdaderas quedan a lados opuestos de los rangos permitidos
        guesses = (1100., 950.)
        focal_range = (0.9, 1.1)
        calibration = self._calibrate(guesses, refine_focal=True, focal_range=focal_range)
        self._assert_focal_bounds(calibration, guesses, focal_range)

    def test_scalar_guess_accepts_custom_range(self):
        calibration = self._calibrate(1000., refine_focal=True, focal_range=(0.9, 1.1))
        self._assert_focal_bounds(calibration, (1000., 1000.), (0.9, 1.1))

    def test_correct_pair_reconstructs_clean_scene_with_low_reprojection_error(self):
        calibration = self._calibrate(self.focals, refine_focal=True, focal_range=(0.9, 1.1))
        self._assert_focal_bounds(calibration, self.focals, (0.9, 1.1))
        sequence = triangulacion.triangulate_sequence(
            calibration, self.observations[0], self.observations[1], self.valid,
        )
        self.assertEqual(sequence['points'].shape, self.points.shape)
        self.assertTrue(np.isfinite(sequence['points']).all())

        for key, observations in zip(('P1', 'P2'), self.observations):
            projected = _project_points(calibration[key], sequence['points'])
            errors = np.linalg.norm(projected - observations, axis=-1)
            self.assertTrue(np.isfinite(errors).all(), key)
            self.assertLess(np.median(errors), 1., key)


if __name__ == '__main__':
    unittest.main()
