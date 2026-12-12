import argparse
import csv
import json
from pathlib import Path
from statistics import median


parser = argparse.ArgumentParser(description='Compara dos series completas del ensayo de latencia')
parser.add_argument('referencia', type=Path)
parser.add_argument('secuencial', type=Path)
parser.add_argument('salida', type=Path)
parser.add_argument('--repeticion', action='append', type=Path, default=[])
args = parser.parse_args()


def leer(carpeta, nombre):
    return [json.loads(linea) for linea in (carpeta / f'{nombre}.jsonl').read_text(encoding='utf-8').splitlines()]


def corridas(serie, camaras, cantidad=3):
    carpeta = serie / f'cuda-{camaras}'
    registros = [leer(carpeta, nombre) for nombre in ('navegador', 'etapas', 'chequeos')]
    if any(len(registro) != cantidad for registro in registros):
        raise ValueError(f'Serie incompleta: {carpeta}')
    if [registro['i'] for registro in registros[0]] != list(range(cantidad)):
        raise ValueError(f'Orden de corrida inesperado: {carpeta}')
    for navegador, etapas, resultado in zip(*registros, strict=True):
        if len(etapas['camaras']) != camaras or len(resultado['camaras']) != camaras:
            raise ValueError(f'Cantidad de cámaras inesperada: {carpeta}')
        yield navegador, etapas, resultado


def tiempos(nombre, camaras, corrida):
    navegador, etapas, _ = corrida
    fila = {'version': nombre, 'camaras': camaras, 'corrida': navegador['i'] + 1, 'tiro': navegador['shot'],
            'navegador_s': round(navegador['segundos'], 4), 'servidor_s': etapas['servidor']}
    for camara in etapas['camaras']:
        for etapa, segundos in camara['segundos'].items():
            fila[etapa] = round(fila.get(etapa, 0.0) + segundos, 4)
    return fila


def comparar(camaras, referencia, optimizada, version):
    antes_app, _, antes_res = referencia
    despues_app, _, despues_res = optimizada
    if (antes_app['shot'], antes_app['views']) != (despues_app['shot'], despues_app['views']):
        raise ValueError('Las series usaron clips distintos')
    antes, despues = antes_res['camaras'], despues_res['camaras']
    return {'version': version, 'camaras': camaras, 'corrida': despues_app['i'] + 1,
            'tiro': despues_app['shot'], 'coinciden': antes == despues, 'referencia': antes, 'secuencial': despues}


mediciones, comparaciones = [], []
pares_referencia = {}
for camaras in (1, 2):
    for referencia, optimizada in zip(corridas(args.referencia, camaras), corridas(args.secuencial, camaras), strict=True):
        pares_referencia[camaras, referencia[0]['i']] = referencia
        mediciones.extend((tiempos('referencia', camaras, referencia), tiempos('secuencial', camaras, optimizada)))
        comparaciones.append(comparar(camaras, referencia, optimizada, 'secuencial'))

for indice, serie in enumerate(args.repeticion, 1):
    version = f'repeticion-{indice}'
    for camaras in (1, 2):
        carpeta = serie / f'cuda-{camaras}'
        if carpeta.is_dir():
            cantidad = len(leer(carpeta, 'navegador'))
            for corrida in corridas(serie, camaras, cantidad):
                mediciones.append(tiempos(version, camaras, corrida))
                comparaciones.append(comparar(camaras, pares_referencia[camaras, corrida[0]['i']], corrida, version))

args.salida.mkdir(parents=True, exist_ok=True)
with (args.salida / 'por-corrida.csv').open('w', newline='', encoding='utf-8') as archivo:
    escritor = csv.DictWriter(archivo, fieldnames=list(mediciones[0]))
    escritor.writeheader()
    escritor.writerows(mediciones)
(args.salida / 'comparacion-chequeos.json').write_text(
    json.dumps(comparaciones, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
for version in ('referencia', 'secuencial'):
    for camaras in (1, 2):
        primero, *siguientes = [m['navegador_s'] for m in mediciones if m['version'] == version and m['camaras'] == camaras]
        print(f'{version} {camaras}: primero={primero:.2f}, mediana={median(siguientes):.2f}, {siguientes}')
print(f"Coinciden {sum(c['coinciden'] for c in comparaciones)}/{len(comparaciones)} corridas")
if not all(c['coinciden'] for c in comparaciones):
    raise SystemExit(1)
