"""Arma las trayectorias por tiro y los eventos de las reglas con la pose RTMW ya guardada.

Lee la pose de perfil cacheada por la triangulacion (30 cuadros por segundo alrededor de cada
suelta) y las marcas visuales de las pruebas de llegada. No vuelve a correr modelos. Usa el
entorno del demo: los eventos salen de las mismas funciones que la comparacion de llegada.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

CARPETA = Path(__file__).resolve().parent
PILOTO = CARPETA.parent
REPO = PILOTO.parents[1]
sys.path[:0] = [str(REPO / 'scripts'), str(PILOTO / 'llegada-regla-simple')]

import comparar  # noqa: E402
import demo_perfil as demo  # noqa: E402
from demo_rodilla import puntos_visibles  # noqa: E402

FPS = 60.0
CADENCIA = 30
CAMBIOS = (-2, -1, 0, 1, 2)
METODOS = ('pico', 'meseta_6', 'pelvis')
# Cuadros de 60 fps alrededor de la suelta: mas que la ventana del demo (1 s antes, 0,5 s despues).
ANTES_CUADROS, DESPUES_CUADROS = 80, 40
CLASES = {
    'Habitual': 'habitual',
    'Temprana confirmada': 'temprana',
    'Tard' + chr(0xED) + 'a confirmada': 'tardia',
}


def leer_csv(ruta):
    with Path(ruta).open(encoding='utf-8-sig', newline='') as archivo:
        return list(csv.DictReader(archivo))


def escribir_csv(ruta, filas):
    with Path(ruta).open('w', encoding='utf-8', newline='') as archivo:
        tabla = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator='\n')
        tabla.writeheader()
        tabla.writerows(filas)


def cargar_cache(ruta):
    filas = [json.loads(linea) for linea in Path(ruta).read_text(encoding='utf-8').splitlines() if linea]
    return sorted(filas, key=lambda fila: fila['frame'])


def poses_tiro(filas, suelta, forma):
    """Cuadros, tiempos y 17 puntos del cuerpo con la misma visibilidad que el demo."""
    elegidas = [f for f in filas if suelta - ANTES_CUADROS <= f['frame'] <= suelta + DESPUES_CUADROS]
    cuadros = np.array([f['frame'] for f in elegidas], int)
    tiempos = np.array([f['time_s'] for f in elegidas], float)
    poses = np.array([
        puntos_visibles(np.asarray(f['points'], float), np.asarray(f['scores'], float), forma, list(range(17)))
        for f in elegidas
    ]).reshape(-1, 17, 2)
    return cuadros, tiempos, poses


def canales(poses, mano):
    """Rodilla en grados y alturas de pelvis y muneca en centesimos del largo nariz-tobillo."""
    pc = demo.pc
    muneca, cadera, rodilla, tobillo = np.moveaxis(poses[:, demo.PUNTOS[mano]], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        angulo = demo.smooth(demo.angle(cadera - rodilla, tobillo - rodilla), 3)
        tobillos = demo.middle(poses, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
        pelvis = demo.middle(poses, pc.LEFT_HIP, pc.RIGHT_HIP)
        talla = np.linalg.norm(poses[:, pc.NOSE] - tobillos, axis=1)
        escala = np.median(talla[np.isfinite(talla)])
        altura_pelvis = demo.smooth(-100 * pelvis[:, 1] / escala, 3)
        altura_muneca = demo.smooth(-100 * muneca[:, 1] / escala, 3)
    return {'rodilla': angulo, 'pelvis': altura_pelvis, 'muneca': altura_muneca}


def tiempo_de(cuadro, cuadros, tiempos):
    return float(np.interp(cuadro, cuadros, tiempos))


def eventos_reglas(cuadros, tiempos, poses, suelta, mano):
    """Desfase de cada regla con la rejilla fija del cache y la suelta corrida -2..+2 cuadros."""
    comparar.MANO = mano
    datos = {'fps': FPS, 'cuadros': cuadros, 'tiempos': tiempos, 'poses': poses}
    for cambio in CAMBIOS:
        cuadro = suelta + cambio
        # Cuadro de la rejilla mas cercano; en un empate, el mas cercano a la suelta sin mover.
        ancla = int(min(cuadros, key=lambda c: (abs(c - cuadro), abs(c - suelta))))
        eventos, _ = comparar.estimar_eventos(datos, ancla, CADENCIA)
        t_suelta = tiempo_de(cuadro, cuadros, tiempos)
        for metodo in METODOS:
            indice, motivo = eventos[metodo]
            desfase = None if indice is None else 1000 * (tiempos[indice] - t_suelta)
            yield cambio, metodo, desfase, motivo


def intervalo_ms(marca, campo, suelta):
    desde, hasta = marca[f'{campo}_desde'], marca[f'{campo}_hasta']
    if not desde or not hasta:
        return None, None
    return (int(desde) - suelta) * 1000 / FPS, (int(hasta) - suelta) * 1000 / FPS


def distancia(ms, desde, hasta):
    if ms is None or desde is None:
        return None
    return 0.0 if desde <= ms <= hasta else min(abs(ms - desde), abs(ms - hasta))


def conservacion(reglas, previos):
    """Compara los desfases de esta pose con los de las pruebas anteriores, sin mover la suelta.

    Las pruebas anteriores corrieron RTMW con la rejilla anclada a la marca; aca la rejilla es
    la del cache. Cuenta tiros a un cuadro de 60 fps o menos y tiros con el mismo aviso.
    """
    anteriores = {}
    for ruta in previos:
        for fila in leer_csv(ruta):
            if (fila['escenario'] == 'visual y perturbaciones' and fila['rejilla'] == 'anclada a la marca'
                    and fila['cambio_cuadros'] == '0' and fila['pose_fps'] == str(CADENCIA)):
                anteriores.setdefault((fila['tiro'], fila['metodo']), fila['evento_menos_suelta_ms'])
    tabla = []
    for metodo in METODOS:
        pares = [(float(r['evento_menos_suelta_ms']), float(anteriores[r['tiro'], metodo]))
                 for r in reglas if r['metodo'] == metodo and r['cambio_cuadros'] == 0
                 and r['evento_menos_suelta_ms'] is not None and anteriores.get((r['tiro'], metodo))]
        diferencias = np.array([abs(a - b) for a, b in pares])
        tabla.append({
            'metodo': metodo, 'tiros': len(pares),
            'a_un_cuadro_o_menos': int((diferencias <= 1000 / FPS + 0.5).sum()),
            'diferencia_maxima_ms': round(float(diferencias.max()), 1),
            'mismo_aviso_100_ms': sum(aviso(a) == aviso(b) for a, b in pares),
        })
    return tabla


def aviso(ms, margen=100.0):
    return 'temprana' if ms > margen else 'tardia' if ms < -margen else 'en rango'


def redondear(valor):
    return None if valor is None else round(float(valor), 4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=REPO / 'data/grabacion/triangulacion')
    parser.add_argument('--marcas-p3', type=Path, default=PILOTO / 'coordinacion-visual/por-tiro.csv')
    parser.add_argument('--marcas-reserva', type=Path, default=PILOTO / 'llegada-pelvis-reserva/marcas.csv')
    parser.add_argument('--series', type=Path, default=REPO / 'data/llegada-temporal/series.json')
    parser.add_argument('--reglas', type=Path, default=CARPETA / 'reglas.csv')
    parser.add_argument('--previos', type=Path, nargs='+', default=[
        PILOTO / 'llegada-regla-simple/sensibilidad.csv', PILOTO / 'llegada-pelvis-reserva/por-tiro.csv'])
    args = parser.parse_args()

    marcas = leer_csv(args.marcas_p3) + leer_csv(args.marcas_reserva)
    caches, formas = {}, {}
    series, reglas = [], []
    for marca in marcas:
        tanda = marca['tiro'][1]
        if tanda not in caches:
            caches[tanda] = cargar_cache(args.cache / tanda / 'perfil/cuerpo.jsonl')
            with np.load(args.cache / tanda / 'perfil/homografias.npz') as archivo:
                ancho, alto = (int(v) for v in archivo['size'])
            formas[tanda] = (alto, ancho)
        suelta = int(marca['ultimo_contacto_desde'])
        mano = marca.get('mano') or 'derecha'
        cuadros, tiempos, poses = poses_tiro(caches[tanda], suelta, formas[tanda])
        clase = CLASES.get(marca['gesto_observado'])
        pelvis = intervalo_ms(marca, 'fin_subida_pelvis', suelta)
        rodilla = intervalo_ms(marca, 'fin_extension_rodilla', suelta)
        series.append({
            'tiro': marca['tiro'], 'tirador': marca['tirador'], 'consigna': marca['consigna'],
            'gesto_visual': marca['gesto_observado'], 'clase': clase, 'mano': mano, 'suelta_s': tiempo_de(suelta, cuadros, tiempos),
            'tiempos': tiempos.tolist(),
            'canales': {k: [None if not np.isfinite(v) else float(v) for v in serie]
                        for k, serie in canales(poses, mano).items()},
            'pelvis_desde_ms': pelvis[0], 'pelvis_hasta_ms': pelvis[1],
            'rodilla_desde_ms': rodilla[0], 'rodilla_hasta_ms': rodilla[1],
        })
        for cambio, metodo, desfase, motivo in eventos_reglas(cuadros, tiempos, poses, suelta, mano):
            # Mover la suelta corre tambien el intervalo visual medido desde ella.
            desde, hasta = pelvis if metodo == 'pelvis' else rodilla
            corrido = (None, None) if desde is None else (desde - cambio * 1000 / FPS, hasta - cambio * 1000 / FPS)
            reglas.append({
                'tiro': marca['tiro'], 'tirador': marca['tirador'], 'gesto_visual': marca['gesto_observado'],
                'clase': clase or '', 'cambio_cuadros': cambio, 'metodo': metodo,
                'evento_menos_suelta_ms': redondear(desfase),
                'distancia_al_intervalo_visual_ms': redondear(distancia(desfase, *corrido)),
                'motivo_abstencion': motivo,
            })
    args.series.parent.mkdir(parents=True, exist_ok=True)
    args.series.write_text(json.dumps(series), encoding='utf-8')
    escribir_csv(args.reglas, reglas)
    escribir_csv(args.reglas.with_name('conservacion.csv'), conservacion(reglas, args.previos))


if __name__ == '__main__':
    main()
