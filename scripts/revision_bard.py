'''Precalcula la reconstrucción 2D y abre la página local de revisión BARD.'''
import argparse
import csv
import hashlib
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
BARD = ROOT / 'data' / 'bard'
VERSION = 1
VERSION_CALCULO = 3


def escribir_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
            f.close()
            temp.replace(path)
        finally:
            f.close()
            temp.unlink(missing_ok=True)


def listar_recortes(folder, cantidad):
    videos = sorted(folder.glob('*.mp4'))
    lista = folder / 'lista.csv'
    if lista.is_file():
        with lista.open(encoding='utf-8-sig', newline='') as f:
            archivos = {row['archivo'] for row in csv.DictReader(f) if row['estado'] == 'recortado'}
        faltan = archivos - {p.name for p in videos}
        if faltan:
            raise ValueError(f'Faltan {len(faltan)} videos de lista.csv: {", ".join(sorted(faltan)[:3])}')
        videos = [p for p in videos if p.name in archivos]
    if len(videos) != cantidad:
        raise ValueError(f'Se esperaban {cantidad} recortes en {folder}; se encontraron {len(videos)}.')
    return videos


def ancla_original(video, estados):
    nombre = video.stem.rsplit('_', 1)[0]
    path = estados / f'{nombre}.json'
    if path.is_file():
        rows = json.loads(path.read_text(encoding='utf-8')).get('decision', [])
        for row in rows:
            if row.get('archivo') == video.name and row.get('caja') and 'armado' in row and 'cuadros' in row:
                return row['armado'] - row['cuadros'][0], row['caja']
    return None


def preparar(args):
    videos = listar_recortes(args.recortes, args.cantidad)
    from revision_bard_pose import Cuerpo, reconstruir

    estados = args.estados or args.recortes.parent / 'estado'
    anclas = {video: ancla_original(video, estados) for video in videos}
    modelo = None
    clips = []
    for i, video in enumerate(videos, 1):
        ancla = anclas[video]
        firma_video = hashlib.sha256(video.read_bytes()).hexdigest()
        firma = hashlib.sha256(json.dumps([VERSION_CALCULO, firma_video, ancla]).encode()).hexdigest()
        pose_file = args.salida / f'{video.stem}.json'
        meta_file = args.salida / '.cache' / f'{video.stem}.json'
        meta = json.loads(meta_file.read_text(encoding='utf-8')) if meta_file.is_file() else {}
        if not pose_file.is_file() or meta.get('firma') != firma:
            if modelo is None:
                modelo = Cuerpo(args.hilos, args.modelos)
            meta, poses = reconstruir(video, ancla, modelo)
            meta.update(firma=firma, fuente=firma_video, id=video.stem, archivo=video.name)
            escribir_json(pose_file, poses)
            escribir_json(meta_file, meta)
            estado = f"{meta['cuadros_con_esqueleto']}/{meta['cuadros']} cuadros con puntos"
        else:
            estado = 'ya precalculado'
        print(f'[{i}/{len(videos)}] {video.name} · {estado}', flush=True)
        clips.append({key: value for key, value in meta.items() if key != 'firma'})
    escribir_json(args.salida / 'clips.json', {'version': VERSION, 'clips': clips})


def servir(args):
    carpetas = {'revision': ROOT / 'revision', 'datos': args.salida, 'clips': args.recortes}
    tipos = {'revision': {'.html', '.css', '.mjs'}, 'datos': {'.json'}, 'clips': {'.mp4'}}

    class RevisionHandler(SimpleHTTPRequestHandler):
        extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript'}

        def translate_path(self, path):
            partes = unquote(urlsplit(path).path).strip('/').split('/')
            if partes in ([''], ['revision']):
                partes = ['revision', 'index.html']
            if len(partes) == 2:
                carpeta, nombre = partes
                if carpeta in carpetas and '\\' not in nombre and Path(nombre).suffix.lower() in tipos[carpeta]:
                    base = carpetas[carpeta].resolve()
                    archivo = (base / nombre).resolve()
                    if archivo.parent == base and archivo.is_file():
                        return str(archivo)
            return str(ROOT / 'revision' / 'no-encontrado')

    with ThreadingHTTPServer(('127.0.0.1', args.puerto), RevisionHandler) as server:
        print(f'Revisión BARD en http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    comandos = parser.add_subparsers(dest='comando', required=True)
    datos = comandos.add_parser('preparar', help='precalcular las poses y los eventos')
    pagina = comandos.add_parser('servir', help='abrir el servidor local')
    for comando in (datos, pagina):
        comando.add_argument('--recortes', type=Path, default=BARD / 'recortes')
        comando.add_argument('--salida', type=Path, default=BARD / 'revision')
    datos.add_argument('--cantidad', type=int, default=51, help='tamaño esperado del lote')
    datos.add_argument('--estados', type=Path, help='carpeta estado/ del proceso de recorte')
    datos.add_argument('--modelos', type=Path, help='carpeta con yolox/ y rtmw/ ya descargados')
    datos.add_argument('--hilos', type=int, default=4)
    pagina.add_argument('--puerto', type=int, default=8765)
    args = parser.parse_args()
    if args.comando == 'preparar':
        if args.cantidad < 1 or args.hilos < 1:
            parser.error('la cantidad y los hilos deben ser positivos')
        try:
            preparar(args)
        except ValueError as error:
            parser.error(str(error))
    else:
        servir(args)


if __name__ == '__main__':
    main()
