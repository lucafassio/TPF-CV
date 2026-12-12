import json
import os
import sys
from pathlib import Path
from time import perf_counter, time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
source = Path(os.environ.get('LATENCIA_FUENTE', ROOT / 'fuente')).resolve()
sys.path.insert(0, str(source / 'scripts'))
import analisis_auto
import app_demo
import piloto_common
import psutil

device, count, port = sys.argv[1:]
clips = ('T1-07-perfil.mp4', 'T1-07-atras.mp4', 'T5-08-perfil.mp4', 'T5-08-atras.mp4')
inputs = Path(os.environ.get('LATENCIA_CLIPS', ROOT.parent / 'integracion-rfdetr' / 'verificacion')).resolve()
piloto_common.MODELS_DIR = Path(os.environ.get(
    'LATENCIA_MODELOS', ROOT.parent / 'integracion-rfdetr' / 'data' / 'modelos')).resolve()
data = ROOT / os.environ.get('LATENCIA_CORRIDA', '') / f'{device}-{count}'
data.mkdir(parents=True, exist_ok=True)

def save(filename, record):
    with (data / filename).open('a', encoding='utf-8') as file:
        file.write(json.dumps(record, ensure_ascii=False) + '\n')

prefixes = {
    'personas, pelotas_crudas, tiempos =': 'escaneo_personas_pelota',
    'poses, pelotas =': 'reconstruccion_y_seguimiento',
    'if cuadro_suelta is not None:': 'suelta_y_refinamiento',
    'antes = np.asarray': 'vista',
    'registro = {}': 'reconstruccion_y_chequeos',
}
lines = Path(analisis_auto.__file__).read_text(encoding='utf-8').splitlines()
milestones = {i: phase for i, line in enumerate(lines, 1)
              for prefix, phase in prefixes.items()
              if line.lstrip().startswith(prefix) and not line.startswith(' ' * 12)}
analyze = app_demo.crear_analizador(device)
camera_records = []

def timed(video, hand, **kwargs):
    start = perf_counter()
    marks = [(start, 'preparacion_video')]

    def trace_analyze(frame, event, arg):
        if event == 'line' and frame.f_lineno in milestones:
            marks.append((perf_counter(), milestones[frame.f_lineno]))
        return trace_analyze

    def trace_calls(frame, event, arg):
        if event == 'call' and frame.f_code is analisis_auto.analizar_video.__code__:
            marks.append((perf_counter(), 'carga_modelos_y_apertura'))
            return trace_analyze

    sys.settrace(trace_calls)
    try:
        result = analyze(video, hand, **kwargs)
    finally:
        sys.settrace(None)
    finished = perf_counter()
    seconds = {name: round(end - begin, 4) for (begin, name), (end, _) in
               zip(marks, marks[1:] + [(finished, None)])}
    camera_records.append({'vista': result['vista'], 'metodo_suelta': result['metodo_suelta'],
                           'segundos': seconds})
    return result

server = app_demo.crear_servidor(data, analizador=timed, convertidor=app_demo.convertir,
                                tiros=[], clips=inputs, puerto=int(port))
class Handler(server.RequestHandlerClass):
    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/medir':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write((ROOT / 'medir.html').read_bytes())
        elif path.startswith('/clip/') and path.removeprefix('/clip/') in clips:
            self._archivo(inputs / path.removeprefix('/clip/'))
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == '/medicion':
            save('navegador.jsonl', json.loads(self._cuerpo()))
            self._json({'ok': True})
        else:
            super().do_POST()

    def _analizar(self):
        camera_records.clear()
        start = perf_counter()
        self.result = None
        super()._analizar()
        if self.result is not None:
            save('etapas.jsonl', {'servidor': round(perf_counter() - start, 4), 'camaras': camera_records})
            save('chequeos.jsonl', {**self.result, 'camaras': [
                {key: value for key, value in cam.items() if key not in ('poses', 'video', 'id')}
                for cam in self.result['camaras']]})

    def _json(self, datos, codigo=200):
        if isinstance(datos, dict) and {'camaras', 'chequeos', 'segundos'} <= datos.keys():
            self.result = datos
        return super()._json(datos, codigo)

server.RequestHandlerClass = Handler
save('arranque.jsonl', {'segundos': round(time() - psutil.Process().create_time(), 4)})
print(f'http://127.0.0.1:{port}/medir?camaras={count}', flush=True)
server.serve_forever()
