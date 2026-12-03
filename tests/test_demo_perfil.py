import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from demo_perfil import (
    CHEQUEOS_POSTURA, NOMBRES, analizar, evaluar_arranque, evaluar_postura, formatear_medida, juzgar_brazo,
    main, medir_arranque, medir_brazo_final,
    medir_alineacion_trasera, medir_codo_cuerpo, medir_hombro, medir_liberacion, medir_llegada,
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


class DemoAlineacionTraseraTests(unittest.TestCase):
    paso = 1 / 30
    suelta = 1.0
    tiempos = np.arange(38) * paso

    def pose_trasera(self, mano, grados):
        poses = np.full((len(self.tiempos), 17, 2), np.nan)
        poses[:, 5] = (80, 100)
        poses[:, 6] = (120, 100)
        poses[:, 11] = (84, 200)
        poses[:, 12] = (116, 200)
        hombro, codo, muneca = ARTICULACIONES[mano][0]
        sentido = 1 if mano == 'derecha' else -1
        # El codo se abre desde el cuadro 26. El brazo queda estirado en el 34.
        aperturas = np.interp(self.tiempos / self.paso, [0, 26, 34, 37], [100, 100, 180, 145])
        orientacion = np.deg2rad(grados + 180 - aperturas)
        antebrazo = np.deg2rad(grados)
        poses[:, codo] = poses[:, hombro] + 36 * np.stack((sentido * np.sin(orientacion), -np.cos(orientacion)), axis=-1)
        poses[:, muneca] = poses[:, codo] + 36 * np.array([sentido * np.sin(antebrazo), -np.cos(antebrazo)])
        return poses

    def medir(self, poses, mano, chequeo):
        return medir_alineacion_trasera(self.tiempos, poses, self.suelta, mano, self.paso, chequeo)

    def test_mide_los_eventos_correctos_y_conserva_el_signo_para_ambas_manos(self):
        for mano in ARTICULACIONES:
            for grados in (-12, 12):
                poses = self.pose_trasera(mano, grados)
                for chequeo, esperado in [('antebrazo', 26), ('brazo-aro', 34)]:
                    with self.subTest(mano=mano, grados=grados, chequeo=chequeo):
                        indice, angulo, motivo = self.medir(poses, mano, chequeo)
                        self.assertEqual((indice, motivo), (esperado, ''))
                        self.assertAlmostEqual(angulo, grados)

    def test_sin_veredicto_si_falta_el_seguimiento_o_cambia_de_lado_el_cuerpo(self):
        poses = self.pose_trasera('derecha', 0)
        indice, angulo, motivo = medir_alineacion_trasera(
            self.tiempos[:34], poses[:34], self.suelta, 'derecha', self.paso, 'brazo-aro',
        )
        self.assertEqual((indice, angulo), (None, None))
        self.assertIn('seguimiento', motivo)
        poses[26, [11, 12]] = poses[26, [12, 11]]
        indice, angulo, motivo = self.medir(poses, 'derecha', 'antebrazo')
        self.assertEqual((indice, angulo), (26, None))
        self.assertIn('de lado', motivo)

    def test_sin_veredicto_si_la_muneca_queda_detras_de_la_cabeza(self):
        poses = self.pose_trasera('derecha', 0)
        muneca = poses[26, 10]
        poses[26, [3, 4]] = muneca + [(-9, 8), (9, 8)]
        indice, angulo, motivo = self.medir(poses, 'derecha', 'antebrazo')
        self.assertEqual((indice, angulo), (26, None))
        self.assertIn('cabeza', motivo)

    def test_usa_limites_inclusivos_y_las_correcciones_del_catalogo(self):
        for chequeo, bajo, alto in [('antebrazo', -25, 3), ('brazo-aro', -5, 10)]:
            with self.subTest(chequeo=chequeo):
                self.assertEqual(juzgar_brazo(chequeo, bajo, '')[0], 'ok')
                self.assertEqual(juzgar_brazo(chequeo, alto, '')[0], 'ok')
                self.assertIn('adentro', juzgar_brazo(chequeo, bajo - 1, '')[2])
                self.assertIn('afuera', juzgar_brazo(chequeo, alto + 1, '')[2])

    def test_analizar_lee_los_dos_eventos_desde_atras_en_una_pasada(self):
        captura = MagicMock()
        captura.get.side_effect = {cv2.CAP_PROP_FPS: 30, cv2.CAP_PROP_FRAME_COUNT: len(self.tiempos)}.__getitem__
        poses = self.pose_trasera('izquierda', -12)

        def leer_pose(captura, primero, ultimo, cuadros_cuerpo, cuadros_mano, modelos, mano, *, vista):
            return self.tiempos[cuadros_cuerpo], poses[cuadros_cuerpo], []

        with (patch('demo_perfil.cv2.VideoCapture', return_value=captura),
              patch('demo_perfil.cargar_modelos'), patch('demo_perfil.leer_cuadro'),
              patch('demo_perfil.leer_pose', side_effect=leer_pose) as leer):
            _, resultados = analizar('tiro.mp4', 'izquierda', self.suelta, ('antebrazo', 'brazo-aro'),
                                     None, 1, 'cpu', vista='atras')
        leer.assert_called_once()
        self.assertEqual(resultados['antebrazo'][:2], ('ok', -12.0))
        self.assertEqual(resultados['brazo-aro'][:2], ('corregir', -12.0))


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

    def test_cli_muestra_el_catalogo_completo_y_permite_seleccion_explicita(self):
        chequeo = 'arranque-coordinado'
        imagen = np.zeros((24, 24, 3), dtype=np.uint8)
        with TemporaryDirectory() as carpeta:
            salida = str(Path(carpeta) / 'demo.png')
            argumentos = ['demo_perfil.py', 'tiro.mp4', '--suelta', '1.5', '--mano', 'derecha', '--salida', salida]
            with (patch('demo_perfil.analizar', return_value=(imagen, {})) as analizar_cli,
                  patch('builtins.print')):
                with patch.object(sys, 'argv', argumentos):
                    main()
                predeterminados = analizar_cli.call_args.args[3]
                self.assertEqual(len(predeterminados), 19)
                self.assertEqual(predeterminados, tuple(NOMBRES))
                with patch.object(sys, 'argv', argumentos + ['--chequeos', chequeo]):
                    main()
                self.assertEqual(analizar_cli.call_args.args[3], (chequeo,))

    def test_el_informe_motiva_la_abstencion_por_vista_y_pies(self):
        imagen = np.zeros((24, 24, 3), dtype=np.uint8)
        with (patch('demo_perfil.cv2.VideoCapture'),
              patch('demo_perfil.datos_video', return_value=(60, 90)),
              patch('demo_perfil.leer_cuadro', return_value=imagen),
              patch('demo_perfil.cargar_modelos') as cargar):
            _, resultados = analizar('tiro.mp4', 'derecha', 1.5, ('muneca', 'apertura-pies'),
                                      None, 1, 'cpu', vista='atras')
        cargar.assert_not_called()
        self.assertEqual(resultados['muneca'], ('NA', None, 'Requiere una vista de perfil'))
        self.assertIn('talón y punta', resultados['apertura-pies'][2])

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


class DemoPosturaTests(unittest.TestCase):
    paso = 1 / 30
    tiempos = np.arange(-36, 13) * paso
    cuadros = range(200, 298, 2)
    suelta = 36

    def pose_de_perfil(self):
        t = self.tiempos
        grados = np.interp(t, [-0.8, -0.3, 0.1, 0.4], [155, 110, 175, 160])
        rodilla = np.deg2rad(grados)
        poses = np.full((len(t), 17, 2), np.nan)
        poses[:, [11, 12]] = (300, 300)
        poses[:, [13, 14]] = (300, 400)
        poses[:, 16] = np.column_stack((300 + 100 * np.sin(rodilla), 400 - 100 * np.cos(rodilla)))
        poses[:, 15] = poses[:, 16] - [15, 0]
        tobillos = poses[:, [15, 16]].mean(axis=1)
        inclinacion = np.deg2rad(np.interp(t, [-0.6, -0.3, -0.1, 0, 0.1], [-25, 2, -12, 4, 10]))
        hombros = tobillos + np.column_stack((245 * np.tan(inclinacion), np.full(len(t), -245)))
        poses[:, [5, 6]] = hombros[:, None]
        poses[:, 0] = hombros + [10, -55]
        poses[:, 3] = poses[:, 0] - [10, 0]
        return poses

    def evaluar(self, poses, mano):
        with patch('demo_perfil.eventos_perfil', return_value={'inicio_concentrico': -0.25}):
            return evaluar_postura(self.cuadros, self.tiempos, poses, self.suelta, mano, self.paso, CHEQUEOS_POSTURA)

    def test_cuadros_y_signos_con_la_camara_de_cada_lado(self):
        poses = self.pose_de_perfil()
        resultados = self.evaluar(poses, 'derecha')
        for chequeo, cuadro in zip(CHEQUEOS_POSTURA, (280, 266, 254)):
            self.assertIn(f'Cuadro {cuadro}', resultados[chequeo][2])
        self.assertEqual(resultados['cuerpo-inclinado'][:2], ('corregir', -12))
        self.assertGreater(resultados['tronco-quebrado'][1], 0)
        self.assertEqual(resultados['pie-adelantado'][:2], ('ok', 5))
        self.assertEqual(formatear_medida('pie-adelantado', 5), '+5.0 % del largo')

        reflejo = poses * [-1, 1]
        reflejo[:, [15, 16, 13, 14, 11, 12]] = reflejo[:, [16, 15, 14, 13, 12, 11]]
        self.assertEqual(self.evaluar(reflejo, 'izquierda'), resultados)
        self.assertEqual(self.evaluar(poses * [-1, 1], 'derecha'), resultados)

        poses[:, 15, 0] += 30
        self.assertEqual(self.evaluar(poses, 'derecha')['pie-adelantado'][:2], ('corregir', -5))

    def test_solo_el_chequeo_afectado_queda_sin_veredicto(self):
        poses = self.pose_de_perfil()
        poses[27, 15] = poses[27, 16]
        resultados = self.evaluar(poses, 'derecha')
        self.assertEqual(resultados['pie-adelantado'][:2], ('NA', None))
        self.assertIn('superponen', resultados['pie-adelantado'][2])
        self.assertEqual(resultados['cuerpo-inclinado'][1], -12)

        poses = self.pose_de_perfil()
        poses[40, 11] = np.nan
        resultados = self.evaluar(poses, 'derecha')
        self.assertEqual(resultados['tronco-quebrado'][:2], ('NA', None))
        self.assertEqual(resultados['cuerpo-inclinado'][1], -12)
        self.assertEqual(resultados['pie-adelantado'][1], 5)

    def test_sin_inicio_del_empuje_solo_falta_la_inclinacion(self):
        resultados = evaluar_postura(self.cuadros, self.tiempos, self.pose_de_perfil(),
                                     self.suelta, 'derecha', self.paso, CHEQUEOS_POSTURA)
        self.assertEqual(resultados['cuerpo-inclinado'][:2], ('NA', None))
        self.assertIn('empuje', resultados['cuerpo-inclinado'][2])
        self.assertIsNotNone(resultados['tronco-quebrado'][1])
        self.assertIsNotNone(resultados['pie-adelantado'][1])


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
