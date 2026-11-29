import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

try:
    import prueba_una_camara
except ImportError as error:
    prueba_una_camara = None
    REFERENCE_IMPORT_ERROR = str(error)
else:
    REFERENCE_IMPORT_ERROR = ''


class TestTandasImport(unittest.TestCase):
    def test_import_does_not_open_videos_or_load_models(self):
        # un proceso nuevo evita que un import previo oculte efectos al importar
        script = '''
import builtins
import sys
from pathlib import Path
from unittest.mock import patch
import cv2

sys.path.insert(0, str(Path.cwd() / 'scripts'))
original_open = builtins.open

def guarded_open(path, *args, **kwargs):
    if isinstance(path, (str, bytes, Path)):
        suffix = Path(str(path)).suffix.lower()
        if suffix in {'.mp4', '.mov', '.avi', '.pt', '.pth', '.onnx', '.h5'}:
            raise AssertionError('import intento leer un video o modelo')
    return original_open(path, *args, **kwargs)

with patch('builtins.open', side_effect=guarded_open), \\
     patch.object(cv2, 'VideoCapture', side_effect=AssertionError('import abrio un video')), \\
     patch.object(cv2.dnn, 'readNet', side_effect=AssertionError('import cargo un modelo')), \\
     patch.object(cv2.dnn, 'readNetFromONNX', side_effect=AssertionError('import cargo un modelo')):
    import triangulacion_tandas as tt
'''
        completed = subprocess.run(
            [sys.executable, '-c', script], capture_output=True, text=True,
            cwd=Path(__file__).resolve().parents[1], timeout=30,
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


class TestTandas(unittest.TestCase):
    def setUp(self):
        import triangulacion_tandas as tt

        self.tt = tt
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def _write_csvs(self, batches=None, shots=None, encoding='utf-8'):
        if batches is None:
            batches = [
                (2, 'perfil2.mp4', 'atras2.mov', 'Lateral, plano abierto', '1.25'),
                (1, 'perfil1.mp4', 'atras1.mov', 'Esquina, fondo fijo', '-2.5'),
            ]
        if shots is None:
            shots = [(2, '8.5'), (1, '4.0'), (2, '2.0'), (1, '1.5')]
        batches_path = self.folder / 'tandas.csv'
        shots_path = self.folder / 'tiros.csv'
        batch_header = ['tanda', 'archivo_perfil', 'archivo_trasera', 'posicion_variable', 'desfase_trasera_s']

        for path, header, rows in (
            (batches_path, batch_header, batches),
            (shots_path, ['tanda', 'suelta_perfil_s'], shots),
        ):
            with path.open('w', encoding=encoding, newline='') as stream:
                writer = csv.writer(stream)
                writer.writerow(header)
                writer.writerows(rows)
        return batches_path, shots_path

    def test_focal_constant_and_orientation_use_long_side(self):
        self.assertEqual(self.tt.LADO_LARGO_EQUIVALENTE_MM, 34.616)
        expected = 26. / 34.616 * 1920

        for size in ((1920, 1080), (1080, 1920)):
            with self.subTest(size=size):
                self.assertAlmostEqual(self.tt.focal_ficha(26., size), expected)

    def test_focal_scales_with_equivalent_focal_and_resolution(self):
        self.assertAlmostEqual(self.tt.focal_ficha(34.616, (640, 480)), 640.)
        self.assertAlmostEqual(self.tt.focal_ficha(69.232, (480, 640)), 1280.)

    def test_focal_rejects_nonpositive_and_nonfinite_values(self):

        for value in (0., -1., np.nan, np.inf, -np.inf):
            with self.subTest(focal=value), self.assertRaises(ValueError):
                self.tt.focal_ficha(value, (640, 480))

            for size in ((value, 480), (640, value)):
                with self.subTest(size=size), self.assertRaises(ValueError):
                    self.tt.focal_ficha(26., size)

    def test_csv_orders_batches_and_shots_with_bom_and_quoted_commas(self):

        for encoding in ('utf-8', 'utf-8-sig'):
            with self.subTest(encoding=encoding):
                paths = self._write_csvs(encoding=encoding)
                batches = self.tt.leer_tandas(*paths)
                self.assertEqual(batches, [
                    {'tanda': 1, 'perfil': 'perfil1.mp4', 'atras': 'atras1.mov',
                     'desfase_atras_s': -2.5, 'sueltas_perfil_s': [1.5, 4.]},
                    {'tanda': 2, 'perfil': 'perfil2.mp4', 'atras': 'atras2.mov',
                     'desfase_atras_s': 1.25, 'sueltas_perfil_s': [2., 8.5]},
                ])

                for batch in batches:
                    self.assertIsInstance(batch['tanda'], int)
                    self.assertIsInstance(batch['desfase_atras_s'], float)
                    self.assertIsInstance(batch['sueltas_perfil_s'], list)
                    self.assertTrue(all(isinstance(value, float) for value in batch['sueltas_perfil_s']))

    def test_csv_filters_optional_batch_subset(self):
        paths = self._write_csvs()
        batches = self.tt.leer_tandas(*paths, tandas=[2])
        self.assertEqual([batch['tanda'] for batch in batches], [2])
        self.assertEqual(batches[0]['sueltas_perfil_s'], [2., 8.5])
        ordered = self.tt.leer_tandas(*paths, tandas=[2, 1])
        self.assertEqual([batch['tanda'] for batch in ordered], [1, 2])

    def test_csv_rejects_batch_without_shots(self):
        paths = self._write_csvs(shots=[(1, '2.0')])
        with self.assertRaises(ValueError):
            self.tt.leer_tandas(*paths)

    def test_csv_rejects_shot_from_unknown_batch(self):
        paths = self._write_csvs(shots=[(1, '2.0'), (2, '3.0'), (99, '4.0')])
        with self.assertRaises(ValueError):
            self.tt.leer_tandas(*paths)

    def test_csv_rejects_nonfinite_offsets(self):

        for value in ('nan', 'inf', '-inf'):
            with self.subTest(value=value):
                paths = self._write_csvs(
                    batches=[(1, 'p.mp4', 'a.mov', 'Lateral, lejos', value)],
                    shots=[(1, '2.0')],
                )
                with self.assertRaises(ValueError):
                    self.tt.leer_tandas(*paths)

    def test_csv_rejects_nonfinite_releases(self):

        for value in ('nan', 'inf', '-inf'):
            with self.subTest(value=value):
                paths = self._write_csvs(shots=[(1, value), (2, '2.0')])
                with self.assertRaises(ValueError):
                    self.tt.leer_tandas(*paths)

    def test_profile_windows_sort_and_merge_overlaps_transitively(self):
        windows = self.tt.ventanas_perfil([5., 1., 2.5, 3.5, 9.], 1., 1.)
        np.testing.assert_allclose(windows, [(0., 6.), (8., 10.)])

    def test_profile_windows_merge_touching_endpoints(self):
        windows = self.tt.ventanas_perfil([5., 1., 3.], 1., 1.)
        np.testing.assert_allclose(windows, [(0., 6.)])

    def test_profile_windows_clip_start_at_zero(self):
        windows = self.tt.ventanas_perfil([0.2, 4.], 1., 0.5)
        np.testing.assert_allclose(windows, [(0., 0.7), (3., 4.5)])

    def test_profile_windows_empty(self):
        self.assertEqual(self.tt.ventanas_perfil([], 1., 0.5), [])

    def test_rear_windows_positive_offset_is_added(self):
        windows = self.tt.ventanas_atras([(0., 1.), (3., 4.)], 2.5)
        np.testing.assert_allclose(windows, [(2.5, 3.5), (5.5, 6.5)])

    def test_rear_windows_negative_offset_clips_and_discards(self):
        windows = self.tt.ventanas_atras([(0., 1.), (2., 4.), (6., 7.)], -3.)
        np.testing.assert_allclose(windows, [(0., 1.), (3., 4.)])

    def test_rear_windows_empty(self):
        self.assertEqual(self.tt.ventanas_atras([], -3.), [])

    def test_pairing_adds_positive_offset(self):
        profile, rear = self.tt.emparejar(np.array([0., 1., 2.]), np.array([2., 3., 4.]), 2.)
        np.testing.assert_array_equal(profile, [0, 1, 2])
        np.testing.assert_array_equal(rear, [0, 1, 2])

    def test_pairing_adds_negative_offset_and_drops_early_frames(self):
        profile, rear = self.tt.emparejar(np.array([0., 1., 2., 3.]), np.array([0., 1., 2.]), -1.)
        np.testing.assert_array_equal(profile, [1, 2, 3])
        np.testing.assert_array_equal(rear, [0, 1, 2])

    def test_pairing_different_steps_and_gaps_uses_half_rear_step(self):
        # paso mediano trasero 0.2; los tiempos 0.6 y 1.15 no tienen pareja cercana
        profile, rear = self.tt.emparejar(
            np.array([0., 0.07, 0.2, 0.6, 0.91, 1.15]),
            np.array([0.3, 0.5, 0.7, 1.3]), 0.3,
        )
        np.testing.assert_array_equal(profile, [0, 1, 2, 4])
        np.testing.assert_array_equal(rear, [0, 0, 1, 3])

    def test_pairing_includes_half_step_boundary_but_rejects_beyond(self):
        profile, rear = self.tt.emparejar(np.array([0.5, 1.50001]), np.array([0., 1.]), 0.)
        np.testing.assert_array_equal(profile, [0])
        # en el empate cualquiera de los dos cuadros es el mas cercano
        self.assertIn(int(rear[0]), (0, 1))

    def test_pairing_empty_inputs(self):

        for profile_times, rear_times in (([], [0., 1.]), ([0., 1.], []), ([], [])):
            with self.subTest(profile=profile_times, rear=rear_times):
                profile, rear = self.tt.emparejar(np.array(profile_times), np.array(rear_times), 1.)
                self.assertEqual(len(profile), 0)
                self.assertEqual(len(rear), 0)

    def test_pairing_single_rear_frame_requires_exact_match(self):
        profile, rear = self.tt.emparejar(np.array([0., 0.01, 1.]), np.array([2.]), 2.)
        np.testing.assert_array_equal(profile, [0])
        np.testing.assert_array_equal(rear, [0])

    def test_homographies_multiply_link_on_left_for_each_window(self):
        local = np.array([[1., 0., 2.], [0., 1., -3.], [0., 0., 1.]])
        link = np.array([[2., 0., 5.], [0., 3., 7.], [0.01, 0., 1.]])
        locals_ = np.stack((local, np.eye(3), local))
        links = np.stack((np.eye(3), link))
        composed = self.tt.componer_homografias(locals_, links, np.array([1, 0, 0]))
        expected = np.stack((link @ local, np.eye(3), local))
        self.assertEqual(composed.shape, (3, 3, 3))
        np.testing.assert_allclose(composed, expected)

    def test_homographies_partial_nan_or_missing_window_invalidates_whole_frame(self):
        locals_ = np.repeat(np.eye(3)[None], 5, axis=0)
        links = np.repeat(np.eye(3)[None], 2, axis=0)
        locals_[1, 0, 2] = np.nan
        links[1, 2, 1] = np.nan
        composed = self.tt.componer_homografias(locals_, links, np.array([0, 0, 1, -1, 0]))
        self.assertEqual(composed.shape, (5, 3, 3))
        self.assertTrue(np.isnan(composed[[1, 2, 3]]).all())
        np.testing.assert_allclose(composed[[0, 4]], np.repeat(np.eye(3)[None], 2, axis=0))

    def _save_skeleton(self):
        times = np.array([0.1, 0.2, 0.4])
        points = np.arange(3 * 23 * 3, dtype=float).reshape(3, 23, 3) / 100.
        valid = np.ones((3, 23), dtype=bool)
        valid[0, 2] = False
        valid[1] = False
        valid[2, 22] = False
        rotation = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])
        calibration = {
            'R': rotation, 't': np.array([0.2, 0.3, 0.4]),
            'K1': np.diag([800., 800., 1.]), 'K2': np.diag([1200., 1200., 1.]),
        }
        error_profile = np.arange(69, dtype=float).reshape(3, 23) / 10.
        error_rear = error_profile + 1.
        error_profile[~valid] = np.nan
        error_rear[~valid] = np.nan
        path = self.folder / 'nested' / 'batch' / 'skeleton.npz'
        self.tt.guardar_esqueleto(path, times, points, valid, calibration, error_profile, error_rear)
        return path, times, points, valid, calibration, error_profile, error_rear

    def test_saved_skeleton_keys_shapes_values_and_safe_joint_names(self):
        path, times, points, valid, calibration, error_profile, error_rear = self._save_skeleton()
        self.assertTrue(path.is_file())
        with np.load(path, allow_pickle=False) as saved:
            expected_keys = {
                'times', 'points', 'valid', 'R', 't', 'K1', 'K2',
                'error_perfil', 'error_atras', 'joint_names',
            }
            self.assertTrue(expected_keys.issubset(saved.files))
            np.testing.assert_array_equal(saved['times'], times)
            self.assertEqual(saved['points'].shape, (3, 23, 3))
            np.testing.assert_allclose(saved['points'][valid], points[valid])
            np.testing.assert_array_equal(saved['valid'], valid)
            self.assertEqual(saved['valid'].dtype, np.dtype(bool))

            for key in ('R', 't', 'K1', 'K2'):
                np.testing.assert_array_equal(saved[key], calibration[key])

            for key, expected in (('error_perfil', error_profile), ('error_atras', error_rear)):
                self.assertEqual(saved[key].shape, (3, 23))
                np.testing.assert_allclose(saved[key], expected, equal_nan=True)

            names = saved['joint_names']
            self.assertEqual(names.shape, (23,))
            self.assertTrue(all(isinstance(name, (str, bytes)) and len(name) > 0 for name in names))

    @unittest.skipUnless(prueba_una_camara is not None, f'dependencias de referencia ausentes: {REFERENCE_IMPORT_ERROR}')
    def test_saved_skeleton_can_be_loaded_by_single_camera_reference(self):
        path, times, points, valid, calibration, _, _ = self._save_skeleton()
        reference = prueba_una_camara.cargar_referencia(path)
        expected_profile = np.where(valid[:, :17, None], points[:, :17], np.nan)
        expected_rear = expected_profile @ calibration['R'].T
        self.assertEqual(set(reference), {'perfil', 'atras'})

        for key, expected in (('perfil', expected_profile), ('atras', expected_rear)):
            actual_times, actual_points = reference[key]
            np.testing.assert_array_equal(actual_times, times)
            self.assertEqual(actual_points.shape, (3, 17, 3))
            np.testing.assert_allclose(actual_points, expected, equal_nan=True)


if __name__ == '__main__':
    unittest.main()
