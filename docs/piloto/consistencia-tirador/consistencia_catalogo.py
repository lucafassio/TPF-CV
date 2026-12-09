"""Compara dispersión de los chequeos por tirador y sesión contra tandas SPL del mismo tamaño."""

import argparse
from collections import defaultdict
from math import ceil
from pathlib import Path

import numpy as np

from comparar_tiradores import CARPETA, PUNTOS, REPO, cameras, demo, guardar_csv, leer_csv, load, mirror


PERFIL = {
    'rodilla': '°', 'codo-armado': '°', 'codo-estirado': '°', 'hombro-90': '°', 'brazo-final': '°',
    'arranque-coordinado': 'ms', 'llegada-coordinada': 'ms', 'liberacion-frente': '%',
    'tronco-quebrado': '°', 'cuerpo-inclinado': '°', 'pie-adelantado': '%',
}
TRASERA = {'codo-cuerpo': '°', 'antebrazo': '°', 'brazo-aro': '°'}
CATALOGO = PERFIL | TRASERA
MIN_PROPIOS = 7
MIN_SPL = 4


def serie(tiempos, poses, suelta, fps, cadencia):
    """Abrir la ventana alrededor de un cuadro de suelta, incluida la carga previa."""
    salto = round(fps / cadencia)
    paso = salto / fps
    previos = ceil((demo.BUSQUEDA_INICIO_S + demo.ONSET_SEARCH_S) / paso)
    posteriores = ceil(demo.LLEGADA_SEGUIMIENTO_S / paso)
    indices = suelta + salto * np.arange(-previos, posteriores + 1)
    indices = indices[(indices >= 0) & (indices < len(tiempos))]
    relativos = tiempos[indices] - tiempos[suelta]
    ventana = (relativos >= -(previos + .5) * paso) & (relativos <= (posteriores + .5) * paso)
    indices = indices[ventana]
    return relativos[ventana], poses[indices], np.searchsorted(indices, suelta), paso


def perfil(t, pose, i, mano, paso):
    antes = slice(None, i + 1)
    _, rodilla, _, _ = demo.evaluar_rodilla(t[antes], pose[antes][:, demo.PUNTOS[mano]], 0, paso)
    eventos = demo.eventos_perfil(t, pose, 0, mano)
    codo = demo.medir_codos(t, pose, eventos, mano, 'perfil')
    _, hombro, _ = demo.medir_hombro(t, pose, eventos, mano, paso)
    _, brazo_final, _ = demo.medir_brazo_final(t, pose, 0, mano, paso)
    _, arranque, _ = demo.evaluar_arranque(t[antes], pose[antes], mano, paso)
    _, liberacion, _ = demo.medir_liberacion(pose[i], mano)
    laterales = demo.evaluar_postura(np.arange(len(t)), t, pose, i, mano, paso, demo.CHEQUEOS_POSTURA)
    desde = max(0, i - ceil(demo.LLEGADA_PREVIA_S / paso))
    _, llegada, _ = demo.medir_llegada(t[desde:], pose[desde:], i - desde, mano, paso)
    return {'rodilla': rodilla, 'codo-armado': codo['codo_armado'], 'codo-estirado': codo['codo_estirado'],
            'hombro-90': hombro, 'brazo-final': brazo_final, 'arranque-coordinado': arranque,
            'llegada-coordinada': llegada, 'liberacion-frente': liberacion} | {
        nombre: salida[1] for nombre, salida in laterales.items()
    }


def trasera(t, pose, mano, paso):
    _, (_, codo, _) = demo.medir_codo_cuerpo(t, pose, 0, mano, paso)
    alineaciones = {m: demo.medir_alineacion_trasera(t, pose, 0, mano, paso, m)[1]
                    for m in ('antebrazo', 'brazo-aro')}
    return {'codo-cuerpo': codo} | alineaciones


def sondeo(tiempos, poses, sueltas, fps, cadencia, mano, identidad):
    t, pose, i, paso = serie(tiempos[0], poses[0], sueltas[0], fps[0], cadencia)
    lateral = perfil(t, pose, i, mano, paso)
    t, pose, _, paso = serie(tiempos[1], poses[1], sueltas[1], fps[1], cadencia)
    detras = trasera(t, pose, mano, paso)
    return identidad | {'fps_analisis': cadencia} | lateral | detras


def spl(datos, marcas):
    referencias = {(f['session'], f['participant'], f['trial']): f for f in leer_csv(marcas)}
    vistos = set()
    for ruta in sorted(datos.glob('*/*/*.json')):
        meta, tiempos, pelota, puntos = load(ruta)
        clave = meta['session'], meta['participant_id'], meta['trial_id']
        marca = referencias[clave]
        vistos.add(clave)
        if marca['zurdo'] == 'True':
            puntos, _ = mirror(puntos, pelota)
        signo = 1 if np.nanmedian(puntos['LEFT_HIP'][:, 0]) > 0 else -1
        pose = np.stack([puntos[punto] for punto in PUNTOS], axis=1)
        poses = [c.project(pose) * [1000, -1000] + 1000 for c in cameras(puntos, signo)]
        fps = int(marca['fps'])
        suelta = int(marca['rel'])
        identidad = dict(zip(('sesion', 'tirador', 'tiro'), clave)) | {'fuente': 'SPL', 'gesto_visual': '', 'fps_origen': fps}
        for cadencia in (30, 60) if fps == 60 else (30,):
            yield sondeo((tiempos, tiempos), poses, (suelta, suelta), (fps, fps), cadencia, 'derecha', identidad)
    if vistos != set(referencias):
        raise ValueError(f'SPL incompleto: {len(vistos)} de {len(referencias)} tiros')


def propios(rtmw, registro, marcas_reserva, marcas_ajuste):
    marcas = {f['tiro']: f for r in (marcas_reserva, marcas_ajuste) for f in leer_csv(r)}
    tiros = leer_csv(registro / 'tiros.csv')
    for tanda in leer_csv(registro / 'tandas.csv'):
        numero = tanda['tanda']
        if numero not in ('1', '2', '3'):
            continue
        mano = 'izquierda' if numero == '1' else 'derecha'
        series = [demo.pc.load_body_file(rtmw / numero / vista / 'cuerpo.jsonl')
                  for vista in ('perfil', 'trasera')]
        tiempos = [s['times'] for s in series]
        poses = [np.where((s['scores'][:, :17, None] >= .5), s['points'][:, :17], np.nan) for s in series]
        fps = [1 / np.median(np.diff(t)[np.diff(t) < .04]) for t in tiempos]
        for tiro in tiros:
            if tiro['tanda'] != numero or tiro['consigna'] != 'Tiro normal':
                continue
            marca = marcas[tiro['id']]
            origen = int(marca['ultimo_contacto_desde'])
            i = int(np.flatnonzero(series[0]['frames'] == origen)[0])
            centro_trasero = tiempos[0][i] + float(tanda['desfase_trasera_s'])
            j = int(np.argmin(abs(tiempos[1] - centro_trasero)))
            if abs(tiempos[1][j] - centro_trasero) > .02:
                raise ValueError(f"Falta la suelta trasera de {tiro['id']}")
            identidad = {'sesion': f'T{numero}', 'tirador': tiro['tirador'], 'tiro': tiro['id'],
                         'fuente': 'Propios', 'gesto_visual': marca['gesto_observado'], 'fps_origen': round(fps[0])}
            for cadencia in (30, 60):
                yield sondeo(tiempos, poses, (i, j), fps, cadencia, mano, identidad)


def iqr(datos, axis=None):
    p25, p75 = np.percentile(datos, [25, 75], axis=axis)
    return p75 - p25


def medir_grupos(filas):
    campos = ('fuente', 'sesion', 'tirador', 'fps_analisis')
    grupos = defaultdict(list)
    for fila in filas:
        grupos[tuple(fila[k] for k in campos)].append(fila)
    for clave, grupo in sorted(grupos.items()):
        for medida, unidad in CATALOGO.items():
            valores = np.asarray([f[medida] if f[medida] is not None else np.nan for f in grupo])
            disponibles = valores[np.isfinite(valores)]
            p25, mediana, p75 = np.percentile(disponibles, [25, 50, 75]) if len(disponibles) else (None,) * 3
            yield (dict(zip(campos, clave)) | {'chequeo': medida, 'unidad': unidad, 'n': len(disponibles),
                   'total': len(valores), 'p25': p25, 'mediana': mediana, 'p75': p75,
                   'iqr': p75 - p25 if len(disponibles) else None,
                   'media': np.mean(disponibles) if len(disponibles) else None,
                   'desvio_estandar': np.std(disponibles, ddof=1) if len(disponibles) >= 2 else None})


def bloques_spl(series, medida, n):
    for grupo in series:
        valores = np.asarray([f[medida] if f[medida] is not None else np.nan for f in grupo])
        bloques = np.lib.stride_tricks.sliding_window_view(valores, n)
        completos = bloques[np.isfinite(bloques).all(axis=1)]
        if len(completos):
            yield iqr(completos, axis=1)


def contraste(filas, resumen):
    por_cadencia = defaultdict(lambda: defaultdict(list))
    for fila in filas:
        if fila['fuente'] == 'SPL' and fila['sesion'] == '2025-12-18':
            por_cadencia[fila['fps_analisis']][fila['tirador']].append(fila)
    for medida in resumen:
        if medida['fuente'] != 'Propios':
            continue
        nombre, n, cadencia = (medida[k] for k in ('chequeo', 'n', 'fps_analisis'))
        bloques = list(bloques_spl(por_cadencia[cadencia].values(), nombre, n)) if n >= MIN_PROPIOS else []
        # Cada tirador aporta la misma masa, aunque tenga distinta cantidad de bloques completos.
        referencia = (np.concatenate([np.quantile(g, (np.arange(201) + .5) / 201) for g in bloques])
                      if len(bloques) >= MIN_SPL else [])
        q10, q50, q90 = np.percentile(referencia, [10, 50, 90]) if len(referencia) else (None,) * 3
        razon = medida['iqr'] / q50 if q50 is not None and q50 > 0 else None
        comparacion = ''
        if q50 is not None:
            comparacion = 'mayor que P90 SPL' if medida['iqr'] > q90 else (
                'menor que P10 SPL' if medida['iqr'] < q10 else 'dentro de P10–P90 SPL')
        yield {'tirador': medida['tirador'], 'fps_analisis': cadencia, 'chequeo': nombre, 'unidad': medida['unidad'],
               'n_propios': n, 'total_propios': medida['total'], 'iqr_propio': medida['iqr'],
               'tiradores_spl': len(bloques), 'bloques_spl': sum(map(len, bloques)),
               'iqr_spl_p10': q10, 'iqr_spl_mediano': q50, 'iqr_spl_p90': q90,
               'razon': razon, 'comparacion': comparacion}


def graficar(contrastes, salida):
    import matplotlib
    matplotlib.use('Agg')
    matplotlib.rcParams['svg.fonttype'] = 'none'
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    datos = {(f['chequeo'], f['tirador']): f for f in contrastes
             if f['fps_analisis'] == 60 and f['razon'] is not None}
    medidas = [m for m in CATALOGO if any((m, p) in datos for p in ('P1', 'P2', 'P3'))]
    nombres = demo.NOMBRES | {'hombro-90': 'Apertura del hombro', 'brazo-final': 'Altura final del brazo',
                             'llegada-coordinada': 'Llegada (pico de rodilla)',
                             'brazo-aro': 'Brazo al aro desde atrás', 'codo-cuerpo': 'Codo cerca del cuerpo desde atrás'}
    colores = {'P1': '#087496', 'P2': '#AA4D10', 'P3': '#7040A0'}
    letra = '#182739'
    fig, ax = plt.subplots(figsize=(11.8, 8.3), facecolor='white')
    fig.subplots_adjust(left=.305, right=.94, top=.78, bottom=.17)
    ax.set_xscale('log')
    ax.set_xlim(.46, 5)
    ax.set_xticks([.5, 1, 2, 3, 4, 5], labels=['0,5×', '1×', '2×', '3×', '4×', '5×'])
    ax.minorticks_off()
    ax.set_ylim(len(medidas) - .45, -.55)
    ax.set_yticks(range(len(medidas)), labels=[nombres[m] for m in medidas])
    ax.tick_params(axis='both', which='both', length=0, colors=letra, labelsize=12, pad=8)
    ax.set_xlabel('Dispersión propia ÷ dispersión mediana en SPL', fontsize=13, color=letra, labelpad=13)
    for j, medida in enumerate(medidas):
        if j % 2 == 0:
            ax.axhspan(j - .5, j + .5, color='#F2F5F8', zorder=0)
        for offset, (tirador, color) in zip((-.22, 0, .22), colores.items()):
            fila = datos.get((medida, tirador))
            if fila is not None:
                lleno = fila['comparacion'] == 'mayor que P90 SPL'
                ax.scatter(fila['razon'], j + offset, s=56, color=color if lleno else 'white',
                           edgecolors=color, linewidths=1.65, zorder=3)
    ax.grid(axis='x', which='major', color='#D9E1E9', linewidth=.8)
    ax.axvline(1, color='#263C55', linewidth=1.6)
    ax.spines[:].set_visible(False)
    fig.text(.07, .94, '¿Qué cambia de un tiro al siguiente?', fontweight='bold', fontsize=26, color=letra)
    mayores = sum(f['razon'] > 1 for f in datos.values())
    fig.text(.07, .898, f'En {mayores} de {len(datos)} comparaciones, nuestros tiros variaron más que la tanda típica de SPL.',
             fontsize=13, color=letra)
    marcas = [Line2D([], [], marker='o', linestyle='none', markerfacecolor='white', markeredgecolor=c,
                     markersize=7, markeredgewidth=1.65, label=p) for p, c in colores.items()]
    marcas.append(Line2D([], [], marker='o', linestyle='none', color='#263C55', markersize=7, label='Supera el P90 de SPL'))
    fig.legend(handles=marcas, loc='upper left', bbox_to_anchor=(.067, .87), ncols=4,
               frameon=False, fontsize=11, borderpad=0, handletextpad=.4)
    fig.text(.07, .061, '30 tiros propios y 458 de SPL a 60 fps. Cada punto usa el rango de la mitad central de 7–10 tiros.',
             fontsize=10.5, color='#42556A')
    fig.text(.07, .034, 'SPL aporta cinco tiradores no profesionales. Las poses de video propio y SPL tienen distinta precisión.',
             fontsize=10.5, color='#42556A')
    fig.savefig(salida / 'consistencia-poster.svg')
    fig.savefig(salida / 'consistencia-poster.png', dpi=190)
    plt.close(fig)


def escribir(ruta, filas):
    guardar_csv(ruta, [{k: round(float(v), 3) if isinstance(v, (float, np.floating)) and np.isfinite(v) else (
        None if isinstance(v, (float, np.floating)) else v) for k, v in fila.items()} for fila in filas])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--spl', type=Path, required=True)
    parser.add_argument('--historico', type=Path, default=REPO / 'docs/spl/chequeos_por_tiro.csv')
    parser.add_argument('--rtmw', type=Path, required=True)
    parser.add_argument('--registro', type=Path, default=REPO / 'docs/grabacion')
    parser.add_argument('--reserva-marcas', type=Path, required=True)
    parser.add_argument('--ajuste-marcas', type=Path, required=True)
    parser.add_argument('--salida', type=Path, default=CARPETA)
    args = parser.parse_args()
    with np.errstate(invalid='ignore', divide='ignore'):
        filas = [*spl(args.spl, args.historico), *propios(args.rtmw, args.registro, args.reserva_marcas, args.ajuste_marcas)]
    grupos = list(medir_grupos(filas))
    comparaciones = list(contraste(filas, grupos))
    args.salida.mkdir(parents=True, exist_ok=True)
    escribir(args.salida / 'catalogo-por-tiro.csv', filas)
    escribir(args.salida / 'catalogo-por-tirador.csv', grupos)
    escribir(args.salida / 'catalogo-contraste-spl.csv', comparaciones)
    graficar(comparaciones, args.salida)


if __name__ == '__main__':
    main()
