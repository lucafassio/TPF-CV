"""Comparar RTMW y MotionBERT por vista con eventos de tiro sincronizados."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

import piloto_common as pc
from evaluar_una_camara import CALIDADES, evaluar
from piloto_chequeos import FOLLOW_S
from spl_common import angle, signed


RTMW = 'RTMW 2D'
SAM = 'SAM 3D Body'
VISTAS = ('perfil', 'atras')
EVENTOS = ('inicio_concentrico', 'inicio_lanzamiento', 'liberacion')
ARTICULACIONES = {
    'derecha': ([6, 8, 10], [12, 14, 16]),
    'izquierda': ([5, 7, 9], [11, 13, 15]),
}


def paso_medio(tiempos):
    if len(tiempos) < 2 or not np.isfinite(tiempos).all() or np.any(np.diff(tiempos) <= 0):
        raise ValueError('Se necesitan al menos dos tiempos crecientes y finitos por secuencia')
    return float(np.median(np.diff(tiempos)))


def angulo_codo_cuerpo(eje, brazo_superior, mano):
    """Ángulo desde el eje del tronco hacia abajo al hombro-codo, positivo hacia afuera."""
    signo = -1 if mano == 'derecha' else 1
    angulo = signo * signed(-eje, brazo_superior)
    validos = (np.linalg.norm(eje, axis=-1) > 0) & (np.linalg.norm(brazo_superior, axis=-1) > 0)
    return np.where(validos, angulo, np.nan)


def medir(tiempos, puntos, eventos, mano, vista):
    """Medir los mismos chequeos en cada reconstrucción, en ejes x derecha / y abajo."""
    if len(tiempos) < 2:
        lecturas = dict(codo_armado=np.nan, codo_estirado=np.nan, pierde_fuerza=np.nan)
        if vista == 'atras':
            lecturas.update(antebrazo=np.nan, codo_cuerpo=np.nan)
        return lecturas
    brazo, pierna = ARTICULACIONES[mano]
    hombro, codo, muneca = np.moveaxis(puntos[:, brazo], 1, 0)
    cadera, rodilla, tobillo = np.moveaxis(puntos[:, pierna], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        flexion_codo = angle(hombro - codo, muneca - codo)
        flexion_rodilla = angle(cadera - rodilla, tobillo - rodilla)
    tolerancia = 0.51 * paso_medio(tiempos)

    def en_evento(serie, instante):
        if instante is None:
            return np.nan
        indice = np.argmin(abs(tiempos - instante))
        return serie[indice] if abs(tiempos[indice] - instante) <= tolerancia else np.nan

    def extremo(serie, desde, hasta, operacion):
        if desde is None or hasta is None or tiempos[0] > desde + tolerancia or tiempos[-1] < hasta - tolerancia:
            return np.nan
        seleccion = serie[(tiempos >= desde - 1e-8) & (tiempos <= hasta + 1e-8)]
        finitos = seleccion[np.isfinite(seleccion)]
        return operacion(finitos) if len(finitos) >= 2 else np.nan

    concentrico = eventos.get('inicio_concentrico')
    lanzamiento = eventos.get('inicio_lanzamiento')
    liberacion = eventos.get('liberacion')
    lecturas = {
        'codo_armado': en_evento(flexion_codo, lanzamiento),
        'codo_estirado': extremo(flexion_codo, liberacion,
                                 None if liberacion is None else liberacion + FOLLOW_S, np.max),
        'pierde_fuerza': extremo(flexion_rodilla, None if concentrico is None else concentrico - 0.5,
                                 liberacion, np.min),
    }
    if vista == 'atras':
        plano = puntos[..., :2]
        eje = plano[:, [5, 6]].mean(axis=1) - plano[:, [11, 12]].mean(axis=1)
        antebrazo = (muneca - codo)[:, :2]
        brazo_superior = (codo - hombro)[:, :2]
        signo = 1 if mano == 'derecha' else -1
        angulo_antebrazo = signo * signed(eje, antebrazo)
        angulo_antebrazo[(np.linalg.norm(eje, axis=1) == 0) | (np.linalg.norm(antebrazo, axis=1) == 0)] = np.nan
        lecturas['antebrazo'] = en_evento(angulo_antebrazo, lanzamiento)
        lecturas['codo_cuerpo'] = en_evento(angulo_codo_cuerpo(eje, brazo_superior, mano), concentrico)
    return lecturas


def leer_tanda(path):
    tanda = json.loads(path.read_text(encoding='utf-8'))
    if 'eventos_perfil_s' in tanda:
        # El piloto recurre al pico de velocidad del codo como sustituto de la liberación.
        tiros = [
            dict(id=f'piloto-{i}', mano='derecha',
                 eventos=dict(eventos, liberacion=eventos['liberacion_reemplazo']))
            for i, eventos in enumerate(tanda['eventos_perfil_s'], 1)
        ]
        return {'tipo': 'piloto'}, tiros

    calidad, tiros = tanda['referencia'], tanda['tiros']
    if calidad['tipo'] not in CALIDADES:
        raise ValueError('Los tipos de referencia son piloto, exploratoria y cuantitativa')
    if calidad['tipo'] == 'cuantitativa':
        verificacion = calidad.get('verificacion', {})
        real = verificacion.get('distancia_real')
        reconstruida = verificacion.get('distancia_reconstruida')
        if (not calidad.get('calibracion_independiente') or not verificacion.get('registro')
                or not verificacion.get('unidad') or real is None or reconstruida is None
                or not np.isfinite([real, reconstruida]).all() or min(real, reconstruida) <= 0):
            raise ValueError('La referencia cuantitativa requiere calibración independiente y registro de una distancia de verificación')
        verificacion['diferencia_absoluta'] = abs(real - reconstruida)
    if not tiros or len({tiro['id'] for tiro in tiros}) != len(tiros):
        raise ValueError('La tanda debe tener identificadores de tiro únicos')
    for tiro in tiros:
        eventos = [tiro['eventos'].get(clave) for clave in EVENTOS]
        disponibles = [evento for evento in eventos if evento is not None]
        if not np.isfinite(disponibles).all() or disponibles != sorted(disponibles):
            raise ValueError(f"Eventos fuera de orden o inválidos en {tiro['id']}")
        if tiro['mano'] not in ARTICULACIONES:
            raise ValueError(f"Indicar mano derecha o izquierda en {tiro['id']}")
    return calidad, tiros


def cargar_referencia(path):
    if path is None:
        return {}
    with np.load(path, allow_pickle=False) as archivo:
        tiempos, puntos = archivo['times'], archivo['points']
        validos = archivo['valid']
        rotacion = archivo['R']
    puntos = np.where(validos[:, :17, None], puntos[:, :17], np.nan)
    # La referencia está en ejes de perfil. La traslación se cancela al restar articulaciones.
    return {'perfil': (tiempos, puntos), 'atras': (tiempos, puntos @ rotacion.T)}


def cargar_rtmw(path, ajuste, confianza):
    datos = pc.load_body_file(path)
    tiempos = datos['times'] + ajuste
    paso_medio(tiempos)
    puntos = datos['points'][:, :17]
    puntajes = datos['scores'][:, :17]
    validos = np.isfinite(puntos).all(axis=-1) & (puntajes >= confianza)
    return tiempos, np.where(validos[..., None], puntos, np.nan), puntajes


def cargar_sam(path, ajuste):
    with np.load(path, allow_pickle=False) as archivo:
        tiempos, puntos = archivo['times'] + ajuste, archivo['points']
    paso_medio(tiempos)
    if puntos.shape != (len(tiempos), 17, 3):
        raise ValueError('SAM requiere times y points en orden COCO: (cuadros, 17, 3)')
    return tiempos, puntos


class MotionBERT:
    def __init__(self, lab, solo_original=False):
        import torch
        from ajustar_motionbert_spl import ADJUSTED, ORIGINAL
        from comparar_lifting_spl import load_models

        torch.set_num_threads(4)
        modelos, self.crop_scale = load_models(lab, names=(ORIGINAL,))
        self.modelo = modelos[ORIGINAL]
        self.nombres = (ORIGINAL,) if solo_original else (ORIGINAL, ADJUSTED)
        self.cuadros = 81
        self.pesos = []
        if solo_original:
            return
        carpeta = lab / 'ajuste-spl'
        self.cuadros = json.loads((carpeta / 'resumen.json').read_text(encoding='utf-8'))['frames_at_50hz']
        pesos = sorted(carpeta.glob('head-sin-*.pt'))
        if len(pesos) != 5:
            raise ValueError('Se requieren los cinco pesos ajustados de SPL')
        self.pesos = [torch.load(path, map_location='cpu', weights_only=True)['weight'] for path in pesos]

    def predecir(self, tiempos, puntos, puntajes, eventos):
        import torch
        from ajustar_motionbert_spl import REQUIRED, model_input
        from comparar_lifting_spl import COCO_JOINTS, H36M_JOINTS, centered, resample

        vacio = np.full((*puntos.shape[:2], 3), np.nan, dtype=np.float32)
        anclas = [eventos[clave] for clave in EVENTOS if eventos.get(clave) is not None]
        if len(tiempos) < 2 or not anclas or not np.isfinite(puntos[:, REQUIRED]).all(axis=-1).any(axis=0).all():
            return dict.fromkeys(self.nombres, vacio)
        if anclas[-1] < tiempos[0] or anclas[-1] > tiempos[-1]:
            return dict.fromkeys(self.nombres, vacio)

        inicio = anclas[0] - 0.5 if eventos.get('inicio_concentrico') is not None else anclas[0]
        primero = int(np.searchsorted(tiempos, inicio, side='right') - 1)
        ultimo = int(np.argmin(abs(tiempos - anclas[-1])))
        registro = dict(times=tiempos, noisy=puntos, ic=max(0, primero), il=ultimo, rel=ultimo)
        ventana, entradas = model_input(registro, self.crop_scale, self.cuadros)
        if len(ventana) < 2:
            return dict.fromkeys(self.nombres, vacio)
        if len(ventana) > 243:
            raise ValueError('La ventana del tiro excede los 243 cuadros de MotionBERT Lite a 50 Hz')
        cercanos = np.abs(tiempos[:, None] - ventana).argmin(axis=0)
        confianza = np.where(np.isfinite(puntos[cercanos]).all(axis=-1), puntajes[cercanos], 0)
        entradas[:, H36M_JOINTS, 2] = confianza[:, COCO_JOINTS]
        entradas[:, 9, 2] = confianza[:, 0]
        with torch.inference_mode():
            representacion = self.modelo.get_representation(torch.from_numpy(entradas[None]))[0, :, H36M_JOINTS]
            original = centered(self.modelo.head(representacion).numpy())
            reconstrucciones = [original]
            if self.pesos:
                ajustado = np.mean([centered((representacion @ peso.T).numpy()) for peso in self.pesos], axis=0)
                reconstrucciones.append(ajustado)

        dentro = (tiempos >= ventana[0] - 1e-8) & (tiempos <= ventana[-1] + 1e-8)
        salidas = {}
        for nombre, reconstruccion in zip(self.nombres, reconstrucciones):
            salida = vacio.copy()
            salida[np.ix_(dentro, COCO_JOINTS)] = resample(reconstruccion, ventana, tiempos[dentro])
            salida[~np.isfinite(puntos).all(axis=-1)] = np.nan
            salidas[nombre] = salida
        return salidas


def escribir_csv(path, filas):
    with path.open('w', newline='', encoding='utf-8-sig') as archivo:
        salida = csv.DictWriter(archivo, fieldnames=filas[0])
        salida.writeheader()
        salida.writerows(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eventos', type=Path, required=True)
    parser.add_argument('--perfil', type=Path, help='cuerpo.jsonl de RTMW en perfil')
    parser.add_argument('--atras', type=Path, help='cuerpo.jsonl de RTMW desde atrás')
    parser.add_argument('--desfase-s', type=float, default=0, help='segundos que se suman al reloj de atrás')
    parser.add_argument('--triangulacion', type=Path, help='NPZ de la referencia de dos cámaras')
    parser.add_argument('--lifting', type=Path, help='directorio data/lifting con MotionBERT y las cinco cabezas')
    parser.add_argument('--sam-atras', type=Path, help='NPZ con tiempos locales y puntos COCO 3D en ejes de cámara')
    parser.add_argument('--confianza', type=float, default=0.5)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.perfil is None and args.atras is None and args.sam_atras is None:
        parser.error('se necesita al menos una reconstrucción monocular')
    if not np.isfinite(args.desfase_s) or not 0 <= args.confianza <= 1:
        parser.error('indicar un desfase finito y una confianza entre 0 y 1')
    calidad, tiros = leer_tanda(args.eventos)
    if calidad['tipo'] == 'cuantitativa' and args.triangulacion is None:
        parser.error('se necesita la triangulación para una referencia cuantitativa')
    referencia = cargar_referencia(args.triangulacion)
    motionbert = MotionBERT(args.lifting) if args.lifting is not None else None
    rtmw = {vista: cargar_rtmw(path, ajuste, args.confianza)
            for vista, path, ajuste in zip(VISTAS, (args.perfil, args.atras), (0, args.desfase_s))
            if path is not None}
    sam = cargar_sam(args.sam_atras, args.desfase_s) if args.sam_atras else None

    casos = []
    for tiro in tiros:
        eventos, mano = tiro['eventos'], tiro['mano']
        for vista in VISTAS:
            metodos = {}
            if vista in rtmw:
                tiempos, puntos, puntajes = rtmw[vista]
                metodos[RTMW] = (tiempos, puntos)
                if motionbert is not None:
                    for metodo, pose in motionbert.predecir(tiempos, puntos, puntajes, eventos).items():
                        metodos[metodo] = (tiempos, pose)
            if vista == 'atras' and sam is not None:
                metodos[SAM] = sam
            valores_ref = medir(*referencia[vista], eventos, mano, vista) if vista in referencia else {}
            for metodo, (tiempos, puntos) in metodos.items():
                for chequeo, valor in medir(tiempos, puntos, eventos, mano, vista).items():
                    casos.append(dict(
                        tiro=tiro['id'], consigna=tiro.get('consigna', ''), metodo=metodo,
                        vista=vista, chequeo=chequeo, valor=valor, referencia=valores_ref.get(chequeo),
                    ))
    detalles, resumen = evaluar(casos, calidad['tipo'])
    args.out.mkdir(parents=True, exist_ok=True)
    escribir_csv(args.out / 'por_tiro.csv', detalles)
    escribir_csv(args.out / 'por_chequeo.csv', resumen)
    (args.out / 'referencia.json').write_text(
        json.dumps(calidad, ensure_ascii=False, indent=2) + '\n', encoding='utf-8',
    )


if __name__ == '__main__':
    main()
