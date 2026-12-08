"""Resumir las corridas de validar_avisos_suelta.py en tablas por toma y por aviso."""

import argparse
import csv
import json
from pathlib import Path

MODOS = ('habitual', 'rfdetr', 'visual')
AVISOS = ('codo-estirado', 'liberacion-frente', 'brazo-aro')


def leer(carpeta):
    return {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in sorted(Path(carpeta).glob('*.json'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('corridas', type=Path)
    parser.add_argument('--muestra', type=Path, required=True)
    parser.add_argument('--gesto', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args()

    corridas = leer(args.corridas)
    with open(args.muestra, encoding='utf-8', newline='') as archivo:
        muestra = {f['toma']: f for f in csv.DictReader(archivo)}
    with open(args.gesto, encoding='utf-8', newline='') as archivo:
        gesto = {f['toma']: f for f in csv.DictReader(archivo)}

    por_toma, avisos = [], []
    for toma, datos in corridas.items():
        fila = {'toma': toma, 'grupo': muestra[toma]['grupo'], 'vista': datos['vista'],
                'vista_auto': datos['vista_auto'], 'cuadro_visual': muestra[toma]['referencia'],
                'tapar': datos['tapar'], 'rfdetr_respaldo': datos['respaldo']}
        for modo in ('habitual', 'rfdetr'):
            m = datos['modos'][modo]
            fila |= {f'{modo}_cuadro': m['cuadro_original'], f'{modo}_origen': m['metodo'],
                     f'{modo}_error_cuadros': m['error_cuadros'],
                     f'{modo}_error_ms': (None if m['error_cuadros'] is None
                                          else round(1000 * m['error_cuadros'] / datos['fps'], 1))}
        fila |= {'tiempo_habitual_s': datos['tiempo_habitual_s'], 'tiempo_rfdetr_s': datos['tiempo_rfdetr_s']}
        por_toma.append(fila)
        base = toma.replace('-tapada', '')
        for clave in AVISOS:
            if not any(clave in datos['modos'][m]['chequeos'] for m in MODOS if m in datos['modos']):
                continue
            fila = {'toma': toma, 'grupo': muestra[toma]['grupo'], 'chequeo': clave,
                    'gesto': (gesto[base]['codo_en_seguimiento'] if clave == 'codo-estirado'
                              else gesto[base]['muneca_al_soltar'] if clave == 'liberacion-frente' else '')
                    if base in gesto else ''}
            for modo in MODOS:
                c = datos['modos'].get(modo, {}).get('chequeos', {}).get(clave)
                fila |= {f'{modo}_estado': c['estado'] if c else '', f'{modo}_valor': c['valor'] if c else '',
                         f'{modo}_detalle': c['detalle'] if c else ''}
            avisos.append(fila)
    args.salida.mkdir(parents=True, exist_ok=True)
    for nombre, filas in (('por-toma.csv', por_toma), ('avisos.csv', avisos)):
        with open(args.salida / nombre, 'w', encoding='utf-8', newline='') as archivo:
            escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]))
            escritor.writeheader()
            escritor.writerows(filas)


if __name__ == '__main__':
    main()
