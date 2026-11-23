import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from profundidad_monocular import extraer, muestrear_profundidad


class LecturaDeProfundidad(unittest.TestCase):
    def test_conserva_el_orden_xy_y_redondea_al_pixel_mas_cercano(self):
        mapa = np.array([[2, 3, 5, 7], [11, 13, 17, 19], [23, 29, 31, 37]])
        puntos = np.array([[3, 2], [1.4, 0.6], [2.5, 0], [0, 0]])
        np.testing.assert_equal(muestrear_profundidad(mapa, puntos), [37, 13, 7, 2])

    def test_deja_faltantes_las_articulaciones_invalidas(self):
        mapa = np.array([[0, 2, np.nan], [3, 5, np.inf]])
        puntos = np.array([[1, 0], [0, 1], [-0.1, 0], [3, 1], [np.nan, 1],
                           [1, np.inf], [2, 0], [2, 1], [0, 0]])
        scores = np.array([0.5, 0.49, 1, 1, 1, 1, 1, 1, np.nan])
        esperado = [2, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan]
        np.testing.assert_equal(muestrear_profundidad(mapa, puntos, scores), esperado)

    def test_lee_el_cuadro_exacto_de_un_evento_fuera_del_paso(self):
        with TemporaryDirectory() as carpeta:
            video = Path(carpeta) / 'prueba.avi'
            grabador = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*'MJPG'), 10, (16, 16))
            self.assertTrue(grabador.isOpened())
            try:
                for nivel in (10, 40, 70, 100):
                    grabador.write(np.full((16, 16, 3), nivel, dtype=np.uint8))
            finally:
                grabador.release()
            pose = Path(carpeta) / 'pose.json'
            pose.write_text(json.dumps(dict(
                tiempos=[0, 0.1, 0.2, 0.3], indices=[5, 6, 11, 12], poses=[[[3, 3]] * 4] * 4,
            )), encoding='utf-8')

            def mapa(imagen):
                return imagen[:, :, 0] // 30

            lecturas = extraer(video, pose, mapa, 0.5, 3, cuadros_revision={1})
        np.testing.assert_equal(lecturas['frames'], [0, 1, 3])
        np.testing.assert_equal(lecturas['depth'][:, 0], [0, 1, 3])
