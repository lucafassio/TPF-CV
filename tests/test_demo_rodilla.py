import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from demo_rodilla import clasificar, evaluar, puntos_visibles


class DemoRodillaTests(unittest.TestCase):
    def setUp(self):
        self.paso = 0.05
        self.tiempos = np.arange(31) * self.paso
        self.fondo = 20

    def evaluar_angulos(self, angulos, cuadro_sin_rodilla=None):
        pose = np.zeros((len(self.tiempos), 4, 2))
        pose[:, 1] = (1, 0)
        radianes = np.deg2rad(angulos)
        pose[:, 3] = np.column_stack([np.cos(radianes), np.sin(radianes)])
        if cuadro_sin_rodilla is not None:
            pose[cuadro_sin_rodilla, 2] = np.nan
        with patch('demo_rodilla.find_onset', return_value=1.0):
            return evaluar(self.tiempos, pose, self.tiempos[-1], self.paso)

    def test_los_dos_limites_estan_dentro_del_rango(self):
        self.assertEqual(clasificar(np.array([99, 100, 140, 141])).tolist(),
                         ['baja mucho', 'dentro del rango', 'dentro del rango', 'flexiona poco'])

    def test_reporta_el_cuadro_de_maxima_flexion(self):
        for minimo, texto in [(90, 'baja mucho'), (120, 'dentro del rango'), (155, 'flexiona poco')]:
            with self.subTest(minimo=minimo):
                angulos = np.full(len(self.tiempos), minimo + 10)
                angulos[self.fondo] = minimo
                cuadro, grados, veredicto, _ = self.evaluar_angulos(angulos)
                self.assertEqual(cuadro, self.fondo)
                self.assertAlmostEqual(grados, minimo)
                self.assertEqual(veredicto, texto)

    def test_se_abstiene_si_el_entorno_del_fondo_cruza_el_limite(self):
        angulos = np.full(len(self.tiempos), 143)
        angulos[self.fondo] = 138
        cuadro, _, veredicto, motivo = self.evaluar_angulos(angulos)
        self.assertEqual(cuadro, self.fondo)
        self.assertEqual(veredicto, 'sin veredicto')
        self.assertIn('limite', motivo)

    def test_no_mide_si_falta_un_cuadro_confiable_en_la_carga(self):
        angulos = np.full(len(self.tiempos), 150)
        cuadro, grados, veredicto, _ = self.evaluar_angulos(angulos, self.fondo)
        self.assertEqual((cuadro, grados, veredicto), (None, None, 'sin veredicto'))

    def test_descarta_puntos_fuera_del_cuadro_y_con_baja_confianza(self):
        puntos = np.array([[10, 20], [30, 40], [200, 50]])
        visibles = puntos_visibles(puntos, np.array([0.5, 0.49, 0.9]), (100, 200, 3), [0, 1, 2])
        np.testing.assert_array_equal(visibles[0], [10, 20])
        self.assertTrue(np.isnan(visibles[1:]).all())


if __name__ == '__main__':
    unittest.main()
