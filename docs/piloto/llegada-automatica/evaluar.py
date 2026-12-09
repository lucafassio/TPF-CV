"""Compare the demo's arrival check with regression for early and pelvis for late releases."""
import argparse
from collections import Counter
import csv
import json
import os
from pathlib import Path
import sys

import numpy as np

CARPETA = Path(__file__).resolve().parent
REPO = Path(os.environ.get('TPF_CV_REPO', CARPETA.parents[2]))
PILOTO = REPO / 'docs/piloto'
sys.path.insert(0, str(PILOTO / 'llegada-temporal'))
import extraer
import temporal
from comparar import ingreso_sostenido


ABSTENCION = 'sin veredicto'
RANGO = 'en rango'
DIRECCIONES = {'temprana', 'tardia'}
GRUPOS = ('temprana', 'tardia', 'habitual', 'dudoso P1', 'otros')
CAMBIOS = (-1, 0, 1)


def combinar(lineal, pelvis):
    opuestos = lineal in DIRECCIONES and pelvis in DIRECCIONES and lineal != pelvis
    if opuestos or lineal is None or pelvis is None:
        return ABSTENCION, opuestos
    if lineal == 'temprana':
        return 'temprana', False
    if pelvis == 'tardia':
        return 'tardia', False
    return RANGO, False


def entradas(lectura, fps, mano):
    tiempos = np.asarray(lectura['tiempos'], float)
    poses = np.asarray(lectura['poses'], float)
    # Use the measured timestamp of the release frame. Allow interpolation for the
    # sub-millisecond edge discrepancy between the nominal 30 Hz grid and the clip PTS.
    centro = tiempos[np.argmin(abs(tiempos - lectura['ancla'] / fps))]
    relativo = tiempos - centro
    grilla = temporal.rejilla()
    for borde, valor in ((0, grilla[0]), (-1, grilla[-1])):
        if abs(relativo[borde] - valor) < 0.001:
            relativo[borde] = valor
    tiro = dict(tiempos=relativo, canales=extraer.canales(poses, mano), suelta_s=0)
    return temporal.serie(tiro)


def pelvis_ms(lectura, mano):
    tiempos = np.asarray(lectura['pelvis_tiempos'], float)
    poses = np.asarray(lectura['pelvis_poses'], float)
    ancla = lectura['pelvis_indice']
    altura = extraer.canales(poses, mano)['pelvis']
    fondo = int(np.argmin(altura[:ancla + 1]))
    indice, motivo = ingreso_sostenido(altura, tiempos, fondo, 1.5, 4.0)
    return (None if indice is None else 1000 * (tiempos[indice] - tiempos[ancla])), motivo


def entrenamiento(archivos):
    tiros = []
    for datos in archivos:
        marca = datos['marca']
        manual = next(m for m in datos['medidas'] if m['origen'] == 'visual')
        lectura = manual.get('evaluaciones', {}).get('0')
        if not lectura or not marca['fin_extension_rodilla_desde']:
            continue
        x = entradas(lectura, manual['fps'], datos['mano'])
        if not temporal.completa(x[None])[0]:
            continue
        desde, hasta = (int(marca[f'fin_extension_rodilla_{extremo}']) for extremo in ('desde', 'hasta'))
        objetivo = ((desde + hasta) / 2 - int(marca['ultimo_contacto_desde'])) * 1000 / manual['fps']
        tiros.append((marca['tirador'], x, objetivo))
    return tiros


def evaluar(datos, predecir):
    marca = datos['marca']
    clase = extraer.CLASES.get(marca['gesto_observado'])
    grupo = clase or ('dudoso P1' if marca['tirador'] == 'P1' else 'otros')
    visual = int(marca['ultimo_contacto_desde'])
    for modo in datos['medidas']:
        if grupo == 'otros' and modo['origen'] != 'visual':
            continue
        cuadro = modo.get('cuadro')
        for cambio in CAMBIOS:
            lectura = modo.get('evaluaciones', {}).get(str(cambio))
            vigente, vigente_ms, razon_vigente = 'NA', None, modo.get('error') or 'El demo no aplica el chequeo en esa vista'
            predicho, pelvis, razon_pelvis = None, None, ''
            if lectura:
                vigente, vigente_ms, razon_vigente = lectura['vigente']
                x = entradas(lectura, modo['fps'], datos['mano'])
                if temporal.completa(x[None])[0]:
                    predicho = float(predecir(x[None])[0])
                pelvis, razon_pelvis = pelvis_ms(lectura, datos['mano'])
            aviso_v = (ABSTENCION if vigente == 'NA' else RANGO if vigente == 'ok'
                       else 'temprana' if vigente_ms > 0 else 'tardia')
            aviso_lineal = temporal.aviso_desfase(predicho)
            aviso_pelvis = temporal.aviso_desfase(pelvis)
            combinado, desacuerdo = combinar(aviso_lineal, aviso_pelvis)
            yield dict(tiro=marca['tiro'], tirador=marca['tirador'], grupo=grupo, modo=modo['origen'],
                       fuente=modo.get('metodo') or 'sin suelta', vista=modo.get('vista', ''),
                       cuadro_visual=visual, cuadro_central=None if cuadro is None else cuadro + datos['clip_desde'],
                       diferencia_visual=None if cuadro is None else cuadro + datos['clip_desde'] - visual,
                       cambio_cuadros=cambio, vigente=aviso_v, combinado=combinado,
                       desacuerdo=int(desacuerdo), lineal=aviso_lineal, pelvis=aviso_pelvis,
                       pico_ms=redondear(vigente_ms), lineal_ms=redondear(predicho), pelvis_ms=redondear(pelvis),
                       motivo_vigente=razon_vigente if aviso_v == ABSTENCION else '', motivo_pelvis=razon_pelvis,
                       registro='medido' if lectura else 'sin medicion')


def redondear(valor):
    return None if valor is None else round(valor, 2)


def agrupar(filas):
    perturbaciones = {(f['modo'], f['tiro'], f['cambio_cuadros']): f for f in filas}
    centrales = [f for f in filas if f['cambio_cuadros'] == 0]
    alcances = {'visual': [f for f in centrales if f['modo'] == 'visual'],
                'RF-DETR activado': [f for f in centrales if f['modo'] == 'rfdetr_activado'],
                'respaldo': [f for f in centrales if f['modo'] == 'respaldo']}
    mismos_tiros = {f['tiro'] for f in alcances['RF-DETR activado']}
    alcances['visual / mismos tiros'] = [f for f in alcances['visual'] if f['tiro'] in mismos_tiros]
    pareados = {f['tiro'] for f in alcances['RF-DETR activado'] if f['fuente'] == 'pelota-rfdetr'}
    for modo in ('RF-DETR activado', 'respaldo'):
        fuentes = sorted({f['fuente'] for f in alcances[modo]})
        for fuente in fuentes:
            alcances[f'{modo} / {fuente}'] = [f for f in alcances[modo] if f['fuente'] == fuente]
        alcances[f'{modo} / pareados'] = [f for f in alcances[modo] if f['tiro'] in pareados]
    for modo, candidatas in alcances.items():
        for grupo in (*GRUPOS, 'todos'):
            elegidas = [f for f in candidatas if grupo == 'todos' or f['grupo'] == grupo]
            if not elegidas:
                continue
            desacuerdos = sum(f['desacuerdo'] for f in elegidas)
            for metodo in ('vigente', 'combinado'):
                cuenta = Counter(f[metodo] for f in elegidas)
                sin_veredicto = cuenta[ABSTENCION]
                cambios = sum(any(perturbaciones[f['modo'], f['tiro'], d][metodo] != f[metodo]
                                  for d in (-1, 1)) for f in elegidas)
                positivo = grupo in DIRECCIONES
                otro = 'tardia' if grupo == 'temprana' else 'temprana'
                yield dict(modo=modo, grupo=grupo, metodo=metodo, total=len(elegidas),
                           **{'temprana': cuenta['temprana'], 'tardia': cuenta['tardia']},
                           en_rango=cuenta[RANGO], abstenciones=sin_veredicto, cobertura=len(elegidas) - sin_veredicto,
                           aciertos=cuenta[grupo] if positivo else cuenta[RANGO] if grupo == 'habitual' else None,
                           omisiones=cuenta[RANGO] if positivo else None, sentido_opuesto=cuenta[otro] if positivo else None,
                           falsos_avisos=cuenta['temprana'] + cuenta['tardia'] if grupo == 'habitual' else None,
                           desacuerdos=desacuerdos if metodo == 'combinado' else None, cambian_con_1_cuadro=cambios)


def escribir(ruta, filas):
    with ruta.open('w', newline='', encoding='utf-8') as salida:
        tabla = csv.DictWriter(salida, fieldnames=list(filas[0]), lineterminator='\n')
        tabla.writeheader()
        tabla.writerows(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datos', type=Path, default=REPO / 'data/llegada-automatica')
    parser.add_argument('--salida', type=Path, default=CARPETA)
    parser.add_argument('--parcial', action='store_true')
    parser.add_argument('--series-previas', type=Path, help='Alternativa de entrenamiento para un control parcial')
    parser.add_argument('--modelo', type=Path, help='Escribe los coeficientes del demo ajustados con los tres tiradores')
    args = parser.parse_args()
    archivos = [json.loads(p.read_text(encoding='utf-8')) for p in sorted((args.datos / 'adquisicion').glob('T*.json'))]
    if not archivos or (not args.parcial and len(archivos) != 50):
        parser.error(f'Se esperan datos de los 50 tiros. Hay {len(archivos)}.')
    tiradores = sorted({d['marca']['tirador'] for d in archivos})
    if args.series_previas:
        previos = temporal.cargar_series(args.series_previas)
        ajuste = [(t['tirador'], t['X'][0], t['objetivo_ms']) for t in previos if temporal.puede_regresar(t)]
    else:
        ajuste = entrenamiento(archivos)
    if args.modelo:
        if args.parcial or args.series_previas:
            parser.error('El modelo del demo requiere la corrida visual completa')
        _, entradas_modelo, marcas_modelo = zip(*ajuste)
        modelo = temporal.ridge(entradas_modelo, marcas_modelo)
        forma = entradas_modelo[0].shape
        intercepto = float(modelo(np.zeros((1, *forma)))[0])
        bases = np.eye(np.prod(forma)).reshape(-1, *forma)
        pesos = modelo(bases) - intercepto
        datos = {'intercepto_ms': intercepto, 'pesos': pesos.tolist(), 'tiros_entrenamiento': len(ajuste)}
        args.modelo.write_text(json.dumps(datos, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    modelos = {}
    for persona in tiradores:
        otros = [(x, y) for tirador, x, y in ajuste if tirador != persona]
        if not otros:
            parser.error(f'Faltan trayectorias manuales con referencia al reservar {persona}')
        modelos[persona] = temporal.ridge(*zip(*otros))
    filas = [f for d in archivos for f in evaluar(d, modelos[d['marca']['tirador']])]
    if not args.parcial:
        centrales = [f for f in filas if f['cambio_cuadros'] == 0]
        for modo in ('rfdetr_activado', 'respaldo'):
            conteo = Counter(f['grupo'] for f in centrales if f['modo'] == modo)
            esperado = {'temprana': 8, 'tardia': 1, 'habitual': 13, 'dudoso P1': 8}
            if conteo != esperado:
                parser.error(f'Faltan corridas automáticas para {modo}: {conteo}')
        if len(filas) != 330 or len({(f['modo'], f['tiro'], f['cambio_cuadros']) for f in filas}) != 330:
            parser.error('Cada corrida debe tener una lectura central y dos perturbaciones')
    carpeta = args.salida
    carpeta.mkdir(parents=True, exist_ok=True)
    escribir(carpeta / 'por-tiro.csv', [f for f in filas if f['cambio_cuadros'] == 0])
    escribir(carpeta / 'sensibilidad.csv', filas)
    escribir(carpeta / 'resumen.csv', list(agrupar(filas)))
    print(f'{len(archivos)} tiros, entrenamiento {Counter(t[0] for t in ajuste)}')


if __name__ == '__main__':
    main()
