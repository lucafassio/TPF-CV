import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import triangulacion

import cv2
import numpy as np


def _project_points(matrix, points):
    homogeneous = np.concatenate((points, np.ones((*points.shape[:-1], 1))), axis=-1)
    image = homogeneous @ matrix.T
    return image[..., :2] / image[..., 2:3]


def _look_at(center, target):
    forward = target - center
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 1., 0.])
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    return np.stack((right, down, forward))


def _make_scene():
    # huesos rigidos con movimiento independiente de piernas, brazos y torso
    phase = np.linspace(0., 4. * np.pi, 150)
    points = np.zeros((len(phase), 16, 3))
    points[:, 0, 1] = 0.94 + 0.03 * np.sin(phase)
    points[:, 1] = points[:, 0] + [-0.14, 0., 0.]
    points[:, 2] = points[:, 0] + [0.14, 0., 0.]

    for hip, knee, ankle, shift in [(1, 3, 5, 0.), (2, 4, 6, 0.6)]:
        thigh_angle = 0.18 + 0.22 * np.sin(phase + shift)
        shin_angle = -0.2 - 0.3 * np.sin(phase + shift)
        points[:, knee] = points[:, hip] + 0.44 * np.column_stack(
            (np.zeros(len(phase)), -np.cos(thigh_angle), np.sin(thigh_angle))
        )
        points[:, ankle] = points[:, knee] + 0.43 * np.column_stack(
            (np.zeros(len(phase)), -np.cos(shin_angle), np.sin(shin_angle))
        )

    points[:, 7] = points[:, 0] + [0., 0.43, 0.]
    points[:, 8] = points[:, 7] + [0., 0.15, 0.]
    points[:, 9] = points[:, 8] + [0., 0.25, 0.]

    for shoulder, elbow, wrist, side, shift in [
        (10, 12, 14, -1., 0.), (11, 13, 15, 1., 0.35)
    ]:
        points[:, shoulder] = points[:, 7] + [side * 0.21, 0.07, 0.]
        arm_angle = 1.15 + 1.0 * np.sin(phase + shift)
        forearm_angle = arm_angle + 0.65 + 0.45 * np.cos(1.3 * phase + shift)
        points[:, elbow] = points[:, shoulder] + 0.30 * np.column_stack(
            (np.zeros(len(phase)), -np.cos(arm_angle), np.sin(arm_angle))
        )
        points[:, wrist] = points[:, elbow] + 0.27 * np.column_stack(
            (np.zeros(len(phase)), -np.cos(forearm_angle), np.sin(forearm_angle))
        )

    yaw = 0.32 * np.sin(0.7 * phase)
    upper_body = points[:, 7:] - points[:, :1]
    rotated = upper_body.copy()
    rotated[..., 0] = (
        np.cos(yaw)[:, None] * upper_body[..., 0]
        + np.sin(yaw)[:, None] * upper_body[..., 2]
    )
    rotated[..., 2] = (
        -np.sin(yaw)[:, None] * upper_body[..., 0]
        + np.cos(yaw)[:, None] * upper_body[..., 2]
    )
    points[:, 7:] = rotated + points[:, :1]
    bones = [
        (0, 1), (0, 2), (1, 3), (2, 4), (3, 5), (4, 6), (0, 7),
        (7, 8), (8, 9), (7, 10), (7, 11), (10, 12), (11, 13),
        (12, 14), (13, 15),
    ]

    size = (480, 850)
    focal = 1000.
    intrinsic = np.array([[focal, 0., 240.], [0., focal, 425.], [0., 0., 1.]])
    target = np.array([0., 0.95, 0.])
    center1 = target + [4., 0., 0.]
    center2 = target + [0., 0., 4.]
    rotation1 = _look_at(center1, target)
    rotation2 = _look_at(center2, target)
    baseline = np.linalg.norm(center2 - center1)
    rotation = rotation2 @ rotation1.T
    translation = rotation2 @ (center1 - center2) / baseline
    camera_points = (points - center1) @ rotation1.T / baseline
    projection1 = intrinsic @ np.column_stack((np.eye(3), np.zeros(3)))
    projection2 = intrinsic @ np.column_stack((rotation, translation))
    exact1 = _project_points(projection1, camera_points)
    exact2 = _project_points(projection2, camera_points)
    rng = np.random.default_rng(2601)
    observations1 = exact1 + rng.normal(0., 1., exact1.shape)
    observations2 = exact2 + rng.normal(0., 1., exact2.shape)
    return {
        'points': camera_points, 'height': 1.8 / baseline, 'bones': bones,
        'size': size, 'focal': focal, 'exact1': exact1, 'exact2': exact2,
        'x1': observations1, 'x2': observations2,
        'valid': np.ones(points.shape[:2], dtype=bool),
        'calibration': {
            'K1': intrinsic.copy(), 'K2': intrinsic.copy(),
            'R': rotation, 't': translation, 'P1': projection1, 'P2': projection2,
        },
    }


def _similarity_errors(reconstructed, truth):
    # una sola similaridad global conserva los errores entre cuadros
    centered = reconstructed - reconstructed.mean(axis=0)
    target = truth - truth.mean(axis=0)
    left, singular_values, right = np.linalg.svd(centered.T @ target)
    signs = np.ones(3)
    signs[-1] = np.linalg.det(left @ right)
    rotation = (left * signs) @ right
    scale = np.sum(singular_values * signs) / np.sum(centered ** 2)
    return np.linalg.norm(scale * centered @ rotation - target, axis=1)


def _rotation_error_degrees(actual, expected):
    cosine = (np.trace(actual @ expected.T) - 1.) / 2.
    return np.degrees(np.arccos(np.clip(cosine, -1., 1.)))


class TestCalibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene = _make_scene()

    def _calibrate(self, x1=None, x2=None, valid=None, refine_focal=True):
        scene = self.scene
        cv2.setRNGSeed(26)
        return triangulacion.calibrate(
            scene['x1'].copy() if x1 is None else x1,
            scene['x2'].copy() if x2 is None else x2,
            scene['valid'].copy() if valid is None else valid,
            scene['size'], scene['size'], scene['bones'],
            focal_guess=1400. if refine_focal else scene['focal'],
            refine_focal=refine_focal,
        )

    def _assert_camera_contract(self, calibration):
        expected_shapes = {
            'K1': (3, 3), 'K2': (3, 3), 'R': (3, 3),
            'P1': (3, 4), 'P2': (3, 4),
        }

        for key, shape in expected_shapes.items():
            self.assertIsInstance(calibration[key], np.ndarray)
            self.assertEqual(calibration[key].shape, shape)
            self.assertTrue(np.isfinite(calibration[key]).all(), key)

        translation = np.asarray(calibration['t']).reshape(-1)
        self.assertEqual(translation.shape, (3,))
        self.assertTrue(np.isfinite(translation).all())
        np.testing.assert_allclose(np.linalg.norm(translation), 1., atol=1e-6)
        rotation = calibration['R']
        np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), atol=1e-6)
        self.assertAlmostEqual(np.linalg.det(rotation), 1., delta=1e-6)
        np.testing.assert_allclose(
            calibration['P1'],
            calibration['K1'] @ np.column_stack((np.eye(3), np.zeros(3))),
            atol=1e-6,
        )
        np.testing.assert_allclose(
            calibration['P2'],
            calibration['K2'] @ np.column_stack((rotation, translation)),
            atol=1e-6,
        )

    def _assert_reconstruction(self, calibration, x1, x2, good, pixel_limit):
        scene = self.scene
        sequence = triangulacion.triangulate_sequence(
            calibration, x1, x2, scene['valid'].copy()
        )
        points = sequence['points']
        self.assertTrue(np.isfinite(points[good]).all())
        errors = _similarity_errors(points[good], scene['points'][good])
        self.assertLess(np.median(errors), 0.05 * scene['height'])

        for key, observations in [('P1', x1), ('P2', x2)]:
            projected = _project_points(calibration[key], points)
            errors = np.linalg.norm(projected[good] - observations[good], axis=-1)
            self.assertLess(np.median(errors), pixel_limit, key)

    def test_fixed_focal_recovers_relative_pose(self):
        calibration = self._calibrate(refine_focal=False)
        self._assert_camera_contract(calibration)
        truth = self.scene['calibration']
        self.assertLess(_rotation_error_degrees(calibration['R'], truth['R']), 2.)
        direction = np.asarray(calibration['t']).reshape(3)
        cosine = np.dot(direction, truth['t']) / np.linalg.norm(direction)
        self.assertLess(np.degrees(np.arccos(np.clip(cosine, -1., 1.))), 5.)

        for key in ['K1', 'K2']:
            np.testing.assert_allclose(calibration[key], truth[key], atol=1e-6)

    def test_refines_wrong_focal_with_constant_bones(self):
        scene = self.scene
        calibration = self._calibrate()
        self._assert_camera_contract(calibration)
        self.assertLess(
            _rotation_error_degrees(calibration['R'], scene['calibration']['R']), 8.
        )
        self._assert_reconstruction(
            calibration, scene['x1'], scene['x2'], scene['valid'], 2.
        )
        sequence = triangulacion.triangulate_sequence(
            calibration, scene['x1'], scene['x2'], scene['valid']
        )
        lengths = triangulacion.bone_lengths(sequence['points'], scene['bones'])
        variation = triangulacion.bone_variation(lengths)
        self.assertEqual(variation.shape, (len(scene['bones']),))
        self.assertTrue(np.isfinite(variation).all())
        # la calibracion verdadera mide el ruido inherente a cada hueso
        true_sequence = triangulacion.triangulate_sequence(
            scene['calibration'], scene['x1'], scene['x2'], scene['valid']
        )
        true_lengths = triangulacion.bone_lengths(true_sequence['points'], scene['bones'])
        true_variation = triangulacion.bone_variation(true_lengths)
        self.assertTrue((variation <= true_variation + 0.5).all(), variation)
        self.assertTrue((variation[true_variation < 2.5] < 3.).all(), variation)

    def test_outliers_preserve_rotation_and_reconstruction(self):
        scene = self.scene
        rng = np.random.default_rng(2602)
        observations1 = scene['x1'].copy()
        observations2 = scene['x2'].copy()
        good = scene['valid'].copy()
        indices = rng.choice(good.size, size=good.size // 10, replace=False)
        good.flat[indices] = False
        angles = rng.uniform(-np.pi, np.pi, len(indices))
        shifts = rng.uniform(30., 60., len(indices))[:, None] * np.column_stack(
            (np.cos(angles), np.sin(angles))
        )
        split = len(indices) // 2
        observations1.reshape(-1, 2)[indices[:split]] += shifts[:split]
        observations2.reshape(-1, 2)[indices[split:]] += shifts[split:]
        calibration = self._calibrate(observations1, observations2)
        self._assert_camera_contract(calibration)
        self.assertLess(
            _rotation_error_degrees(calibration['R'], scene['calibration']['R']), 8.
        )
        self._assert_reconstruction(
            calibration, observations1, observations2, good, 2.5
        )

    def test_masked_garbage_matches_missing_observations(self):
        scene = self.scene
        valid = scene['valid'].copy()
        valid[::9, ::3] = False
        valid[13] = False
        missing1 = scene['x1'].copy()
        missing2 = scene['x2'].copy()
        missing1[~valid] = np.nan
        missing2[~valid] = np.nan
        garbage1 = missing1.copy()
        garbage2 = missing2.copy()
        garbage1[~valid] = [1e100, -1e100]
        garbage2[~valid] = [-1e100, np.nan]
        reference = self._calibrate(missing1, missing2, valid, refine_focal=False)
        actual = self._calibrate(garbage1, garbage2, valid, refine_focal=False)

        for key in ['K1', 'K2', 'R', 't', 'P1', 'P2']:
            np.testing.assert_allclose(actual[key], reference[key], rtol=1e-6, atol=1e-6)

        self._assert_camera_contract(actual)
        self.assertLess(
            _rotation_error_degrees(actual['R'], scene['calibration']['R']), 2.
        )

    def test_sequence_has_expected_shapes_and_mask(self):
        scene = self.scene
        valid = scene['valid'].copy()
        valid[::7, ::2] = False
        valid[20] = False
        valid[:, 15] = False
        observations1 = scene['x1'].copy()
        observations2 = scene['x2'].copy()
        observations1[~valid] = [np.nan, 1e100]
        observations2[~valid] = [-1e100, np.nan]
        sequence = triangulacion.triangulate_sequence(
            scene['calibration'], observations1, observations2, valid
        )
        self.assertEqual(sequence['points'].shape, (*valid.shape, 3))
        np.testing.assert_array_equal(
            np.isnan(sequence['points']), np.repeat((~valid)[..., None], 3, axis=-1)
        )
        self.assertTrue(np.isfinite(sequence['points'][valid]).all())
        errors = np.linalg.norm(sequence['points'][valid] - scene['points'][valid], axis=1)
        self.assertLess(np.median(errors), 0.05 * scene['height'])

        for key, projection, observations in [
            ('error1', 'P1', observations1), ('error2', 'P2', observations2)
        ]:
            self.assertEqual(sequence[key].shape, valid.shape)
            np.testing.assert_array_equal(np.isnan(sequence[key]), ~valid)
            self.assertTrue(np.isfinite(sequence[key][valid]).all())
            expected = np.linalg.norm(
                _project_points(scene['calibration'][projection], sequence['points'])
                - observations, axis=-1
            )
            np.testing.assert_allclose(sequence[key][valid], expected[valid], atol=1e-6)
            self.assertLess(np.median(sequence[key][valid]), 2.)

    def test_exact_sequence_recovers_ground_truth(self):
        scene = self.scene
        sequence = triangulacion.triangulate_sequence(
            scene['calibration'], scene['exact1'], scene['exact2'], scene['valid']
        )
        np.testing.assert_allclose(sequence['points'], scene['points'], atol=1e-7)
        np.testing.assert_allclose(sequence['error1'], 0., atol=1e-7)
        np.testing.assert_allclose(sequence['error2'], 0., atol=1e-7)

    def test_sequence_without_valid_observations_returns_nan(self):
        scene = self.scene
        valid = np.zeros_like(scene['valid'])
        sequence = triangulacion.triangulate_sequence(
            scene['calibration'], np.full_like(scene['x1'], 1e100),
            np.full_like(scene['x2'], np.nan), valid,
        )
        self.assertEqual(sequence['points'].shape, (*valid.shape, 3))

        for key in ['points', 'error1', 'error2']:
            self.assertTrue(np.isnan(sequence[key]).all(), key)

        self.assertEqual(sequence['error1'].shape, valid.shape)
        self.assertEqual(sequence['error2'].shape, valid.shape)


if __name__ == '__main__':
    unittest.main()
