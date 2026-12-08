import csv
import math
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'docs/piloto/llegada-bosque'))

import bosque


class LlegadaBosqueTest(unittest.TestCase):
    def _row(self, shot='A', method='pico', value='120.5', **changes):
        row = {
            'tiro': shot, 'tirador': 'P1', 'gesto_visual': 'Habitual',
            'uso': 'Ajuste', 'pose_fps': '30', 'metodo': method,
            'evento_menos_suelta_ms': value, 'cambio_cuadros': '0',
            'rejilla': 'anclada a la marca', 'escenario': 'visual y perturbaciones',
        }
        row.update(changes)
        return row

    def _load_rows(self, simple_rows, reserve_rows, **options):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / 'simple.csv', Path(folder) / 'reserva.csv']

            for path, rows in zip(paths, (simple_rows, reserve_rows)):
                with path.open('w', encoding='utf-8', newline='') as target:
                    writer = csv.DictWriter(target, fieldnames=list(self._row()))
                    writer.writeheader()
                    writer.writerows(rows)
            return bosque.cargar_tiros(*paths, **options)

    def _shots(self):
        shots = []

        for shooter in ('P3', 'P1', 'P2'):

            for index, label in enumerate(('habitual', 'temprana', None, 'tardia')):
                shots.append({
                    'tiro': f'{shooter}-{index}', 'tirador': shooter, 'clase': label,
                    'fps': 60, 'pico': float(index), 'meseta_6': 10.0, 'pelvis': 20.0,
                })
        return shots

    def test_constants(self):
        self.assertEqual(bosque.METODOS, ('pico', 'meseta_6', 'pelvis'))
        self.assertEqual(bosque.MARGEN_MS, 100.0)

    def test_visual_labels_only_accept_confirmed_classes(self):
        cases = [
            ('Habitual', 'habitual'), ('Temprana confirmada', 'temprana'),
            ('Tard\u00eda confirmada', 'tardia'), ('Dudoso', None),
            ('Compatible con habitual', None), ('', None), ('habitual', None),
        ]

        for gesture, expected in cases:
            with self.subTest(gesture=gesture):
                self.assertEqual(bosque.clase_visual(gesture), expected)

    def test_rule_includes_both_boundaries_and_abstains_for_nan(self):
        cases = [
            (-100.001, 'tardia'), (-100.0, 'en rango'), (0.0, 'en rango'),
            (100.0, 'en rango'), (100.001, 'temprana'), (math.nan, None),
        ]

        for offset, expected in cases:
            with self.subTest(offset=offset):
                self.assertEqual(bosque.aviso_regla(offset), expected)

    def test_rule_uses_custom_margin(self):

        for offset, expected in [(-25.01, 'tardia'), (-25, 'en rango'),
                                 (25, 'en rango'), (25.01, 'temprana')]:
            with self.subTest(offset=offset):
                self.assertEqual(bosque.aviso_regla(offset, margen=25), expected)
        self.assertEqual(bosque.aviso_regla(0, margen=0), 'en rango')

    def test_loader_groups_methods_and_keeps_fps_separate(self):
        rows = [
            self._row(method='pelvis', value='-20.25'),
            self._row(method='meseta_6', value=''),
            self._row(method='meseta_3', value='9999'),
            self._row(), self._row(pose_fps='60', value='50'),
        ]
        loaded = self._load_rows(rows, [])
        self.assertEqual(len(loaded), 2)
        by_fps = {shot['fps']: shot for shot in loaded}
        self.assertEqual(set(by_fps), {30, 60})
        shot = by_fps[30]
        self.assertIs(type(shot['fps']), int)
        self.assertEqual({key: shot[key] for key in
                          ('tiro', 'tirador', 'gesto_visual', 'uso', 'clase')}, {
            'tiro': 'A', 'tirador': 'P1', 'gesto_visual': 'Habitual',
            'uso': 'Ajuste', 'clase': 'habitual',
        })
        self.assertEqual(shot['pico'], 120.5)
        self.assertEqual(shot['pelvis'], -20.25)
        self.assertNotIn('meseta_3', shot)
        self.assertTrue(math.isnan(shot['meseta_6']))
        self.assertEqual(by_fps[60]['pico'], 50.0)

        for method in ('meseta_6', 'pelvis'):
            self.assertTrue(math.isnan(by_fps[60][method]))

        for shot in loaded:

            for method in bosque.METODOS:
                self.assertIsInstance(shot[method], float)

    def test_loader_filters_scenario_frame_change_and_grid(self):
        rows = [
            self._row(shot='default'),
            self._row(shot='changed', cambio_cuadros='1'),
            self._row(shot='fixed', rejilla='fija'),
            self._row(shot='both', cambio_cuadros='1', rejilla='fija'),
            self._row(shot='other', escenario='otro escenario'),
            self._row(shot='other-selected', escenario='otro escenario',
                      cambio_cuadros='1', rejilla='fija'),
        ]
        reserve = [self._row(shot='reserve'), self._row(shot='reserve-fixed', rejilla='fija')]
        self.assertEqual({shot['tiro'] for shot in self._load_rows(rows, reserve)},
                         {'default', 'reserve'})
        self.assertEqual([shot['tiro'] for shot in
                          self._load_rows(rows, reserve, cambio=1)], ['changed'])
        self.assertEqual({shot['tiro'] for shot in
                          self._load_rows(rows, reserve, rejilla='fija')},
                         {'fixed', 'reserve-fixed'})
        self.assertEqual([shot['tiro'] for shot in
                          self._load_rows(rows, reserve, cambio=1, rejilla='fija')], ['both'])

    def test_loader_simple_file_wins_duplicate_shot_and_fps(self):
        simple = [self._row(method='pico', value=''),
                  self._row(method='pelvis', value='-299.93')]
        reserve = [self._row(method='pico', value='500', uso='reserva principal'),
                   self._row(method='pelvis', value='-266.61', uso='reserva principal'),
                   self._row(pose_fps='60', value='77')]
        loaded = self._load_rows(simple, reserve)
        self.assertEqual(len(loaded), 2)
        by_fps = {shot['fps']: shot for shot in loaded}
        self.assertEqual(by_fps[30]['uso'], 'Ajuste')
        self.assertEqual(by_fps[30]['pelvis'], -299.93)
        self.assertTrue(math.isnan(by_fps[30]['pico']))
        self.assertEqual(by_fps[60]['pico'], 77.0)

    def test_loader_reads_utf8_and_classifies_visual_gesture(self):
        rows = [self._row(shot=str(index), gesto_visual=gesture)
                for index, gesture in enumerate(
                    ('Habitual', 'Temprana confirmada', 'Tard\u00eda confirmada', 'Dudoso'))]
        loaded = {shot['tiro']: shot for shot in self._load_rows([], rows)}

        for index, expected in enumerate(('habitual', 'temprana', 'tardia', None)):
            self.assertEqual(loaded[str(index)]['clase'], expected)
            self.assertEqual(loaded[str(index)]['gesto_visual'], rows[index]['gesto_visual'])

    def test_loader_empty_csvs(self):
        self.assertEqual(self._load_rows([], []), [])

    def test_loader_real_data_counts_and_known_values(self):
        loaded = bosque.cargar_tiros(
            REPO / 'docs/piloto/llegada-regla-simple/sensibilidad.csv',
            REPO / 'docs/piloto/llegada-pelvis-reserva/por-tiro.csv',
        )
        by_key = {(shot['tiro'], shot['fps']): shot for shot in loaded}
        self.assertEqual(len(loaded), 100)
        self.assertEqual(len(by_key), len(loaded))

        for fps in (30, 60):
            self.assertEqual(len({shot['tiro'] for shot in loaded if shot['fps'] == fps}), 50)

            for method in bosque.METODOS:
                self.assertTrue(math.isnan(by_key[('T5-05', fps)][method]))
        self.assertAlmostEqual(by_key[('T6-02', 30)]['pelvis'], -299.93, delta=0.01)
        shot = by_key[('T5-08', 60)]
        self.assertEqual((shot['tirador'], shot['clase']), ('P2', 'temprana'))
        self.assertAlmostEqual(shot['pico'], 83.32, delta=0.01)

    def test_shift_copies_metadata_and_preserves_missing_values(self):
        original = {'tiro': 'A', 'fps': 30, 'tirador': 'P1', 'clase': 'habitual',
                    'pico': 100.0, 'meseta_6': math.nan, 'pelvis': -20.0}
        before = original.copy()

        for frames, source_fps in [(2, 60.0), (-3, 30.0), (0, 60.0)]:
            with self.subTest(frames=frames, source_fps=source_fps):
                shifted = bosque.desplazar(original, frames, fps_origen=source_fps)
                self.assertIsNot(shifted, original)
                self.assertEqual(set(shifted), set(original))

                for key in ('tiro', 'fps', 'tirador', 'clase'):
                    self.assertEqual(shifted[key], original[key])

                for method in ('pico', 'pelvis'):
                    self.assertAlmostEqual(shifted[method], original[method] - frames * 1000 / source_fps)
                self.assertTrue(math.isnan(shifted['meseta_6']))
        self.assertEqual(original, before)
        self.assertAlmostEqual(bosque.desplazar(original, 1)['pico'], 100 - 1000 / 60)

    def test_threshold_separates_unsorted_values_and_ignores_nan(self):
        self.assertEqual(bosque.ajustar_umbral([20, math.nan, -20, 10, -10],
                                             [True, False, False, True, False]), 0.0)

    def test_threshold_uses_balanced_accuracy_instead_of_total_accuracy(self):
        self.assertEqual(bosque.ajustar_umbral(
            list(range(10)), [False, False, False, True, True, False, False, False, False, True],
        ), 2.5)

    def test_threshold_breaks_ties_toward_largest_candidate(self):
        self.assertEqual(bosque.ajustar_umbral([0, 10, 20, 30],
                                             [False, True, False, True]), 25.0)

    def test_threshold_uses_distinct_values_and_outer_candidates(self):
        cases = [
            ([4, 4], [False, True], 5.0),
            ([0, 0, 10, 10], [False, False, True, True], 5.0),
            ([0, 10], [True, False], 11.0),
        ]

        for values, labels, expected in cases:
            with self.subTest(values=values, labels=labels):
                self.assertEqual(bosque.ajustar_umbral(values, labels), expected)

    def test_threshold_requires_both_classes_after_removing_nan(self):
        cases = [([], []), ([1, 2], [True, True]), ([1, 2], [False, False]),
                 ([math.nan, 1], [True, False]), ([math.nan], [False])]

        for values, labels in cases:
            with self.subTest(values=values, labels=labels), self.assertRaises(ValueError):
                bosque.ajustar_umbral(values, labels)

    def test_forest_fits_separable_data_and_returns_self(self):
        features = [[-100.0] * 3, [-90.0] * 3, [90.0] * 3, [100.0] * 3] * 10
        labels = [False, False, True, True] * 10
        model = bosque.Bosque()
        self.assertIs(model.ajustar(features, labels), model)
        predicted = model.predecir([[-95.0] * 3, [95.0] * 3])
        self.assertIsInstance(predicted, list)
        self.assertEqual(predicted, ['en rango', 'temprana'])

    def test_forest_discards_training_nan_and_abstains_for_each_missing_feature(self):
        features = [[-100.0] * 3, [100.0] * 3] * 20
        labels = [False, True] * 20
        incomplete = [[math.nan, 0.0, 0.0], [0.0, math.nan, 0.0], [0.0, 0.0, math.nan]]
        clean = bosque.Bosque(profundidad=2, arboles=80, semilla=7).ajustar(features, labels)
        dirty = bosque.Bosque(profundidad=2, arboles=80, semilla=7).ajustar(
            incomplete[:1] + features + incomplete[1:], [True] + labels + [False, True],
        )
        queries = [[-100.0] * 3] + incomplete + [[100.0] * 3]
        self.assertEqual(dirty.predecir(queries), ['en rango', None, None, None, 'temprana'])
        self.assertEqual(dirty.predecir(queries), clean.predecir(queries))

    def test_forest_is_deterministic_for_seed(self):
        features = [[float(index), float(index % 3), float(index % 5)] for index in range(30)]
        labels = [index % 4 == 0 for index in range(30)]
        first = bosque.Bosque(profundidad=2, arboles=50, semilla=23).ajustar(features, labels)
        second = bosque.Bosque(profundidad=2, arboles=50, semilla=23).ajustar(features, labels)
        queries = features + [[2.5, 1.5, 3.5], [17.5, 0.5, 2.5]]
        self.assertEqual(first.predecir(queries), second.predecir(queries))
        self.assertTrue(set(first.predecir(queries)) <= {'temprana', 'en rango'})

    def test_validation_holds_out_every_shooter_without_leakage(self):
        shots = self._shots()
        before = deepcopy(shots)
        held_out = []

        def factory(training):
            train_shooters = {shot['tirador'] for shot in training}
            reserved = ({'P1', 'P2', 'P3'} - train_shooters).pop()
            held_out.append(reserved)
            expected = [shot for shot in shots if shot['tirador'] != reserved
                        and shot['clase'] in ('temprana', 'habitual')]
            self.assertEqual(training, expected)

            def predict(shot):
                self.assertEqual(shot['tirador'], reserved)
                self.assertNotIn(shot['tiro'], {row['tiro'] for row in training})
                return 'temprana' if shot['pico'] == 1.0 else 'en rango'

            return predict

        validated = bosque.validar_por_tirador(shots, factory)
        self.assertEqual(held_out, ['P1', 'P2', 'P3'])
        self.assertEqual(len(validated), len(shots))
        self.assertEqual([shot['tirador'] for shot in validated],
                         ['P1'] * 4 + ['P2'] * 4 + ['P3'] * 4)
        originals = {shot['tiro']: shot for shot in shots}
        self.assertEqual({shot['tiro'] for shot in validated}, set(originals))

        for shot in validated:
            original = originals[shot['tiro']]
            self.assertIsNot(shot, original)
            self.assertEqual(shot['tirador_reservado'], original['tirador'])
            self.assertEqual(shot['aviso'], 'temprana' if original['pico'] == 1 else 'en rango')

            for key, value in original.items():
                self.assertEqual(shot[key], value)
        self.assertEqual(shots, before)

    def test_validation_rejects_fold_missing_either_training_class(self):

        for missing_class in ('temprana', 'habitual'):
            shots = [shot for shot in self._shots()
                     if shot['clase'] != missing_class or shot['tirador'] == 'P2']
            with self.subTest(missing_class=missing_class), self.assertRaises(ValueError):
                bosque.validar_por_tirador(shots, lambda training: lambda shot: 'en rango')

    def test_validation_rejects_single_shooter_with_empty_training(self):
        shots = [shot for shot in self._shots() if shot['tirador'] == 'P1']
        with self.assertRaises(ValueError):
            bosque.validar_por_tirador(shots, lambda training: lambda shot: 'en rango')

    def test_counts_all_outcomes_per_shooter_and_class(self):
        rows = []

        for label in ('habitual', 'temprana', 'tardia', None):

            for notice in ('en rango', 'temprana', 'tardia', None):
                rows.append({'tirador': 'P1', 'clase': label, 'aviso': notice})
        rows.append({'tirador': 'P2', 'clase': 'habitual', 'aviso': 'en rango'})
        before = deepcopy(rows)
        counted = bosque.contar(rows)
        self.assertEqual(set(counted), {('P1', 'habitual'), ('P1', 'temprana'),
                                       ('P1', 'tardia'), ('P2', 'habitual')})
        self.assertEqual(counted[('P1', 'habitual')], {
            'total': 4, 'aciertos': 1, 'falsos_avisos': 2, 'omisiones': 0,
            'sentido_opuesto': 0, 'abstenciones': 1,
        })

        for label in ('temprana', 'tardia'):
            self.assertEqual(counted[('P1', label)], {
                'total': 4, 'aciertos': 1, 'falsos_avisos': 0, 'omisiones': 1,
                'sentido_opuesto': 1, 'abstenciones': 1,
            })
        self.assertEqual(counted[('P2', 'habitual')], {
            'total': 1, 'aciertos': 1, 'falsos_avisos': 0, 'omisiones': 0,
            'sentido_opuesto': 0, 'abstenciones': 0,
        })
        self.assertEqual(rows, before)

    def test_counts_empty_and_unconfirmed_only(self):
        self.assertEqual(bosque.contar([]), {})
        self.assertEqual(bosque.contar([{'tirador': 'P1', 'clase': None, 'aviso': 'temprana'}]), {})

    def test_counts_assigns_each_notice_to_its_exact_category(self):
        cases = [
            ('habitual', 'en rango', 'aciertos'),
            ('habitual', 'temprana', 'falsos_avisos'),
            ('habitual', 'tardia', 'falsos_avisos'),
            ('temprana', 'temprana', 'aciertos'),
            ('temprana', 'en rango', 'omisiones'),
            ('temprana', 'tardia', 'sentido_opuesto'),
            ('tardia', 'tardia', 'aciertos'),
            ('tardia', 'en rango', 'omisiones'),
            ('tardia', 'temprana', 'sentido_opuesto'),
            ('habitual', None, 'abstenciones'),
            ('temprana', None, 'abstenciones'),
            ('tardia', None, 'abstenciones'),
        ]

        for label, notice, category in cases:
            with self.subTest(label=label, notice=notice):
                expected = dict.fromkeys(('aciertos', 'falsos_avisos', 'omisiones',
                                          'sentido_opuesto', 'abstenciones'), 0)
                expected.update(total=1)
                expected[category] = 1
                self.assertEqual(bosque.contar([
                    {'tirador': 'P1', 'clase': label, 'aviso': notice},
                ]), {('P1', label): expected})


if __name__ == '__main__':
    unittest.main()
