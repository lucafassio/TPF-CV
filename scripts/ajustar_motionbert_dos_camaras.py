"""Ajustar la capa de salida de MotionBERT Lite con la triangulación por tanda."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

import numpy as np
import torch

from ajustar_motionbert_spl import ORIGINAL, REQUIRED, Statistics, fit, model_input
from comparar_lifting_spl import COCO_JOINTS, H36M_JOINTS, LAB, centered, load_models, resample
from evaluar_grabacion_monocular import ANTES_SUELTA, DESPUES_SUELTA, eventos_perfil, leer_csv
from evaluar_una_camara import evaluar
from prueba_una_camara import (
    ARTICULACIONES, RTMW, VISTAS, cargar_referencia, cargar_rtmw, escribir_csv, medir, paso_medio,
)


DOCS = LAB.parent.parent / 'docs' / 'grabacion'
TRIANGULACION = LAB.parent / 'grabacion' / 'triangulacion'
AJUSTADO = 'MotionBERT dos cámaras'


@dataclass
class VistaTiro:
    tiro: str
    tanda: str
    tirador: str
    mano: str
    vista: str
    eventos: dict
    tiempos: np.ndarray
    puntos: np.ndarray
    puntajes: np.ndarray
    tiempos_ref: np.ndarray
    puntos_ref: np.ndarray


def particiones(tiros):
    tiradores = sorted({tiro['tirador'] for tiro in tiros})
    if len(tiradores) < 2:
        raise ValueError('Se requieren al menos dos tiradores para reservar uno por partición')
    return {
        reservado: {
            'tiradores_entrenamiento': [persona for persona in tiradores if persona != reservado],
            'tiros_entrenamiento': [t['id'] for t in tiros if t['tirador'] != reservado],
            'tiros_reservados': [t['id'] for t in tiros if t['tirador'] == reservado],
        }
        for reservado in tiradores
    }


def recortar(tiempos, *series, suelta):
    dentro = (tiempos >= suelta - ANTES_SUELTA) & (tiempos <= suelta + DESPUES_SUELTA)
    return tiempos[dentro], *(serie[dentro] for serie in series)


def leer_vistas(tandas, tiros, manos, poses_dir, referencia_dir):
    for tanda in tandas:
        numero = tanda['tanda']
        path = referencia_dir / numero / 'esqueleto_3d.npz'
        referencia = cargar_referencia(path)
        paso_medio(referencia['perfil'][0])
        desfase = float(tanda['desfase_trasera_s'])
        poses = {
            vista: cargar_rtmw(poses_dir / numero / vista / 'cuerpo.jsonl', ajuste, 0.5)
            for vista, ajuste in (('perfil', 0), ('atras', -desfase))
        }
        for tiro in tiros[numero]:
            mano = manos[tiro['tirador']]
            suelta = float(tiro['suelta_perfil_s'])
            eventos = eventos_perfil(*poses['perfil'][:2], suelta, mano)
            for vista in VISTAS:
                tiempos, puntos, puntajes = recortar(*poses[vista], suelta=suelta)
                tiempos_ref, puntos_ref = recortar(*referencia[vista], suelta=suelta)
                yield VistaTiro(tiro['id'], numero, tiro['tirador'], mano, vista, eventos,
                                tiempos, puntos, puntajes, tiempos_ref, puntos_ref)


@torch.inference_mode()
def codificar(tiro, modelo, crop_scale, device):
    tiempos, puntos = tiro.tiempos, tiro.puntos
    suelta = tiro.eventos['liberacion']
    visibles = np.isfinite(puntos).all(axis=-1)
    if (len(tiempos) < 2 or not (tiempos[0] <= suelta <= tiempos[-1])
            or not visibles[:, REQUIRED].any(axis=0).all()):
        return None
    inicio = tiro.eventos['inicio_concentrico']
    inicio = inicio - 0.5 if inicio is not None else tiro.eventos['inicio_lanzamiento']
    primero = np.searchsorted(tiempos, inicio, side='right') - 1 if inicio is not None else 0
    ultimo = int(np.argmin(abs(tiempos - suelta)))
    registro = dict(times=tiempos, noisy=puntos, ic=max(0, primero), il=ultimo, rel=ultimo)
    ventana, entradas = model_input(registro, crop_scale, 81)
    if len(ventana) < 2:
        return None
    cercanos = np.abs(tiempos[:, None] - ventana).argmin(axis=0)
    confianza = np.where(visibles[cercanos], tiro.puntajes[cercanos], 0)
    entradas[:, H36M_JOINTS, 2] = confianza[:, COCO_JOINTS]
    entradas[:, 9, 2] = confianza[:, 0]
    representacion = modelo.get_representation(torch.from_numpy(entradas[None]).to(device))
    return ventana, centered(representacion[0, :, H36M_JOINTS].cpu().numpy())


def dentro_de(tiempos, ventana):
    return (tiempos >= ventana[0] - 1e-8) & (tiempos <= ventana[-1] + 1e-8)


def incorporar(stats, tiro, codificacion, device):
    if codificacion is None:
        return 0
    ventana, representacion = codificacion
    dentro = dentro_de(tiro.tiempos_ref, ventana)
    x = resample(representacion, ventana, tiro.tiempos_ref[dentro])
    y = centered(tiro.puntos_ref[dentro][:, COCO_JOINTS]).astype(np.float32)
    validos = np.isfinite(y).all(axis=-1) & np.isfinite(x).all(axis=-1)
    if validos.any():
        stats.add(torch.from_numpy(x[validos]).to(device), torch.from_numpy(y[validos]).to(device))
    return int(validos.sum())


def ajustar(original, estadisticas, particion):
    stats = Statistics(len(original), original.device)
    for tirador in particion['tiradores_entrenamiento']:
        stats.merge(estadisticas[tirador])
    if not stats.count:
        raise ValueError('La partición no tiene puntos 3D válidos de entrenamiento')
    escala = float((original * stats.cross).sum() / (original * (stats.gram @ original)).sum())
    if not np.isfinite(escala) or escala <= 0:
        raise ValueError('La escala estimada con los tiradores de entrenamiento debe ser positiva y finita')
    pesos, curva = fit(stats, original * escala)
    return pesos.cpu(), curva, escala, stats.count


def predecir(tiro, codificacion, pesos):
    salida = np.full((*tiro.puntos.shape[:2], 3), np.nan, dtype=np.float32)
    if codificacion is not None:
        ventana, representacion = codificacion
        dentro = dentro_de(tiro.tiempos, ventana)
        prediccion = representacion @ pesos.numpy()
        salida[np.ix_(dentro, COCO_JOINTS)] = resample(prediccion, ventana, tiro.tiempos[dentro])
        salida[~np.isfinite(tiro.puntos).all(axis=-1)] = np.nan
    return salida


def medir_tiro(tiro, codificacion, original, ajustado):
    referencia = medir(tiro.tiempos_ref, tiro.puntos_ref, tiro.eventos, tiro.mano, tiro.vista)
    for metodo, puntos in ((RTMW, tiro.puntos), (ORIGINAL, predecir(tiro, codificacion, original)),
                           (AJUSTADO, predecir(tiro, codificacion, ajustado))):
        medidas = medir(tiro.tiempos, puntos, tiro.eventos, tiro.mano, tiro.vista)
        for chequeo, valor in medidas.items():
            yield dict(tiro=tiro.tiro, tanda=tiro.tanda, tirador_reservado=tiro.tirador,
                       vista=tiro.vista, metodo=metodo, chequeo=chequeo, valor=valor,
                       referencia=referencia[chequeo])


def resumir(casos, calidad):
    detalle, resumen = evaluar(casos, calidad)
    grupos = defaultdict(list)
    for fila in detalle:
        grupos[fila['metodo'], fila['vista'], fila['chequeo']].append(fila)
    for fila in resumen:
        pares = grupos[fila['metodo'], fila['vista'], fila['chequeo']]
        valores = [abs(p['valor'] - p['referencia']) for p in pares
                   if p['valor'] is not None and p['referencia'] is not None]
        veredictos = [(p['veredicto'], p['veredicto_referencia']) for p in pares
                      if 'NA' not in (p['veredicto'], p['veredicto_referencia'])]
        diferencia = mean(valores) if valores else None
        cambios = sum(a != b for a, b in veredictos)
        margen = pares[0]['margen']
        con_error = margen is not None and diferencia is not None
        evaluar_ajuste = calidad == 'cuantitativa' and fila['metodo'] != AJUSTADO and (con_error or veredictos)
        fila.update(diferencia_abs_media=diferencia, pares_con_medicion=len(valores),
                    pares_con_veredicto=len(veredictos), veredictos_distintos=cambios, margen=margen,
                    requiere_evaluar_ajuste=(cambios > 0 or (con_error and diferencia > margen))
                    if evaluar_ajuste else None)
    return detalle, resumen


def calidad_referencia(tandas, carpeta, validada):
    unidades, tipos = set(), {}
    for tanda in tandas:
        numero = tanda['tanda']
        with np.load(carpeta / numero / 'esqueleto_3d.npz', allow_pickle=False) as ref:
            unidades.add(ref.get('unidad_3d', np.array('base_entre_camaras')).item())
            tipos[numero] = ref.get('referencia', np.array('exploratoria')).item()
    if len(unidades) != 1:
        raise ValueError('Las tandas deben compartir las unidades 3D; elegir un solo conjunto de referencia')
    unidad = unidades.pop()
    if validada and (unidad != 'm' or any(t not in ('cuantitativa_piso', 'cuantitativa') for t in tipos.values())):
        raise ValueError('La opción --referencia-validada requiere tandas métricas con verificación aprobada')
    return ('cuantitativa' if validada else 'exploratoria'), unidad, tipos


def run(args):
    if args.out.exists():
        raise ValueError(f'La carpeta de salida ya existe: {args.out}')
    tandas = [fila for fila in leer_csv(args.tandas_csv) if not args.tandas or fila['tanda'] in args.tandas]
    numeros = {fila['tanda'] for fila in tandas}
    if not numeros or len(numeros) != len(tandas) or (args.tandas and numeros != set(args.tandas)):
        raise ValueError('Indicar tandas existentes, con una única fila por tanda en el CSV')
    tiros = [fila for fila in leer_csv(args.tiros_csv) if fila['tanda'] in numeros]
    if len({tiro['id'] for tiro in tiros}) != len(tiros):
        raise ValueError('Los identificadores de tiro deben ser únicos')
    por_tanda = defaultdict(list)
    for tiro in tiros:
        por_tanda[tiro['tanda']].append(tiro)
    if set(por_tanda) != numeros:
        raise ValueError('Cada tanda seleccionada debe tener tiros')
    manos = json.loads(args.manos.read_text(encoding='utf-8-sig'))
    particiones_por_tirador = particiones(tiros)
    if any(manos.get(tirador) not in ARTICULACIONES for tirador in particiones_por_tirador):
        raise ValueError('Indicar la mano derecha o izquierda de cada tirador en --manos')
    calidad, unidad, tipos = calidad_referencia(tandas, args.referencia, args.referencia_validada)
    device = torch.device(args.device)
    modelos, crop_scale = load_models(args.lifting.resolve(), names=(ORIGINAL,))
    modelo = modelos[ORIGINAL].to(device)
    original = modelo.head.weight.detach().T.contiguous()
    estadisticas = {tirador: Statistics(len(original), device) for tirador in particiones_por_tirador}
    muestras = {tirador: set() for tirador in particiones_por_tirador}
    codificaciones = []
    for tiro in leer_vistas(tandas, por_tanda, manos, args.poses, args.referencia):
        codigo = codificar(tiro, modelo, crop_scale, device)
        if incorporar(estadisticas[tiro.tirador], tiro, codigo, device):
            muestras[tiro.tirador].add(tiro.tiro)
        codificaciones.append((tiro, codigo))

    pesos_reserva = {}
    for reservado, particion in particiones_por_tirador.items():
        pesos, curva, escala, puntos = ajustar(original, estadisticas, particion)
        pesos_reserva[reservado] = pesos
        usados = set().union(*(muestras[t] for t in particion['tiradores_entrenamiento']))
        particion.update(tiros_entrenamiento_con_referencia=sorted(usados),
                         puntos_entrenamiento=puntos, escala_original=escala, rmse_entrenamiento=curva)

    original = original.cpu()
    casos = [caso for tiro, codigo in codificaciones
             for caso in medir_tiro(tiro, codigo, original, pesos_reserva[tiro.tirador])]
    detalle, resumen = resumir(casos, calidad)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.parent) as temporal:
        salida = Path(temporal) / 'resultados'
        salida.mkdir()
        for i, (reservado, pesos) in enumerate(pesos_reserva.items(), 1):
            archivo = f'head-reserva-{i}.pt'
            torch.save({'weight': pesos.T.contiguous(), 'bias': torch.zeros(3)}, salida / archivo)
            particiones_por_tirador[reservado]['pesos'] = archivo
        escribir_csv(salida / 'por_tiro.csv', detalle)
        escribir_csv(salida / 'por_chequeo.csv', resumen)
        informe = dict(calidad_referencia=calidad, tandas=tipos, unidad_3d=unidad,
                       tiros=len(tiros), particiones=particiones_por_tirador, por_chequeo=resumen)
        (salida / 'resumen.json').write_text(
            json.dumps(informe, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')
        salida.rename(args.out.resolve())
    print(f'{len(tiros)} tiros, {len(pesos_reserva)} particiones, referencia {calidad}: {args.out}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--referencia', type=Path, default=TRIANGULACION)
    parser.add_argument('--poses', type=Path, default=TRIANGULACION)
    parser.add_argument('--lifting', type=Path, default=LAB)
    parser.add_argument('--tandas-csv', type=Path, default=DOCS / 'tandas.csv')
    parser.add_argument('--tiros-csv', type=Path, default=DOCS / 'tiros.csv')
    parser.add_argument('--tandas', nargs='+')
    parser.add_argument('--manos', type=Path, required=True, help='JSON de mano hábil por tirador')
    parser.add_argument('--out', type=Path, required=True, help='Carpeta nueva para los pesos e informes')
    parser.add_argument('--referencia-validada', action='store_true',
                        help='La referencia ya pasó una validación independiente de los ángulos')
    parser.add_argument('--device', choices=('cpu', 'cuda'), default='cuda' if torch.cuda.is_available() else 'cpu')
    parser.add_argument('--threads', type=int, default=4)
    args = parser.parse_args()
    if args.threads < 1:
        parser.error('--threads debe ser positivo')
    torch.set_num_threads(args.threads)
    run(args)


if __name__ == '__main__':
    main()
