import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from evaluar_profundidad import DEPTH, FUSION, comparar_pareado, evaluar_fusion
from prueba_una_camara import RTMW


class ComparacionPareada(unittest.TestCase):
    def test_no_confunde_perder_un_tiro_dificil_con_una_mejora(self):
        casos = []
        for tiro, referencia, depth, rtmw in [
            ('a', 100, 101, 102), ('b', 100, 102, 104), ('c', 100, None, 160),
        ]:
            for metodo, valor in ((DEPTH, depth), (RTMW, rtmw)):
                casos.append(dict(
                    tiro=tiro, metodo=metodo, vista='perfil', chequeo='codo_armado',
                    referencia=referencia, valor=valor,
                ))
        resultado = comparar_pareado(casos, (DEPTH, RTMW))
        self.assertEqual(resultado['pares'], 2)
        self.assertEqual(resultado['metodos'][DEPTH]['error_abs_medio'], 1.5)
        self.assertEqual(resultado['metodos'][RTMW]['error_abs_medio'], 3)
        self.assertFalse(resultado['profundidad_mejora'])

    def test_la_fusion_solo_se_evalua_con_referencia_cuantitativa_y_mejora(self):
        metodos = (DEPTH, RTMW, 'MotionBERT original', 'MotionBERT ajustado')
        tiros = [
            dict(id=tiro, mano='derecha', eventos={'inicio_lanzamiento': 0.1})
            for tiro in ('a', 'b')
        ]
        casos = {('perfil', 'codo_armado'): [
            dict(tiro=tiro['id'], metodo=metodo, vista='perfil', chequeo='codo_armado',
                 referencia=90, valor=valor)
            for tiro in tiros for metodo, valor in zip(metodos, (90, 93, 92, 94))
        ]}
        # Los vectores 3D del brazo (arriba y a la derecha) forman 90 grados.
        pose = np.zeros((3, 17, 3))
        pose[:, [5, 6], 1] = -1
        pose[:, 10, 0] = 1
        lecturas = {'perfil': (np.array([0, 0.1, 0.2]), pose[..., :2], np.ones((3, 17)), pose)}
        poses = {(tiro['id'], 'perfil'): pose for tiro in tiros}

        exploratoria = evaluar_fusion(casos, tiros, lecturas, poses, metodos, 'exploratoria')
        self.assertEqual(exploratoria['estado'], 'pendiente_de_referencia_cuantitativa')
        self.assertEqual(len(casos['perfil', 'codo_armado']), 8)

        resultado = evaluar_fusion(casos, tiros, lecturas, poses, metodos, 'cuantitativa')
        self.assertEqual(resultado['estado'], 'evaluada')
        fusion = resultado['chequeos'][0]['fusion']
        self.assertEqual(fusion['pares'], 2)
        self.assertEqual(fusion['metodos'][FUSION]['error_abs_medio'], 0)
