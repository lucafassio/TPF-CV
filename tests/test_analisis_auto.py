import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, call, patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from analisis_auto import (
    CHEQUEOS_VISTA, _leer_cuadros_escaneo, chequeos_para, clasificar_vista, detectar_suelta,
    preparar_modelos_analisis, seguir_tirador, vista_demo,
)
from demo_perfil import CHEQUEOS_POR_VISTA


class PrepararModelosAnalisisTests(unittest.TestCase):
    def test_prepara_el_detector_de_pelota_de_mano_por_separado_en_cpu(self):
        modelos = Path('modelos')
        pelota_cuda, pelota_cpu = Mock(), Mock()
        with (patch('demo_rodilla.cargar_modelos') as cargar_poses,
              patch('analisis_auto._cargar_pelota', side_effect=[(pelota_cuda, 'cuda:0'), (pelota_cpu, 'cpu')]) as cargar,
              patch('analisis_auto._pelotas') as iniciar):
            resultado = preparar_modelos_analisis(modelos, 6, 'cuda')

        cargar_poses.assert_called_once_with(modelos, 6, 'cuda', incluir_mano=True)
        self.assertEqual(cargar.call_args_list, [call(modelos, 'cuda'), call(modelos, 'cpu')])
        self.assertIs(resultado.poses, cargar_poses.return_value)
        self.assertEqual(resultado.pelota, (pelota_cuda, 'cuda:0'))
        self.assertIs(resultado.pelota_mano, pelota_cpu)
        self.assertEqual(iniciar.call_count, 1)
        self.assertEqual(iniciar.call_args.args[0], resultado.pelota)


class LeerCuadrosEscaneoTests(unittest.TestCase):
    def test_lee_solo_los_cuadros_pedidos_sin_buscar_en_el_video(self):
        captura = Mock()
        captura.grab.return_value = True
        captura.get.side_effect = [1, 4]
        captura.retrieve.side_effect = [(True, 'primero'), (True, 'cuarto')]

        self.assertEqual(list(_leer_cuadros_escaneo(captura, [0, 3])),
                         [(0, 'primero'), (3, 'cuarto')])
        self.assertEqual(captura.grab.call_count, 4)
        captura.set.assert_not_called()
        captura.read.assert_not_called()

    def test_reintenta_con_busqueda_si_falla_la_lectura_secuencial(self):
        captura = Mock()
        captura.grab.side_effect = [True, False, True, True]
        captura.get.side_effect = [1, 6]
        captura.retrieve.side_effect = [(True, 'primero'), (True, 'sexto')]
        captura.read.return_value = (True, 'cuarto')

        self.assertEqual(list(_leer_cuadros_escaneo(captura, [0, 3, 5])),
                         [(0, 'primero'), (3, 'cuarto'), (5, 'sexto')])
        captura.set.assert_called_once()
        self.assertEqual(captura.set.call_args.args[1], 3)


class ClasificarVistaTests(unittest.TestCase):
    def poses(self, razones, caras=(), ordenes=None):
        poses = np.full((len(razones), 17, 2), np.nan)
        for i, razon in enumerate(razones):
            ancho = razon * 100
            poses[i, 5] = (-ancho / 2, 0)
            poses[i, 6] = (ancho / 2, 0)
            poses[i, 11] = (-ancho / 2, 100)
            poses[i, 12] = (ancho / 2, 100)
        if ordenes is not None:
            for i, (hombros, caderas) in enumerate(ordenes):
                poses[i, [5, 6], 0] *= hombros
                poses[i, [11, 12], 0] *= caderas
        for i in caras:
            poses[i, [0, 1, 2]] = ((0, -30), (-5, -35), (5, -35))
        return poses

    def test_vistas_y_bordes_de_razon(self):
        for razon, esperado in (
            (0.16, 'perfil'),
            (0.30, 'perfil'),
            (0.33, 'perfil'),
            (0.3499, 'perfil'),
            (0.35, 'oblicua'),
            (0.3501, 'oblicua'),
            (0.375, 'oblicua'),
            (0.3999, 'oblicua'),
            (0.40, 'oblicua'),
            (0.4001, 'atras'),
            (0.41, 'atras'),
            (0.54, 'atras'),
            (0.60, 'atras'),
            (0.6001, 'atras'),
        ):
            for orden, vista_ancha in (((1, 1), 'atras'), ((-1, -1), 'frente')):
                with self.subTest(razon=razon, orden=orden):
                    poses = self.poses([razon] * 3, ordenes=[orden] * 3)
                    self.assertEqual(clasificar_vista(poses),
                                     vista_ancha if razon > 0.40 else esperado)

    def test_usa_mediana_y_no_promedio(self):
        self.assertEqual(clasificar_vista(self.poses([0.2, 0.2, 2])), 'perfil')

    def test_promedia_anchos_de_hombros_y_caderas(self):
        poses = self.poses([0.4] * 3)
        poses[:, 5, 0] = -10
        poses[:, 6, 0] = 10
        poses[:, 11, 0] = -30
        poses[:, 12, 0] = 30
        self.assertEqual(clasificar_vista(poses), 'oblicua')

    def test_torso_es_distancia_entre_puntos_medios(self):
        poses = self.poses([0.4] * 3)
        poses[:, [11, 12], 0] += 120
        poses[:, [11, 12], 1] = 160
        self.assertEqual(clasificar_vista(poses), 'perfil')

    def test_orden_de_hombros_y_caderas_distingue_atras_de_frente_sin_usar_cara(self):
        for orden, esperado in (((1, 1), 'atras'), ((-1, -1), 'frente')):
            for caras in ((), (0,), (0, 1), (0, 1, 2, 3)):
                with self.subTest(orden=orden, caras=caras):
                    poses = self.poses([0.8] * 4, caras, [orden] * 4)
                    self.assertEqual(clasificar_vista(poses), esperado)

    def test_cara_incompleta_no_cambia_la_vista(self):
        for orden, esperado in (((1, 1), 'atras'), ((-1, -1), 'frente')):
            for punto in (0, 1, 2):
                for coordenada in (0, 1):
                    with self.subTest(orden=orden, punto=punto, coordenada=coordenada):
                        poses = self.poses([0.8] * 3, range(3), [orden] * 3)
                        poses[:, punto, coordenada] = np.nan
                        self.assertEqual(clasificar_vista(poses), esperado)

    def test_suma_signos_de_ambos_pares_y_cero_es_frente(self):
        for orden, esperado in (
            ((1, -1), 'frente'), ((-1, 1), 'frente'),
            ((0, 1), 'atras'), ((1, 0), 'atras'),
            ((0, -1), 'frente'), ((-1, 0), 'frente'),
        ):
            with self.subTest(orden=orden):
                poses = self.poses([1.6] * 3, ordenes=[orden] * 3)
                self.assertEqual(clasificar_vista(poses), esperado)

    def test_usa_mediana_de_suma_de_signos_por_cuadro(self):
        for ordenes, esperado in (
            ([(1, 1), (-1, -1), (1, 1)], 'atras'),
            ([(-1, -1), (1, 1), (-1, -1)], 'frente'),
            ([(1, 1), (1, 1), (-1, -1), (-1, -1)], 'frente'),
            ([(1, 1), (1, -1), (-1, 1)], 'frente'),
        ):
            with self.subTest(ordenes=ordenes):
                poses = self.poses([0.8] * len(ordenes), ordenes=ordenes)
                self.assertEqual(clasificar_vista(poses), esperado)

    def test_orden_usa_signos_y_no_magnitud_de_las_diferencias(self):
        poses = self.poses([0.8] * 3)
        poses[:, 5, 0] = -100
        poses[:, 6, 0] = 100
        poses[:, 11, 0] = 10
        poses[:, 12, 0] = -10
        self.assertEqual(clasificar_vista(poses), 'frente')

    def test_ignora_cuadros_sin_hombros_o_caderas(self):
        for punto in (5, 6, 11, 12):
            for coordenada in (0, 1):
                with self.subTest(punto=punto, coordenada=coordenada):
                    poses = self.poses([0.2] * 3 + [2] * 4, range(3, 7))
                    poses[3:, punto, coordenada] = np.nan
                    self.assertEqual(clasificar_vista(poses), 'perfil')

    def test_mediana_de_orden_solo_cuenta_cuadros_usables(self):
        for orden, esperado in (((1, 1), 'atras'), ((-1, -1), 'frente')):
            for punto in (5, 6, 11, 12):
                for coordenada in (0, 1):
                    with self.subTest(orden=orden, punto=punto, coordenada=coordenada):
                        opuesto = tuple(-signo for signo in orden)
                        poses = self.poses([0.8] * 7,
                                           ordenes=[orden] * 3 + [opuesto] * 4)
                        poses[3:, punto, coordenada] = np.nan
                        self.assertEqual(clasificar_vista(poses), esperado)

    def test_menos_de_tres_cuadros_usables_es_error(self):
        for cantidad in (0, 1, 2):
            with self.subTest(cantidad=cantidad):
                with self.assertRaises(ValueError):
                    clasificar_vista(self.poses([0.2] * cantidad))
        poses = self.poses([0.2] * 5)
        poses[2:, 11] = np.nan
        with self.assertRaises(ValueError):
            clasificar_vista(poses)
        with self.assertRaises(ValueError):
            clasificar_vista(np.full((4, 17, 2), np.nan))


class ChequeosVistaTests(unittest.TestCase):
    def test_chequeos_y_mapeo_de_todas_las_vistas(self):
        perfil = CHEQUEOS_POR_VISTA['perfil']
        for vista, demo, esperados in (
            ('perfil', 'perfil', perfil),
            ('oblicua', 'perfil', perfil),
            ('atras', 'atras', CHEQUEOS_POR_VISTA['atras']),
            ('frente', 'atras', ('codo-cuerpo', 'antebrazo', 'brazo-aro')),
        ):
            with self.subTest(vista=vista):
                chequeos = chequeos_para(vista)
                self.assertIsInstance(chequeos, tuple)
                self.assertEqual(chequeos, esperados)
                self.assertEqual(CHEQUEOS_VISTA[vista], esperados)
                self.assertEqual(vista_demo(vista), demo)

    def test_vista_desconocida_es_error(self):
        for vista in ('', 'lateral', 'PERFIL'):
            for funcion in (chequeos_para, vista_demo):
                with self.subTest(vista=vista, funcion=funcion.__name__):
                    with self.assertRaises(ValueError):
                        funcion(vista)


class SeguirTiradorTests(unittest.TestCase):
    def cajas(self, *cajas):
        return np.asarray(cajas, dtype=float).reshape(-1, 4)

    def comprobar(self, personas, pelotas, esperadas):
        resultado = seguir_tirador(personas, pelotas)
        self.assertIsInstance(resultado, list)
        self.assertEqual(len(resultado), len(esperadas))
        for i, (caja, esperada) in enumerate(zip(resultado, esperadas)):
            with self.subTest(cuadro=i):
                if esperada is None:
                    self.assertIsNone(caja)
                else:
                    self.assertIsInstance(caja, np.ndarray)
                    self.assertEqual(caja.shape, (4,))
                    self.assertTrue(np.issubdtype(caja.dtype, np.floating))
                    np.testing.assert_allclose(caja, esperada)

    def test_sigue_al_de_la_pelota_aunque_el_companero_sea_mas_grande(self):
        tirador = [(0, 0, 10, 20), (1, 0, 11, 20), (2, 0, 12, 20)]
        companero = (50, 0, 100, 100)
        personas = [self.cajas(tirador[0], companero),
                    self.cajas(companero, tirador[1]),
                    self.cajas(tirador[2], companero)]
        self.comprobar(personas, [None, (4, 4, 6, 6), None], tirador)

    def test_semilla_es_primer_cuadro_con_persona_cerca_de_pelota(self):
        chico, grande = (0, 0, 10, 20), (100, 0, 140, 80)
        personas = [self.cajas(), self.cajas(chico, grande),
                    self.cajas(grande, chico), self.cajas(chico, grande)]
        pelotas = [(0, 0, 2, 2), (500, 500, 502, 502),
                   (4, 4, 6, 6), (110, 10, 112, 12)]
        self.comprobar(personas, pelotas, [None, chico, chico, chico])

    def test_semilla_elige_menor_distancia_antes_que_area(self):
        chico, grande = (0, 0, 10, 10), (15, 0, 35, 10)
        self.comprobar([self.cajas(grande, chico)], [(4, 4, 6, 6)], [chico])

    def test_semilla_desempata_por_area(self):
        chico, grande = (0, 0, 10, 10), (-5, -5, 15, 15)
        self.comprobar([self.cajas(chico, grande)], [(4, 4, 6, 6)], [grande])

    def test_semilla_agranda_diez_por_ciento_por_lado_y_admite_distancia_05(self):
        chico, grande = (0, 0, 100, 100), (1000, 0, 1200, 200)
        for x, esperada in ((160, chico), (160.01, grande)):
            with self.subTest(x=x):
                self.comprobar([self.cajas(chico, grande)],
                               [(x - 1, 49, x + 1, 51)], [esperada])

    def test_distancia_a_la_caja_usa_ambos_ejes(self):
        chico, grande = (0, 0, 100, 100), (1000, 0, 1200, 200)
        # Desde la esquina expandida (110, 110): sqrt(30**2 + 40**2) = 50.
        for y, esperada in ((150, chico), (150.01, grande)):
            with self.subTest(y=y):
                self.comprobar([self.cajas(chico, grande)],
                               [(139, y - 1, 141, y + 1)], [esperada])

    def test_sin_semilla_por_pelota_usa_mayor_area_del_primer_cuadro_con_personas(self):
        chico, grande, posterior = (0, 0, 10, 10), (50, 0, 70, 20), (200, 0, 300, 100)
        personas = [self.cajas(), self.cajas(chico, grande), self.cajas(posterior, grande)]
        for pelotas in ([None] * 3, [(500, 500, 502, 502)] * 3):
            with self.subTest(pelotas=pelotas):
                self.comprobar(personas, pelotas, [None, grande, grande])

    def test_iou_admite_exactamente_02_y_rechaza_menos(self):
        inicial = (0, 0, 12, 10)
        for x, aceptada in ((8, True), (8.001, False)):
            with self.subTest(x=x):
                siguiente = (x, 0, x + 12, 10)
                self.comprobar([self.cajas(inicial), self.cajas(siguiente)],
                               [None, None], [inicial, siguiente if aceptada else None])

    def test_elige_mayor_iou_aunque_otra_caja_tenga_mayor_area(self):
        inicial, cercana, grande = (0, 0, 10, 10), (1, 0, 11, 10), (0, 0, 20, 20)
        self.comprobar([self.cajas(inicial), self.cajas(grande, cercana)],
                       [None, None], [inicial, cercana])

    def test_oclusiones_y_cuadros_vacios_conservan_ultima_caja_en_ambos_sentidos(self):
        tirador, otro = (0, 0, 10, 20), (50, 0, 100, 100)
        personas = [self.cajas(tirador, otro), self.cajas(otro), self.cajas(),
                    self.cajas(otro, tirador), self.cajas(otro),
                    self.cajas(), self.cajas(tirador, otro)]
        pelotas = [None, None, None, (4, 4, 6, 6), None, None, None]
        self.comprobar(personas, pelotas,
                       [tirador, None, None, tirador, None, None, tirador])

    def test_sin_personas_y_secuencia_vacia(self):
        self.comprobar([self.cajas(), self.cajas()], [None, (0, 0, 2, 2)], [None, None])
        self.comprobar([], [], [])

    def test_largos_distintos_son_error(self):
        for personas, pelotas in (([self.cajas()], []), ([], [None])):
            with self.subTest(personas=personas, pelotas=pelotas):
                with self.assertRaises(ValueError):
                    seguir_tirador(personas, pelotas)


class DetectarSueltaTests(unittest.TestCase):
    def datos(self, distancias, tiempos=None):
        n = len(distancias)
        tiempos = np.asarray(tiempos if tiempos is not None else np.arange(n) * 0.05,
                             dtype=float)
        munecas = np.tile((0., 100.), (n, 1))
        pelotas = [None if d is None else (0., 100 - d * 10, 10.) for d in distancias]
        return tiempos, munecas, pelotas, np.full(n, np.nan)

    def comprobar(self, datos, tiempo, metodo):
        resultado = detectar_suelta(*datos)
        self.assertIsInstance(resultado, tuple)
        self.assertEqual(len(resultado), 2)
        self.assertAlmostEqual(resultado[0], tiempo)
        self.assertEqual(resultado[1], metodo)

    def test_pelota_subiendo_usa_ultimo_contacto_y_tiempo_real(self):
        datos = self.datos([1, 2, 2.5, 3, 5], [1, 1.04, 1.09, 1.15, 1.22])
        self.comprobar(datos, 1.09, 'pelota')

    def test_bordes_de_distancia_de_contacto_y_separacion(self):
        for contacto, separada, sirve in (
            (2.5, 3.0, True), (2.5001, 3.0, False), (2.5, 2.9999, False),
        ):
            with self.subTest(contacto=contacto, separada=separada):
                datos = self.datos([contacto, separada])
                if sirve:
                    self.comprobar(datos, 0, 'pelota')
                else:
                    with self.assertRaises(ValueError):
                        detectar_suelta(*datos)

    def test_normaliza_distancia_por_radio(self):
        tiempos, munecas, _, codos = self.datos([None, None])
        self.comprobar((tiempos, munecas, [(0, 50, 20), (0, 40, 20)], codos),
                       0, 'pelota')

    def test_separacion_en_tercer_indice_siguiente_pero_no_en_cuarto(self):
        for distancias, sirve in (([2.5, None, None, 3], True),
                                  ([2.5, None, None, None, 3], False)):
            with self.subTest(distancias=distancias):
                datos = self.datos(distancias)
                if sirve:
                    self.comprobar(datos, 0, 'pelota')
                else:
                    with self.assertRaises(ValueError):
                        detectar_suelta(*datos)

    def test_separacion_exige_pelota_estrictamente_mas_arriba(self):
        for y in (75, 76):
            with self.subTest(y=y):
                tiempos, munecas, pelotas, codos = self.datos([2.5, 3])
                pelotas[1] = (30, y, 10)
                with self.assertRaises(ValueError):
                    detectar_suelta(tiempos, munecas, pelotas, codos)

    def test_falso_arranque_que_vuelve_a_la_mano_no_cuenta(self):
        self.comprobar(self.datos([2.5, 3, 2, 2.5, 3, 5]), 0.15, 'pelota')

    def test_retorno_hasta_030_segundos_inclusive_invalida_candidato(self):
        for retorno, sirve in ((0.2999, False), (0.30, False), (0.3001, True)):
            with self.subTest(retorno=retorno):
                datos = self.datos([2.5, 3, 2.5], [0, 0.1, retorno])
                if sirve:
                    self.comprobar(datos, 0, 'pelota')
                else:
                    with self.assertRaises(ValueError):
                        detectar_suelta(*datos)

    def test_retorno_solo_invalida_si_distancia_es_hasta_25(self):
        self.comprobar(self.datos([2.5, 3, 2.5001], [0, 0.1, 0.2]), 0, 'pelota')

    def test_elige_primera_suelta_confirmada_en_el_tiempo(self):
        self.comprobar(self.datos([2.5, 3, 2.5, 3], [0, 0.1, 0.5, 0.6]), 0, 'pelota')

    def test_muneca_ausente_no_da_contacto_ni_separacion(self):
        for indice in (0, 1):
            with self.subTest(indice=indice):
                tiempos, munecas, pelotas, codos = self.datos([2.5, 3])
                munecas[indice] = np.nan
                with self.assertRaises(ValueError):
                    detectar_suelta(tiempos, munecas, pelotas, codos)

    def test_pelota_tiene_prioridad_sobre_pose(self):
        tiempos, munecas, pelotas, _ = self.datos([1, 2.5, 3, 5])
        self.comprobar((tiempos, munecas, pelotas, np.array([10, 20, 30, 150.])),
                       0.05, 'pelota')

    def test_sin_pelota_cae_a_mayor_aumento_de_codo(self):
        tiempos, munecas, pelotas, _ = self.datos([None] * 4, [1, 1.1, 1.2, 1.3])
        self.comprobar((tiempos, munecas, pelotas, np.array([20, 30, 80, 90.])),
                       1.2, 'pose')

    def test_falso_arranque_sin_suelta_confirmada_cae_a_pose(self):
        tiempos, munecas, pelotas, _ = self.datos([2.5, 3, 2])
        self.comprobar((tiempos, munecas, pelotas, np.array([20, 30, 80.])),
                       0.1, 'pose')

    def test_pose_ignora_pares_con_nan_sin_unir_cuadros_no_consecutivos(self):
        tiempos, munecas, pelotas, _ = self.datos([None] * 5)
        munecas[:] = np.nan
        self.comprobar((tiempos, munecas, pelotas, np.array([0, np.nan, 100, 105, 103.])),
                       0.15, 'pose')

    def test_pose_usa_aumento_y_no_angulo_maximo_ni_cambio_absoluto(self):
        tiempos, munecas, pelotas, _ = self.datos([None] * 4)
        self.comprobar((tiempos, munecas, pelotas, np.array([170, 20, 50, 60.])),
                       0.1, 'pose')

    def test_sin_datos_o_sin_aumento_positivo_es_error(self):
        for angulos in ([], [30], [np.nan, np.nan], [20, 20], [30, 20],
                        [10, np.nan, 30]):
            with self.subTest(angulos=angulos):
                tiempos, munecas, pelotas, _ = self.datos([None] * len(angulos))
                munecas[:] = np.nan
                with self.assertRaises(ValueError):
                    detectar_suelta(tiempos, munecas, pelotas, np.asarray(angulos))

    def test_largos_distintos_son_error(self):
        for indice in range(4):
            with self.subTest(argumento=indice):
                datos = list(self.datos([2.5, 3, 5]))
                datos[indice] = datos[indice][:-1]
                with self.assertRaises(ValueError):
                    detectar_suelta(*datos)


if __name__ == '__main__':
    unittest.main()
