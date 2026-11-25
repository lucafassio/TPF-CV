"""Evaluar la sesión exploratoria de tiros libres a partir de las poses guardadas."""

import argparse
import csv
import json
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from evaluar_una_camara import evaluar
from extraer_grabacion_rtmw import ANTES_SUELTA, DESPUES_SUELTA
from piloto_chequeos import find_onset
from prueba_una_camara import (
    ARTICULACIONES, RTMW, MotionBERT, cargar_rtmw, escribir_csv, medir,
)
from spl_common import angle


def leer_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as archivo:
        return list(csv.DictReader(archivo))


def eventos_perfil(tiempos, puntos, suelta, mano):
    eventos = dict(inicio_concentrico=None, inicio_lanzamiento=None, liberacion=suelta)
    antes = (tiempos >= suelta - 1.15) & (tiempos <= suelta)
    if antes.sum() < 5:
        return eventos
    tiempos, puntos = tiempos[antes], puntos[antes]
    hombro, codo, muneca = np.moveaxis(puntos[:, ARTICULACIONES[mano][0]], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        apertura = angle(hombro - codo, muneca - codo)
    # Igual que el piloto, la subida de la muñeca aproxima el inicio concéntrico.
    inicio = find_onset(-muneca[:, 1], tiempos, 0, len(tiempos) - 1)
    eventos['inicio_concentrico'] = float(inicio) if np.isfinite(inicio) else None
    desde = int(np.searchsorted(tiempos, inicio)) if np.isfinite(inicio) else 0
    lanzamiento = find_onset(apertura, tiempos, desde, len(tiempos) - 1)
    eventos['inicio_lanzamiento'] = float(lanzamiento) if np.isfinite(lanzamiento) else None
    return eventos


def evaluar_tanda(base, tanda, tiros, manos, motionbert, vistas):
    numero = tanda['tanda']
    poses = {
        vista: cargar_rtmw(base / 'rtmw' / numero / vista / 'cuerpo.jsonl', 0, 0.5)
        for vista in dict.fromkeys(('perfil', *vistas))
    }
    casos = []
    for tiro in tiros:
        mano = manos[tiro['tirador']]
        suelta_perfil = float(tiro['suelta_perfil_s'])
        eventos = eventos_perfil(*poses['perfil'][:2], suelta_perfil, mano)
        for vista in vistas:
            suelta = float(tiro[f'suelta_{vista}_s'])
            ajuste = suelta - suelta_perfil
            eventos_locales = {
                fase: instante + ajuste if instante is not None else None
                for fase, instante in eventos.items()
            }
            tiempos, puntos, puntajes = poses[vista]
            ventana = (tiempos >= suelta - ANTES_SUELTA) & (tiempos <= suelta + DESPUES_SUELTA)
            tiempos, puntos, puntajes = tiempos[ventana], puntos[ventana], puntajes[ventana]
            metodos = {RTMW: puntos}
            if motionbert is not None:
                metodos.update(motionbert.predecir(tiempos, puntos, puntajes, eventos_locales))
            plano = 'atras' if vista == 'trasera' else 'perfil'
            etiqueta = tanda['posicion_variable'] if vista == 'variable' else plano
            for metodo, pose in metodos.items():
                for chequeo, valor in medir(tiempos, pose, eventos_locales, mano, plano).items():
                    casos.append(dict(
                        tiro=tiro['id'], tanda=numero, grupo=tanda['tipo'],
                        tirador=tiro['tirador'], consigna=tiro['consigna'], mano=mano,
                        metodo=metodo, vista=etiqueta,
                        chequeo=chequeo, valor=valor, referencia=None, **eventos_locales,
                    ))
    return casos


def comparar_veredictos(detalle):
    observaciones = defaultdict(dict)
    for fila in detalle:
        clave = fila['vista'], fila['chequeo'], fila['tiro']
        observaciones[clave][fila['metodo']] = fila['veredicto'], fila['correccion']
    pares = defaultdict(list)
    for (vista, chequeo, _), veredictos in observaciones.items():
        for a, b in combinations(sorted(veredictos), 2):
            pares[vista, chequeo, a, b].append((veredictos[a], veredictos[b]))
    resumen = []
    for (vista, chequeo, a, b), lista in sorted(pares.items()):
        comparables = [(valor_a, valor_b) for valor_a, valor_b in lista
                       if 'NA' not in (valor_a[0], valor_b[0])]
        ambas_corrigen = [(texto_a, texto_b) for (estado_a, texto_a), (estado_b, texto_b) in comparables
                          if estado_a == estado_b == 'corregir']
        resumen.append(dict(
            vista=vista, chequeo=chequeo, metodo_a=a, metodo_b=b,
            tiros=len(lista), ambos_con_veredicto=len(comparables),
            discrepancias=sum(va[0] != vb[0] for va, vb in comparables),
            ambos_corrigen=len(ambas_corrigen),
            correcciones_distintas=sum(a != b for a, b in ambas_corrigen),
        ))
    return resumen


def resumir_consignas(detalle):
    grupos = defaultdict(list)
    for fila in detalle:
        clave = fila['metodo'], fila['vista'], fila['chequeo'], fila['consigna']
        grupos[clave].append(fila['veredicto'])
    return [
        dict(metodo=metodo, vista=vista, chequeo=chequeo, consigna=consigna,
             tiros=len(estados), ok=estados.count('ok'),
             corregir=estados.count('corregir'), sin_veredicto=estados.count('NA'))
        for (metodo, vista, chequeo, consigna), estados in sorted(grupos.items())
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--lifting', type=Path)
    parser.add_argument('--solo-original', action='store_true')
    parser.add_argument('--manos', type=Path, required=True, help='JSON por identificador de tirador')
    parser.add_argument('--vistas', nargs='+', choices=('perfil', 'trasera', 'variable'),
                        default=('perfil', 'trasera', 'variable'))
    parser.add_argument('--tandas', nargs='+', help='números de las tandas a evaluar')
    args = parser.parse_args()
    manos = json.loads(args.manos.read_text(encoding='utf-8-sig'))
    tandas, tiros = (leer_csv(args.base / nombre) for nombre in ('tandas.csv', 'tiros.csv'))
    if args.tandas:
        tandas = [tanda for tanda in tandas if tanda['tanda'] in args.tandas]
        tiros = [tiro for tiro in tiros if tiro['tanda'] in args.tandas]
    if not tandas or not tiros:
        parser.error('la selección de tandas debe contener tiros')
    modelo = MotionBERT(args.lifting.resolve(), solo_original=args.solo_original) if args.lifting else None
    casos = []
    for tanda in tandas:
        tiros_tanda = [tiro for tiro in tiros if tiro['tanda'] == tanda['tanda']]
        casos.extend(evaluar_tanda(args.base, tanda, tiros_tanda, manos, modelo, args.vistas))
    detalle, resumen = evaluar(casos, 'exploratoria')
    args.out.mkdir(parents=True, exist_ok=True)
    escribir_csv(args.out / 'por_tiro.csv', detalle)
    escribir_csv(args.out / 'por_chequeo.csv', resumen)
    escribir_csv(args.out / 'por_consigna.csv', resumir_consignas(detalle))
    comparacion = comparar_veredictos(detalle)
    if comparacion:
        escribir_csv(args.out / 'concordancia.csv', comparacion)
    print(f'{len(tiros)} tiros, {len(detalle)} lecturas, {len(resumen)} grupos')


if __name__ == '__main__':
    main()
