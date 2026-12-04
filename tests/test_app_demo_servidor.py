import http.client
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from app_demo import crear_servidor


class AppDemoServidorTests(unittest.TestCase):
    original_bytes = b'original ficticio distinto del convertido'
    converted_bytes = b'0123456789abcdef'

    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name) / 'datos'
        self.folder.mkdir()
        (self.folder / 'pruebas').mkdir()
        self.outside = Path(self.temporary.name) / 'fuera.mp4'
        self.outside.write_bytes(b'no debe salir de la carpeta')
        self.analysis_calls = []
        self.conversion_calls = []
        self.analysis_error = None
        self.metadata = {'fps': 30.0, 'duracion': 4.0, 'ancho': 640, 'alto': 480}
        self.shots = [
            {'id': 'T1-01', 'tanda': 1, 'tiro': 1, 'tirador': 'P1',
             'consigna': 'Tiro normal', 'mano': 'izquierda',
             'videos': {'perfil': 'perfil.mov', 'atras': 'atras.mp4'},
             'suelta': {'perfil': 1.0, 'atras': 1.5}},
            {'id': 'T2-01', 'tanda': 2, 'tiro': 1, 'tirador': 'P2',
             'consigna': 'Sin flexionar las piernas', 'mano': 'derecha',
             'videos': {'perfil': 'otro.mp4'}, 'suelta': {'perfil': 2.0}},
            {'id': 'T3-01', 'tanda': 3, 'tiro': 1, 'tirador': 'P3',
             'consigna': 'Tiro normal', 'mano': 'derecha',
             'videos': {'perfil': 'pendiente.mp4'}, 'suelta': {'perfil': 1.0}},
        ]
        self.profile_checks = [
            {'clave': 'rodilla', 'nombre': 'Flexi\u00f3n de rodilla', 'estado': 'ok',
             'valor': 120.0, 'medida': '120.0\u00b0', 'detalle': 'Dentro del rango'},
        ]
        self.rear_checks = [
            {'clave': 'codo-cuerpo', 'nombre': 'Codo cerca del cuerpo',
             'estado': 'corregir', 'valor': 35.0, 'medida': '35.0\u00b0',
             'detalle': 'Acercar el codo'},
        ]
        self.poses_json = {
            'ancho': 640, 'alto': 480, 'tiempos': [0.0, 0.5],
            'puntos': [[[10.0, 20.0]] * 17, [[30.0, 40.0]] * 17],
        }
        self.saved_profile = {
            'id': 'T1-01', 'vista': 'perfil', 'mano': 'izquierda', 'suelta': 1.0,
            'chequeos': self.profile_checks, 'poses': self.poses_json,
            'video': '/media/pruebas/T1-01-perfil.mp4',
        }
        self.saved_rear = {
            'id': 'T1-01', 'vista': 'atras', 'mano': 'izquierda', 'suelta': 1.5,
            'chequeos': self.rear_checks, 'poses': self.poses_json,
            'video': '/media/pruebas/T1-01-atras.mp4',
        }
        self._write_json('pruebas/T1-01-perfil.json', self.saved_profile)
        self._write_json('pruebas/T1-01-atras.json', self.saved_rear)
        self._write_json('pruebas/T2-01-perfil.json', {
            'id': 'T2-01', 'vista': 'perfil', 'error': 'No se encontro una pose',
        })
        (self.folder / 'pruebas' / 'clip.mp4').write_bytes(self.converted_bytes)
        self.server = crear_servidor(
            self.folder, analizador=self._fake_analyzer,
            convertidor=self._fake_converter, tiros=self.shots,
            clips=self.folder, puerto=0,
        )
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        try:
            self.server.shutdown()
        finally:
            self.server.server_close()
            self.thread.join(timeout=5)
        self.assertFalse(self.thread.is_alive())

    def _write_json(self, relative_path, payload):
        (self.folder / relative_path).write_text(
            json.dumps(payload, ensure_ascii=False), encoding='utf-8',
        )

    def _fake_analyzer(self, video, mano, suelta, vista):
        self.analysis_calls.append((video, mano, suelta, vista, Path(video).read_bytes()))
        if self.analysis_error is not None:
            raise ValueError(self.analysis_error)
        if vista == 'perfil':
            checks = {'rodilla': ('ok', 120.0, 'Dentro del rango')}
        else:
            checks = {'codo-cuerpo': ('corregir', 35.0, 'Acercar el codo')}
        poses = np.array([[[10.0, 20.0]] * 17, [[30.0, 40.0]] * 17])
        return checks, {
            'tiempos': np.array([0.0, 0.5]), 'poses': poses,
            'ancho': 640, 'alto': 480,
        }

    def _fake_converter(self, origen, destino, inicio=None, fin=None):
        self.conversion_calls.append((origen, destino, inicio, fin, Path(origen).read_bytes()))
        Path(destino).write_bytes(self.converted_bytes)
        return self.metadata.copy()

    def _request(self, path, method='GET', body=None, headers=None):
        connection = http.client.HTTPConnection(
            '127.0.0.1', self.server.server_port, timeout=5,
        )
        try:
            connection.request(method, path, body=body, headers=headers or {})
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def _json_request(self, path, method='GET', body=None, headers=None):
        status, response_headers, content = self._request(path, method, body, headers)
        self.assertEqual(response_headers.get_content_type(), 'application/json', content)
        return status, json.loads(content.decode('utf-8'))

    def _assert_api_error(self, path, expected_status, method='GET', body=None, headers=None):
        status, payload = self._json_request(path, method, body, headers)
        self.assertEqual(status, expected_status, payload)
        self.assertIsInstance(payload, dict)
        self.assertIsInstance(payload.get('error'), str)
        self.assertTrue(payload['error'])
        return payload

    def _upload(self, filename='tiro.MOV'):
        status, payload = self._json_request(
            '/api/videos', 'POST', self.original_bytes, {'X-Nombre': filename},
        )
        self.assertIn(status, (200, 201), payload)
        self.assertRegex(payload['id'], r'\A[0-9a-fA-F]{12}\Z')
        return payload

    def _analysis_body(self, upload_id, **changes):
        payload = {'id': upload_id, 'suelta': 1.0, 'mano': 'izquierda', 'vista': 'perfil'}
        payload.update(changes)
        return json.dumps(payload).encode('utf-8')

    def test_root_serves_html(self):
        status, headers, content = self._request('/')
        self.assertEqual(status, 200)
        self.assertEqual(headers.get_content_type(), 'text/html')
        self.assertIn(b'<html', content.lower())

    def test_app_serves_static_files_with_their_content_types(self):
        routes = [
            ('/app/index.html', ('text/html',)),
            ('/app/app.js', ('text/javascript', 'application/javascript')),
            ('/app/app.css', ('text/css',)),
        ]

        for path, content_types in routes:
            with self.subTest(path=path):
                status, headers, content = self._request(path)
                self.assertEqual(status, 200)
                self.assertIn(headers.get_content_type(), content_types)
                self.assertTrue(content)

    def test_app_rejects_traversal(self):
        paths = ['/app/../AGENTS.md', '/app/%2e%2e/AGENTS.md', '/app/..%2fAGENTS.md']

        for path in paths:
            with self.subTest(path=path):
                status, _, _ = self._request(path)
                self.assertEqual(status, 404)

    def test_pruebas_lists_saved_missing_and_failed_results(self):
        status, payload = self._json_request('/api/pruebas')
        self.assertEqual(status, 200)
        expected_shots = []

        for shot in self.shots:
            expected = dict(shot)
            expected['resultados'] = {'perfil': None, 'atras': None}
            if shot['id'] == 'T1-01':
                expected['resultados'] = {
                    'perfil': self.profile_checks, 'atras': self.rear_checks,
                }
            expected_shots.append(expected)

        self.assertEqual(payload['tiros'], expected_shots)
        self.assertEqual(payload['resumen'], {
            'consignas': [
                {'consigna': 'Sin flexionar las piernas', 'vista': 'perfil',
                 'chequeo': 'rodilla', 'tiros': 1, 'analizados': 0,
                 'detectados': 0, 'sin_veredicto': 0},
            ],
            'normales': [
                {'vista': 'perfil', 'chequeo': 'rodilla', 'analizados': 1,
                 'correcciones': 0, 'sin_veredicto': 0},
                {'vista': 'atras', 'chequeo': 'codo-cuerpo', 'analizados': 1,
                 'correcciones': 1, 'sin_veredicto': 0},
            ],
        })
        self.assertEqual(self.analysis_calls, [])
        self.assertEqual(self.conversion_calls, [])

    def test_prueba_returns_saved_json_for_each_view(self):

        for view, expected in [('perfil', self.saved_profile), ('atras', self.saved_rear)]:
            with self.subTest(view=view):
                status, payload = self._json_request(f'/api/pruebas/T1-01/{view}')
                self.assertEqual(status, 200)
                self.assertEqual(payload, expected)

        self.assertEqual(self.analysis_calls, [])
        self.assertEqual(self.conversion_calls, [])

    def test_prueba_returns_404_for_unknown_or_uncalculated_shot(self):

        for shot_id in ['T9-99', 'T3-01']:
            with self.subTest(shot_id=shot_id):
                self._assert_api_error(f'/api/pruebas/{shot_id}/perfil', 404)

    def test_prueba_rejects_invalid_view(self):
        self._assert_api_error('/api/pruebas/T1-01/frente', 400)

    def test_upload_accepts_all_extensions_and_preserves_original(self):
        extensions = ['.mp4', '.mov', '.webm', '.mkv', '.avi', '.MP4', '.MOV', '.WeBm', '.MKV', '.AVI']
        upload_ids = set()

        for extension in extensions:
            with self.subTest(extension=extension):
                payload = self._upload(f'tiro{extension}')
                upload_id = payload['id']
                self.assertNotIn(upload_id, upload_ids)
                upload_ids.add(upload_id)
                expected_video = f'/media/subidas/{upload_id}/video.mp4'
                self.assertEqual(payload['video'], expected_video)

                for key, value in self.metadata.items():
                    self.assertEqual(payload[key], value)

                original, converted, start, end, content = self.conversion_calls[-1]
                self.assertIsInstance(original, Path)
                self.assertIsInstance(converted, Path)
                self.assertEqual(original.parent, self.folder / 'subidas' / upload_id)
                self.assertEqual(original.stem, 'original')
                self.assertEqual(original.suffix.lower(), extension.lower())
                self.assertEqual(original.read_bytes(), self.original_bytes)
                self.assertEqual(content, self.original_bytes)
                self.assertEqual(converted, original.parent / 'video.mp4')
                self.assertEqual(converted.read_bytes(), self.converted_bytes)
                self.assertIsNone(start)
                self.assertIsNone(end)
                status, _, video = self._request(payload['video'])
                self.assertEqual(status, 200)
                self.assertEqual(video, self.converted_bytes)

        self.assertEqual(len(self.conversion_calls), len(extensions))
        self.assertEqual(self.analysis_calls, [])

    def test_upload_rejects_invalid_extension_and_empty_body(self):
        cases = [('tiro.txt', self.original_bytes), ('tiro', self.original_bytes),
                 ('tiro.mp4.exe', self.original_bytes), ('tiro.mp4', b'')]

        for filename, content in cases:
            with self.subTest(filename=filename, empty=not content):
                self._assert_api_error(
                    '/api/videos', 400, 'POST', content, {'X-Nombre': filename},
                )

        self.assertEqual(self.conversion_calls, [])
        self.assertEqual(self.analysis_calls, [])

    def test_analysis_uses_original_returns_json_and_saves_response(self):
        upload = self._upload()
        cases = [('izquierda', 'perfil', 0.0), ('derecha', 'atras', 3.99)]

        for hand, view, release in cases:
            with self.subTest(hand=hand, view=view, release=release):
                status, payload = self._json_request(
                    '/api/analisis', 'POST',
                    self._analysis_body(upload['id'], mano=hand, vista=view, suelta=release),
                    {'Content-Type': 'application/json'},
                )
                self.assertEqual(status, 200)
                self.assertEqual(payload['id'], upload['id'])
                self.assertEqual(payload['mano'], hand)
                self.assertEqual(payload['vista'], view)
                self.assertEqual(payload['suelta'], release)
                self.assertEqual(payload['video'], upload['video'])
                expected_checks = self.profile_checks if view == 'perfil' else self.rear_checks
                self.assertEqual(payload['chequeos'], expected_checks)
                self.assertEqual(payload['poses'], self.poses_json)
                self.assertIsInstance(payload['segundos'], (int, float))
                self.assertGreaterEqual(payload['segundos'], 0)
                original = self.conversion_calls[0][0]
                self.assertEqual(self.analysis_calls[-1], (
                    original, hand, release, view, self.original_bytes,
                ))
                saved = self.folder / 'subidas' / upload['id'] / 'resultado.json'
                self.assertEqual(json.loads(saved.read_text(encoding='utf-8')), payload)

        self.assertEqual(len(self.analysis_calls), len(cases))
        self.assertEqual(len(self.conversion_calls), 1)

    def test_analysis_rejects_invalid_values(self):
        upload = self._upload()
        changes = [
            {'mano': 'ambas'}, {'mano': None}, {'vista': 'frente'}, {'vista': None},
            {'suelta': -0.1}, {'suelta': 4.0}, {'suelta': 5.0},
            {'suelta': '1.0'}, {'suelta': None}, {'suelta': []}, {'suelta': {}},
        ]

        for change in changes:
            with self.subTest(change=change):
                self._assert_api_error(
                    '/api/analisis', 400, 'POST',
                    self._analysis_body(upload['id'], **change),
                    {'Content-Type': 'application/json'},
                )

        self.assertEqual(self.analysis_calls, [])

    def test_analysis_rejects_empty_malformed_or_non_object_json(self):

        for body in [b'', b'{', b'{"id":', b'no es json', b'[]', b'null', b'42']:
            with self.subTest(body=body):
                self._assert_api_error(
                    '/api/analisis', 400, 'POST', body,
                    {'Content-Type': 'application/json'},
                )

        self.assertEqual(self.analysis_calls, [])

    def test_analysis_rejects_missing_fields(self):
        upload = self._upload()
        complete = json.loads(self._analysis_body(upload['id']))

        for field in complete:
            with self.subTest(field=field):
                incomplete = complete.copy()
                del incomplete[field]
                self._assert_api_error(
                    '/api/analisis', 400, 'POST', json.dumps(incomplete).encode('utf-8'),
                    {'Content-Type': 'application/json'},
                )

        self.assertEqual(self.analysis_calls, [])

    def test_analysis_returns_404_for_unknown_upload(self):
        self._assert_api_error(
            '/api/analisis', 404, 'POST', self._analysis_body('abcdef123456'),
            {'Content-Type': 'application/json'},
        )
        self.assertEqual(self.analysis_calls, [])

    def test_analysis_returns_value_error_message(self):
        upload = self._upload()
        self.analysis_error = 'No se pudo encontrar la liberacion'
        payload = self._assert_api_error(
            '/api/analisis', 400, 'POST', self._analysis_body(upload['id']),
            {'Content-Type': 'application/json'},
        )
        self.assertEqual(payload['error'], self.analysis_error)
        self.assertEqual(len(self.analysis_calls), 1)

    def test_media_returns_complete_file(self):
        status, _, content = self._request('/media/pruebas/clip.mp4')
        self.assertEqual(status, 200)
        self.assertEqual(content, self.converted_bytes)

    def test_media_supports_partial_open_and_single_byte_ranges(self):
        ranges = [('bytes=2-5', 2, 5), ('bytes=10-', 10, 15), ('bytes=0-0', 0, 0)]

        for requested_range, start, end in ranges:
            with self.subTest(requested_range=requested_range):
                status, headers, content = self._request(
                    '/media/pruebas/clip.mp4', headers={'Range': requested_range},
                )
                self.assertEqual(status, 206)
                self.assertEqual(headers['Accept-Ranges'], 'bytes')
                self.assertEqual(headers['Content-Range'], f'bytes {start}-{end}/16')
                self.assertEqual(content, self.converted_bytes[start:end + 1])

    def test_media_rejects_invalid_ranges(self):

        for requested_range in ['bytes=16-', 'bytes=100-120', 'bytes=8-2', 'bytes=abc-def']:
            with self.subTest(requested_range=requested_range):
                status, _, _ = self._request(
                    '/media/pruebas/clip.mp4', headers={'Range': requested_range},
                )
                self.assertEqual(status, 416)

    def test_media_rejects_missing_files_and_traversal(self):
        paths = [
            '/media/inexistente.mp4', '/media/../fuera.mp4',
            '/media/%2e%2e/fuera.mp4', '/media/..%2ffuera.mp4',
            '/media/pruebas/../../fuera.mp4',
        ]

        for path in paths:
            with self.subTest(path=path):
                status, _, content = self._request(path)
                self.assertEqual(status, 404)
                self.assertNotIn(self.outside.read_bytes(), content)


if __name__ == '__main__':
    unittest.main()
