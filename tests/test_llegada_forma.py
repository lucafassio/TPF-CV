import math
import sys
import unittest
from copy import deepcopy
from itertools import combinations
from pathlib import Path

import numpy as np
import torch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'docs/piloto/llegada-temporal'))
sys.path.insert(0, str(REPO / 'docs/piloto/llegada-forma'))

import forma
import temporal


class LlegadaFormaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous_threads = torch.get_num_threads()
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        torch.set_num_threads(cls.previous_threads)

    def _curve(self):
        relative = np.array([-1, -.75, -.5, -.25, 0, .25, .5])
        features = np.array([
            [80, 60, 70, 100, 150, 160, 155],
            [0, 0, 0, 0, 0, 0, 0],
            [-2, -2, -1, -.5, 0, .5, 1],
        ], dtype=float)
        return features, relative

    def _measurements(self):
        return {
            'fondo_rodilla': 60., 'meseta_rodilla': 160., 'amplitud_extension': 100.,
            'fin_rodilla_ms': -50., 'duracion_extension_ms': 700.,
            'velocidad_maxima': 200., 'momento_velocidad_ms': -125.,
            'inicio_muneca_ms': -700.,
        }

    def _steps(self, offsets_ms, channels=1):
        relative = temporal.rejilla()
        offsets = np.asarray(offsets_ms)[:, None] / 1000
        ramps = np.clip((relative[None, :] - offsets) / .04 + .5, 0, 1)
        return np.repeat(ramps[:, None, :], channels, axis=1).astype(np.float32)

    def _assert_predictions(self, predictor, features, values):
        self.assertTrue(callable(predictor))
        predictions = predictor(features, values)
        self.assertIsInstance(predictions, np.ndarray)
        self.assertEqual(predictions.shape, (len(features),))
        self.assertTrue(np.issubdtype(predictions.dtype, np.floating))
        self.assertTrue(np.isfinite(predictions).all())
        return predictions

    def test_constants_and_group_order(self):
        expected = {
            'tiempos': ('pico_ms', 'meseta_ms', 'pelvis_ms'),
            'forma': ('fondo_rodilla', 'meseta_rodilla', 'amplitud_extension'),
            'velocidad': ('velocidad_maxima', 'momento_velocidad_ms', 'duracion_extension_ms'),
            'encadenamiento': ('rodilla_pelvis_ms', 'piernas_muneca_ms'),
        }
        self.assertIsInstance(forma.GRUPOS, dict)
        self.assertEqual(list(forma.GRUPOS.items()), list(expected.items()))
        self.assertEqual(forma.VARIABLES, tuple(name for group in expected.values() for name in group))
        self.assertEqual(forma.RELATIVAS_SUELTA,
                         ('pico_ms', 'meseta_ms', 'pelvis_ms', 'momento_velocidad_ms'))
        self.assertEqual(forma.UMBRAL_EXTENSION, .9)
        self.assertEqual(forma.UMBRAL_MUNECA, .1)
        self.assertEqual(forma.SEMILLAS, tuple(range(20)))
        self.assertEqual(forma.CASI_TODAS, .95)

    def test_combinations_order_custom_empty_and_single_group(self):
        expected = [group for size in range(1, 5) for group in combinations(forma.GRUPOS, size)]
        self.assertEqual(forma.combinaciones(), expected)
        self.assertEqual(len(expected), 15)
        self.assertEqual(forma.combinaciones(('a', 'b')), [('a',), ('b',), ('a', 'b')])
        self.assertEqual(forma.combinaciones(('b', 'a')), [('b',), ('a',), ('b', 'a')])
        self.assertEqual(forma.combinaciones(()), [])
        self.assertEqual(forma.combinaciones(('a',)), [('a',)])

    def test_curve_exact_knee_crossing_and_interpolated_wrist(self):
        features, relative = self._curve()
        before = features.copy(), relative.copy()
        measured = forma.variables_curva(features, rel=relative)
        expected = self._measurements()
        expected.update(fin_rodilla_ms=0., duracion_extension_ms=750.)
        self.assertTrue(set(expected) <= set(measured))

        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertIsInstance(measured[key], float)
                self.assertAlmostEqual(measured[key], value)
        np.testing.assert_array_equal(features, before[0])
        np.testing.assert_array_equal(relative, before[1])

    def test_curve_interpolates_first_knee_crossing(self):
        features, relative = self._curve()
        features[0] = [80, 60, 70, 140, 160, 130, 160]
        measured = forma.variables_curva(features, rel=relative)
        self.assertAlmostEqual(measured['fin_rodilla_ms'], -125.)
        self.assertAlmostEqual(measured['duracion_extension_ms'], 625.)
        self.assertAlmostEqual(measured['velocidad_maxima'], 280.)
        self.assertAlmostEqual(measured['momento_velocidad_ms'], -375.)

    def test_curve_default_grid_and_post_release_peak(self):
        relative = temporal.rejilla()
        features = np.array([100 + 20 * relative, relative, relative])
        default = forma.variables_curva(features)
        explicit = forma.variables_curva(features, rel=relative)
        self.assertEqual(default, explicit)
        self.assertAlmostEqual(default['fondo_rodilla'], 80.)
        self.assertAlmostEqual(default['meseta_rodilla'], 110.)
        self.assertAlmostEqual(default['amplitud_extension'], 30.)
        self.assertAlmostEqual(default['fin_rodilla_ms'], 350.)
        self.assertAlmostEqual(default['duracion_extension_ms'], 1350.)
        self.assertAlmostEqual(default['inicio_muneca_ms'], -900.)

    def test_curve_first_minimum_and_first_tied_maximum_slope(self):
        features, relative = self._curve()
        features[0] = [60, 60, 80, 100, 120, 120, 120]
        measured = forma.variables_curva(features, rel=relative)
        self.assertAlmostEqual(measured['fin_rodilla_ms'], -75.)
        self.assertAlmostEqual(measured['duracion_extension_ms'], 925.)
        self.assertAlmostEqual(measured['velocidad_maxima'], 80.)
        self.assertAlmostEqual(measured['momento_velocidad_ms'], -625.)
        # el primer minimo de muneca sigue siendo el de -1 s
        self.assertAlmostEqual(measured['inicio_muneca_ms'], -700.)

    def test_curve_wrist_exact_crossing_and_knee_minimum_at_release(self):
        features, relative = self._curve()
        features[0] = [100, 90, 80, 70, 60, 100, 160]
        features[2] = [-10, -9, -5, -2, 0, 1, 2]
        measured = forma.variables_curva(features, rel=relative)
        self.assertAlmostEqual(measured['inicio_muneca_ms'], -750.)
        self.assertAlmostEqual(measured['fondo_rodilla'], 60.)
        self.assertAlmostEqual(measured['fin_rodilla_ms'], 1000 * (0.25 + 50 / 60 * .25))
        self.assertAlmostEqual(measured['duracion_extension_ms'], measured['fin_rodilla_ms'])
        self.assertAlmostEqual(measured['velocidad_maxima'], 240.)
        self.assertAlmostEqual(measured['momento_velocidad_ms'], 375.)

    def test_curve_nan_knee_invalidates_only_knee_including_post_release(self):
        knee_keys = set(self._measurements()) - {'inicio_muneca_ms'}

        for index in range(7):
            features, relative = self._curve()
            features[0, index] = np.nan
            with self.subTest(index=index):
                measured = forma.variables_curva(features, rel=relative)

                for key in knee_keys:
                    self.assertTrue(math.isnan(measured[key]), key)
                self.assertAlmostEqual(measured['inicio_muneca_ms'], -700.)

    def test_curve_nan_wrist_and_pelvis_leave_knee_independent(self):
        features, relative = self._curve()
        baseline = forma.variables_curva(features, rel=relative)

        for index in range(5):
            dirty = features.copy()
            dirty[2, index] = np.nan
            with self.subTest(index=index):
                measured = forma.variables_curva(dirty, rel=relative)
                self.assertTrue(math.isnan(measured['inicio_muneca_ms']))

                for key in set(baseline) - {'inicio_muneca_ms'}:
                    self.assertEqual(measured[key], baseline[key])
        features[1] = np.nan
        features[2, 5:] = np.nan
        self.assertEqual(forma.variables_curva(features, rel=relative), baseline)

    def test_curve_zero_amplitude_and_nonpositive_wrist_rise(self):
        features, relative = self._curve()
        features[0] = 80
        features[2] = 0
        measured = forma.variables_curva(features, rel=relative)
        self.assertEqual(measured['fondo_rodilla'], 80.)
        self.assertEqual(measured['meseta_rodilla'], 80.)
        self.assertEqual(measured['amplitud_extension'], 0.)

        for key in ('fin_rodilla_ms', 'duracion_extension_ms', 'velocidad_maxima',
                    'momento_velocidad_ms', 'inicio_muneca_ms'):
            self.assertTrue(math.isnan(measured[key]), key)

    def test_variables_mapping_and_both_leg_orderings(self):

        for pelvis, expected in [(25., -725.), (-100., -650.)]:
            curve = self._measurements()
            rules = {'pico': 20., 'meseta_6': 40., 'pelvis': pelvis}
            before = deepcopy((curve, rules))
            measured = forma.variables(curve, rules)
            self.assertEqual(set(measured), set(forma.VARIABLES))
            self.assertEqual(measured['pico_ms'], 20.)
            self.assertEqual(measured['meseta_ms'], 40.)
            self.assertEqual(measured['pelvis_ms'], pelvis)
            self.assertEqual(measured['rodilla_pelvis_ms'], pelvis + 50.)
            self.assertEqual(measured['piernas_muneca_ms'], expected)

            for key in forma.GRUPOS['forma'] + forma.GRUPOS['velocidad']:
                self.assertEqual(measured[key], curve[key])

            for value in measured.values():
                self.assertIsInstance(value, float)
            self.assertEqual((curve, rules), before)

    def test_variables_missing_rules_and_nan_propagation(self):
        curve = self._measurements()
        missing = forma.variables(curve, dict.fromkeys(('pico', 'meseta_6', 'pelvis')))

        for key in ('pico_ms', 'meseta_ms', 'pelvis_ms', 'rodilla_pelvis_ms', 'piernas_muneca_ms'):
            self.assertTrue(math.isnan(missing[key]), key)

        for key in ('fin_rodilla_ms', 'inicio_muneca_ms'):
            dirty = dict(curve, **{key: math.nan})
            with self.subTest(key=key):
                measured = forma.variables(dirty, {'pico': 10., 'meseta_6': 20., 'pelvis': 30.})
                self.assertTrue(math.isnan(measured['piernas_muneca_ms']))
                if key == 'fin_rodilla_ms':
                    self.assertTrue(math.isnan(measured['rodilla_pelvis_ms']))
                else:
                    self.assertEqual(measured['rodilla_pelvis_ms'], 80.)

    def test_threshold_learns_each_direction_and_discards_nan_pairs(self):

        for labels, expected_direction in [([False, False, True, True], 'mayor'),
                                           ([True, True, False, False], 'menor')]:
            values = np.array([-10., -2., 3., 20., np.nan])
            target = np.array(labels + [not labels[0]])
            threshold, direction = forma.ajustar_umbral_sentido(values, target)
            self.assertEqual(direction, expected_direction)
            self.assertNotIn(threshold, values[:4])
            self.assertGreater(threshold, -2.)
            self.assertLess(threshold, 3.)
            predicted = values[:4] > threshold if direction == 'mayor' else values[:4] < threshold
            np.testing.assert_array_equal(predicted, labels)

    def test_threshold_optimizes_balanced_accuracy_not_raw_accuracy(self):
        values = np.array([0.] * 8 + [1., 2., 3.])
        labels = np.array([False] * 8 + [True, False, False])
        threshold, direction = forma.ajustar_umbral_sentido(values, labels)
        predicted = values > threshold if direction == 'mayor' else values < threshold
        self.assertAlmostEqual((predicted[labels].mean() + (~predicted[~labels]).mean()) / 2, .9)
        self.assertEqual(direction, 'mayor')

    def test_threshold_tie_prefers_greater_and_can_choose_outside_range(self):
        threshold, direction = forma.ajustar_umbral_sentido([5., 5.], [True, False])
        self.assertEqual(direction, 'mayor')
        self.assertNotEqual(threshold, 5.)
        self.assertTrue(math.isfinite(threshold))

    def test_threshold_requires_both_classes_after_discarding_nan(self):

        for values, labels in [([], []), ([np.nan], [True]), ([1, 2], [False, False]),
                               ([1, 2], [True, True]), ([1, np.nan], [True, False])]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                forma.ajustar_umbral_sentido(values, labels)

    def test_pelvis_notice_ranges_boundaries_strict_threshold_and_missing(self):

        for margin in (100., 25., 0.):

            for direction, positive, negative in [('mayor', 6., 4.), ('menor', 4., 6.)]:

                for pelvis, expected in [(margin + .001, 'temprana'),
                                          (-margin - .001, 'tardia')]:
                    with self.subTest(margin=margin, pelvis=pelvis, direction=direction):
                        self.assertEqual(forma.aviso_pelvis_mas(
                            pelvis, None, 5., direction, margen=margin), expected)

                for pelvis in (-margin, 0., margin):

                    for value, expected in [(positive, 'temprana'), (negative, 'en rango'),
                                             (5., 'en rango'), (None, 'en rango'),
                                             (math.nan, 'en rango'), (math.inf, 'en rango'),
                                             (-math.inf, 'en rango')]:
                        with self.subTest(margin=margin, pelvis=pelvis, value=value, direction=direction):
                            self.assertEqual(forma.aviso_pelvis_mas(
                                pelvis, value, 5., direction, margen=margin), expected)

        for pelvis in (None, math.nan):
            self.assertIsNone(forma.aviso_pelvis_mas(pelvis, 6., 5., 'mayor'))
        self.assertEqual(forma.aviso_pelvis_mas(100.001, None, 5., 'mayor'), 'temprana')
        self.assertEqual(forma.aviso_pelvis_mas(100., None, 5., 'mayor'), 'en rango')

    def test_balanced_accuracy_ignores_other_classes_and_counts_abstentions(self):
        labels = ['temprana'] * 2 + ['habitual'] * 4 + ['tardia', None]
        notices = ['temprana', None, 'en rango', 'en rango', 'temprana', 'tardia', None, 'temprana']
        self.assertEqual(forma.exactitud_balanceada(labels, notices), .5)
        self.assertEqual(forma.exactitud_balanceada(['temprana', 'habitual'], [None, None]), 0.)
        self.assertEqual(forma.exactitud_balanceada(['temprana', 'habitual'],
                                                 ['temprana', 'en rango']), 1.)

        for labels in ([], ['habitual'], ['temprana'], ['tardia', None]):
            with self.subTest(labels=labels):
                self.assertIsNone(forma.exactitud_balanceada(labels, ['en rango'] * len(labels)))

    def test_network_forward_shape_with_and_without_variables(self):

        for channels, length, batch, count in [(1, 46, 1, 0), (3, 46, 4, 11), (2, 31, 2, 1)]:
            with self.subTest(channels=channels, length=length, batch=batch, count=count):
                network = forma.RedEventoVariables(channels, length, count, filtros=4, ancho=3)
                self.assertIsInstance(network, torch.nn.Module)
                features = torch.zeros(batch, channels, length)
                values = torch.zeros(batch, count)
                with torch.no_grad():
                    predictions = network(features, values)
                self.assertIsInstance(predictions, torch.Tensor)
                self.assertEqual(tuple(predictions.shape), (batch,))
                self.assertTrue(torch.isfinite(predictions).all().item())

    def test_training_rejects_invalid_shapes_lengths_and_nonfinite_targets(self):
        features = self._steps([-200, 0, 200])
        values = np.zeros((3, 2))
        labels = np.array([-200., 0., 200.])
        dirty_features, dirty_values = features.copy(), values.copy()
        dirty_features[0, 0, 0] = np.nan
        dirty_values[0, 0] = np.nan
        cases = [
            (features[0], values, labels), (features[..., None], values, labels),
            (features[:0], values[:0], labels[:0]), (dirty_features, values, labels),
            (features, dirty_values, labels), (features, values[:, 0], labels),
            (features, values[..., None], labels), (features, values[:2], labels),
            (features, values, labels[:2]),
        ]

        for invalid in (math.nan, math.inf, -math.inf):
            cases.append((features, values, np.array([invalid, 0., 200.])))

        for index, (curves, extra, target) in enumerate(cases):
            with self.subTest(index=index), self.assertRaises(ValueError):
                forma.entrenar_evento(curves, extra, target, epocas=1)

    def test_training_predictions_deterministic_and_inputs_unchanged(self):
        labels = np.array([-200., -100., 100., 200.])
        features = self._steps(labels, channels=3)
        values = np.column_stack([labels, np.ones(4)])
        before = features.copy(), values.copy(), labels.copy()
        first = forma.entrenar_evento(features, values, labels, semilla=17, epocas=5)
        predictions = self._assert_predictions(first, features, values)
        forma.entrenar_evento(features, values, labels, semilla=99, epocas=1)
        second = forma.entrenar_evento(features, values, labels, semilla=17, epocas=5)
        np.testing.assert_array_equal(predictions, second(features, values))
        np.testing.assert_array_equal(predictions, first(features, values))

        for actual, original in zip((features, values, labels), before):
            np.testing.assert_array_equal(actual, original)

    def test_training_learns_event_from_curve_without_variables(self):
        labels = np.linspace(-250, 250, 16).astype(np.float32)
        features = self._steps(labels)
        values = np.empty((len(labels), 0))
        predictor = forma.entrenar_evento(features, values, labels, semilla=3,
                                         epocas=200, desplazamiento=0)
        predictions = self._assert_predictions(predictor, features, values)
        baseline = np.mean(np.abs(labels - labels.mean()))
        self.assertLess(np.mean(np.abs(predictions - labels)), baseline * .5)

    def test_training_learns_target_variable_with_uninformative_curve(self):
        labels = np.linspace(-200, 200, 16).astype(np.float32)
        features = np.zeros((len(labels), 1, 46), dtype=np.float32)
        values = labels[:, None].copy()
        predictor = forma.entrenar_evento(features, values, labels, semilla=7,
                                         epocas=250, desplazamiento=0)
        predictions = self._assert_predictions(predictor, features, values)
        self.assertLess(np.mean(np.abs(predictions - labels)), 30.)

    def test_augmented_training_preserves_time_variable_and_relative_channel_behavior(self):
        labels = np.linspace(-250, 250, 20).astype(np.float32)
        # la variable y el evento indican el mismo instante; la otra variable no es temporal
        values = np.column_stack([np.ones(len(labels)) * 7, labels])
        features = self._steps(labels, channels=3)
        features[:, 1:] -= features[:, 1:, 30:31]
        predictor = forma.entrenar_evento(features, values, labels, semilla=3, epocas=250,
                                         desplazamiento=2, relativos=(1, 2), variables_tiempo=(1,))
        initial = self._assert_predictions(predictor, features, values)
        self.assertLess(np.mean(np.abs(initial - labels)), 60.)

        for shift in (-2, 2):
            delta = shift * 1000 / temporal.HZ
            shifted = self._steps(labels - delta, channels=3)
            shifted[:, 1:] -= shifted[:, 1:, 30:31]
            shifted_values = values.copy()
            shifted_values[:, 1] -= delta
            predictions = self._assert_predictions(predictor, shifted, shifted_values)
            self.assertLess(np.mean(np.abs(predictions - (labels - delta))), 60.)
            self.assertLess(np.mean(np.abs((predictions - initial) + delta)), 50.)
            self.assertLess(float(np.mean(predictions - initial)) * shift, 0.)

    def test_shuffle_couples_features_within_shooter_and_preserves_metadata(self):
        shots = []

        for index, shooter in enumerate(['P2', 'P1', 'P2', 'P1', 'P3', 'P2', 'P1']):
            shots.append({
                'tiro': f'tiro-{index}', 'tirador': shooter,
                'clase': 'temprana' if index % 2 else 'habitual',
                'objetivo_ms': index * 10., 'objetivo_desde_ms': index * 10. - 5,
                'objetivo_hasta_ms': index * 10. + 5, 'extra': f'marca-{index}',
                'X': np.full((3, 46), index, dtype=float),
                'reglas': {'pico': float(index)}, 'variables': {'pico_ms': float(index)},
            })
        before = deepcopy(shots)
        shuffled = forma.barajar_por_tirador(shots, 17)
        again = forma.barajar_por_tirador(shots, 17)
        self.assertIsInstance(shuffled, list)
        self.assertIsNot(shuffled, shots)
        self.assertEqual(len(shuffled), len(shots))
        dynamic = {'X', 'reglas', 'variables'}

        for original, saved, changed, repeated in zip(shots, before, shuffled, again):
            self.assertEqual(set(changed), set(original))
            source_index = int(changed['X'][0, 0])
            self.assertEqual(shots[source_index]['tirador'], original['tirador'])
            np.testing.assert_array_equal(changed['X'], shots[source_index]['X'])
            self.assertEqual(changed['reglas'], shots[source_index]['reglas'])
            self.assertEqual(changed['variables'], shots[source_index]['variables'])
            np.testing.assert_array_equal(changed['X'], repeated['X'])
            self.assertEqual(changed['reglas'], repeated['reglas'])
            self.assertEqual(changed['variables'], repeated['variables'])
            np.testing.assert_array_equal(original['X'], saved['X'])

            for key in set(original) - {'X'}:
                self.assertEqual(original[key], saved[key])

            for key in set(original) - dynamic:
                self.assertEqual(changed[key], original[key])

        for shooter in ('P1', 'P2', 'P3'):
            source = [int(shot['X'][0, 0]) for shot in shots if shot['tirador'] == shooter]
            target = [int(shot['X'][0, 0]) for shot in shuffled if shot['tirador'] == shooter]
            self.assertCountEqual(target, source)
        np.testing.assert_array_equal(shuffled[4]['X'], shots[4]['X'])
        # varias semillas evitan aceptar una funcion que siempre devuelve el orden original
        orders = {tuple(int(shot['X'][0, 0]) for shot in forma.barajar_por_tirador(shots, seed))
                  for seed in range(5)}
        self.assertGreater(len(orders), 1)
        self.assertEqual(forma.barajar_por_tirador([], 0), [])

    def test_order_each_tiebreaker_missing_scores_and_stability(self):
        base = {'metodo': 'base', 'exactitud_balanceada': .8,
                'falsos_avisos_habituales': 2, 'confirmados_que_cambian_1': 2,
                'variables': 2, 'complejidad': 2}
        cases = [
            ({'exactitud_balanceada': .9, 'falsos_avisos_habituales': 99}, {}),
            ({'exactitud_balanceada': 0.}, {'exactitud_balanceada': None}),
            ({'falsos_avisos_habituales': 1, 'confirmados_que_cambian_1': 99}, {}),
            ({'confirmados_que_cambian_1': 1, 'variables': 99}, {}),
            ({'confirmados_que_cambian_1': 1000}, {'confirmados_que_cambian_1': None}),
            ({'variables': 1, 'complejidad': 99}, {}),
            ({'complejidad': 1}, {}),
        ]

        for index, (better, worse) in enumerate(cases):
            rows = [dict(base, **worse), dict(base, **better)]
            rows[0]['metodo'], rows[1]['metodo'] = 'peor', 'mejor'
            before = deepcopy(rows)
            with self.subTest(index=index):
                ordered = forma.ordenar(rows)
                self.assertIsInstance(ordered, list)
                self.assertIsNot(ordered, rows)
                self.assertEqual([row['metodo'] for row in ordered], ['mejor', 'peor'])
                self.assertEqual(rows, before)
        ties = [dict(base, metodo=name) for name in ('z', 'a', 'm')]
        self.assertEqual(forma.ordenar(ties), ties)
        self.assertEqual(forma.ordenar([]), [])

    def test_shuffle_test_strict_comparison_proportion_and_custom_cutoff(self):
        maxima = [.4, .5, .6, .7]
        before = maxima.copy()
        self.assertEqual(forma.prueba_barajada(.6, maxima), {
            'superadas': 2, 'repeticiones': 4, 'proporcion': .5, 'cuenta': False,
        })
        self.assertTrue(forma.prueba_barajada(.6, maxima, casi_todas=.5)['cuenta'])
        self.assertFalse(forma.prueba_barajada(.6, maxima, casi_todas=.5001)['cuenta'])
        self.assertEqual(maxima, before)
        self.assertEqual(forma.prueba_barajada(.4, maxima)['superadas'], 0)
        self.assertEqual(forma.prueba_barajada(.8, maxima)['proporcion'], 1.)
        self.assertTrue(forma.prueba_barajada(.8, [.5] * 19 + [.8])['cuenta'])
        self.assertFalse(forma.prueba_barajada(.8, [.5] * 18 + [.8] * 2)['cuenta'])
        with self.assertRaises(ValueError):
            forma.prueba_barajada(.8, [])


if __name__ == '__main__':
    unittest.main()
