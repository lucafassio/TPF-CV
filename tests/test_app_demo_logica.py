import csv
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import app_demo
from app_demo import (
    esperado, leer_tiros, poses_a_json, precalcular, resultado_a_json, resumen_pruebas,
)
from demo_perfil import CHEQUEOS_POR_VISTA, NOMBRES, formatear_medida


class CrearAnalizadorTests(unittest.TestCase):
    def test_prepara_una_vez_y_comparte_los_modelos_entre_vistas_y_tiros(self):
        with (patch('analisis_auto.preparar_modelos_analisis') as preparar,
              patch('analisis_auto.analizar_video') as analizar,
              patch('app_demo._cfr', return_value=False)):
            servidor = app_demo.crear_analizador('cuda')
            preparar.assert_called_once()
            for video, mano in (('perfil.mp4', 'derecha'), ('atras.mp4', 'derecha'), ('otro.mp4', 'izquierda')):
                servidor(video, mano)

        preparar.assert_called_once()
        self.assertEqual(analizar.call_count, 3)
        for llamada in analizar.call_args_list:
            self.assertIs(llamada.kwargs['modelos_cargados'], preparar.return_value)
            self.assertEqual(llamada.kwargs['dispositivo'], 'cuda')


class LeerTirosTests(unittest.TestCase):
    def escribir_csv(self, carpeta, nombre, columnas, filas):
        ruta = carpeta / nombre
        with ruta.open('w', encoding='utf-8', newline='') as archivo:
            escritor = csv.writer(archivo)
            escritor.writerow(columnas.split(','))
            escritor.writerows(filas)
        return ruta

    def leer_registro(self, carpeta, filas, tandas=None):
        tiros = self.escribir_csv(
            carpeta, 'tiros.csv',
            'id,tanda,tiro,tirador,consigna,suelta_perfil_s,suelta_trasera_s,suelta_variable_s',
            filas,
        )
        if tandas is None:
            tandas = [
                [1, 'P1', 'Normal', 1, 'perfil1.mp4', 'atras1.MOV', 'variable1.MOV'],
                [2, 'P2', 'Normal', 1, 'perfil2.mp4', 'atras2.MOV', 'variable2.MOV'],
                [3, 'P3', 'Normal', 1, 'perfil3.mp4', 'atras3.MOV', 'variable3.MOV'],
            ]
        ruta_tandas = self.escribir_csv(
            carpeta, 'tandas.csv',
            'tanda,tirador,tipo,tiros,archivo_perfil,archivo_trasera,archivo_variable', tandas,
        )
        return leer_tiros(tiros, ruta_tandas)

    def test_une_por_tanda_preserva_orden_comas_y_comillas(self):
        consigna = 'Tirar "alto", sin cargar el tiro'
        with TemporaryDirectory() as temporal:
            tiros = self.leer_registro(Path(temporal), [
                ['T3-02', 3, 2, 'P3', consigna, 1.25, 2.5, 9],
                ['T1-01', 1, 1, 'P1', 'Tiro normal', 6.2, 3.8, 12.2],
                ['T2-01', 2, 1, 'P2', 'Abrir mucho el codo', 2.1, 2.5, 15.8],
            ])
        self.assertEqual([t['id'] for t in tiros], ['T3-02', 'T1-01', 'T2-01'])
        self.assertEqual(tiros[0], {
            'id': 'T3-02', 'tanda': 3, 'tiro': 2, 'tirador': 'P3',
            'consigna': consigna, 'mano': 'derecha',
            'videos': {'perfil': 'perfil3.mp4', 'atras': 'atras3.MOV'},
            'suelta': {'perfil': 1.25, 'atras': 2.5},
        })
        self.assertEqual([t['mano'] for t in tiros], ['derecha', 'izquierda', 'derecha'])
        for tiro in tiros:
            self.assertIsInstance(tiro['tanda'], int)
            self.assertIsInstance(tiro['tiro'], int)
            for suelta in tiro['suelta'].values():
                self.assertIsInstance(suelta, float)

    def test_tirador_desconocido(self):
        with TemporaryDirectory() as temporal, self.assertRaises(ValueError):
            self.leer_registro(Path(temporal), [
                ['T1-01', 1, 1, 'P9', 'Tiro normal', 1, 2, 3],
            ], [[1, 'P9', 'Normal', 1, 'p.mp4', 'a.mov', 'v.mov']])

    def test_tanda_inexistente(self):
        with TemporaryDirectory() as temporal, self.assertRaises(ValueError):
            self.leer_registro(Path(temporal), [
                ['T9-01', 9, 1, 'P1', 'Tiro normal', 1, 2, 3],
            ])

    def test_sin_tiros(self):
        with TemporaryDirectory() as temporal:
            self.assertEqual(self.leer_registro(Path(temporal), []), [])

    def test_registro_real(self):
        carpeta = Path(__file__).resolve().parents[1] / 'docs' / 'grabacion'
        tiros = leer_tiros(carpeta / 'tiros.csv', carpeta / 'tandas.csv')
        self.assertEqual(len(tiros), 61)
        por_id = {t['id']: t for t in tiros}
        self.assertEqual(por_id['T1-01']['tirador'], 'P1')
        self.assertEqual(por_id['T1-01']['mano'], 'izquierda')
        self.assertEqual(por_id['T2-02'], {
            'id': 'T2-02', 'tanda': 2, 'tiro': 2, 'tirador': 'P2',
            'consigna': 'Tiro normal', 'mano': 'derecha',
            'videos': {'perfil': '20261124_135939.mp4', 'atras': 'IMG_2960.MOV'},
            'suelta': {'perfil': 9.9, 'atras': 10.3},
        })


class EsperadoTests(unittest.TestCase):
    def test_consignas_con_correccion(self):
        casos = {
            'Sin flexionar las piernas': {'perfil': 'rodilla'},
            'Abrir mucho el codo': {'atras': 'codo-cuerpo'},
            'Soltar antes de terminar de subir': {'perfil': 'llegada-coordinada'},
            'Soltar después de subir el cuerpo': {'perfil': 'llegada-coordinada'},
        }
        for consigna, correccion in casos.items():
            with self.subTest(consigna=consigna):
                self.assertEqual(esperado(consigna), correccion)

    def test_normal_y_consignas_no_definidas(self):
        for consigna in ('Tiro normal', '', 'Una consigna nueva', 'Tirar con la pelota muy alta'):
            with self.subTest(consigna=consigna):
                self.assertEqual(esperado(consigna), {})


class ResultadoAJsonTests(unittest.TestCase):
    def test_orden_nombres_medidas_estados_y_detalles(self):
        resultados = {
            'llegada-coordinada': ('prueba', -25.0, 'Primera línea\nSegunda línea'),
            'rodilla': ('ok', 120.0, 'Dentro del rango'),
            'muneca': ('NA', None, 'Sin punto'),
            'pie-adelantado': ('corregir', 12.0, 'Adelantar'),
        }
        self.assertEqual(resultado_a_json(resultados, 'perfil'), [
            {'clave': 'llegada-coordinada', 'nombre': 'Llegada coordinada',
             'estado': 'prueba', 'valor': -25.0, 'medida': '-25.0 ms',
             'detalle': 'Primera línea\nSegunda línea'},
            {'clave': 'rodilla', 'nombre': 'Flexión de rodilla', 'estado': 'ok',
             'valor': 120.0, 'medida': '120.0°', 'detalle': 'Dentro del rango'},
            {'clave': 'muneca', 'nombre': 'Mano firme', 'estado': 'NA',
             'valor': None, 'medida': '', 'detalle': 'Sin punto'},
            {'clave': 'pie-adelantado', 'nombre': 'Pie adelantado', 'estado': 'corregir',
             'valor': 12.0, 'medida': '+12.0 % del largo', 'detalle': 'Adelantar'},
        ])

    def test_vista_trasera_y_medida_con_signo(self):
        self.assertEqual(resultado_a_json({'antebrazo': ('ok', -2.0, '')}, 'atras'), [
            {'clave': 'antebrazo', 'nombre': 'Antebrazo alineado', 'estado': 'ok',
             'valor': -2.0, 'medida': '-2.0°', 'detalle': ''},
        ])

    def test_no_finitos_se_serializan_como_null(self):
        for valor in (float('nan'), float('inf'), float('-inf')):
            with self.subTest(valor=valor):
                resultado = resultado_a_json({'rodilla': ('NA', valor, 'Sin medida')}, 'perfil')
                self.assertIsNone(resultado[0]['valor'])
                json.dumps(resultado, allow_nan=False)

    def test_estados_invalidos(self):
        for estado in ('OK', 'error', '', None):
            with self.subTest(estado=estado), self.assertRaises(ValueError):
                resultado_a_json({'rodilla': (estado, 90.0, '')}, 'perfil')

    def test_vistas_invalidas(self):
        for vista in ('trasera', '', None):
            with self.subTest(vista=vista), self.assertRaises(ValueError):
                resultado_a_json({'rodilla': ('ok', 90.0, '')}, vista)

    def test_resultados_vacios(self):
        for vista in ('perfil', 'atras'):
            with self.subTest(vista=vista):
                self.assertEqual(resultado_a_json({}, vista), [])


class ResumenPruebasTests(unittest.TestCase):
    def tiro(self, identificador, consigna):
        return {'id': identificador, 'consigna': consigna}

    def chequeos(self, *pares):
        return [{'clave': clave, 'nombre': clave, 'estado': estado, 'valor': None,
                 'medida': '', 'detalle': ''} for clave, estado in pares]

    def test_consignas_orden_y_conteos_solo_del_chequeo_y_vista_esperados(self):
        codo = 'Abrir mucho el codo'
        piernas = 'Sin flexionar las piernas'
        tiros = [self.tiro('C1', codo), self.tiro('P1', piernas)]
        tiros += [self.tiro(f'C{i}', codo) for i in range(2, 7)]
        resultados = {
            ('C1', 'atras'): self.chequeos(('codo-cuerpo', 'corregir')),
            ('C2', 'atras'): self.chequeos(('codo-cuerpo', 'NA')),
            ('C3', 'atras'): self.chequeos(('codo-cuerpo', 'prueba')),
            ('C4', 'atras'): self.chequeos(('codo-cuerpo', 'ok')),
            ('C5', 'atras'): self.chequeos(('antebrazo', 'corregir')),
            ('C6', 'perfil'): self.chequeos(('codo-cuerpo', 'corregir')),
            ('P1', 'perfil'): self.chequeos(('rodilla', 'corregir')),
        }
        self.assertEqual(resumen_pruebas(tiros, resultados), {
            'consignas': [
                {'consigna': codo, 'vista': 'atras', 'chequeo': 'codo-cuerpo',
                 'tiros': 6, 'analizados': 4, 'detectados': 1, 'sin_veredicto': 1},
                {'consigna': piernas, 'vista': 'perfil', 'chequeo': 'rodilla',
                 'tiros': 1, 'analizados': 1, 'detectados': 1, 'sin_veredicto': 0},
            ], 'normales': [],
        })

    def test_pares_faltantes_y_resultados_vacios(self):
        consigna = 'Sin flexionar las piernas'
        tiros = [self.tiro('A', consigna), self.tiro('B', consigna)]
        self.assertEqual(resumen_pruebas(tiros, {('B', 'perfil'): []}), {
            'consignas': [{'consigna': consigna, 'vista': 'perfil', 'chequeo': 'rodilla',
                           'tiros': 2, 'analizados': 0, 'detectados': 0, 'sin_veredicto': 0}],
            'normales': [],
        })

    def test_normales_orden_por_vista_y_aparicion_excluye_otras_consignas(self):
        tiros = [self.tiro(f'N{i}', 'Tiro normal') for i in range(1, 6)]
        tiros += [self.tiro('X', 'Consigna desconocida')]
        resultados = {
            ('N1', 'atras'): self.chequeos(('antebrazo', 'prueba'), ('codo-cuerpo', 'corregir')),
            ('N1', 'perfil'): self.chequeos(('muneca', 'ok'), ('rodilla', 'corregir')),
            ('N2', 'perfil'): self.chequeos(('rodilla', 'NA'), ('muneca', 'prueba')),
            ('N3', 'perfil'): self.chequeos(('rodilla', 'prueba')),
            ('N4', 'perfil'): [],
            ('X', 'perfil'): self.chequeos(('rodilla', 'corregir'), ('hombro-90', 'NA')),
        }
        self.assertEqual(resumen_pruebas(tiros, resultados), {
            'consignas': [], 'normales': [
                {'vista': 'perfil', 'chequeo': 'muneca', 'analizados': 2,
                 'correcciones': 0, 'sin_veredicto': 0},
                {'vista': 'perfil', 'chequeo': 'rodilla', 'analizados': 3,
                 'correcciones': 1, 'sin_veredicto': 1},
                {'vista': 'atras', 'chequeo': 'antebrazo', 'analizados': 1,
                 'correcciones': 0, 'sin_veredicto': 0},
                {'vista': 'atras', 'chequeo': 'codo-cuerpo', 'analizados': 1,
                 'correcciones': 1, 'sin_veredicto': 0},
            ],
        })

    def test_sin_tiros(self):
        self.assertEqual(resumen_pruebas([], {}), {'consignas': [], 'normales': []})


class PosesAJsonTests(unittest.TestCase):
    def test_redondeo_nan_y_json_estricto(self):
        poses = np.full((2, 17, 2), np.nan)
        poses[0, 0] = [12.34, -8.76]
        poses[0, 1] = [np.nan, 4.0]
        poses[0, 2] = [4.0, np.nan]
        poses[1, 16] = [0.0, 99.99]
        resultado = poses_a_json(np.array([0.12345, 1.98765]), poses, 640, 480)
        puntos = [[None] * 17 for _ in range(2)]
        puntos[0][0] = [12.3, -8.8]
        puntos[1][16] = [0.0, 100.0]
        self.assertEqual(resultado, {
            'ancho': 640, 'alto': 480, 'tiempos': [0.123, 1.988], 'puntos': puntos,
        })
        json.dumps(resultado, allow_nan=False)

    def test_arrays_vacios_con_formas_validas(self):
        self.assertEqual(poses_a_json(np.empty(0), np.empty((0, 17, 2)), 640, 480), {
            'ancho': 640, 'alto': 480, 'tiempos': [], 'puntos': [],
        })

    def test_formas_invalidas(self):
        casos = [
            (np.zeros(2), np.zeros((1, 17, 2))),
            (np.zeros((2, 1)), np.zeros((2, 17, 2))),
            (np.array(0.0), np.zeros((1, 17, 2))),
            (np.zeros(2), np.zeros((2, 16, 2))),
            (np.zeros(2), np.zeros((2, 17, 3))),
            (np.zeros(2), np.zeros((2, 17))),
        ]
        for tiempos, poses in casos:
            with self.subTest(tiempos=tiempos.shape, poses=poses.shape), self.assertRaises(ValueError):
                poses_a_json(tiempos, poses, 640, 480)


class ResumenSueltasTests(unittest.TestCase):
    def test_vacio(self):
        self.assertEqual(app_demo.resumen_sueltas([]), {
            'tiros': 0, 'cerca': 0, 'mediana_ms': None,
        })

    def test_limite_inclusivo_de_100_ms_en_ambos_sentidos(self):
        pares = [(0.1, 0.0), (0.0, 0.1), (0.1001, 0.0), (0.0, 0.1001)]
        self.assertEqual(app_demo.resumen_sueltas(pares), {
            'tiros': 4, 'cerca': 2, 'mediana_ms': 100,
        })

    def test_mediana_par_promedia_los_dos_errores_centrales(self):
        pares = [(0.5, 0.0), (0.0, 0.01), (0.2, 0.0), (0.0, 0.04)]
        self.assertEqual(app_demo.resumen_sueltas(pares), {
            'tiros': 4, 'cerca': 2, 'mediana_ms': 120,
        })

    def test_mediana_impar_de_errores_absolutos_y_redondeo(self):
        pares = [(0.0, 0.0506), (0.0, 0.0), (0.8, 0.0)]
        resultado = app_demo.resumen_sueltas(pares)
        self.assertEqual(resultado, {'tiros': 3, 'cerca': 2, 'mediana_ms': 51})
        self.assertIsInstance(resultado['mediana_ms'], int)


class PrecalcularTests(unittest.TestCase):
    def setUp(self):
        temporal = TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.carpeta = Path(temporal.name)
        self.clips = self.carpeta / 'clips'
        self.datos = self.carpeta / 'datos'
        self.analisis = []
        self.conversiones = []
        self.llamadas = []
        self.fallas = set()
        self.fallas_conversion = set()
        self.detecciones = {
            'T1-01-perfil.mp4': ('frente', 'atras', 2.75, 'pelota'),
            'T1-01-atras.mp4': ('oblicua', 'perfil', 1.25, 'pose'),
            'T2-01-perfil.mp4': ('perfil', 'perfil', 2.5, 'pose'),
            'T2-01-atras.mp4': ('atras', 'atras', 3.25, 'pelota'),
        }
        self.tiros = [
            {'id': 'T1-01', 'tanda': 1, 'tiro': 1, 'tirador': 'P1',
             'consigna': 'Tiro normal', 'mano': 'izquierda',
             'videos': {'perfil': 'perfil1.mp4', 'atras': 'atras1.MOV'},
             'suelta': {'perfil': 6.25, 'atras': 2.0}},
            {'id': 'T2-01', 'tanda': 2, 'tiro': 1, 'tirador': 'P2',
             'consigna': 'Tiro normal', 'mano': 'derecha',
             'videos': {'perfil': 'perfil2.mp4', 'atras': 'atras2.MOV'},
             'suelta': {'perfil': 8.0, 'atras': 4.0}},
        ]

    def analizador(self, video, mano):
        self.analisis.append((video, mano))
        self.llamadas.append(('analizar', video, mano))
        if Path(video).name in self.fallas:
            raise ValueError('No se encontró la pose')
        self.assertTrue(Path(video).is_file(), 'El tramo debe existir antes de analizarlo')
        vista, vista_demo, suelta, metodo = self.detecciones[Path(video).name]
        return {
            'vista': vista, 'suelta': suelta, 'metodo_suelta': metodo,
            'resultados': {
                clave: ('ok', 120.0, 'Dentro del rango')
                for clave in CHEQUEOS_POR_VISTA[vista_demo] if clave != 'arranque-coordinado'
            },
            'registro': {
                'tiempos': np.array([0.25, suelta, suelta + 0.25]),
                'poses': np.zeros((3, 17, 2)), 'ancho': 640, 'alto': 480,
            },
        }

    def convertidor(self, origen, destino, inicio=None, fin=None):
        self.conversiones.append((origen, destino, inicio, fin))
        self.llamadas.append(('convertir', origen, destino, inicio, fin))
        if Path(destino).name in self.fallas_conversion:
            raise ValueError('No se pudo convertir el tramo')
        destino = Path(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(b'video falso')
        return {'fps': 30.0, 'duracion': fin - inicio, 'ancho': 640, 'alto': 480}

    def calcular(self, **opciones):
        return precalcular(self.tiros, self.clips, self.datos,
                           self.analizador, self.convertidor, **opciones)

    def leer_resultado(self, identificador, vista):
        ruta = self.datos / 'pruebas' / f'{identificador}-{vista}.json'
        return json.loads(ruta.read_text(encoding='utf-8'))

    def test_convierte_antes_de_analizar_el_mp4_del_tramo(self):
        procesados = self.calcular()
        pares = [(t['id'], vista) for t in self.tiros for vista in ('perfil', 'atras')]
        self.assertCountEqual(procesados, pares)
        self.assertCountEqual(self.analisis, [
            (self.datos / 'pruebas' / f"{t['id']}-{vista}.mp4", t['mano'])
            for t in self.tiros for vista in ('perfil', 'atras')
        ])
        conversiones = []
        for tiro in self.tiros:
            for vista in ('perfil', 'atras'):
                suelta = tiro['suelta'][vista]
                inicio = max(0, suelta - 3)
                destino = self.datos / 'pruebas' / f"{tiro['id']}-{vista}.mp4"
                conversion = (self.clips / tiro['videos'][vista], destino, inicio, suelta + 1.5)
                conversiones.append(conversion)
                self.assertTrue(destino.is_file())
                self.assertLess(self.llamadas.index(('convertir', *conversion)),
                                self.llamadas.index(('analizar', destino, tiro['mano'])))
        self.assertCountEqual(self.conversiones, conversiones)

    def test_json_con_vista_detectada_sueltas_y_poses_relativas_al_tramo(self):
        self.calcular()
        for tiro in self.tiros:
            for vista in ('perfil', 'atras'):
                with self.subTest(id=tiro['id'], vista=vista):
                    nombre = f"{tiro['id']}-{vista}.mp4"
                    detectada, vista_demo, suelta, metodo = self.detecciones[nombre]
                    inicio = max(0, tiro['suelta'][vista] - 3)
                    chequeos = [
                        {'clave': clave, 'nombre': NOMBRES[clave], 'estado': 'ok',
                         'valor': 120.0, 'medida': formatear_medida(clave, 120.0),
                         'detalle': 'Dentro del rango'}
                        for clave in CHEQUEOS_POR_VISTA[vista_demo]
                        if clave != 'arranque-coordinado'
                    ]
                    self.assertEqual(self.leer_resultado(tiro['id'], vista), {
                        'id': tiro['id'], 'vista': vista, 'vista_detectada': detectada,
                        'mano': tiro['mano'], 'suelta': suelta, 'metodo_suelta': metodo,
                        'suelta_registro': tiro['suelta'][vista] - inicio,
                        'chequeos': chequeos, 'video': f'/media/pruebas/{nombre}',
                        'poses': {
                            'ancho': 640, 'alto': 480,
                            'tiempos': [0.25, suelta, suelta + 0.25],
                            'puntos': [[[0.0, 0.0] for _ in range(17)] for _ in range(3)],
                        },
                    })

    def test_serializa_chequeos_con_vista_demo_de_la_detectada(self):
        for nombre, (detectada, vista_demo, _, _) in self.detecciones.items():
            identificador, vista = nombre.removesuffix('.mp4').rsplit('-', 1)
            with self.subTest(vista_detectada=detectada):
                with patch.object(app_demo, 'resultado_a_json', wraps=resultado_a_json) as serializar:
                    self.calcular(ids=[identificador], vistas=(vista,))
                serializar.assert_called_once()
                resultados = {
                    clave: ('ok', 120.0, 'Dentro del rango')
                    for clave in CHEQUEOS_POR_VISTA[vista_demo] if clave != 'arranque-coordinado'
                }
                serializar.assert_called_once_with(resultados, vista_demo)

    def test_filtra_ids_y_vistas(self):
        self.assertEqual(self.calcular(ids=['T2-01'], vistas=('atras',)), [('T2-01', 'atras')])
        self.assertEqual(self.analisis, [
            (self.datos / 'pruebas' / 'T2-01-atras.mp4', 'derecha'),
        ])
        self.assertEqual(len(self.conversiones), 1)
        archivos = {ruta.name for ruta in (self.datos / 'pruebas').iterdir()}
        self.assertEqual(archivos, {'T2-01-atras.json', 'T2-01-atras.mp4'})

    def test_no_repite_pares_calculados_y_completa_los_faltantes(self):
        self.calcular(ids=['T1-01'], vistas=('perfil',))
        ruta = self.datos / 'pruebas' / 'T1-01-perfil.json'
        guardado = ruta.read_bytes()
        self.analisis.clear()
        self.conversiones.clear()
        self.assertCountEqual(self.calcular(), [
            ('T1-01', 'atras'), ('T2-01', 'perfil'), ('T2-01', 'atras'),
        ])
        self.assertEqual(len(self.analisis), 3)
        self.assertEqual(len(self.conversiones), 3)
        self.assertEqual(ruta.read_bytes(), guardado)
        self.analisis.clear()
        self.conversiones.clear()
        self.assertEqual(self.calcular(), [])
        self.assertEqual(self.analisis, [])
        self.assertEqual(self.conversiones, [])

    def test_rehacer_repite_resultados_existentes(self):
        self.calcular(ids=['T1-01'], vistas=('perfil',))
        self.analisis.clear()
        self.conversiones.clear()
        self.assertEqual(self.calcular(ids=['T1-01'], vistas=('perfil',), rehacer=True),
                         [('T1-01', 'perfil')])
        self.assertEqual(len(self.analisis), 1)
        self.assertEqual(len(self.conversiones), 1)

    def test_value_error_analizador_se_guarda_continua_y_solo_reintenta_con_rehacer(self):
        self.fallas.add('T1-01-perfil.mp4')
        self.assertCountEqual(self.calcular(vistas=('perfil',)), [
            ('T1-01', 'perfil'), ('T2-01', 'perfil'),
        ])
        self.assertEqual(self.leer_resultado('T1-01', 'perfil'), {
            'id': 'T1-01', 'vista': 'perfil', 'error': 'No se encontró la pose',
        })
        self.assertEqual(self.leer_resultado('T2-01', 'perfil')['id'], 'T2-01')
        self.assertEqual(len(self.analisis), 2)
        self.assertEqual(len(self.conversiones), 2)
        self.analisis.clear()
        self.conversiones.clear()
        self.fallas.clear()
        self.assertEqual(self.calcular(vistas=('perfil',)), [])
        self.assertEqual(self.analisis, [])
        self.assertEqual(self.conversiones, [])
        self.assertEqual(self.calcular(ids=['T1-01'], vistas=('perfil',), rehacer=True),
                         [('T1-01', 'perfil')])
        resultado = self.leer_resultado('T1-01', 'perfil')
        self.assertNotIn('error', resultado)
        self.assertEqual(resultado['chequeos'][0]['estado'], 'ok')
        self.assertEqual(len(self.analisis), 1)
        self.assertEqual(len(self.conversiones), 1)

    def test_value_error_convertidor_se_guarda_continua_y_solo_reintenta_con_rehacer(self):
        self.fallas_conversion.add('T1-01-perfil.mp4')
        self.assertCountEqual(self.calcular(vistas=('perfil',)), [
            ('T1-01', 'perfil'), ('T2-01', 'perfil'),
        ])
        self.assertEqual(self.leer_resultado('T1-01', 'perfil'), {
            'id': 'T1-01', 'vista': 'perfil', 'error': 'No se pudo convertir el tramo',
        })
        self.assertNotIn('error', self.leer_resultado('T2-01', 'perfil'))
        self.assertEqual(self.analisis, [
            (self.datos / 'pruebas' / 'T2-01-perfil.mp4', 'derecha'),
        ])
        self.assertEqual(len(self.conversiones), 2)
        self.analisis.clear()
        self.conversiones.clear()
        self.fallas_conversion.clear()
        self.assertEqual(self.calcular(vistas=('perfil',)), [])
        self.assertEqual(self.analisis, [])
        self.assertEqual(self.conversiones, [])
        self.assertEqual(self.calcular(ids=['T1-01'], vistas=('perfil',), rehacer=True),
                         [('T1-01', 'perfil')])
        self.assertNotIn('error', self.leer_resultado('T1-01', 'perfil'))
        self.assertEqual(len(self.analisis), 1)
        self.assertEqual(len(self.conversiones), 1)

    def test_sin_tiros_no_llama_al_analizador_ni_al_convertidor(self):
        self.tiros = []
        self.assertEqual(self.calcular(), [])
        self.assertEqual(self.analisis, [])
        self.assertEqual(self.conversiones, [])


if __name__ == '__main__':
    unittest.main()
