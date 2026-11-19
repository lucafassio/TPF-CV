import sys
import unittest
from pathlib import Path

import numpy as np
from numpy.testing import assert_allclose, assert_array_equal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import triangulacion


class GeometryTests(unittest.TestCase):

    def test_pair_frames_different_rates_and_positive_offset(self):
        '''Empareja videos cercanos a 60 fps con desfase positivo.'''
        times_a = np.arange(180) / 60.0
        times_b = np.arange(120) / 59.94
        targets = times_a - 0.6
        distances = np.abs(targets[:, None] - times_b[None, :])
        nearest = np.argmin(distances, axis=1)
        tolerance = 0.004
        expected_a = np.flatnonzero(distances[np.arange(180), nearest] <= tolerance)

        indices_a, indices_b = triangulacion.pair_frames(
            times_a, times_b, 0.6, tolerance_s=tolerance
        )

        assert_array_equal(indices_a, expected_a)
        assert_array_equal(indices_b, nearest[expected_a])
        self.assertTrue(np.issubdtype(indices_a.dtype, np.integer))
        self.assertTrue(np.issubdtype(indices_b.dtype, np.integer))
        self.assertTrue(np.all(np.diff(indices_a) > 0))
        self.assertGreater(len(indices_a), 0)
        self.assertGreater(indices_a[0], 0)
        self.assertLess(indices_a[-1], len(times_a) - 1)

    def test_pair_frames_offset_sign(self):
        '''Verifica ambos signos del desfase sin empates.'''
        times_a = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
        times_b = times_a.copy()

        for offset, expected_a, expected_b in [
            (0.5, [2, 3, 4], [0, 1, 2]),
            (-0.5, [0, 1, 2], [2, 3, 4]),
        ]:
            with self.subTest(offset=offset):
                indices_a, indices_b = triangulacion.pair_frames(
                    times_a, times_b, offset, tolerance_s=0.0
                )
                assert_array_equal(indices_a, expected_a)
                assert_array_equal(indices_b, expected_b)

    def test_pair_frames_tolerance_is_inclusive(self):
        '''Incluye el borde exacto y excluye diferencias mayores.'''
        times_a = np.array([-0.25, 0.25, 0.5, 0.75, 1.25, 1.5])
        times_b = np.array([0.0, 1.0])
        indices_a, indices_b = triangulacion.pair_frames(
            times_a, times_b, 0.0, tolerance_s=0.25
        )
        assert_array_equal(indices_a, [0, 1, 3, 4])
        assert_array_equal(indices_b, [0, 0, 1, 1])

    def test_pair_frames_default_uses_median_step(self):
        '''Usa media mediana del paso aunque haya un salto grande.'''
        times_a = np.array([-0.5, -0.49, 0.5, 0.51, 4.0, 6.49, 6.5])
        times_b = np.array([0.0, 1.0, 2.0, 6.0])
        indices_a, indices_b = triangulacion.pair_frames(times_a, times_b, 0.0)
        assert_array_equal(indices_a, [0, 1, 2, 3, 5, 6])
        self.assertEqual(indices_b[0], 0)
        self.assertEqual(indices_b[1], 0)
        self.assertIn(indices_b[2], [0, 1])
        assert_array_equal(indices_b[3:], [1, 3, 3])

    def test_pair_frames_no_matches(self):
        '''Devuelve indices enteros vacios si no hay parejas.'''
        indices_a, indices_b = triangulacion.pair_frames(
            np.array([0.0, 1.0]), np.array([3.0, 4.0]), 0.0, tolerance_s=0.1
        )
        self.assertEqual(indices_a.shape, (0,))
        self.assertEqual(indices_b.shape, (0,))
        self.assertTrue(np.issubdtype(indices_a.dtype, np.integer))
        self.assertTrue(np.issubdtype(indices_b.dtype, np.integer))

    def test_apply_homographies_identity_translation_scale(self):
        '''Aplica una transformacion distinta por cuadro sin mutar entradas.'''
        points = np.array([
            [[1.0, 2.0], [-3.0, 4.0]],
            [[2.0, -1.0], [0.0, 5.0]],
            [[3.0, 4.0], [-2.0, 1.0]],
        ])
        homographies = np.array([
            np.eye(3),
            [[1.0, 0.0, 7.0], [0.0, 1.0, -2.0], [0.0, 0.0, 1.0]],
            [[2.0, 0.0, 0.0], [0.0, 3.0, 0.0], [0.0, 0.0, 1.0]],
        ])
        original_points = points.copy()
        original_homographies = homographies.copy()
        transformed = triangulacion.apply_homographies(points, homographies)
        expected = np.array([
            [[1.0, 2.0], [-3.0, 4.0]],
            [[9.0, -3.0], [7.0, 3.0]],
            [[6.0, 12.0], [-4.0, 3.0]],
        ])
        self.assertEqual(transformed.shape, points.shape)
        assert_allclose(transformed, expected, rtol=0, atol=1e-12)
        assert_array_equal(points, original_points)
        assert_array_equal(homographies, original_homographies)

    def test_apply_homographies_divides_homogeneous_coordinate(self):
        '''Divide por la tercera coordenada con perspectiva.'''
        points = np.array([[[2.0, 4.0], [0.0, 3.0]]])
        homographies = np.array([[
            [2.0, 0.0, 2.0], [0.0, 3.0, -2.0], [0.5, 0.0, 1.0],
        ]])
        transformed = triangulacion.apply_homographies(points, homographies)
        assert_allclose(transformed, [[[3.0, 5.0], [2.0, 7.0]]], atol=1e-12)

    def test_apply_homographies_nan_frame_and_points(self):
        '''Propaga faltantes sin contaminar otros puntos o cuadros.'''
        points = np.array([
            [[1.0, 2.0], [np.nan, 3.0], [4.0, np.nan]],
            [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]],
            [[7.0, 8.0], [9.0, 10.0], [11.0, 12.0]],
        ])
        homographies = np.repeat(np.eye(3)[None], 3, axis=0)
        homographies[1, 0, 2] = np.nan
        original_points = points.copy()
        original_homographies = homographies.copy()
        transformed = triangulacion.apply_homographies(points, homographies)
        assert_allclose(transformed[0, 0], [1.0, 2.0])
        self.assertTrue(np.isnan(transformed[0, 1:]).all())
        self.assertTrue(np.isnan(transformed[1]).all())
        assert_allclose(transformed[2], points[2])
        assert_array_equal(points, original_points)
        assert_array_equal(homographies, original_homographies)

    def test_intrinsics_center_focal_and_no_skew(self):
        '''Construye la camara pinhole con centro en media imagen.'''

        for focal, width, height in [(800.0, 640, 480), (1234.5, 641, 479)]:
            with self.subTest(width=width, height=height):
                matrix = triangulacion.intrinsics(focal, width, height)
                expected = np.array([
                    [focal, 0.0, width / 2],
                    [0.0, focal, height / 2],
                    [0.0, 0.0, 1.0],
                ])
                self.assertEqual(matrix.shape, (3, 3))
                assert_allclose(matrix, expected, rtol=0, atol=1e-12)

    def test_projection_matrix_translation_shapes(self):
        '''Acepta traslacion plana, fila o columna y respeta K[R|t].'''
        intrinsics = np.array([[2.0, 0.0, 3.0], [0.0, 4.0, 5.0], [0.0, 0.0, 1.0]])
        rotation = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.0]])
        expected = np.array([
            [-3.0, 0.0, 2.0, 11.0],
            [-5.0, 4.0, 0.0, 23.0],
            [-1.0, 0.0, 0.0, 3.0],
        ])

        for shape in [(3,), (1, 3), (3, 1)]:
            with self.subTest(shape=shape):
                translation = np.array([1.0, 2.0, 3.0]).reshape(shape)
                matrix = triangulacion.projection_matrix(intrinsics, rotation, translation)
                self.assertEqual(matrix.shape, (3, 4))
                assert_allclose(matrix, expected, rtol=0, atol=1e-12)

    def test_project_known_pixels_and_nan_rows(self):
        '''Proyecta con profundidad y traslacion sin mezclar filas faltantes.'''
        projection = np.array([
            [800.0, 0.0, 320.0, 800.0],
            [0.0, 800.0, 240.0, -1600.0],
            [0.0, 0.0, 1.0, 0.0],
        ])
        points = np.array([
            [1.0, 3.0, 2.0], [-1.0, 2.0, 4.0],
            [np.nan, 1.0, 2.0], [1.0, np.nan, 2.0], [1.0, 2.0, np.nan],
        ])
        projected = triangulacion.project(projection, points)
        self.assertEqual(projected.shape, (5, 2))
        assert_allclose(projected[:2], [[1120.0, 640.0], [320.0, 240.0]])
        self.assertTrue(np.isnan(projected[2:]).all())

    def _camera_scene(self):
        # ejes opticos a 90 grados, con profundidad positiva en ambas vistas
        projection1 = np.array([
            [800.0, 0.0, 320.0, 0.0],
            [0.0, 800.0, 240.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
        ])
        projection2 = np.array([
            [-300.0, 0.0, 900.0, -1200.0],
            [-200.0, 900.0, 0.0, 1600.0],
            [-1.0, 0.0, 0.0, 8.0],
        ])
        rng = np.random.default_rng(26)
        points = rng.uniform([2.0, -1.0, 3.0], [6.0, 1.0, 7.0], size=(32, 3))
        observation1 = np.column_stack((
            800.0 * points[:, 0] / points[:, 2] + 320.0,
            800.0 * points[:, 1] / points[:, 2] + 240.0,
        ))
        observation2 = np.column_stack((
            900.0 * (points[:, 2] - 4.0) / (8.0 - points[:, 0]) + 300.0,
            900.0 * points[:, 1] / (8.0 - points[:, 0]) + 200.0,
        ))
        return projection1, projection2, points, observation1, observation2

    def test_triangulate_exact_round_trip(self):
        '''Recupera puntos exactos con dos camaras ortogonales.'''
        projection1, projection2, points, observation1, observation2 = self._camera_scene()
        reconstructed = triangulacion.triangulate(
            projection1, projection2, observation1, observation2
        )
        self.assertEqual(reconstructed.shape, points.shape)
        assert_allclose(reconstructed, points, rtol=1e-9, atol=1e-9)

        for projection, observations in [
            (projection1, observation1), (projection2, observation2),
        ]:
            with self.subTest(projection=projection.tolist()):
                assert_allclose(
                    triangulacion.project(projection, reconstructed), observations,
                    rtol=1e-9, atol=1e-7,
                )
                errors = triangulacion.reprojection_errors(projection, reconstructed, observations)
                self.assertEqual(errors.shape, (len(points),))
                assert_allclose(errors, 0.0, rtol=0, atol=1e-7)

    def test_triangulate_nan_in_either_view(self):
        '''Descarta una correspondencia si falta cualquier coordenada.'''
        projection1, projection2, points, observation1, observation2 = self._camera_scene()
        observation1[0, 0] = np.nan
        observation1[1, 1] = np.nan
        observation2[2, 0] = np.nan
        observation2[3, 1] = np.nan
        observation1[4] = np.nan
        observation2[4] = np.nan
        reconstructed = triangulacion.triangulate(
            projection1, projection2, observation1, observation2
        )
        self.assertEqual(reconstructed.shape, points.shape)
        self.assertTrue(np.isnan(reconstructed[:5]).all())
        assert_allclose(reconstructed[5:], points[5:], rtol=1e-9, atol=1e-9)

    def test_triangulate_single_point(self):
        '''Conserva las dimensiones con una sola correspondencia.'''
        projection1, projection2, points, observation1, observation2 = self._camera_scene()
        reconstructed = triangulacion.triangulate(
            projection1, projection2, observation1[:1], observation2[:1]
        )
        self.assertEqual(reconstructed.shape, (1, 3))
        assert_allclose(reconstructed, points[:1], rtol=1e-9, atol=1e-9)

    def test_reprojection_errors_pixel_distance_and_nan(self):
        '''Mide distancia euclidea en pixeles y propaga faltantes.'''
        projection1, _, points, observations, _ = self._camera_scene()
        observations[0] += [3.0, 4.0]
        observations[1] += [-6.0, 8.0]
        observations[2, 0] = np.nan
        observations[3, 1] = np.nan
        points[4, 2] = np.nan
        errors = triangulacion.reprojection_errors(projection1, points, observations)
        self.assertEqual(errors.shape, (len(points),))
        assert_allclose(errors[:2], [5.0, 10.0], atol=1e-10)
        self.assertTrue(np.isnan(errors[2:5]).all())
        assert_allclose(errors[5:], 0.0, atol=1e-10)

    def test_bone_lengths_euclidean_and_missing_endpoints(self):
        '''Calcula huesos en 3D y aisla las puntas faltantes.'''
        points = np.array([
            [[0.0, 0.0, 0.0], [3.0, 4.0, 0.0], [3.0, 4.0, 12.0]],
            [[1.0, 2.0, 3.0], [1.0, 2.0, 3.0], [1.0, 2.0, 5.0]],
            [[np.nan, 0.0, 0.0], [3.0, 4.0, 0.0], [3.0, 4.0, 12.0]],
            [[0.0, 0.0, 0.0], [3.0, 4.0, 0.0], [3.0, 4.0, np.nan]],
        ])
        lengths = triangulacion.bone_lengths(points, [(0, 1), (1, 2), (0, 2)])
        expected = np.array([
            [5.0, 12.0, 13.0], [0.0, 2.0, 2.0],
            [np.nan, 12.0, np.nan], [5.0, np.nan, np.nan],
        ])
        self.assertEqual(lengths.shape, (4, 3))
        assert_allclose(lengths, expected, equal_nan=True)

    def test_constant_bones_have_zero_variation(self):
        '''Mantiene largos constantes frente a traslaciones por cuadro.'''
        rng = np.random.default_rng(2601)
        skeleton = np.array([[0.0, 0.0, 0.0], [3.0, 4.0, 0.0], [3.0, 4.0, 12.0]])
        points = skeleton[None] + rng.integers(-10, 10, size=(50, 1, 3))
        lengths = triangulacion.bone_lengths(points, [(0, 1), (1, 2)])
        assert_allclose(lengths, np.tile([5.0, 12.0], (50, 1)))
        variation = triangulacion.bone_variation(lengths)
        self.assertEqual(variation.shape, (2,))
        assert_allclose(variation, 0.0, atol=1e-12)

    def test_bone_variation_exact_iqr_formula_and_nan(self):
        '''Usa cuartiles y mediana por columna ignorando NaN.'''
        lengths = np.array([
            [1.0, 10.0], [2.0, np.nan], [3.0, 20.0],
            [4.0, 30.0], [5.0, 40.0], [np.nan, 50.0],
        ])
        expected = np.array([100.0 * 2.0 / (1.349 * 3.0), 100.0 * 20.0 / (1.349 * 30.0)])
        variation = triangulacion.bone_variation(lengths)
        self.assertEqual(variation.shape, (2,))
        assert_allclose(variation, expected, rtol=1e-12)

    def test_bone_variation_normal_noise_and_five_percent_outliers(self):
        '''Aproxima std/media y resiste un cinco por ciento de cuadros malos.'''
        rng = np.random.default_rng(2602)
        lengths = rng.normal([10.0, 30.0], [0.5, 3.0], size=(20000, 2))
        expected = 100.0 * np.std(lengths, axis=0) / np.mean(lengths, axis=0)
        baseline = triangulacion.bone_variation(lengths)
        assert_allclose(baseline, expected, rtol=0.04)

        corrupted = lengths.copy()
        corrupted[:1000] = [1e6, 1e8]
        robust = triangulacion.bone_variation(corrupted)
        self.assertTrue(np.isfinite(robust).all())
        assert_allclose(robust, baseline, rtol=0.15)

    def test_bone_variation_fewer_than_two_values(self):
        '''Devuelve NaN para cero o un valor y acepta exactamente dos.'''
        lengths = np.array([
            [np.nan, 5.0, 2.0],
            [np.nan, np.nan, 4.0],
            [np.nan, np.nan, np.nan],
        ])
        variation = triangulacion.bone_variation(lengths)
        self.assertEqual(variation.shape, (3,))
        self.assertTrue(np.isnan(variation[:2]).all())
        self.assertAlmostEqual(variation[2], 100.0 / (1.349 * 3.0))


if __name__ == '__main__':
    unittest.main()
