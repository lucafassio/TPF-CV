import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from evaluar_grabacion_monocular import comparar_veredictos, resumir_consignas


class ResumenExploratorio(unittest.TestCase):
    def setUp(self):
        self.filas = [
            dict(tiro=tiro, vista='perfil', chequeo='codo_armado', consigna='Tiro normal',
                 metodo=metodo, veredicto=estado, correccion='')
            for tiro, par in enumerate([('ok', 'ok'), ('ok', 'corregir'), ('NA', 'ok')], 1)
            for metodo, estado in zip(('RTMW', 'MotionBERT'), par)
        ]

    def test_desacuerdos_solo_entre_tiros_con_dos_veredictos(self):
        fila, = comparar_veredictos(self.filas)
        self.assertEqual(fila['tiros'], 3)
        self.assertEqual(fila['ambos_con_veredicto'], 2)
        self.assertEqual(fila['discrepancias'], 1)

    def test_consigna_conserva_los_tiros_sin_veredicto(self):
        rtmw = next(fila for fila in resumir_consignas(self.filas) if fila['metodo'] == 'RTMW')
        self.assertEqual((rtmw['tiros'], rtmw['ok'], rtmw['corregir'], rtmw['sin_veredicto']),
                         (3, 2, 0, 1))

    def test_distingue_correcciones_en_direcciones_opuestas(self):
        filas = [dict(self.filas[i], veredicto='corregir', correccion=texto)
                 for i, texto in enumerate(('codo muy cerrado', 'codo muy abierto'))]
        fila, = comparar_veredictos(filas)
        self.assertEqual(fila['discrepancias'], 0)
        self.assertEqual((fila['correcciones_distintas'], fila['ambos_corrigen']), (1, 1))


if __name__ == '__main__':
    unittest.main()
