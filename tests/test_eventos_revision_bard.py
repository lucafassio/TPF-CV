import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from piloto_chequeos import find_shots


class EventosRevisionBardTest(unittest.TestCase):
    def test_usa_el_armado_del_recorte_si_el_tirador_ya_esta_flexionado(self):
        cuadros = np.arange(54)
        series = {
            'rodilla': np.interp(cuadros, [0, 20, 40], [125, 136, 165]),
            'codo': np.interp(cuadros, [0, 33, 43], [120, 82, 165]),
            'muneca_y': np.interp(cuadros, [0, 23, 41], [0, 0, 160]),
            'cuerpo_inclinado': np.linspace(10, 0, len(cuadros)),
        }

        tiros = find_shots(series, cuadros / 25, release_window=(34, 42))

        self.assertEqual(len(tiros), 1)
        tiro = tiros[0]
        self.assertGreaterEqual(tiro['liberacion_reemplazo'], 34)
        self.assertLessEqual(tiro['liberacion_reemplazo'], 42)
        self.assertLess(tiro['inicio_concentrico'], tiro['inicio_lanzamiento'])
        self.assertLessEqual(tiro['inicio_lanzamiento'], tiro['liberacion_reemplazo'])


if __name__ == '__main__':
    unittest.main()
