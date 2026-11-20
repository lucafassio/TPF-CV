import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from evaluar_una_camara import evaluar


class MetricasMonoculares(unittest.TestCase):
    def test_error_absoluto_en_grados_y_como_porcentaje_del_margen(self):
        caso = dict(tiro='01', metodo='RTMW 2D', vista='perfil', chequeo='pierde_fuerza',
                    valor=130, referencia=110)
        detalles, resumen = evaluar([caso], calidad='cuantitativa')

        self.assertEqual(detalles[0]['error_abs'], 20)
        self.assertEqual(detalles[0]['error_pct_margen'], 100)
        self.assertEqual(detalles[0]['unidad'], 'grados')
        self.assertEqual(resumen[0]['error_abs_medio'], 20)

    def test_distingue_falsas_omitidas_y_falta_de_veredicto(self):
        pares = [(100, 170), (175, 170), (None, 170),
                 (175, 155), (150, 155), (None, 151), (175, None)]
        casos = [dict(tiro=str(i), metodo='RTMW 2D', vista='atras',
                      chequeo='codo_estirado', valor=valor, referencia=ref)
                 for i, (valor, ref) in enumerate(pares)]

        detalle, (resumen,) = evaluar(casos, calidad='cuantitativa')

        self.assertEqual([fila['veredicto_referencia'] for fila in detalle],
                         ['ok', 'ok', 'ok', 'corregir', 'corregir', 'corregir', 'NA'])
        self.assertEqual(resumen['falsas'], 1)
        self.assertEqual(resumen['base_falsas'], 2)
        self.assertEqual(resumen['omitidas'], 1)
        self.assertEqual(resumen['base_omitidas'], 2)
        self.assertEqual(resumen['sin_veredicto'], 2)
        self.assertEqual(resumen['casos'], 7)
        self.assertEqual(resumen['sin_veredicto_referencia'], 1)

    def test_la_triangulacion_exploratoria_no_produce_tasas_ni_error_cuantitativo(self):
        caso = dict(tiro='01', metodo='RTMW 2D', vista='atras',
                    chequeo='codo_estirado', valor=150, referencia=170)

        (fila,), (resumen,) = evaluar([caso], calidad='exploratoria')

        self.assertEqual(fila['calidad_referencia'], 'exploratoria')
        self.assertEqual(fila['referencia'], 170)
        self.assertEqual(fila['veredicto_referencia'], 'ok')
        self.assertIsNone(fila['error_abs'])
        self.assertIsNone(resumen['falsas'])
        self.assertIsNone(resumen['base_falsas'])
        self.assertEqual(resumen['casos'], 1)
