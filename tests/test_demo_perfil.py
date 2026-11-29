import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from demo_perfil import analizar, juzgar_brazo, medir_brazo_final, medir_hombro
from prueba_una_camara import ARTICULACIONES


class DemoPerfilTests(unittest.TestCase):
    paso = 0.05
    suelta = 1.0
    tiempos = np.arange(27) * paso
    eventos = {'inicio_concentrico': 0.6, 'liberacion': suelta}

    def pose_de_perfil(self, mano, aperturas, direcciones=0):
        poses = np.full((len(self.tiempos), 17, 2), np.nan)
        poses[:, [5, 6]] = (1, 1)
        poses[:, [11, 12]] = (1, 2)
        hombro, codo, muneca = ARTICULACIONES[mano][0]
        sentido = 1 if mano == 'derecha' else -1
        a, d = np.deg2rad(aperturas), np.deg2rad(direcciones)
        poses[:, codo] = poses[:, hombro] + np.stack((sentido * np.cos(d), -np.sin(d)), axis=-1)
        antebrazo = np.stack((-sentido * np.cos(a - d), -np.sin(a - d)), axis=-1)
        poses[:, muneca] = poses[:, codo] + antebrazo
        return poses

    def test_hombro_se_mide_en_el_ultimo_cuadro_antes_de_abrir_el_codo(self):
        aperturas = np.full(len(self.tiempos), 80.0)
        aperturas[17:21] = (90, 110, 135, 155)
        for mano in ARTICULACIONES:
            with self.subTest(mano=mano):
                poses = self.pose_de_perfil(mano, aperturas)
                cuadro, grados, motivo = medir_hombro(self.tiempos, poses, self.eventos, mano, self.paso)
                self.assertEqual((cuadro, motivo), (16, ''))
                self.assertAlmostEqual(grados, 90)

    def test_hombro_sin_veredicto_si_hay_dos_arranques_o_falta_la_muneca(self):
        aperturas = np.full(len(self.tiempos), 80.0)
        aperturas[14:21] = (100, 120, 80, 80, 105, 140, 160)
        poses = self.pose_de_perfil('derecha', aperturas)
        cuadro, grados, motivo = medir_hombro(self.tiempos, poses, self.eventos, 'derecha', self.paso)
        self.assertEqual((cuadro, grados), (None, None))
        self.assertIn('inicio', motivo)
        poses[18, 10] = np.nan
        cuadro, grados, motivo = medir_hombro(self.tiempos, poses, self.eventos, 'derecha', self.paso)
        self.assertEqual((cuadro, grados), (None, None))
        self.assertIn('cuadros claros', motivo)

    def test_brazo_final_mide_la_altura_del_cuadro_de_maxima_extension(self):
        aperturas = np.full(len(self.tiempos), 120.0)
        aperturas[[22, 25]] = (170, 180)
        for mano in ARTICULACIONES:
            with self.subTest(mano=mano):
                poses = self.pose_de_perfil(mano, aperturas, 45)
                cuadro, grados, motivo = medir_brazo_final(self.tiempos, poses, self.suelta, mano, self.paso)
                self.assertEqual((cuadro, motivo), (22, ''))
                self.assertAlmostEqual(grados, 50)

    def test_brazo_final_rechaza_el_recorte_y_los_huecos_de_visibilidad(self):
        poses = self.pose_de_perfil('derecha', np.full(len(self.tiempos), 160.0))
        cuadro, grados, motivo = medir_brazo_final(self.tiempos[:24], poses[:24], self.suelta, 'derecha', self.paso)
        self.assertEqual((cuadro, grados), (None, None))
        self.assertIn('200 ms', motivo)
        poses[21, 6] = np.nan
        cuadro, grados, motivo = medir_brazo_final(self.tiempos, poses, self.suelta, 'derecha', self.paso)
        self.assertEqual((cuadro, grados), (None, None))
        self.assertIn('cuadros claros', motivo)

    def test_comparte_lectura_y_cubre_el_final_aunque_el_reloj_del_video_se_desplace(self):
        fps = 20
        captura = MagicMock()
        captura.get.side_effect = {cv2.CAP_PROP_FPS: fps, cv2.CAP_PROP_FRAME_COUNT: 27}.__getitem__
        aperturas = np.full(len(self.tiempos), 160.0)
        poses = self.pose_de_perfil('derecha', aperturas, 40)

        def leer_pose(captura, primero, ultimo, cuadros_cuerpo, cuadros_mano, modelos, mano):
            cuadros = np.asarray(cuadros_cuerpo)
            return cuadros / fps - 0.001, poses[cuadros], []

        with (patch('demo_perfil.cv2.VideoCapture', return_value=captura),
              patch('demo_perfil.cargar_modelos'), patch('demo_perfil.leer_cuadro'),
              patch('demo_perfil.leer_pose', side_effect=leer_pose) as leer):
            _, resultados = analizar('tiro.mp4', 'derecha', self.suelta,
                                     ('hombro-90', 'brazo-final'), None, 1, 'cpu')
        leer.assert_called_once()
        self.assertEqual(resultados['hombro-90'][0], 'NA')
        self.assertEqual(resultados['brazo-final'][:2], ('ok', 50.0))

    def test_ambos_chequeos_incluyen_sus_limites_y_dan_correccion(self):
        for clave, bajo, alto in [('hombro-90', 80, 100), ('brazo-final', 45, 60)]:
            with self.subTest(chequeo=clave):
                self.assertEqual(juzgar_brazo(clave, bajo, '')[0], 'ok')
                self.assertEqual(juzgar_brazo(clave, alto, '')[0], 'ok')
                self.assertEqual(juzgar_brazo(clave, bajo - 1, '')[0], 'corregir')
                self.assertEqual(juzgar_brazo(clave, alto + 1, '')[0], 'corregir')


if __name__ == '__main__':
    unittest.main()
