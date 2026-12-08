import math
import sys
import unittest
from copy import deepcopy
from pathlib import Path

import numpy as np
import torch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'docs/piloto/llegada-temporal'))

import temporal


class LlegadaTemporalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def _shot(self):
        times = np.arange(181, dtype=float) / 60
        return {
            'tiempos': times, 'suelta_s': 1.5,
            'canales': {'rodilla': 80 + 12 * times, 'pelvis': 2 + 3 * times,
                        'muneca': 10 - 2 * times},
        }

    def _steps(self, offsets_ms, channels=1, seed=0, noise=0.005):
        rng = np.random.default_rng(seed)
        relative = np.linspace(-1, 0.5, 46)
        offsets = np.asarray(offsets_ms)[:, None] / 1000
        # la rampa corta permite representar eventos entre cuadros sin escalones ambiguos
        base = np.clip((relative[None, :] - offsets) / 0.04 + 0.5, 0, 1)
        features = np.repeat(base[:, None, :], channels, axis=1)
        features += rng.normal(0, noise, features.shape)
        return features.astype(np.float32)

    def _assert_predictions(self, predictor, features, classification=False):
        self.assertTrue(callable(predictor))
        predicted = predictor(features)
        self.assertIsInstance(predicted, np.ndarray)
        self.assertEqual(predicted.shape, (len(features),))
        self.assertTrue(np.isfinite(predicted).all())
        if classification:
            self.assertTrue(((predicted >= 0) & (predicted <= 1)).all())
        return predicted

    def test_constants(self):
        self.assertEqual(temporal.MARGEN_MS, 100.0)
        self.assertEqual(temporal.HZ, 30)
        self.assertEqual(temporal.ANTES_S, 1.0)
        self.assertEqual(temporal.DESPUES_S, 0.5)
        self.assertEqual(temporal.CANALES, ('rodilla', 'pelvis', 'muneca'))
        self.assertEqual(temporal.CONTEOS, (
            'total', 'aciertos', 'falsos_avisos', 'omisiones',
            'sentido_opuesto', 'abstenciones',
        ))

    def test_grid_includes_endpoints_zero_and_uniform_steps(self):
        relative = temporal.rejilla()
        self.assertIsInstance(relative, np.ndarray)
        self.assertEqual(relative.shape, (46,))
        np.testing.assert_allclose(relative, np.linspace(-1, 0.5, 46), atol=1e-9)
        self.assertLess(abs(relative[30]), 1e-9)
        self.assertTrue((np.diff(relative) > 0).all())
        np.testing.assert_allclose(temporal.rejilla(antes_s=0.5, despues_s=0.25, hz=4),
                                   [-0.5, -0.25, 0, 0.25], atol=1e-9)
        np.testing.assert_allclose(temporal.rejilla(antes_s=0, despues_s=0, hz=30), [0])

    def test_resampling_interpolates_at_center_and_preserves_inputs(self):
        times = np.array([1.0, 1.0625, 1.125])
        values = np.array([2.0, 4.0, 8.0])
        relative = np.array([-0.0625, -0.03125, 0, 0.03125, 0.0625])
        before = [array.copy() for array in (times, values, relative)]
        sampled = temporal.remuestrear(times, values, 1.0625, rel=relative)
        self.assertIsInstance(sampled, np.ndarray)
        np.testing.assert_allclose(sampled, [2, 3, 4, 6, 8])

        for actual, original in zip((times, values, relative), before):
            np.testing.assert_array_equal(actual, original)

    def test_resampling_default_grid(self):
        times = np.arange(121) / 60
        sampled = temporal.remuestrear(times, 5 + 2 * times, 1.0)
        self.assertEqual(sampled.shape, (46,))
        np.testing.assert_allclose(sampled, 7 + 2 * temporal.rejilla(), atol=1e-9)

    def test_resampling_gaps_keep_exact_samples_but_never_extrapolate(self):
        times = np.array([0, 0.0625, 0.125, 0.5, 0.5625])
        values = np.array([0, 2, 4, 16, 18], dtype=float)
        queries = np.array([-0.01, 0, 0.03125, 0.125, 0.25, 0.5, 0.53125, 0.6])
        sampled = temporal.remuestrear(times, values, 0, rel=queries)
        np.testing.assert_allclose(sampled, [np.nan, 0, 1, 4, np.nan, 16, 17, np.nan],
                                   equal_nan=True)
        np.testing.assert_allclose(
            temporal.remuestrear(times, values, 0, rel=np.array([0.25]), max_hueco_s=0.375),
            [8],
        )

    def test_resampling_ignores_nonfinite_pairs_and_uses_finite_range(self):
        times = np.array([-0.0625, 0, 0.03125, 0.0625, 0.125, 0.1875, 0.25])
        values = np.array([np.nan, 0, np.inf, 2, np.nan, 6, -np.inf])
        sampled = temporal.remuestrear(times, values, 0, rel=times)
        np.testing.assert_allclose(sampled, [np.nan, 0, 1, 2, np.nan, 6, np.nan],
                                   equal_nan=True)
        sampled = temporal.remuestrear(
            np.array([0, 0.0625, np.nan, np.inf]), np.array([0, 2, 99, 99]),
            0, rel=np.array([0.03125, 0.1]),
        )
        np.testing.assert_allclose(sampled, [1, np.nan], equal_nan=True)

    def test_resampling_empty_single_and_all_missing(self):

        for times, values, expected in [
            ([], [], [np.nan] * 3),
            ([0], [7], [np.nan, 7, np.nan]),
            ([0, 0.1], [np.nan, np.nan], [np.nan] * 3),
        ]:
            with self.subTest(times=times, values=values):
                sampled = temporal.remuestrear(np.array(times), np.array(values), 0,
                                               rel=np.array([-0.01, 0, 0.01]))
                np.testing.assert_allclose(sampled, expected, equal_nan=True)

    def test_series_channel_order_relative_heights_and_frame_shifts(self):
        shot = self._shot()
        before = deepcopy(shot)
        relative = temporal.rejilla()

        for frames, fps in [(0, 60), (2, 60), (-3, 30)]:
            with self.subTest(frames=frames, fps=fps):
                features = temporal.serie(shot, corrimiento_cuadros=frames, fps_origen=fps)
                self.assertIsInstance(features, np.ndarray)
                self.assertEqual(features.shape, (3, 46))
                center = 1.5 + frames / fps
                np.testing.assert_allclose(features[0], 80 + 12 * (center + relative))
                np.testing.assert_allclose(features[1], 3 * relative, atol=1e-9)
                np.testing.assert_allclose(features[2], -2 * relative, atol=1e-9)
        np.testing.assert_allclose(temporal.serie(shot, corrimiento_cuadros=2),
                                   temporal.serie(shot, corrimiento_cuadros=2, fps_origen=60))
        self.assertEqual(shot['suelta_s'], before['suelta_s'])
        np.testing.assert_array_equal(shot['tiempos'], before['tiempos'])

        for channel in shot['canales']:
            np.testing.assert_array_equal(shot['canales'][channel], before['canales'][channel])

    def test_series_missing_center_invalidates_only_its_height_channel(self):

        for missing in ('pelvis', 'muneca'):
            with self.subTest(missing=missing):
                shot = self._shot()
                shot['canales'][missing][87:94] = np.nan
                features = temporal.serie(shot)
                index = temporal.CANALES.index(missing)
                self.assertTrue(np.isnan(features[index]).all())
                self.assertTrue(np.isfinite(np.delete(features, index, axis=0)).all())

    def test_series_preserves_missing_samples_away_from_center(self):
        shot = self._shot()
        shot['canales']['rodilla'][40:50] = np.nan
        features = temporal.serie(shot)
        self.assertTrue(np.isnan(features[0]).any())
        self.assertTrue(np.isfinite(features[1:]).all())

    def test_complete_checks_all_channels_and_times(self):
        features = np.zeros((4, 3, 46))
        features[1, 0, 0] = np.nan
        features[2, 2, -1] = np.nan
        before = features.copy()
        complete = temporal.completa(features)
        self.assertIsInstance(complete, np.ndarray)
        self.assertEqual(complete.dtype, np.dtype(bool))
        np.testing.assert_array_equal(complete, [True, False, False, True])
        np.testing.assert_array_equal(features, before)
        self.assertEqual(temporal.completa(np.empty((0, 3, 46))).shape, (0,))

    def test_normalization_uses_training_statistics_per_channel_and_copies(self):
        train = np.array([[[1, 3], [10, 14], [7, 7]],
                          [[5, np.nan], [18, 22], [7, 7]]], dtype=float)
        valid = np.array([[[7, np.nan], [26, 30], [8, 9]]], dtype=float)
        extra = np.array([[[-1, 3], [2, 6], [6, 7]]], dtype=float)
        originals = [array.copy() for array in (train, valid, extra)]
        normalized = temporal.normalizar(train, valid, extra)
        self.assertIsInstance(normalized, tuple)
        self.assertEqual(len(normalized), 3)
        mean = np.array([3, 16, 7])[None, :, None]
        scale = np.array([np.sqrt(8 / 3), np.sqrt(20), 1])[None, :, None]

        for actual, source, original in zip(normalized, (train, valid, extra), originals):
            self.assertIsInstance(actual, np.ndarray)
            np.testing.assert_allclose(actual, (original - mean) / scale, equal_nan=True)
            self.assertFalse(np.shares_memory(actual, source))
            np.testing.assert_array_equal(source, original)
        train_only = temporal.normalizar(train)
        self.assertIsInstance(train_only, tuple)
        self.assertEqual(len(train_only), 1)
        np.testing.assert_allclose(train_only[0], normalized[0], equal_nan=True)

    def test_offset_notice_exact_boundaries_missing_and_custom_margin(self):

        for margin in (100, 25, 0):

            for value, expected in [(-margin - 0.001, 'tardia'), (-margin, 'en rango'),
                                    (0, 'en rango'), (margin, 'en rango'),
                                    (margin + 0.001, 'temprana'), (None, None), (math.nan, None)]:
                with self.subTest(margin=margin, value=value):
                    self.assertEqual(temporal.aviso_desfase(value, margen=margin), expected)
        self.assertEqual(temporal.aviso_desfase(100), 'en rango')
        self.assertEqual(temporal.aviso_desfase(100.001), 'temprana')
        self.assertEqual(temporal.aviso_desfase(-100.001), 'tardia')

    def test_interval_distance_includes_both_boundaries_and_point_interval(self):

        for value, expected in [(-50, 25), (-25, 0), (0, 0), (75, 0), (90, 15)]:
            with self.subTest(value=value):
                self.assertEqual(temporal.distancia_intervalo(value, -25, 75), expected)
        self.assertEqual(temporal.distancia_intervalo(12, 12, 12), 0)
        self.assertEqual(temporal.distancia_intervalo(10, 12, 12), 2)

    def test_interval_distance_abstains_if_any_argument_is_missing(self):

        for index in range(3):

            for missing in (None, math.nan):
                arguments = [0, -25, 75]
                arguments[index] = missing
                with self.subTest(index=index, missing=missing):
                    self.assertIsNone(temporal.distancia_intervalo(*arguments))

    def test_result_all_class_notice_combinations(self):
        notices = ('en rango', 'temprana', 'tardia', None)
        expected = {
            'habitual': ('aciertos', 'falsos_avisos', 'falsos_avisos', 'abstenciones'),
            'temprana': ('omisiones', 'aciertos', 'sentido_opuesto', 'abstenciones'),
            'tardia': ('omisiones', 'sentido_opuesto', 'aciertos', 'abstenciones'),
        }

        for label, categories in expected.items():

            for notice, category in zip(notices, categories):
                with self.subTest(label=label, notice=notice):
                    self.assertEqual(temporal.resultado(label, notice), category)

    def test_vote_majorities_abstentions_and_order_independent_ties(self):
        cases = [
            ([], None), ([None, None], None), ([None, 'temprana'], 'temprana'),
            (['tardia', 'temprana', 'temprana', None], 'temprana'),
            (['tardia', 'en rango', None], 'en rango'),
            (['temprana', 'en rango'], 'en rango'),
            (['temprana', 'tardia'], 'tardia'),
            (['temprana', 'tardia', 'en rango'], 'en rango'),
            (['temprana', 'temprana', 'tardia', 'tardia', 'en rango'], 'tardia'),
        ]

        for notices, expected in cases:
            before = notices.copy()
            with self.subTest(notices=notices):
                self.assertEqual(temporal.votar(notices), expected)
                self.assertEqual(temporal.votar(list(reversed(notices))), expected)
                self.assertEqual(notices, before)

    def test_network_public_forward_shape(self):

        for channels, length, batch in [(1, 46, 1), (3, 46, 4), (2, 31, 2)]:
            with self.subTest(channels=channels, length=length, batch=batch):
                network = temporal.RedTemporal(channels, length)
                self.assertIsInstance(network, torch.nn.Module)
                features = torch.zeros(batch, channels, length, dtype=torch.float32)
                with torch.no_grad():
                    predicted = network(features)
                self.assertIsInstance(predicted, torch.Tensor)
                self.assertEqual(tuple(predicted.shape), (batch,))
                self.assertTrue(torch.isfinite(predicted).all().item())

    def test_training_rejects_unknown_task_nan_and_single_class(self):
        features = self._steps([-200, 200, -150, 150])
        labels = np.array([True, False, True, False])
        with self.assertRaises(ValueError):
            temporal.entrenar(features, labels, 'otra', epocas=1)

        for task in ('clasificacion', 'regresion'):
            dirty = features.copy()
            dirty[0, 0, 4] = np.nan
            with self.subTest(task=task), self.assertRaises(ValueError):
                temporal.entrenar(dirty, labels, task, epocas=1)

        for label in (True, False):
            with self.subTest(label=label), self.assertRaises(ValueError):
                temporal.entrenar(features, np.full(4, label), 'clasificacion', epocas=1)

    def test_classifier_learns_event_order_on_new_noisy_series(self):
        offsets = np.tile([-250, 250, -200, 200, -150, 150, -100, 100, -300, 300], 2)
        train = self._steps(offsets, seed=10)
        labels = offsets < 0
        before = train.copy(), labels.copy()
        predictor = temporal.entrenar(train, labels, 'clasificacion', semilla=7,
                                      epocas=300, desplazamiento=0)
        query_offsets = np.array([-275, 275, -225, 225, -175, 175, -125, 125, -280, 280])
        query = self._steps(query_offsets, seed=11)
        predicted = self._assert_predictions(predictor, query, classification=True)
        self.assertGreaterEqual(np.mean((predicted >= 0.5) == (query_offsets < 0)), 0.9)
        np.testing.assert_array_equal(train, before[0])
        np.testing.assert_array_equal(labels, before[1])

    def test_regressor_learns_milliseconds_and_recentered_events(self):
        offsets = np.linspace(-300, 300, 25)
        train = self._steps(offsets, channels=3, seed=20)
        labels = offsets.astype(np.float32)
        before = train.copy(), labels.copy()
        predictor = temporal.entrenar(train, labels, 'regresion', semilla=3,
                                      epocas=400, desplazamiento=2)
        query_offsets = np.array([-275, -225, -175, -125, -75, -25, 25, 75, 125, 175, 225, 275])
        query = self._steps(query_offsets, channels=3, seed=21)
        predicted = self._assert_predictions(predictor, query)
        self.assertLess(np.mean(np.abs(predicted - query_offsets)), 60)
        # recentrada dos muestras mas tarde, la misma trayectoria debe dar un desfase menor
        initial = self._steps([-100, 0, 100], channels=3, noise=0)
        later = self._steps(np.array([-100, 0, 100]) - 2 * 1000 / 30,
                            channels=3, noise=0)
        change = predictor(later) - predictor(initial)
        self.assertLess(np.mean(np.abs(change + 2 * 1000 / 30)), 60)
        self.assertLess(float(np.mean(change)), 0)
        np.testing.assert_array_equal(train, before[0])
        np.testing.assert_array_equal(labels, before[1])

    def test_training_is_deterministic_for_each_task(self):
        offsets = np.array([-200, 200, -100, 100, -250, 250])
        features = self._steps(offsets, channels=3, seed=31)
        query = self._steps([-150, 150], channels=3, seed=32)

        for task in ('clasificacion', 'regresion'):
            labels = offsets < 0 if task == 'clasificacion' else offsets.astype(np.float32)
            with self.subTest(task=task):
                first = temporal.entrenar(features, labels, task, semilla=17, epocas=5)
                first_prediction = self._assert_predictions(first, query, task == 'clasificacion')
                temporal.entrenar(features, labels, task, semilla=99, epocas=1)
                second = temporal.entrenar(features, labels, task, semilla=17, epocas=5)
                np.testing.assert_array_equal(first_prediction, second(query))
                np.testing.assert_array_equal(first_prediction, first(query))

    def test_training_normalizes_raw_channels_and_prediction_is_batch_independent(self):
        offsets = np.array([-200, 200, -100, 100, -250, 250])
        features = self._steps(offsets, channels=3, seed=40)
        query = self._steps([-175, 175, 0], channels=3, seed=41)
        scale = np.array([2, 4, 8], dtype=np.float32)[None, :, None]
        bias = np.array([10, -20, 100], dtype=np.float32)[None, :, None]

        for task in ('clasificacion', 'regresion'):
            labels = offsets < 0 if task == 'clasificacion' else offsets.astype(np.float32)
            with self.subTest(task=task):
                first = temporal.entrenar(features, labels, task, semilla=5,
                                          epocas=5, desplazamiento=0)
                second = temporal.entrenar(features * scale + bias, labels, task,
                                           semilla=5, epocas=5, desplazamiento=0)
                predicted = first(query)
                np.testing.assert_allclose(second(query * scale + bias), predicted,
                                           atol=1e-3, rtol=1e-3)
                separate = np.concatenate([first(query[index:index + 1]) for index in range(3)])
                np.testing.assert_allclose(separate, predicted, atol=1e-5, rtol=1e-5)

    def test_validation_keeps_reserved_shooter_out_for_every_seed(self):
        shots = [{'tiro': f'{shooter}-{index}', 'tirador': shooter, 'usable': index == 0,
                  'extra': f'metadata-{index}'}
                 for shooter in ('P3', 'P1', 'P2') for index in range(2)]
        before = deepcopy(shots)
        calls = []

        def factory(training, seed):
            train_shooters = {shot['tirador'] for shot in training}
            self.assertEqual(len(train_shooters), 2)
            reserved = ({'P1', 'P2', 'P3'} - train_shooters).pop()
            self.assertEqual(training, [shot for shot in shots
                                        if shot['tirador'] != reserved and shot['usable']])
            calls.append((reserved, seed))

            def predict(shot):
                self.assertEqual(shot['tirador'], reserved)
                self.assertNotIn(shot['tiro'], {row['tiro'] for row in training})
                return (shot['tiro'], seed)

            return predict

        rows = temporal.validar_por_tirador(shots, factory, semillas=(7, 2),
                                            entrenable=lambda shot: shot['usable'])
        self.assertIsInstance(rows, list)
        self.assertEqual(calls, [(shooter, seed) for shooter in ('P1', 'P2', 'P3')
                                 for seed in (7, 2)])
        self.assertEqual(len(rows), 12)
        originals = {shot['tiro']: shot for shot in shots}
        self.assertEqual({(row['tiro'], row['semilla']) for row in rows},
                         {(shot['tiro'], seed) for shot in shots for seed in (7, 2)})

        for row in rows:
            original = originals[row['tiro']]
            self.assertIsNot(row, original)
            self.assertEqual(row, dict(original, semilla=row['semilla'],
                                       tirador_reservado=original['tirador'],
                                       valor=(original['tiro'], row['semilla'])))
        self.assertEqual(shots, before)

    def test_validation_defaults_use_all_training_shots_and_seed_zero(self):
        shots = [{'tiro': 'b', 'tirador': 'P2'}, {'tiro': 'a', 'tirador': 'P1'}]
        calls = []

        def factory(training, seed):
            calls.append((deepcopy(training), seed))
            return lambda shot: None

        rows = temporal.validar_por_tirador(shots, factory)
        self.assertEqual(calls, [([shots[0]], 0), ([shots[1]], 0)])
        self.assertEqual([row['tirador_reservado'] for row in rows], ['P1', 'P2'])
        self.assertTrue(all(row['semilla'] == 0 and row['valor'] is None for row in rows))

    def test_validation_rejects_empty_training_for_any_reserved_shooter(self):
        cases = [([{'tiro': 'a', 'tirador': 'P1'}], None),
                 ([{'tiro': 'a', 'tirador': 'P1'}, {'tiro': 'b', 'tirador': 'P2'}],
                  lambda shot: False),
                 ([{'tiro': 'a', 'tirador': 'P1'}, {'tiro': 'b', 'tirador': 'P2'}],
                  lambda shot: shot['tirador'] == 'P1')]

        for shots, trainable in cases:
            with self.subTest(shots=shots, trainable=trainable), self.assertRaises(ValueError):
                temporal.validar_por_tirador(shots, lambda training, seed: lambda shot: 0,
                                             entrenable=trainable)

    def test_counts_partition_methods_shooters_classes_and_all_outcomes(self):
        rows = [{'metodo': method, 'tirador': shooter, 'clase': label, 'aviso': notice}
                for method in ('regla', 'red') for shooter in ('P1', 'P2')
                for label in ('habitual', 'temprana', 'tardia', None)
                for notice in ('en rango', 'temprana', 'tardia', None)]
        rows.append({'metodo': 'red', 'tirador': 'P2', 'clase': 'temprana', 'aviso': 'temprana'})
        before = deepcopy(rows)
        counted = temporal.contar(rows)
        expected_keys = {(method, shooter, label) for method in ('regla', 'red')
                         for shooter in ('P1', 'P2') for label in ('habitual', 'temprana', 'tardia')}
        self.assertEqual(set(counted), expected_keys)

        for key in expected_keys:
            expected = dict(total=4, aciertos=1, falsos_avisos=0, omisiones=1,
                            sentido_opuesto=1, abstenciones=1)
            if key[2] == 'habitual':
                expected.update(falsos_avisos=2, omisiones=0, sentido_opuesto=0)
            if key == ('red', 'P2', 'temprana'):
                expected.update(total=5, aciertos=2)
            self.assertEqual(counted[key], expected)

            for value in counted[key].values():
                self.assertIs(type(value), int)
        self.assertEqual(rows, before)

    def test_counts_empty_and_unconfirmed_only(self):
        self.assertEqual(temporal.contar([]), {})
        self.assertEqual(temporal.contar([
            {'metodo': 'red', 'tirador': 'P1', 'clase': None, 'aviso': 'temprana'},
        ]), {})


if __name__ == '__main__':
    unittest.main()
