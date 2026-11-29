import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from mano_firme import AVISO, Lectura, SIN_AVISO, SIN_VEREDICTO, desviacion_de_carga, seleccionar


class ManoFirmeTests(unittest.TestCase):
    def seleccionar(self, angulos):
        lecturas = [None if grados is None else Lectura(cuadro, np.zeros((3, 2)), grados)
                    for cuadro, grados in enumerate(angulos)]
        return seleccionar(lecturas, 60)

    def test_avisa_al_confirmar_una_carga_abierta(self):
        marca, veredicto, _ = self.seleccionar([8] * 19)
        self.assertEqual(veredicto, AVISO)
        self.assertEqual(marca.grados, 8)

    def test_un_salto_aislado_no_activa_el_aviso(self):
        _, veredicto, _ = self.seleccionar([25] * 9 + [4] + [25] * 9)
        self.assertEqual(veredicto, SIN_AVISO)

    def test_los_huecos_interrumpen_la_duracion(self):
        _, veredicto, motivo = self.seleccionar([5] * 6 + [None] + [6] * 6)
        self.assertEqual(veredicto, SIN_VEREDICTO)
        self.assertIn('consecutivos', motivo)

    def test_se_abstiene_cerca_del_limite_o_con_baja_cobertura(self):
        for angulos in ([16] * 19, [4] * 8 + [None] * 11):
            with self.subTest(angulos=angulos):
                self.assertEqual(self.seleccionar(angulos)[1], SIN_VEREDICTO)

    def test_perfil_opuesto_conserva_el_signo_hacia_la_carga(self):
        izquierda = np.array([[0, 0], [3, 0], [7, 2]])
        derecha = izquierda * [-1, 1]
        grados = desviacion_de_carga(izquierda, 'izquierda')
        self.assertGreater(grados, 0)
        self.assertAlmostEqual(grados, desviacion_de_carga(derecha, 'derecha'))


if __name__ == '__main__':
    unittest.main()
