"""Compara cuatro eventos de llegada con las marcas visuales sin volver a inferir pose."""

import argparse
from collections import Counter
import csv
from math import ceil
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import demo_perfil as demo


METODOS = ('pico', 'meseta_3', 'meseta_6', 'pelvis')
COLORES = dict(zip(METODOS, ('#7851a9', '#147e55', '#cc6208', '#1e68a8')))
ETIQUETAS = dict(zip(METODOS, ('Pico actual', 'Meseta 3°', 'Meseta 6°', 'Fin de subida de pelvis')))
MARGEN = demo.MARGINS['llegada_coordinada_ms']
DURACION_S = 0.060
MANO = 'derecha'
NORMAL, TEMPRANA, TARDIA, SIN = 'en rango', 'suelta temprana', 'suelta tardía', 'sin veredicto'
VERDAD = {'Habitual': NORMAL, 'Temprana confirmada': TEMPRANA, 'Tardía confirmada': TARDIA}
MARCAS_ANTERIORES = {'T6-02': 624, 'T6-04': 1464}


def ingreso_sostenido(curva, tiempos, fondo, banda, cambio_minimo):
    if not np.isfinite(curva).all():
        return None, 'Faltan puntos visibles'
    nivel = curva[fondo:].max()
    if nivel - curva[fondo] < cambio_minimo:
        return None, 'El cambio desde el fondo es insuficiente'
    for i in range(fondo + 1, len(curva)):
        ultimo = np.searchsorted(tiempos, tiempos[i] + DURACION_S - 1e-8)
        if ultimo < len(curva) and np.all(curva[i:ultimo + 1] >= nivel - banda):
            return i, ''
    return None, 'No se observa una meseta sostenida'


def estimar_eventos(datos, ancla, cadencia):
    paso_cuadros = 60 // cadencia
    fps = float(datos['fps'])
    paso = paso_cuadros / fps
    primero = ancla - ceil(demo.LLEGADA_PREVIA_S / paso) * paso_cuadros
    ultimo = ancla + ceil(demo.LLEGADA_SEGUIMIENTO_S / paso) * paso_cuadros
    cuadros = datos['cuadros']
    indices = np.flatnonzero((cuadros >= primero) & (cuadros <= ultimo)
                             & ((cuadros - ancla) % paso_cuadros == 0))
    tiempos = datos['tiempos'][indices]
    poses = datos['poses'][indices]
    indice_suelta = int(np.flatnonzero(cuadros[indices] == ancla)[0])
    cadera, rodilla, tobillo = np.moveaxis(poses[:, demo.PUNTOS[MANO][1:]], 1, 0)
    with np.errstate(invalid='ignore', divide='ignore'):
        angulo = demo.smooth(demo.angle(cadera - rodilla, tobillo - rodilla), 3)
        pc = demo.pc
        tobillos = demo.middle(poses, pc.LEFT_ANKLE, pc.RIGHT_ANKLE)
        pelvis = demo.middle(poses, pc.LEFT_HIP, pc.RIGHT_HIP)
        talla = np.linalg.norm(poses[:, pc.NOSE] - tobillos, axis=1)
        escala = np.median(talla[np.isfinite(talla)])
        # La altura se mide en la imagen de cámara fija, incluso si suben los tobillos.
        altura = demo.smooth(-100 * pelvis[:, 1] / escala, 3)

    pico, motivo = demo.cuadro_rodilla_extendida(tiempos, poses, indice_suelta, MANO, paso)
    disponibles = {'pico': (pico, motivo)}
    for banda in (3, 6):
        disponibles[f'meseta_{banda}'] = ingreso_sostenido(
            angulo, tiempos, int(np.argmin(angulo[:indice_suelta + 1])), banda,
            demo.MIN_APERTURA_RODILLA,
        )
    disponibles['pelvis'] = ingreso_sostenido(
        altura, tiempos, int(np.argmin(altura[:indice_suelta + 1])), 1.5, 4.0,
    )
    eventos = {clave: (int(indices[i]) if i is not None else None, razon)
               for clave, (i, razon) in disponibles.items()}
    return eventos, (tiempos, angulo, altura)


def aviso(delta, margen=MARGEN):
    if delta is None:
        return SIN
    if abs(delta) <= margen + 1e-8:
        return NORMAL
    return TEMPRANA if delta > 0 else TARDIA


def evaluar(marca, datos):
    tiempos = datos['tiempos']
    primero = int(datos['cuadros'][0])
    desde = int(marca['ultimo_contacto_desde'])
    hasta = int(marca['ultimo_contacto_hasta'])
    escenarios = [(cuadro, 'visual y perturbaciones') for cuadro in range(desde - 2, hasta + 3)]
    if marca['tiro'] in MARCAS_ANTERIORES:
        escenarios.append((MARCAS_ANTERIORES[marca['tiro']], 'registro aproximado'))
    for cadencia in (30, 60):
        fijo, _ = estimar_eventos(datos, desde, cadencia)
        for cuadro, escenario in escenarios:
            movido, _ = estimar_eventos(datos, cuadro, cadencia)
            for grilla, eventos in (('anclada a la marca', movido), ('fija', fijo)):
                for metodo, (i, razon) in eventos.items():
                    delta = float(1000 * (tiempos[i] - tiempos[cuadro - primero])) if i is not None else None
                    yield {
                        'tiro': marca['tiro'], 'tirador': marca['tirador'], 'uso': marca['uso'],
                        'gesto_visual': marca['gesto_observado'], 'pose_fps': cadencia,
                        'rejilla': grilla, 'suelta_visual_desde': desde, 'suelta_visual_hasta': hasta,
                        'cuadro_suelta': cuadro, 'cambio_cuadros': cuadro - desde,
                        'escenario': escenario, 'metodo': metodo,
                        'cuadro_evento': int(datos['cuadros'][i]) if i is not None else None,
                        'evento_menos_suelta_ms': round(delta, 4) if delta is not None else None,
                        'aviso_75_ms': aviso(delta, 75), 'aviso_100_ms': aviso(delta),
                        'aviso_125_ms': aviso(delta, 125), 'aviso_150_ms': aviso(delta, 150),
                        'motivo_abstencion': razon,
                    }


def resumir(filas):
    cuentas = {}
    for fila in filas:
        if fila['cambio_cuadros'] != 0 or fila['rejilla'] != 'anclada a la marca':
            continue
        esperado = VERDAD.get(fila['gesto_visual'])
        if esperado is None:
            continue
        for margen in (75, 100, 125, 150):
            previsto = fila[f'aviso_{margen}_ms']
            clave = tuple(fila[c] for c in ('tirador', 'uso', 'gesto_visual', 'pose_fps', 'metodo')) + (margen,)
            if previsto == SIN:
                resultado = 'abstenciones'
            elif previsto == esperado:
                resultado = 'aciertos'
            elif previsto == NORMAL:
                resultado = 'omisiones'
            else:
                resultado = 'falsos_avisos' if esperado == NORMAL else 'sentido_opuesto'
            cuentas.setdefault(clave, Counter())[resultado] += 1
    nombres = ('tirador', 'uso', 'gesto_visual', 'pose_fps', 'metodo', 'margen_ms')
    categorias = ('aciertos', 'falsos_avisos', 'omisiones', 'abstenciones', 'sentido_opuesto')
    return [dict(zip(nombres, clave)) | {'total': sum(cuenta.values())}
            | {cat: cuenta[cat] for cat in categorias} for clave, cuenta in sorted(cuentas.items())]


def graficar(casos, destino):
    plt.rcParams.update({'svg.fonttype': 'none', 'font.size': 10, 'axes.spines.top': False,
                         'axes.spines.right': False})
    fig, ejes = plt.subplots(len(casos), 2, figsize=(11, 2.37 * len(casos) + 0.8), sharex=True)
    ejes[0, 0].set_title('Ángulo de rodilla de tiro (°)')
    ejes[0, 1].set_title('Altura relativa de pelvis (% talla en imagen)')
    for (marca, datos), (izq, der) in zip(casos, ejes):
        ancla = int(marca['ultimo_contacto_desde'])
        tiempos = datos['tiempos']
        base = tiempos[ancla - datos['cuadros'][0]]

        def ms(t):
            return (t - base) * 1000

        izq.set_ylabel(marca['tiro'], fontweight='bold', labelpad=11)
        for eje in (izq, der):
            eje.set_xlim(-415, 361)
            eje.axvspan(-MARGEN, MARGEN, color='#edefef', zorder=0)
            eje.axvline(0, color='#1c242b', lw=1.2, zorder=2)
            eje.grid(axis='y', alpha=.22)
        for eje, columna in ((izq, 'fin_extension_rodilla'), (der, 'fin_subida_pelvis')):
            desde, hasta = (int(marca[f'{columna}_{limite}']) for limite in ('desde', 'hasta'))
            eje.axvspan(ms(tiempos[desde - datos['cuadros'][0]]),
                       ms(tiempos[hasta - datos['cuadros'][0]]), color='#eabf61', alpha=.42, zorder=1)
        for cadencia, estilo in ((60, ':'), (30, '-')):
            eventos, (t, rodilla, pelvis) = estimar_eventos(datos, ancla, cadencia)
            visibles = (ms(t) >= -425) & (ms(t) <= 380)
            izq.plot(ms(t[visibles]), rodilla[visibles], estilo, color='#444', lw=1.45)
            der.plot(ms(t[visibles]), (pelvis - np.nanmin(pelvis))[visibles], estilo, color='#444', lw=1.45)
            for metodo, (i, _) in eventos.items():
                if i is not None:
                    eje = der if metodo == 'pelvis' else izq
                    eje.axvline(ms(tiempos[i]), ymin=.15 if cadencia == 30 else .02,
                                ymax=.98 if cadencia == 30 else .15,
                                color=COLORES[metodo], linestyle=estilo, lw=1.25)
    for eje in ejes[-1]:
        eje.set_xlabel('Tiempo desde el último contacto visual (ms)')
    leyenda = [Line2D([], [], color=COLORES[m], label=ETIQUETAS[m]) for m in METODOS]
    leyenda.extend(Line2D([], [], color='#444', linestyle=estilo, label=f'{fps} fps')
                   for fps, estilo in ((30, '-'), (60, ':')))
    leyenda.extend((Line2D([], [], color='#1c242b', label='Suelta visual'),
                    Patch(facecolor='#eabf61', alpha=.42, label='Intervalo visual del evento'),
                    Patch(facecolor='#edefef', label='Margen del aviso (±100 ms)')))
    fig.legend(handles=leyenda, loc='lower center', ncol=3, bbox_to_anchor=(.5, .01), frameon=False)
    fig.tight_layout(rect=(0, .055, 1, 1))
    for extension in ('svg', 'png'):
        fig.savefig(destino.with_suffix('.' + extension), dpi=145)
    plt.close(fig)


def escribir_csv(ruta, filas):
    with ruta.open('w', encoding='utf-8', newline='') as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('marcas', type=Path)
    parser.add_argument('poses', type=Path)
    parser.add_argument('salida', type=Path)
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    with args.marcas.open(encoding='utf-8', newline='') as archivo:
        marcas = list(csv.DictReader(archivo))

    casos = {}
    for marca in marcas:
        tiro = marca['tiro']
        with np.load(args.poses / f'{tiro}.npz') as archivo:
            casos[tiro] = (marca, dict(archivo))
    filas = [fila for marca, datos in casos.values() for fila in evaluar(marca, datos)]
    escribir_csv(args.salida / 'sensibilidad.csv', filas)
    escribir_csv(args.salida / 'resumen.csv', resumir(filas))
    graficar([casos[tiro] for tiro in ('T6-05', 'T6-01', 'T6-03', 'T6-04', 'T6-02')],
             args.salida / 'curvas-llegada')


if __name__ == '__main__':
    main()
