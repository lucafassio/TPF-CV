import sys
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from ajustar_motionbert_dos_camaras import ORIGINAL, Statistics, ajustar, particiones, resumir


class AjusteDosCamarasTest(unittest.TestCase):
    def test_los_pesos_y_la_escala_excluyen_al_tirador_reservado(self):
        tiros = [dict(id='T1-01', tirador='A'), dict(id='T4-01', tirador='A'),
                 dict(id='T2-01', tirador='B')]
        reserva = particiones(tiros)['A']
        self.assertEqual(reserva['tiros_reservados'], ['T1-01', 'T4-01'])
        self.assertEqual(reserva['tiros_entrenamiento'], ['T2-01'])
        original = torch.ones((2, 3))
        muestras = torch.eye(2)
        stats = {persona: Statistics(2, original.device) for persona in ('A', 'B')}
        stats['B'].add(muestras, 2 * original)
        antes, _, escala, puntos = ajustar(original, stats, reserva)
        stats['A'].add(muestras, 1000 * original)
        despues, _, nueva_escala, nuevos_puntos = ajustar(original, stats, reserva)
        self.assertEqual((escala, puntos), (2.0, 2))
        self.assertEqual((nueva_escala, nuevos_puntos), (escala, puntos))
        torch.testing.assert_close(antes, despues, rtol=0, atol=0)

    def test_regla_usa_pares_y_exige_referencia_validada(self):
        def chequear(valor, referencia, calidad):
            casos = [dict(metodo=ORIGINAL, vista='perfil', chequeo='codo_estirado',
                          valor=valor, referencia=referencia)]
            _, (resumen,) = resumir(casos, calidad)
            return resumen['requiere_evaluar_ajuste']

        self.assertTrue(chequear(161, 159, 'cuantitativa'))  # Cambia el veredicto.
        self.assertTrue(chequear(172, 161, 'cuantitativa'))  # Supera el margen de 10°.
        self.assertFalse(chequear(171, 161, 'cuantitativa'))
        self.assertIsNone(chequear(None, 161, 'cuantitativa'))
        self.assertIsNone(chequear(172, 159, 'exploratoria'))


if __name__ == '__main__':
    unittest.main()
