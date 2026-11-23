"""Comparar la profundidad relativa con los métodos de la prueba de una cámara."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from evaluar_una_camara import evaluar
from prueba_una_camara import (
    RTMW, SAM, VISTAS, MotionBERT, cargar_referencia, cargar_sam,
    escribir_csv, leer_tanda, medir, paso_medio,
)


DEPTH = 'RTMW + profundidad relativa'
FUSION = 'MotionBERT ajustado + profundidad relativa'


def comparar_pareado(casos, metodos):
    """Comparar en los mismos tiros y comprobar que se mantenga la cobertura."""
    detalles, _ = evaluar(casos, 'cuantitativa')
    por_metodo = {
        metodo: {fila['tiro']: fila for fila in detalles
                 if fila['metodo'] == metodo and fila['error_abs'] is not None}
        for metodo in metodos
    }
    comunes = sorted(set.intersection(*(set(tiros) for tiros in por_metodo.values())))
    resultados = {}
    for metodo, tiros in por_metodo.items():
        filas = [tiros[tiro] for tiro in comunes]
        resultados[metodo] = dict(
            con_medicion=len(tiros),
            error_abs_medio=mean(fila['error_abs'] for fila in filas) if filas else None,
            falsas=sum(f['veredicto_referencia'] == 'ok' and f['veredicto'] == 'corregir' for f in filas),
            omitidas=sum(f['veredicto_referencia'] == 'corregir' and f['veredicto'] == 'ok' for f in filas),
            base_falsas=sum(f['veredicto_referencia'] == 'ok' for f in filas),
            base_omitidas=sum(f['veredicto_referencia'] == 'corregir' for f in filas),
        )
    nuevo = resultados[DEPTH]
    mejora = len(comunes) >= 2 and all(
        por_metodo[metodo].keys() <= por_metodo[DEPTH].keys()
        and nuevo['error_abs_medio'] < base['error_abs_medio'] - 1e-9
        and nuevo['falsas'] <= base['falsas'] and nuevo['omitidas'] <= base['omitidas']
        for metodo, base in resultados.items() if metodo != DEPTH
    )
    return dict(pares=len(comunes), tiros_pareados=comunes, metodos=resultados,
                profundidad_mejora=mejora)


def centro_caderas(puntos):
    return puntos[:, [11, 12]].mean(axis=1)


def largo_tronco(puntos):
    hombros = puntos[:, [5, 6]].mean(axis=1)
    return np.linalg.norm(hombros - centro_caderas(puntos), axis=1)


def reconstruir_profundidad(puntos, profundidad, contraste):
    """Anclar el eje Z relativo en la pelvis e igualar su escala a la de la imagen."""
    escala = np.full(len(puntos), np.nan)
    tronco = largo_tronco(puntos)
    np.divide(tronco, contraste, out=escala, where=(contraste > 0) & (tronco > 0))
    # Depth Anything devuelve profundidad inversa: invertirla para que z crezca hacia el fondo.
    z = -(profundidad - profundidad[:, [11, 12]].mean(axis=1)[:, None]) * escala[:, None]
    return np.where(np.isfinite(z[..., None]), np.dstack((puntos, z)), np.nan)


def fusionar_profundidad(motionbert, depth):
    """Promediar Z en unidades de tronco de MotionBERT, con los X e Y del modelo."""
    longitud_depth = largo_tronco(depth[..., :2])
    escala = np.full(len(depth), np.nan)
    np.divide(largo_tronco(motionbert[..., :2]), longitud_depth, out=escala,
              where=longitud_depth > 0)
    z_cadera = centro_caderas(motionbert)[:, 2, None]
    z_depth = depth[..., 2] * escala[:, None] + z_cadera
    fusion = motionbert.copy()
    fusion[..., 2] = (motionbert[..., 2] + z_depth) / 2
    return np.where(np.isfinite(fusion).all(axis=-1)[..., None], fusion, np.nan)


def cargar_lecturas(path, ajuste, calidad):
    with np.load(path, allow_pickle=False) as datos:
        tiempos = datos['times'] + ajuste
        paso_medio(tiempos)
        if calidad == 'cuantitativa' and (datos['step'].item() != 1 or
                                          np.any(np.diff(datos['frames']) != 1)):
            raise ValueError('La evaluación cuantitativa requiere lecturas sin saltar cuadros')
        indices = datos['joints'].tolist()
        if not set(range(17)) <= set(indices) or len(indices) != len(set(indices)):
            raise ValueError('Las lecturas deben incluir las 17 articulaciones corporales COCO')
        orden = [indices.index(j) for j in range(17)]
        puntos, scores = datos['points'][:, orden], datos['scores'][:, orden]
        profundidad = datos['depth'][:, orden]
        depth = reconstruir_profundidad(puntos, profundidad, datos['scale'])
    return tiempos, puntos, scores, depth


def caso(tiro, vista, chequeo, metodo, valor, referencia):
    return dict(tiro=tiro['id'], consigna=tiro.get('consigna', ''), vista=vista,
                chequeo=chequeo, metodo=metodo, valor=valor, referencia=referencia)


def generar_casos(tiros, lecturas, referencia, motionbert=None, sam=None):
    casos = defaultdict(list)
    poses_motionbert = {}
    for tiro in tiros:
        eventos, mano = tiro['eventos'], tiro['mano']
        for vista, (tiempos, puntos, puntajes, depth) in lecturas.items():
            metodos = {RTMW: (tiempos, puntos), DEPTH: (tiempos, depth)}
            if motionbert is not None:
                poses = motionbert.predecir(tiempos, puntos, puntajes, eventos)
                poses_motionbert[tiro['id'], vista] = poses[motionbert.nombres[1]]
                metodos.update({metodo: (tiempos, pose) for metodo, pose in poses.items()})
            if vista == 'atras' and sam is not None:
                metodos[SAM] = sam
            valores_ref = medir(*referencia[vista], eventos, mano, vista) if vista in referencia else {}
            for metodo, secuencia in metodos.items():
                for chequeo, valor in medir(*secuencia, eventos, mano, vista).items():
                    casos[vista, chequeo].append(
                        caso(tiro, vista, chequeo, metodo, valor, valores_ref.get(chequeo)),
                    )
    return casos, poses_motionbert


def evaluar_fusion(casos, tiros, lecturas, poses_motionbert, metodos_base, calidad):
    if calidad != 'cuantitativa':
        return dict(estado='pendiente_de_referencia_cuantitativa', chequeos=[])
    if not poses_motionbert:
        return dict(estado='pendiente_de_motionbert', chequeos=[])

    chequeos = []
    for (vista, chequeo), filas in casos.items():
        metodos = (*metodos_base, SAM) if any(fila['metodo'] == SAM for fila in filas) else metodos_base
        inicial = comparar_pareado(filas, metodos)
        resultado = dict(vista=vista, chequeo=chequeo, comparacion=inicial)
        if inicial['profundidad_mejora']:
            tiempos, _, _, depth = lecturas[vista]
            valores_ref = {fila['tiro']: fila['referencia'] for fila in filas if fila['metodo'] == DEPTH}
            for tiro in tiros:
                pose = fusionar_profundidad(poses_motionbert[tiro['id'], vista], depth)
                valor = medir(tiempos, pose, tiro['eventos'], tiro['mano'], vista)[chequeo]
                filas.append(caso(tiro, vista, chequeo, FUSION, valor, valores_ref[tiro['id']]))
            comparacion = comparar_pareado(filas, (DEPTH, *metodos_base[2:], FUSION))
            comparacion.pop('profundidad_mejora')
            resultado['fusion'] = comparacion
        chequeos.append(resultado)
    estado = 'evaluada' if any('fusion' in item for item in chequeos) else 'sin_mejora_demostrada'
    return dict(estado=estado, chequeos=chequeos)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eventos', type=Path, required=True)
    parser.add_argument('--perfil', type=Path, help='lecturas.npz de perfil')
    parser.add_argument('--atras', type=Path, help='lecturas.npz desde atrás')
    parser.add_argument('--desfase-s', type=float, default=0)
    parser.add_argument('--triangulacion', type=Path)
    parser.add_argument('--lifting', type=Path, help='directorio con MotionBERT y las cabezas ajustadas')
    parser.add_argument('--sam-atras', type=Path, help='reconstrucciones SAM de la comparación corta')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if not (args.perfil or args.atras) or not np.isfinite(args.desfase_s):
        parser.error('se necesita al menos una vista y un desfase finito')
    if args.sam_atras and not args.atras:
        parser.error('SAM requiere lecturas de profundidad desde atrás para la comparación')
    calidad, tiros = leer_tanda(args.eventos)
    tipo = calidad['tipo']
    if tipo == 'cuantitativa' and args.triangulacion is None:
        parser.error('para una referencia cuantitativa se necesita la triangulación')
    referencia = cargar_referencia(args.triangulacion)
    motionbert = MotionBERT(args.lifting) if args.lifting else None
    metodos = (DEPTH, RTMW, *motionbert.nombres) if motionbert is not None else (DEPTH, RTMW)
    sam = cargar_sam(args.sam_atras, args.desfase_s) if args.sam_atras else None
    lecturas = {
        vista: cargar_lecturas(path, ajuste, tipo)
        for vista, path, ajuste in zip(VISTAS, (args.perfil, args.atras), (0, args.desfase_s))
        if path is not None
    }
    casos, poses_motionbert = generar_casos(tiros, lecturas, referencia, motionbert, sam)
    fusion = evaluar_fusion(casos, tiros, lecturas, poses_motionbert, metodos, tipo)
    detalles, resumen = evaluar([fila for grupo in casos.values() for fila in grupo], tipo)
    args.out.mkdir(parents=True, exist_ok=True)
    escribir_csv(args.out / 'por_tiro.csv', detalles)
    escribir_csv(args.out / 'por_chequeo.csv', resumen)
    for nombre, datos in (('referencia', calidad), ('fusion', fusion)):
        (args.out / f'{nombre}.json').write_text(
            json.dumps(datos, indent=2, ensure_ascii=False) + '\n', encoding='utf-8',
        )


if __name__ == '__main__':
    main()
