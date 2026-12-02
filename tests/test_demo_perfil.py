import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from demo_perfil import (
    analizar, evaluar_arranque, juzgar_brazo, main, medir_arranque, medir_brazo_final,
    medir_codo_cuerpo, medir_hombro, medir_liberacion, medir_llegada,
)
from demo_rodilla import PUNTOS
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

        def leer_pose(captura, primero, ultimo, cuadros_cuerpo, cuadros_mano, modelos, mano, *, vista):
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


class DemoArranqueTests(unittest.TestCase):
    paso = 1 / 30
    tiempos = np.arange(54) * paso

    def angulos(self):
        t = self.tiempos
        return {
            'rodilla': np.interp(t, [0.8, 1.05, 1.25, 1.6], [160, 115, 115, 175]),
            'tronco': np.interp(t, [1.13, 1.5], [110, 160]),
            'brazo': np.interp(t, [0.99, 1.4], [50, 155]),
        }

    def test_cli_requiere_seleccion_explicita_para_el_arranque(self):
        chequeo = 'arranque-coordinado'
        imagen = np.zeros((24, 24, 3), dtype=np.uint8)
        with TemporaryDirectory() as carpeta:
            salida = str(Path(carpeta) / 'demo.png')
            argumentos = ['demo_perfil.py', 'tiro.mp4', '--suelta', '1.5', '--mano', 'derecha', '--salida', salida]
            with (patch('demo_perfil.analizar', return_value=(imagen, {})) as analizar_cli,
                  patch('builtins.print')):
                with patch.object(sys, 'argv', argumentos):
                    main()
                habituales = analizar_cli.call_args.args[3]
                self.assertNotIn(chequeo, habituales)
                self.assertIn('llegada-coordinada', habituales)
                with patch.object(sys, 'argv', argumentos + ['--chequeos', chequeo]):
                    main()
                self.assertEqual(analizar_cli.call_args.args[3], (chequeo,))

    def test_inclinar_el_tronco_no_adelanta_el_arranque_del_brazo(self):
        t = self.tiempos
        poses = np.full((len(t), 17, 2), np.nan)
        inclinacion = np.deg2rad(np.interp(t, [0.7, 1.15, 1.23, 1.58], [5, 48, 48, 7]))
        hombros = np.column_stack((np.sin(inclinacion), -np.cos(inclinacion)))
        poses[:, [5, 6]] = hombros[:, None]
        poses[:, [11, 12]] = (0, 0)
        poses[:, [13, 14]] = (0, 1)
        rodilla = np.deg2rad(self.angulos()['rodilla'])
        tobillos = np.column_stack((np.sin(rodilla), 1 - np.cos(rodilla)))
        poses[:, [15, 16]] = tobillos[:, None]
        elevacion = np.deg2rad(np.interp(t, [1.16, 1.65], [-70, 45]))
        brazo = np.column_stack((np.cos(elevacion), -np.sin(elevacion)))
        for mano, sentido in (('izquierda', -1), ('derecha', 1)):
            with self.subTest(mano=mano):
                hombro, codo, _ = ARTICULACIONES[mano][0]
                poses[:, codo] = poses[:, hombro] + brazo
                vista = poses * [sentido, 1]
                estado, _, detalle = evaluar_arranque(t, vista, mano, self.paso)
                self.assertEqual(estado, 'prueba')
                arranque = float(detalle.rsplit('Brazo ', 1)[-1].split()[0])
                self.assertAlmostEqual(arranque, 1.16 - self.paso, delta=0.01)

    def test_busca_el_brazo_antes_del_fondo_y_mide_los_tres_instantes(self):
        arranques, motivo = medir_arranque(self.tiempos, self.angulos(), self.tiempos[-1], self.paso)
        self.assertEqual(motivo, '')
        self.assertLess(arranques['brazo'], 1.05)
        self.assertLess(arranques['brazo'], arranques['tronco'])
        self.assertLess(arranques['tronco'], arranques['rodilla'])
        with patch('demo_perfil.angulos_arranque', return_value=self.angulos()):
            estado, desfase, detalle = evaluar_arranque(self.tiempos, None, 'izquierda', self.paso)
        self.assertEqual(estado, 'prueba')
        diferencia = 1000 * (arranques['rodilla'] - arranques['brazo'])
        self.assertAlmostEqual(desfase, diferencia)
        self.assertTrue(all(nombre in detalle for nombre in ('Rodilla', 'Tronco', 'Brazo', 'Sobre 200 ms')))

    def test_fecha_el_arranque_visible_despues_de_la_apertura_minima(self):
        angulos = self.angulos()
        arranques, motivo = medir_arranque(self.tiempos, angulos, self.tiempos[-1], self.paso)
        self.assertEqual(motivo, '')
        self.assertAlmostEqual(arranques['rodilla'], 1.25 + (1.6 - 1.25) * 5 / 60, delta=0.01)
        self.assertAlmostEqual(arranques['tronco'], 1.13 + (1.5 - 1.13) * 5 / 50, delta=0.01)

    def test_deja_sin_veredicto_un_arranque_invisible_o_sin_apertura(self):
        for relleno in (np.nan, 150):
            with self.subTest(relleno=relleno):
                angulos = dict(self.angulos(), brazo=np.full(len(self.tiempos), relleno))
                with patch('demo_perfil.angulos_arranque', return_value=angulos):
                    estado, desfase, detalle = evaluar_arranque(self.tiempos, None, 'derecha', self.paso)
                self.assertEqual((estado, desfase), ('NA', None))
                self.assertIn('No se distingue el arranque de brazo', detalle)

    def test_marca_como_prueba_si_cruza_el_margen_con_la_mitad_de_cuadros(self):
        principal = {'rodilla': 1.32, 'tronco': 1.18, 'brazo': 1.12}
        alternativa = dict(principal, brazo=1.10)
        with (patch('demo_perfil.angulos_arranque', return_value=self.angulos()),
              patch('demo_perfil.medir_arranque', side_effect=[(principal, ''), (alternativa, '')])):
            estado, desfase, detalle = evaluar_arranque(self.tiempos, None, 'derecha', self.paso)
        self.assertEqual(estado, 'prueba')
        self.assertAlmostEqual(desfase, 200)
        self.assertIn('Hasta 200 ms. Cambia con la cadencia', detalle)


class DemoSueltaTests(unittest.TestCase):
    def pose_de_rodilla(self, grados, mano):
        radianes = np.deg2rad(grados)
        poses = np.full((len(grados), 17, 2), np.nan)
        cadera, rodilla, tobillo = PUNTOS[mano][1:]
        poses[:, cadera] = (0, 0)
        poses[:, rodilla] = (0, 1)
        poses[:, tobillo] = np.stack((np.sin(radianes), 1 - np.cos(radianes)), axis=1)
        return poses

    def test_llegada_devuelve_desfase_firmado_e_incluye_los_limites(self):
        paso = 0.025
        tiempos = np.arange(-30, 17) * paso
        for maximo, estado in [(-0.15, 'corregir'), (-0.10, 'ok'), (0.10, 'ok'), (0.15, 'corregir')]:
            with self.subTest(maximo=maximo):
                grados = 130 + 50 * np.clip(1 - np.abs(tiempos - maximo) / 0.3, 0, 1)
                poses = self.pose_de_rodilla(grados, 'izquierda')
                veredicto, desfase, _ = medir_llegada(tiempos, poses, 30, 'izquierda', paso)
                self.assertEqual(veredicto, estado)
                self.assertAlmostEqual(desfase, maximo * 1000)

    def test_llegada_sin_veredicto_si_el_recorte_termina_durante_la_extension(self):
        paso = 0.025
        tiempos = np.arange(-30, 9) * paso
        poses = self.pose_de_rodilla(np.linspace(110, 175, len(tiempos)), 'derecha')
        self.assertEqual(medir_llegada(tiempos, poses, 30, 'derecha', paso)[:2], ('NA', None))

    def test_llegada_elige_el_primer_pico_si_la_rodilla_permanece_extendida(self):
        paso = 0.025
        tiempos = np.arange(-20, 17) * paso
        grados = np.interp(tiempos, [-0.5, 0.05, 0.15, 0.3, 0.4], [110, 175, 173, 177, 176])
        poses = self.pose_de_rodilla(grados, 'derecha')
        estado, desfase, _ = medir_llegada(tiempos, poses, 20, 'derecha', paso)
        self.assertEqual(estado, 'ok')
        self.assertAlmostEqual(desfase, 75)

    def test_liberacion_usa_la_frente_estimada_y_la_muneca_de_tiro(self):
        pose = np.full((17, 2), np.nan)
        pose[0] = (25, 105)
        pose[1:3] = [(23, 100), (27, 100)]
        pose[15:17] = [(22, 205), (28, 205)]
        pose[9], pose[10] = (25, 95), (25, 96)
        self.assertEqual(medir_liberacion(pose, 'izquierda')[0], 'ok')
        self.assertEqual(medir_liberacion(pose, 'derecha')[0], 'corregir')
        pose[1] = np.nan
        self.assertEqual(medir_liberacion(pose, 'izquierda')[:2], ('NA', None))

    def test_cuadro_exacto_y_veredictos_independientes_en_una_sola_lectura(self):
        fps, cuadro_suelta = 60, 61
        captura = MagicMock()
        captura.get.side_effect = {cv2.CAP_PROP_FPS: fps, cv2.CAP_PROP_FRAME_COUNT: 100}.__getitem__

        def leer_pose(captura, primero, ultimo, cuadros_cuerpo, cuadros_mano, modelos, mano, *, vista):
            cuadros = np.asarray(cuadros_cuerpo)
            poses = np.full((len(cuadros), 17, 2), np.nan)
            fila = poses[np.searchsorted(cuadros, cuadro_suelta)]
            fila[[0, 1, 2, 10, 15, 16]] = [(25, 105), (23, 100), (27, 100), (25, 90), (22, 205), (28, 205)]
            return cuadros / fps, poses, []

        with (patch('demo_perfil.cv2.VideoCapture', return_value=captura),
              patch('demo_perfil.cargar_modelos'), patch('demo_perfil.leer_cuadro') as leer_suelta,
              patch('demo_perfil.leer_pose', side_effect=leer_pose) as leer):
            _, resultados = analizar('tiro.mp4', 'derecha', cuadro_suelta / fps,
                                     ('arranque-coordinado', 'llegada-coordinada', 'liberacion-frente'),
                                     None, 1, 'cpu')
        leer.assert_called_once()
        leer_suelta.assert_called_once_with(captura, cuadro_suelta)
        self.assertEqual(resultados['arranque-coordinado'][:2], ('NA', None))
        self.assertEqual(resultados['llegada-coordinada'][:2], ('NA', None))
        self.assertEqual(resultados['liberacion-frente'][0], 'ok')


class DemoTraseraTests(unittest.TestCase):
    paso = 0.05
    tiempos = np.arange(25) * paso
    suelta = 1.2

    def pose_trasera(self, mano, grados, subida):
        poses = np.full((len(self.tiempos), 17, 2), np.nan)
        poses[:, [5, 6]] = [(80, 130), (120, 130)]
        poses[:, [11, 12]] = [(85, 210), (115, 210)]
        hombro, codo, _ = ARTICULACIONES[mano][0]
        sentido = 1 if mano == 'derecha' else -1
        radianes = np.deg2rad(grados)
        poses[:, codo] = poses[:, hombro] + 40 * np.array([sentido * np.sin(radianes), np.cos(radianes)])
        poses[:, :, 1] -= subida[:, None]
        return poses

    def test_codo_abierto_mantiene_el_signo_para_ambas_manos_sin_ver_la_muneca(self):
        subida = 48 * np.clip((self.tiempos - 0.5) / 0.25, 0, 1)
        for mano in ARTICULACIONES:
            with self.subTest(mano=mano):
                poses = self.pose_trasera(mano, 20, subida)
                inicio, resultado = medir_codo_cuerpo(self.tiempos, poses, self.suelta, mano, self.paso)
                self.assertAlmostEqual(inicio, 0.45, delta=self.paso)
                self.assertEqual(resultado, ('corregir', 20.0, 'Codo abierto'))

    def test_codo_sin_veredicto_si_hay_dos_subidas_posibles(self):
        primera = 48 * np.clip((self.tiempos - 0.15) / 0.2, 0, 1)
        segunda = 48 * np.clip((self.tiempos - 0.65) / 0.2, 0, 1)
        poses = self.pose_trasera('derecha', 20, primera + segunda)
        inicio, resultado = medir_codo_cuerpo(self.tiempos, poses, self.suelta, 'derecha', self.paso)
        self.assertIsNone(inicio)
        self.assertEqual(resultado[:2], ('NA', None))
        self.assertIn('inicio del empuje', resultado[2])

    def test_codo_sin_veredicto_si_falta_el_brazo_en_un_cuadro_que_encierra_el_inicio(self):
        subida = 48 * np.clip((self.tiempos - 0.5) / 0.25, 0, 1)
        poses = self.pose_trasera('derecha', 20, subida)
        inicio, _ = medir_codo_cuerpo(self.tiempos, poses, self.suelta, 'derecha', self.paso)
        cuadro = int(np.searchsorted(self.tiempos, inicio))
        poses[cuadro, 8, 0] = np.nan
        inicio, resultado = medir_codo_cuerpo(self.tiempos, poses, self.suelta, 'derecha', self.paso)
        self.assertIsNotNone(inicio)
        self.assertEqual(resultado[:2], ('NA', None))
        self.assertIn('poco del brazo', resultado[2])

    def test_codo_sin_veredicto_si_los_cuadros_alrededor_del_inicio_cruzan_el_rango(self):
        subida = 48 * np.clip((self.tiempos - 0.5) / 0.25, 0, 1)
        poses = self.pose_trasera('derecha', 20, subida)
        inicio, _ = medir_codo_cuerpo(self.tiempos, poses, self.suelta, 'derecha', self.paso)
        cuadro = int(np.searchsorted(self.tiempos, inicio))
        poses[cuadro, 8, 0] = poses[cuadro, 6, 0]
        _, resultado = medir_codo_cuerpo(self.tiempos, poses, self.suelta, 'derecha', self.paso)
        self.assertEqual(resultado[:2], ('NA', None))
        self.assertIn('cruza un límite', resultado[2])


if __name__ == '__main__':
    unittest.main()
