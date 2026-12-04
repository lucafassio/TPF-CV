"""Arma docs/presentacion/presentacion.html: un solo archivo con imagenes, datos y scripts adentro.

Se abre con doble clic, sin servidor. Volver a correrlo despues de cambiar index.html,
viaje.js, datos/ o img/:

    python scripts/empaquetar_presentacion.py
"""
import base64
import json
import mimetypes
import re
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent / 'docs' / 'presentacion'
SALIDA = CARPETA / 'presentacion.html'
DATOS = ('datos/pruebas.json', 'datos/esqueleto.json')


def data_uri(ruta):
    tipo = mimetypes.guess_type(ruta.name)[0] or 'application/octet-stream'
    return f'data:{tipo};base64,' + base64.b64encode(ruta.read_bytes()).decode('ascii')


def main():
    html = (CARPETA / 'index.html').read_text(encoding='utf-8')
    viaje = (CARPETA / 'viaje.js').read_text(encoding='utf-8')

    # imagenes: cada img/... pasa a ir dentro del archivo
    imagenes = {}
    for ruta in sorted(set(re.findall(r'(?:src|href)="(img/[^"]+)"', html))):
        imagenes[ruta] = data_uri(CARPETA / ruta)
    html = re.sub(r'(src|href)="(img/[^"]+)"', lambda m: f'{m.group(1)}="{imagenes[m.group(2)]}"', html)

    # datos: fetch() de los JSON devuelve la copia embebida
    datos = {r: json.loads((CARPETA / r).read_text(encoding='utf-8')) for r in DATOS if (CARPETA / r).exists()}
    puente = ('<script>{const D=' + json.dumps(datos, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') +
              ";const f=window.fetch;window.fetch=(u,o)=>D[u]?Promise.resolve(new Response(JSON.stringify(D[u]),"
              "{headers:{'Content-Type':'application/json'}})):f(u,o)}</script>\n")
    html = html.replace('</head>', puente + '</head>', 1)

    # scripts y enlaces a la otra version
    html = html.replace('<script src="viaje.js"></script>', '<script>\n' + viaje.replace('</script', '<\\/script') + '\n</script>')
    html = re.sub(r' · <a href="clasica\.html"[^>]*>[^<]*</a>', '', html)

    for falta in ('src="img/', 'href="img/', 'src="viaje.js"'):
        assert falta not in html, falta
    SALIDA.write_text(html, encoding='utf-8', newline='\n')
    print(f'{SALIDA.relative_to(CARPETA.parent.parent)}: {SALIDA.stat().st_size / 1e6:.1f} MB, '
          f'{len(imagenes)} imagenes, {len(datos)} archivos de datos')


if __name__ == '__main__':
    main()
