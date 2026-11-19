import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import triangulacion


HEIGHT = 480
WIDTH = 850


def _make_background(width=WIDTH):
    rng = np.random.default_rng(2601)
    noise = rng.integers(30, 220, (HEIGHT, width), dtype=np.uint8)
    background = cv2.GaussianBlur(noise, (5, 5), 0.8)

    for _ in range(width // 3):
        x = int(rng.integers(12, width - 45))
        y = int(rng.integers(12, HEIGHT - 45))
        size = int(rng.integers(6, 34))
        color = int(rng.choice([15, 55, 205, 245]))
        cv2.rectangle(background, (x, y), (x + size, y + size), color, 2)
        cv2.circle(background, (x + size // 2, y + size // 2), 3, color, -1)

    return background


def _camera_transform(dx, dy, angle=0, scale=1):
    transform = np.eye(3)
    transform[:2] = cv2.getRotationMatrix2D((WIDTH / 2, HEIGHT / 2), angle, scale)
    transform[:2, 2] += [dx, dy]
    return transform


def _map_points(points, transform):
    homogeneous = np.column_stack((points, np.ones(len(points))))
    mapped = homogeneous @ transform.T
    return mapped[:, :2] / mapped[:, 2:]


def _render_frames(background, transforms, boxes):
    rng = np.random.default_rng(2602)
    person = rng.integers(0, 256, (360, 390), dtype=np.uint8)
    person = cv2.GaussianBlur(person, (3, 3), 0.5)
    frames = []

    for transform, box in zip(transforms, boxes):
        frame = cv2.warpPerspective(background, transform, (WIDTH, HEIGHT))

        if np.isfinite(box).all():
            x0, y0, x1, y1 = box.astype(int)
            frame[y0:y1, x0:x1] = person[:y1 - y0, :x1 - x0]
            cv2.rectangle(frame, (x0, y0), (x1 - 1, y1 - 1), 250, 3)

        frames.append(frame)

    return frames


def _outside_box(points, box, margin=30):
    if not np.isfinite(box).all():
        return np.ones(len(points), dtype=bool)

    x0, y0, x1, y1 = box
    return (
        (points[:, 0] < x0 - margin)
        | (points[:, 0] > x1 + margin)
        | (points[:, 1] < y0 - margin)
        | (points[:, 1] > y1 + margin)
    )


class BackgroundHomographiesTests(unittest.TestCase):
    def _assert_output(self, homographies, inliers, count):
        self.assertEqual(homographies.shape, (count, 3, 3))
        self.assertEqual(inliers.shape, (count,))
        self.assertTrue(np.issubdtype(inliers.dtype, np.integer))
        self.assertTrue((inliers >= 0).all())

    def _assert_background_error(
        self, homographies, transforms, boxes, reference, tolerance
    ):
        grid_x, grid_y = np.meshgrid(np.arange(65, 790, 65), np.arange(65, 440, 55))
        points = np.column_stack((grid_x.ravel(), grid_y.ravel())).astype(float)

        for index in range(len(transforms)):
            with self.subTest(frame=index):
                expected_transform = transforms[reference] @ np.linalg.inv(transforms[index])
                expected = _map_points(points, expected_transform)
                keep = (
                    (expected[:, 0] > 35)
                    & (expected[:, 0] < WIDTH - 35)
                    & (expected[:, 1] > 35)
                    & (expected[:, 1] < HEIGHT - 35)
                    & _outside_box(points, boxes[index])
                    & _outside_box(expected, boxes[reference])
                )
                self.assertGreater(np.count_nonzero(keep), 15)
                self.assertTrue(np.isfinite(homographies[index]).all())
                actual = _map_points(points[keep], homographies[index])
                errors = np.linalg.norm(actual - expected[keep], axis=1)
                self.assertLess(float(errors.max()), tolerance)

    def test_camera_motion_with_independent_person_and_middle_reference(self):
        '''Compensa traslacion, rotacion y escala ignorando a la persona.'''
        transforms = np.array([
            _camera_transform(-12, 6, -1.0, 0.99),
            _camera_transform(0, 0),
            _camera_transform(8, -5, 1.4, 1.02),
            _camera_transform(39, 17, -1.7, 0.98),
        ])
        boxes = np.array([
            [210, 110, 470, 425],
            [410, 90, 670, 405],
            [140, 105, 400, 420],
            [380, 100, 640, 415],
        ], dtype=float)
        frames = _render_frames(_make_background(), transforms, boxes)
        homographies, inliers = triangulacion.background_homographies(
            frames, boxes, reference=1
        )

        self._assert_output(homographies, inliers, len(frames))
        np.testing.assert_allclose(
            homographies[1] / homographies[1, 2, 2], np.eye(3), atol=1e-6
        )
        self.assertTrue((inliers[[0, 2, 3]] >= 15).all())
        self._assert_background_error(homographies, transforms, boxes, 1, 1.5)

    def test_nan_boxes_without_person(self):
        '''Estima el fondo completo cuando no hay persona.'''
        transforms = np.array([
            _camera_transform(0, 0),
            _camera_transform(-31, 12, 1.1, 1.01),
            _camera_transform(21, -9, -0.8, 0.99),
        ])
        boxes = np.full((3, 4), np.nan)
        frames = _render_frames(_make_background(), transforms, boxes)
        homographies, inliers = triangulacion.background_homographies(
            frames, boxes, reference=0, min_inliers=25
        )

        self._assert_output(homographies, inliers, 3)
        self.assertTrue((inliers[1:] >= 25).all())
        self._assert_background_error(homographies, transforms, boxes, 0, 1.5)

    def test_chains_previous_frame_without_reference_overlap(self):
        '''Encadena dos desplazamientos con fondo compartido solo entre vecinos.'''
        transforms = np.array([
            _camera_transform(0, 0),
            _camera_transform(-520, 0),
            _camera_transform(-1040, 0),
        ])
        boxes = np.full((3, 4), np.nan)
        frames = _render_frames(_make_background(width=1900), transforms, boxes)
        homographies, inliers = triangulacion.background_homographies(
            frames, boxes, reference=0
        )

        self._assert_output(homographies, inliers, 3)
        self.assertTrue((inliers[1:] >= 15).all())
        grid_x, grid_y = np.meshgrid([80, 220, 420, 620, 760], [80, 200, 320, 400])
        local_points = np.column_stack((grid_x.ravel(), grid_y.ravel())).astype(float)
        points = np.repeat(local_points[None], 3, axis=0)
        stabilized = triangulacion.apply_homographies(points, homographies)
        self.assertEqual(stabilized.shape, points.shape)

        for index in [1, 2]:
            with self.subTest(frame=index):
                self.assertTrue(np.isfinite(homographies[index]).all())
                expected = _map_points(local_points, np.linalg.inv(transforms[index]))
                errors = np.linalg.norm(stabilized[index] - expected, axis=1)
                self.assertTrue(np.isfinite(errors).all())
                self.assertLess(float(errors.max()), 3.0)

        # el ultimo cuadro no comparte ninguna coordenada visible con la referencia
        expected_last = _map_points(local_points, np.linalg.inv(transforms[2]))
        self.assertTrue((expected_last[:, 0] > WIDTH).all())

    def test_textureless_frames_fail_and_later_frame_recovers(self):
        '''Devuelve NaN sin textura y conserva cuadros buenos tras un fallo.'''
        background = _make_background()
        transform = _camera_transform(27, -11, 0.7)
        frames = [
            background,
            np.zeros_like(background),
            np.full_like(background, 127),
            cv2.warpPerspective(background, transform, (WIDTH, HEIGHT)),
        ]
        boxes = np.full((4, 4), np.nan)
        min_inliers = 25
        homographies, inliers = triangulacion.background_homographies(
            frames, boxes, reference=0, min_inliers=min_inliers
        )

        self._assert_output(homographies, inliers, 4)
        self.assertTrue(np.isnan(homographies[1:3]).all())
        self.assertTrue((inliers[1:3] < min_inliers).all())
        self.assertGreaterEqual(inliers[3], min_inliers)
        self.assertTrue((inliers[3] > inliers[1:3]).all())

        reference_points = np.array([[110, 100], [390, 190], [730, 390]], dtype=float)
        points = np.repeat(reference_points[None], 4, axis=0)
        points[3] = _map_points(reference_points, transform)
        points[0, 1] = np.nan
        original_points = points.copy()
        original_homographies = homographies.copy()
        stabilized = triangulacion.apply_homographies(points, homographies)

        self.assertEqual(stabilized.shape, points.shape)
        self.assertTrue(np.isnan(stabilized[1:3]).all())
        self.assertTrue(np.isnan(stabilized[0, 1]).all())
        np.testing.assert_allclose(stabilized[0, [0, 2]], reference_points[[0, 2]], atol=1e-6)
        errors = np.linalg.norm(stabilized[3] - reference_points, axis=1)
        self.assertTrue(np.isfinite(errors).all())
        self.assertLess(float(errors.max()), 1.5)
        np.testing.assert_array_equal(points, original_points)
        np.testing.assert_array_equal(homographies, original_homographies)

    def test_single_reference_frame(self):
        '''Conserva la identidad cuando solo hay un cuadro con textura.'''
        homographies, inliers = triangulacion.background_homographies(
            [_make_background()], np.full((1, 4), np.nan), reference=0
        )

        self._assert_output(homographies, inliers, 1)
        np.testing.assert_allclose(
            homographies[0] / homographies[0, 2, 2], np.eye(3), atol=1e-6
        )


if __name__ == '__main__':
    unittest.main()
