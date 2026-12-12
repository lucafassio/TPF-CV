"""Interfaz local del demo: una pestana en vivo y otra con las pruebas sobre la grabacion.

Uso:
    python scripts/app_demo.py [--puerto 8000] [--dispositivo cpu|cuda] [--rfdetr-suelta PESOS] [--no-abrir]
    python scripts/app_demo.py precalcular [--ids T1-01 ...] [--vistas perfil atras] [--rehacer]
"""

import argparse
import csv
import json
import mimetypes
import re
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from math import isfinite
from pathlib import Path
from time import perf_counter
from urllib.parse import unquote, urlsplit

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analisis_auto import MOTIVO_SUELTA_DE_RESPALDO, requiere_abstencion_suelta, vista_demo  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_APP = RAIZ / 'app'
DATOS = RAIZ / 'data' / 'app'
CLIPS = RAIZ / 'data' / 'grabacion' / 'clips'
TIROS_CSV = RAIZ / 'docs' / 'grabacion' / 'tiros.csv'
TANDAS_CSV = RAIZ / 'docs' / 'grabacion' / 'tandas.csv'

MANOS = {'P1': 'izquierda', 'P2': 'derecha', 'P3': 'derecha'}
VISTAS = ('perfil', 'atras')
ESTADOS = ('ok', 'corregir', 'NA', 'prueba')
EXTENSIONES = ('.mp4', '.mov', '.webm', '.mkv', '.avi')
ANTES_S, DESPUES_S = 3.0, 1.5
ESPERADO = {
    'Sin flexionar las piernas': {'perfil': 'rodilla'},
    'Abrir mucho el codo': {'atras': 'codo-cuerpo'},
    'Soltar antes de terminar de subir': {'perfil': 'llegada-coordinada'},
    'Soltar después de subir el cuerpo': {'perfil': 'llegada-coordinada'},
}
NORMAL = 'Tiro normal'


# ---------------------------------------------------------------- datos

def leer_tiros(ruta_tiros, ruta_tandas):
    with open(ruta_tandas, encoding='utf-8', newline='') as archivo:
        tandas = {int(fila['tanda']): fila for fila in csv.DictReader(archivo)}
    tiros = []
    with open(ruta_tiros, encoding='utf-8', newline='') as archivo:
        for fila in csv.DictReader(archivo):
            tanda = int(fila['tanda'])
            if tanda not in tandas:
                raise ValueError(f'La tanda {tanda} del tiro {fila["id"]} no esta en el registro de tandas')
            if fila['tirador'] not in MANOS:
                raise ValueError(f'Tirador desconocido: {fila["tirador"]}')
            tiros.append({
                'id': fila['id'], 'tanda': tanda, 'tiro': int(fila['tiro']), 'tirador': fila['tirador'],
                'consigna': fila['consigna'], 'mano': MANOS[fila['tirador']],
                'videos': {'perfil': tandas[tanda]['archivo_perfil'], 'atras': tandas[tanda]['archivo_trasera']},
                'suelta': {'perfil': float(fila['suelta_perfil_s']), 'atras': float(fila['suelta_trasera_s'])},
            })
    return tiros


def esperado(consigna):
    return dict(ESPERADO.get(consigna, {}))


def _numero(valor):
    if valor is None:
        return None
    valor = float(valor)
    return valor if isfinite(valor) else None


def resultado_a_json(resultados, vista):
    from demo_perfil import NOMBRES, formatear_medida

    if vista not in VISTAS:
        raise ValueError(f'Vista desconocida: {vista}')
    salida = []
    for clave, (estado, valor, detalle) in resultados.items():
        if estado not in ESTADOS:
            raise ValueError(f'Estado desconocido: {estado}')
        valor = _numero(valor)
        salida.append({
            'clave': clave, 'nombre': NOMBRES[clave], 'estado': estado, 'valor': valor,
            'medida': formatear_medida(clave, valor) if valor is not None else '',
            'detalle': detalle or '',
        })
    return salida


def _estado(lista, chequeo):
    for item in lista or ():
        if item['clave'] == chequeo:
            return item['estado']
    return None


def resumen_pruebas(tiros, resultados):
    consignas = []
    vistas_consigna = {}
    for tiro in tiros:
        for vista, chequeo in esperado(tiro['consigna']).items():
            clave = (tiro['consigna'], vista, chequeo)
            if clave not in vistas_consigna:
                vistas_consigna[clave] = {'consigna': tiro['consigna'], 'vista': vista, 'chequeo': chequeo,
                                          'tiros': 0, 'analizados': 0, 'detectados': 0, 'sin_veredicto': 0}
                consignas.append(vistas_consigna[clave])
            fila = vistas_consigna[clave]
            fila['tiros'] += 1
            estado = _estado(resultados.get((tiro['id'], vista)), chequeo)
            if estado is None:
                continue
            fila['analizados'] += 1
            fila['detectados'] += estado == 'corregir'
            fila['sin_veredicto'] += estado == 'NA'

    normales = {}
    for vista in VISTAS:
        for tiro in tiros:
            if tiro['consigna'] != NORMAL:
                continue
            for item in resultados.get((tiro['id'], vista)) or ():
                fila = normales.setdefault((vista, item['clave']), {
                    'vista': vista, 'chequeo': item['clave'], 'analizados': 0, 'correcciones': 0, 'sin_veredicto': 0})
                fila['analizados'] += 1
                fila['correcciones'] += item['estado'] == 'corregir'
                fila['sin_veredicto'] += item['estado'] == 'NA'
    return {'consignas': consignas, 'normales': list(normales.values())}


def resumen_sueltas(pares):
    errores = [abs(float(auto) - float(registro)) for auto, registro in pares]
    if not errores:
        return {'tiros': 0, 'cerca': 0, 'mediana_ms': None}
    return {'tiros': len(errores), 'cerca': sum(e <= 0.100 + 1e-9 for e in errores),
            'mediana_ms': int(round(float(np.median(errores)) * 1000))}


def poses_a_json(tiempos, poses, ancho, alto):
    tiempos = np.asarray(tiempos, dtype=float)
    poses = np.asarray(poses, dtype=float)
    if tiempos.ndim != 1 or poses.ndim != 3 or poses.shape[1:] != (17, 2) or len(poses) != len(tiempos):
        raise ValueError('Las poses tienen que ser (n, 17, 2) con un tiempo por cuadro')
    puntos = [[None if not np.isfinite(p).all() else [round(float(p[0]), 1), round(float(p[1]), 1)]
               for p in pose] for pose in poses]
    return {'ancho': int(ancho), 'alto': int(alto), 'tiempos': [round(float(t), 3) for t in tiempos],
            'puntos': puntos}


def _registro_a_json(registro, desfase=0.0):
    tiempos = np.asarray(registro.get('tiempos', ()), dtype=float) - desfase
    poses = np.asarray(registro.get('poses', np.empty((0, 17, 2))), dtype=float).reshape(-1, 17, 2)
    return poses_a_json(tiempos, poses, registro.get('ancho', 0), registro.get('alto', 0))


# ---------------------------------------------------------------- pruebas

def _ruta_prueba(carpeta_datos, id_tiro, vista, extension):
    return Path(carpeta_datos) / 'pruebas' / f'{id_tiro}-{vista}{extension}'


def precalcular(tiros, clips, carpeta_datos, analizador, convertidor, *, ids=None, vistas=VISTAS, rehacer=False,
                aviso=None):
    procesados = []
    (Path(carpeta_datos) / 'pruebas').mkdir(parents=True, exist_ok=True)
    pedidos = set(ids) if ids else None
    for tiro in tiros:
        if pedidos is not None and tiro['id'] not in pedidos:
            continue
        for vista in vistas:
            destino = _ruta_prueba(carpeta_datos, tiro['id'], vista, '.json')
            if destino.exists() and not rehacer:
                continue
            video = Path(clips) / tiro['videos'][vista]
            suelta = tiro['suelta'][vista]
            inicio, fin = max(0.0, suelta - ANTES_S), suelta + DESPUES_S
            if aviso:
                aviso(f'{tiro["id"]} {vista}')
            try:
                # Se recorta el tiro y se analiza el recorte como si fuera un video subido.
                mp4 = _ruta_prueba(carpeta_datos, tiro['id'], vista, '.mp4')
                convertidor(video, mp4, inicio, fin)
                salida = analizador(mp4, tiro['mano'])
                contenido = {
                    'id': tiro['id'], 'vista': vista, 'vista_detectada': salida['vista'], 'mano': tiro['mano'],
                    'suelta': round(float(salida['suelta']), 3), 'metodo_suelta': salida['metodo_suelta'],
                    'suelta_registro': round(suelta - inicio, 3),
                    'chequeos': resultado_a_json(salida['resultados'], vista_demo(salida['vista'])),
                    'poses': _registro_a_json(salida['registro']),
                    'video': f'/media/pruebas/{tiro["id"]}-{vista}.mp4',
                }
            except ValueError as error:
                contenido = {'id': tiro['id'], 'vista': vista, 'error': str(error)}
            destino.write_text(json.dumps(contenido, ensure_ascii=False), encoding='utf-8')
            procesados.append((tiro['id'], vista))
    return procesados


def _leer_prueba(carpeta_datos, id_tiro, vista):
    ruta = _ruta_prueba(carpeta_datos, id_tiro, vista, '.json')
    if not ruta.is_file():
        return None
    try:
        contenido = json.loads(ruta.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
    if 'error' in contenido:
        return None
    metodo = contenido.get('metodo_suelta')
    for chequeo in contenido.get('chequeos', []):
        if requiere_abstencion_suelta(chequeo['clave'], metodo):
            chequeo.update(estado='NA', valor=None, medida='', detalle=MOTIVO_SUELTA_DE_RESPALDO)
    return contenido


# ---------------------------------------------------------------- servidor

class ErrorPedido(Exception):
    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo


def _dentro(base, relativa):
    base = Path(base).resolve()
    if '\x00' in relativa:
        return None
    ruta = (base / relativa).resolve()
    try:
        ruta.relative_to(base)
    except ValueError:
        return None
    return ruta if ruta.is_file() else None


def crear_servidor(carpeta_datos, *, analizador, convertidor, tiros, clips, puerto=0, carpeta_app=CARPETA_APP):
    carpeta_datos = Path(carpeta_datos)
    carpeta_datos.mkdir(parents=True, exist_ok=True)
    tiros_por_id = {tiro['id']: tiro for tiro in tiros}
    candado = threading.Lock()
    subidas = {}

    class Manejador(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *args):
            pass

        # -------------------------------------------------- respuestas
        def _json(self, datos, codigo=HTTPStatus.OK):
            cuerpo = json.dumps(datos, ensure_ascii=False).encode('utf-8')
            self.send_response(codigo)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(cuerpo)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(cuerpo)

        def _error(self, codigo, mensaje):
            self._json({'error': mensaje}, codigo)

        def _archivo(self, ruta):
            tamano = ruta.stat().st_size
            tipo = mimetypes.guess_type(ruta.name)[0] or 'application/octet-stream'
            if tipo.startswith('text/') or tipo in ('application/javascript', 'application/json'):
                tipo += '; charset=utf-8'
            rango = self.headers.get('Range')
            inicio, fin, codigo = 0, tamano - 1, HTTPStatus.OK
            if rango:
                coincidencia = re.fullmatch(r'bytes=(\d*)-(\d*)', rango.strip())
                if not coincidencia or (not coincidencia[1] and not coincidencia[2]):
                    return self._rango_invalido(tamano)
                if coincidencia[1]:
                    inicio = int(coincidencia[1])
                    fin = int(coincidencia[2]) if coincidencia[2] else tamano - 1
                else:
                    inicio = max(0, tamano - int(coincidencia[2]))
                fin = min(fin, tamano - 1)
                if inicio >= tamano or inicio > fin:
                    return self._rango_invalido(tamano)
                codigo = HTTPStatus.PARTIAL_CONTENT
            largo = fin - inicio + 1
            self.send_response(codigo)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(largo))
            self.send_header('Accept-Ranges', 'bytes')
            if not tipo.startswith('video/'):
                self.send_header('Cache-Control', 'no-cache')
            if codigo == HTTPStatus.PARTIAL_CONTENT:
                self.send_header('Content-Range', f'bytes {inicio}-{fin}/{tamano}')
            self.end_headers()
            if self.command == 'HEAD':
                return None
            with open(ruta, 'rb') as archivo:
                archivo.seek(inicio)
                restante = largo
                while restante > 0:
                    bloque = archivo.read(min(1 << 20, restante))
                    if not bloque:
                        break
                    try:
                        self.wfile.write(bloque)
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        break
                    restante -= len(bloque)
            return None

        def _rango_invalido(self, tamano):
            self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
            self.send_header('Content-Range', f'bytes */{tamano}')
            self.send_header('Content-Length', '0')
            self.end_headers()

        # -------------------------------------------------- despacho
        def _despachar(self, rutas):
            camino = unquote(urlsplit(self.path).path)
            try:
                for patron, funcion in rutas:
                    coincidencia = re.fullmatch(patron, camino)
                    if coincidencia:
                        return funcion(*coincidencia.groups())
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'No existe')
            except ErrorPedido as error:
                self._error(error.codigo, str(error))
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass
            except Exception as error:  # noqa: BLE001 - la pagina tiene que recibir el motivo
                self._error(HTTPStatus.BAD_REQUEST, f'No se pudo completar el pedido: {error}')

        def do_GET(self):
            self._despachar([
                (r'/', lambda: self._estatico('index.html')),
                (r'/app/(.+)', self._estatico),
                (r'/media/(.+)', self._media),
                (r'/api/pruebas', self._pruebas),
                (r'/api/pruebas/([^/]+)', self._prueba_tiro),
                (r'/api/pruebas/([^/]+)/([^/]+)', self._prueba),
            ])

        def do_HEAD(self):
            self.do_GET()

        def do_DELETE(self):
            self._despachar([(r'/api/videos/([^/]*)', self._borrar)])

        def _borrar(self, identificador):
            if identificador not in subidas or not re.fullmatch(r'[0-9a-f]{12}', identificador):
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'Ese video no existe')
            carpeta = (carpeta_datos / 'subidas' / identificador).resolve()
            carpeta.relative_to((carpeta_datos / 'subidas').resolve())
            del subidas[identificador]
            shutil.rmtree(carpeta, ignore_errors=True)
            return self._json({'borrado': identificador})

        def do_POST(self):
            self._despachar([
                (r'/api/videos', self._subir),
                (r'/api/analisis', self._analizar),
            ])

        # -------------------------------------------------- rutas GET
        def _estatico(self, relativa):
            ruta = _dentro(carpeta_app, relativa)
            if ruta is None:
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'No existe')
            return self._archivo(ruta)

        def _media(self, relativa):
            ruta = _dentro(carpeta_datos, relativa)
            if ruta is None:
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'No existe')
            return self._archivo(ruta)

        def _pruebas(self):
            resultados, salida, sueltas = {}, [], []
            for tiro in tiros:
                por_vista = {}
                for vista in VISTAS:
                    prueba = _leer_prueba(carpeta_datos, tiro['id'], vista)
                    por_vista[vista] = prueba['chequeos'] if prueba else None
                    if prueba:
                        resultados[(tiro['id'], vista)] = prueba['chequeos']
                        if prueba.get('suelta') is not None and prueba.get('suelta_registro') is not None:
                            sueltas.append((prueba['suelta'], prueba['suelta_registro']))
                salida.append(dict(tiro, resultados=por_vista))
            resumen = resumen_pruebas(tiros, resultados)
            resumen['suelta'] = resumen_sueltas(sueltas)
            return self._json({'tiros': salida, 'resumen': resumen})

        def _prueba_tiro(self, id_tiro):
            tiro = tiros_por_id.get(id_tiro)
            if tiro is None:
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'Ese tiro no existe')
            return self._json({'id': id_tiro, 'consigna': tiro['consigna'], 'mano': tiro['mano'],
                               'esperado': esperado(tiro['consigna']),
                               'camaras': {v: _leer_prueba(carpeta_datos, id_tiro, v) for v in VISTAS}})

        def _prueba(self, id_tiro, vista):
            if vista not in VISTAS:
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'La vista tiene que ser perfil o atras')
            prueba = _leer_prueba(carpeta_datos, id_tiro, vista) if id_tiro in tiros_por_id else None
            if prueba is None:
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'Ese tiro no esta calculado')
            return self._json(prueba)

        # -------------------------------------------------- rutas POST
        def _cuerpo(self):
            try:
                largo = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'Content-Length invalido') from None
            if largo < 0:
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'Content-Length invalido')
            return self.rfile.read(largo) if largo else b''

        def _subir(self):
            nombre = unquote(self.headers.get('X-Nombre') or '')
            extension = Path(nombre).suffix.lower()
            cuerpo = self._cuerpo()
            if extension not in EXTENSIONES:
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'Formato de video no soportado')
            if not cuerpo:
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'El video llego vacio')
            identificador = secrets.token_hex(6)
            carpeta = carpeta_datos / 'subidas' / identificador
            carpeta.mkdir(parents=True)
            original = carpeta / f'original{extension}'
            original.write_bytes(cuerpo)
            try:
                datos = convertidor(original, carpeta / 'video.mp4')
            except (ValueError, OSError, subprocess.SubprocessError) as error:
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, f'No se pudo leer el video: {error}') from None
            subidas[identificador] = {'original': original, 'duracion': float(datos['duracion'])}
            return self._json({'id': identificador, 'video': f'/media/subidas/{identificador}/video.mp4',
                               'fps': datos['fps'], 'duracion': datos['duracion'],
                               'ancho': datos['ancho'], 'alto': datos['alto']})

        def _analizar(self):
            try:
                pedido = json.loads(self._cuerpo().decode('utf-8'))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'El pedido no es JSON') from None
            if not isinstance(pedido, dict):
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'El pedido no es un objeto JSON')
            ids, mano = pedido.get('ids'), pedido.get('mano')
            if (not isinstance(ids, list) or not 1 <= len(ids) <= 2
                    or not all(isinstance(i, str) and i for i in ids) or len(set(ids)) != len(ids)):
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'Hace falta uno o dos videos distintos')
            if mano not in ('derecha', 'izquierda'):
                raise ErrorPedido(HTTPStatus.BAD_REQUEST, 'La mano tiene que ser derecha o izquierda')
            if any(i not in subidas for i in ids):
                raise ErrorPedido(HTTPStatus.NOT_FOUND, 'Ese video no existe')
            inicio = perf_counter()
            camaras, combinados = [], []
            with candado:
                for identificador in ids:
                    try:
                        salida = analizador(subidas[identificador]['original'], mano)
                        chequeos = resultado_a_json(salida['resultados'], vista_demo(salida['vista']))
                    except ValueError as error:
                        raise ErrorPedido(HTTPStatus.BAD_REQUEST, str(error)) from None
                    camaras.append({
                        'id': identificador, 'video': f'/media/subidas/{identificador}/video.mp4',
                        'vista': salida['vista'], 'suelta': float(salida['suelta']),
                        'metodo_suelta': salida['metodo_suelta'], 'chequeos': chequeos,
                        'poses': _registro_a_json(salida['registro']),
                    })
                    combinados += [dict(c, vista=salida['vista']) for c in chequeos]
            respuesta = {'mano': mano, 'segundos': round(perf_counter() - inicio, 2), 'camaras': camaras,
                         'chequeos': combinados}
            (subidas[ids[0]]['original'].parent / 'resultado.json').write_text(
                json.dumps(respuesta, ensure_ascii=False), encoding='utf-8')
            return self._json(respuesta)

    return ThreadingHTTPServer(('127.0.0.1', puerto), Manejador)


# ---------------------------------------------------------------- produccion

def _ffmpeg():
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def datos_video(ruta):
    import cv2

    captura = cv2.VideoCapture(str(ruta))
    try:
        if not captura.isOpened():
            raise ValueError('OpenCV no pudo abrir el video')
        fps = captura.get(cv2.CAP_PROP_FPS) or 0.0
        cuadros = captura.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
        ancho = int(captura.get(cv2.CAP_PROP_FRAME_WIDTH))
        alto = int(captura.get(cv2.CAP_PROP_FRAME_HEIGHT))
    finally:
        captura.release()
    if fps <= 0 or cuadros <= 0:
        raise ValueError('El video no informa cuadros por segundo o cantidad de cuadros')
    return {'fps': round(float(fps), 3), 'duracion': round(float(cuadros / fps), 3), 'ancho': ancho, 'alto': alto}


def _cfr(origen):
    """Las grabaciones del navegador no tienen cuadros fijos: se pasan a 30 por segundo."""
    return Path(origen).suffix.lower() in ('.webm', '.mkv')


def convertir(origen, destino, inicio=None, fin=None, *, lado=1280, calidad=23):
    comando = [_ffmpeg(), '-y', '-v', 'error']
    if inicio is not None:
        comando += ['-ss', f'{inicio:.3f}']
    comando += ['-i', str(origen)]
    if fin is not None:
        comando += ['-t', f'{fin - (inicio or 0):.3f}']
    escala = f"scale='if(gt(iw,ih),min({lado},iw),-2)':'if(gt(iw,ih),-2,min({lado},ih))'"
    comando += ['-an', '-vf', f'{escala},format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                '-crf', str(calidad), '-movflags', '+faststart']
    comando += ['-fps_mode', 'cfr', '-r', '30'] if _cfr(origen) else ['-fps_mode', 'passthrough']
    comando.append(str(destino))
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    proceso = subprocess.run(comando, capture_output=True, text=True, errors='replace')
    if proceso.returncode != 0 or not Path(destino).is_file():
        raise ValueError(proceso.stderr.strip().splitlines()[-1] if proceso.stderr.strip() else 'ffmpeg fallo')
    return datos_video(destino)


def crear_analizador(dispositivo='cpu', hilos=6, *, rfdetr_suelta=None, precargar=True):
    import piloto_common as pc
    from analisis_auto import analizar_video, preparar_modelos_analisis

    estimador_suelta = None
    if rfdetr_suelta is not None:
        from suelta_rfdetr import crear_estimador

        estimador_suelta = crear_estimador(rfdetr_suelta, dispositivo)

    modelos_cargados = None
    if precargar:
        modelos_cargados = preparar_modelos_analisis(pc.MODELS_DIR, hilos, dispositivo)

    def analizador(video, mano, *, cuadro_suelta=None):
        video = Path(video)
        if _cfr(video):
            # Misma grilla de tiempo que el video que ve la pagina, a resolucion completa.
            copia = video.with_name('analisis.mp4')
            if not copia.is_file():
                convertir(video, copia, lado=4096, calidad=16)
            video = copia
        return analizar_video(video, mano, modelos=pc.MODELS_DIR, dispositivo=dispositivo, hilos=hilos,
                              estimador_suelta=estimador_suelta, cuadro_suelta=cuadro_suelta,
                              modelos_cargados=modelos_cargados)

    return analizador


def _prioridad_baja():
    """El precalculo corre de fondo: en Windows baja su prioridad (la heredan ffmpeg y los modelos)."""
    if sys.platform == 'win32':
        import ctypes

        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if len(sys.argv) > 1 and sys.argv[1] == 'precalcular':
        parser = argparse.ArgumentParser(prog='app_demo.py precalcular',
                                         description='Analiza los tiros de la grabacion para la pestana Pruebas')
        parser.add_argument('--ids', nargs='+')
        parser.add_argument('--vistas', nargs='+', choices=VISTAS, default=list(VISTAS))
        parser.add_argument('--rehacer', action='store_true')
        parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
        parser.add_argument('--hilos', type=int, default=3, help='hilos de inferencia; pocos para no trabar la compu')
        args = parser.parse_args(sys.argv[2:])
        _prioridad_baja()
        tiros = leer_tiros(TIROS_CSV, TANDAS_CSV)
        inicio = perf_counter()
        analizador = crear_analizador(args.dispositivo, args.hilos, precargar=False)
        hechos = precalcular(tiros, CLIPS, DATOS, analizador, convertir, ids=args.ids,
                             vistas=args.vistas, rehacer=args.rehacer,
                             aviso=lambda texto: print(f'[{perf_counter() - inicio:7.1f} s] {texto}', flush=True))
        print(f'Listo: {len(hechos)} analisis en {perf_counter() - inicio:.0f} s')
        return

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--puerto', type=int, default=8000)
    parser.add_argument('--dispositivo', choices=('cpu', 'cuda'), default='cpu')
    parser.add_argument('--no-abrir', action='store_true')
    parser.add_argument('--rfdetr-suelta', type=Path, metavar='PESOS',
                        help='activar RF-DETR para la suelta en videos subidos (requiere --dispositivo cuda)')
    args = parser.parse_args()
    try:
        analizador = crear_analizador(args.dispositivo, rfdetr_suelta=args.rfdetr_suelta)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(f'No se pudieron inicializar los modelos del demo: {error}')
    servidor = crear_servidor(DATOS, analizador=analizador, convertidor=convertir,
                              tiros=leer_tiros(TIROS_CSV, TANDAS_CSV), clips=CLIPS, puerto=args.puerto)
    url = f'http://127.0.0.1:{servidor.server_address[1]}/'
    print(f'Demo abierto en {url}  (Ctrl+C para cerrar)', flush=True)
    if not args.no_abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == '__main__':
    main()
