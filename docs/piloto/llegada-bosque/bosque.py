"""Compara la regla de llegada con un bosque poco profundo dejando un tirador afuera.

Usa los desfases ya medidos (evento menos suelta, en ms) de las pruebas de llegada con
suelta visual. No vuelve a correr pose.
"""
import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier


METODOS = ('pico', 'meseta_6', 'pelvis')
MARGEN_MS = 100.0
ESCENARIO = 'visual y perturbaciones'
ANCLADA = 'anclada a la marca'
CLASES = {
    'Habitual': 'habitual',
    'Temprana confirmada': 'temprana',
    'Tard' + chr(0xED) + 'a confirmada': 'tardia',
}
ENTRENABLES = ('temprana', 'habitual')
CONTEOS = ('total', 'aciertos', 'falsos_avisos', 'omisiones', 'sentido_opuesto', 'abstenciones')

CARPETA = Path(__file__).resolve().parent
PILOTO = CARPETA.parent


def leer_csv(ruta):
    with Path(ruta).open(encoding='utf-8-sig', newline='') as archivo:
        return list(csv.DictReader(archivo))


def escribir_csv(ruta, filas):
    with Path(ruta).open('w', encoding='utf-8', newline='') as archivo:
        tabla = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator='\n')
        tabla.writeheader()
        tabla.writerows(filas)


def clase_visual(gesto):
    return CLASES.get(gesto)


def aviso_regla(desfase_ms, margen=MARGEN_MS):
    if desfase_ms is None or math.isnan(desfase_ms):
        return None
    if desfase_ms > margen:
        return 'temprana'
    if desfase_ms < -margen:
        return 'tardia'
    return 'en rango'


def _numero(texto):
    return float(texto) if texto not in (None, '') else math.nan


def cargar_tiros(simple_csv, reserva_csv, cambio=0, rejilla=ANCLADA):
    """Un dict por (tiro, fps) con los desfases de METODOS; el primer archivo gana."""
    tiros = {}
    for ruta in (simple_csv, reserva_csv):
        propios = {}
        for fila in leer_csv(ruta):
            if (fila['escenario'] != ESCENARIO or fila['rejilla'] != rejilla
                    or int(fila['cambio_cuadros']) != cambio or fila['metodo'] not in METODOS):
                continue
            clave = fila['tiro'], int(fila['pose_fps'])
            if clave in tiros:
                continue
            tiro = propios.setdefault(clave, {
                'tiro': fila['tiro'], 'tirador': fila['tirador'],
                'gesto_visual': fila['gesto_visual'], 'uso': fila['uso'], 'fps': clave[1],
                'clase': clase_visual(fila['gesto_visual']),
                **dict.fromkeys(METODOS, math.nan),
            })
            tiro[fila['metodo']] = _numero(fila['evento_menos_suelta_ms'])
        tiros.update(propios)
    return list(tiros.values())


def desplazar(tiro, cuadros, fps_origen=60.0):
    """Mueve la suelta `cuadros` del original con la rejilla fija: el evento no cambia."""
    movido = dict(tiro)
    for metodo in METODOS:
        movido[metodo] = tiro[metodo] - cuadros * 1000 / fps_origen
    return movido


def _completos(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, bool)
    validos = ~np.isnan(x) if x.ndim == 1 else ~np.isnan(x).any(axis=1)
    return x[validos], y[validos]


def ajustar_umbral(x, y):
    """Umbral de una medida (temprana si x > umbral) con mejor exactitud balanceada."""
    x, y = _completos(x, y)
    if y.all() or not y.any():
        raise ValueError('El umbral necesita tiros tempranos y habituales')
    valores = np.unique(x)
    candidatos = np.concatenate([[valores[0] - 1], (valores[:-1] + valores[1:]) / 2, [valores[-1] + 1]])
    mejor, umbral = -1.0, None
    for candidato in candidatos:
        prediccion = x > candidato
        exactitud = (prediccion[y].mean() + (~prediccion[~y]).mean()) / 2
        if exactitud >= mejor:
            mejor, umbral = exactitud, float(candidato)
    return umbral


class Bosque:
    """Random Forest binario (temprana o en rango) con arboles poco profundos."""

    def __init__(self, profundidad=2, arboles=200, semilla=0):
        self.modelo = RandomForestClassifier(
            n_estimators=arboles, max_depth=profundidad, class_weight='balanced',
            random_state=semilla,
        )

    def ajustar(self, X, y):
        X, y = _completos(X, y)
        self.modelo.fit(X, y)
        return self

    def predecir(self, X):
        X = np.asarray(X, float)
        avisos = [None] * len(X)
        validos = np.flatnonzero(~np.isnan(X).any(axis=1))
        if validos.size:
            temprana = self.modelo.predict(X[validos])
            for indice, es_temprana in zip(validos, temprana):
                avisos[indice] = 'temprana' if es_temprana else 'en rango'
        return avisos

    def importancias(self):
        return dict(zip(METODOS, self.modelo.feature_importances_))


def matriz(tiros):
    return np.array([[t[m] for m in METODOS] for t in tiros], float)


def etiquetas(tiros):
    return np.array([t['clase'] == 'temprana' for t in tiros])


def predictores_por_tirador(tiros, fabricar):
    """Ajusta un predictor por tirador reservado, sin ver ninguno de sus tiros."""
    predictores = {}
    for tirador in sorted({t['tirador'] for t in tiros}):
        entrenamiento = [t for t in tiros if t['tirador'] != tirador and t['clase'] in ENTRENABLES]
        clases = {t['clase'] for t in entrenamiento}
        if clases != set(ENTRENABLES):
            raise ValueError(f'Sin las dos clases para entrenar al reservar a {tirador}')
        predictores[tirador] = fabricar(entrenamiento)
    return predictores


def validar_por_tirador(tiros, fabricar):
    return aplicar_predictores(tiros, predictores_por_tirador(tiros, fabricar))


def aplicar_predictores(tiros, predictores):
    return [
        dict(tiro, aviso=predictores[tirador](tiro), tirador_reservado=tirador)
        for tirador in predictores
        for tiro in tiros if tiro['tirador'] == tirador
    ]


def resultado(clase, aviso):
    if aviso is None:
        return 'abstenciones'
    if clase == 'habitual':
        return 'aciertos' if aviso == 'en rango' else 'falsos_avisos'
    if aviso == clase:
        return 'aciertos'
    return 'omisiones' if aviso == 'en rango' else 'sentido_opuesto'


def contar(resultados):
    conteos = {}
    for fila in resultados:
        if fila['clase'] is None:
            continue
        cuenta = conteos.setdefault((fila['tirador'], fila['clase']), dict.fromkeys(CONTEOS, 0))
        cuenta['total'] += 1
        cuenta[resultado(fila['clase'], fila['aviso'])] += 1
    return conteos


# Modelos comparados. Cada fabrica recibe los tiros de entrenamiento y devuelve un predictor.

def fabrica_regla(metodo):
    return lambda entrenamiento: (lambda tiro: aviso_regla(tiro[metodo]))


def fabrica_umbral(metodo):
    def fabricar(entrenamiento):
        umbral = ajustar_umbral([t[metodo] for t in entrenamiento], etiquetas(entrenamiento))

        def predecir(tiro):
            if math.isnan(tiro[metodo]):
                return None
            return 'temprana' if tiro[metodo] > umbral else 'en rango'
        predecir.umbral = umbral
        return predecir
    return fabricar


def fabrica_bosque(profundidad, semilla):
    def fabricar(entrenamiento):
        bosque = Bosque(profundidad, semilla=semilla).ajustar(matriz(entrenamiento), etiquetas(entrenamiento))

        def predecir(tiro):
            return bosque.predecir(matriz([tiro]))[0]
        predecir.bosque = bosque
        return predecir
    return fabricar


SEMILLAS = range(20)
PROFUNDIDADES = (2, 3)


def modelos(semilla=0):
    fabricas = {f'regla {m}': fabrica_regla(m) for m in METODOS}
    fabricas |= {f'umbral {m}': fabrica_umbral(m) for m in METODOS}
    fabricas |= {f'bosque {p}': fabrica_bosque(p, semilla) for p in PROFUNDIDADES}
    return fabricas


def abreviar(aviso):
    return {'temprana': 'E', 'tardia': 'T', 'en rango': 'R', None: '-'}[aviso]


def experimento(tiros_por_fps, perturbados):
    """Valida cada modelo por tirador y mide la sensibilidad a mover la suelta."""
    por_tiro, resumen, sensibilidad, detalle = [], [], [], {}
    for fps, tiros in tiros_por_fps.items():
        semillas = {}
        for semilla in SEMILLAS:
            for p in PROFUNDIDADES:
                for fila in validar_por_tirador(tiros, fabrica_bosque(p, semilla)):
                    semillas.setdefault((p, fila['tiro']), []).append(fila['aviso'])
        for nombre, fabricar in modelos().items():
            predictores = predictores_por_tirador(tiros, fabricar)
            filas = aplicar_predictores(tiros, predictores)
            detalle[fps, nombre] = predictores
            for fila in filas:
                extra = {}
                if nombre.startswith('bosque'):
                    votos = semillas[int(nombre.split()[1]), fila['tiro']]
                    extra['semillas_temprana'] = sum(v == 'temprana' for v in votos)
                por_tiro.append({
                    'fps': fps, 'modelo': nombre, 'tiro': fila['tiro'], 'tirador': fila['tirador'],
                    'uso': fila['uso'], 'gesto_visual': fila['gesto_visual'],
                    **{m: round(fila[m], 1) for m in METODOS},
                    'aviso': fila['aviso'] or 'abstencion',
                    'resultado': resultado(fila['clase'], fila['aviso']) if fila['clase'] else '',
                    'semillas_temprana_de_20': extra.get('semillas_temprana', ''),
                })
            for (tirador, clase), cuenta in sorted(contar(filas).items()):
                resumen.append({'fps': fps, 'modelo': nombre, 'tirador': tirador, 'clase': clase, **cuenta})
            avisos = {f['tiro']: f['aviso'] for f in filas}
            for (fuente, rejilla, cambio), lista in perturbados.items():
                movidos = [t for t in lista if t['fps'] == fps]
                cambian = [t['tiro'] for t in movidos
                           if predictores[t['tirador']](t) != avisos[t['tiro']]]
                clases = {t['tiro']: t['clase'] for t in movidos}
                confirmados = [tiro for tiro in cambian if clases[tiro]]
                sensibilidad.append({
                    'fps': fps, 'modelo': nombre, 'fuente': fuente, 'rejilla': rejilla,
                    'cambio_cuadros': cambio, 'tiros': len(movidos), 'cambian': len(cambian),
                    'cambian_confirmados': len(confirmados), 'tiros_que_cambian': ' '.join(cambian),
                })
    return por_tiro, resumen, sensibilidad, detalle


def perturbaciones(simple_csv, base):
    """P3 con los desfases medidos; P1 y P2 con la suelta movida sobre la rejilla fija."""
    medidos = {t['tiro'] for t in cargar_tiros(simple_csv, simple_csv)}
    salida = {}
    for cambio in (-2, -1, 1, 2):
        for rejilla in (ANCLADA, 'fija'):
            salida['medido', rejilla, cambio] = cargar_tiros(simple_csv, simple_csv, cambio, rejilla)
        salida['aproximado', 'fija', cambio] = [
            desplazar(t, cambio) for tiros in base.values() for t in tiros if t['tiro'] not in medidos
        ]
    return salida


def error_aproximacion(simple_csv):
    """Distancia entre desplazar la marca y los desfases medidos con rejilla fija (P3)."""
    base = {(t['tiro'], t['fps']): t for t in cargar_tiros(simple_csv, simple_csv)}
    errores = []
    for cambio in (-2, -1, 1, 2):
        for t in cargar_tiros(simple_csv, simple_csv, cambio, 'fija'):
            movido = desplazar(base[t['tiro'], t['fps']], cambio)
            errores += [abs(movido[m] - t[m]) for m in METODOS if not math.isnan(t[m] + movido[m])]
    errores = np.array(errores)
    return {'comparaciones': errores.size, 'iguales_1ms': int((errores <= 1).sum()),
            'mediana_ms': float(np.median(errores)), 'p90_ms': float(np.percentile(errores, 90)),
            'maximo_ms': float(errores.max())}


def aplicar_spl(tiros_por_fps, spl_csv):
    """Avisos en SPL de los modelos ajustados con todos los tiros propios confirmados."""
    columnas = {'pico': 'pico_ms', 'meseta_6': 'meseta_ms', 'pelvis': 'pelvis_ms'}
    spl = [f for f in leer_csv(spl_csv) if f['fuente'] == 'SPL' and f['vista'] == 'perfil']
    filas = []
    for fps, tiros in tiros_por_fps.items():
        entrenamiento = [t for t in tiros if t['clase'] in ENTRENABLES]
        lista = [dict({m: _numero(f[c]) for m, c in columnas.items()}, sesion=f['sesion'], tirador=f['tirador'])
                 for f in spl if int(f['fps_analisis']) == fps]
        for nombre, fabricar in modelos().items():
            predecir = fabricar(entrenamiento)
            grupos = defaultdict(Counter)
            for t in lista:
                grupos[t['sesion'], t['tirador']][abreviar(predecir(t))] += 1
            for (sesion, tirador), cuenta in sorted(grupos.items()):
                filas.append({'fps': fps, 'modelo': nombre, 'sesion': sesion, 'tirador': tirador,
                              'tiros': sum(cuenta.values()), 'en_rango': cuenta['R'],
                              'temprana': cuenta['E'], 'tardia': cuenta['T'], 'abstenciones': cuenta['-']})
    return filas


def graficar(tiros_por_fps, destino):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    colores = {'habitual': '#2b7bba', 'temprana': '#d9480f', 'tardia': '#7b2cbf', None: '#b0b0b0'}
    marcas = {'P1': 's', 'P2': 'o', 'P3': '^'}
    nombres = {'habitual': 'Habitual', 'temprana': 'Temprana', 'tardia': 'Tardia', None: 'Dudoso o exploratorio'}
    figura, ejes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for eje, (fps, tiros) in zip(ejes, sorted(tiros_por_fps.items())):
        eje.axvspan(100, 400, color='#f4e2d8', zorder=0)
        eje.axhspan(100, 300, color='#f4e2d8', zorder=0, alpha=.5)
        # Habituales mas grandes y debajo: si una temprana tiene los mismos valores, se ve el anillo.
        orden = {None: 0, 'habitual': 1, 'temprana': 2, 'tardia': 2}
        for tiro in sorted(tiros, key=lambda t: orden[t['clase']]):
            if math.isnan(tiro['pico'] + tiro['pelvis']):
                continue
            borde = 'black' if tiro['clase'] else 'none'
            eje.scatter(tiro['pico'], tiro['pelvis'], c=colores[tiro['clase']], marker=marcas[tiro['tirador']],
                        s=130 if tiro['clase'] == 'habitual' else 50, edgecolors=borde, linewidths=.6,
                        zorder=2 + orden[tiro['clase']])
            if tiro['tirador'] == 'P2' and tiro['clase']:
                arriba = tiro['clase'] == 'temprana'
                eje.annotate(tiro['tiro'], (tiro['pico'], tiro['pelvis']), textcoords='offset points',
                             xytext=(6, 5 if arriba else -11), fontsize=7)
        eje.axvline(100, color='#555', lw=.8, ls='--')
        eje.axhline(100, color='#555', lw=.8, ls=':')
        eje.set_title(f'{fps} fps')
        eje.set_xlabel('Pico de rodilla menos suelta (ms)')
        eje.set_xlim(-60, 400)
        eje.grid(alpha=.25)
    ejes[0].set_ylabel('Fin de subida de pelvis menos suelta (ms)')
    leyenda = [plt.Line2D([], [], ls='', marker='o', color=c, label=nombres[k]) for k, c in colores.items()]
    leyenda += [plt.Line2D([], [], ls='', marker=m, color='#444', mfc='none', label=k) for k, m in marcas.items()]
    figura.legend(handles=leyenda, loc='lower center', ncol=7, frameon=False, fontsize=8)
    figura.tight_layout(rect=(0, .07, 1, 1))
    figura.savefig(destino)
    plt.close(figura)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--simple', type=Path, default=PILOTO / 'llegada-regla-simple/sensibilidad.csv')
    parser.add_argument('--reserva', type=Path, default=PILOTO / 'llegada-pelvis-reserva/por-tiro.csv')
    parser.add_argument('--spl', type=Path, default=PILOTO / 'consistencia-tirador/por-tiro.csv')
    parser.add_argument('--salida', type=Path, default=CARPETA)
    args = parser.parse_args()

    tiros = cargar_tiros(args.simple, args.reserva)
    tiros_por_fps = {fps: [t for t in tiros if t['fps'] == fps] for fps in sorted({t['fps'] for t in tiros})}
    por_tiro, resumen, sensibilidad, detalle = experimento(tiros_por_fps, perturbaciones(args.simple, tiros_por_fps))
    escribir_csv(args.salida / 'por-tiro.csv', por_tiro)
    escribir_csv(args.salida / 'resumen.csv', resumen)
    escribir_csv(args.salida / 'sensibilidad.csv', sensibilidad)
    escribir_csv(args.salida / 'spl.csv', aplicar_spl(tiros_por_fps, args.spl))
    graficar(tiros_por_fps, args.salida / 'desfases.svg')

    print('Aproximacion de la suelta movida en P3:', error_aproximacion(args.simple))
    for (fps, nombre), predictores in detalle.items():
        for tirador, predecir in predictores.items():
            if hasattr(predecir, 'umbral'):
                print(f'{fps} fps {nombre} sin {tirador}: umbral {predecir.umbral:.1f} ms')
            if hasattr(predecir, 'bosque'):
                pesos = ', '.join(f'{m} {v:.2f}' for m, v in predecir.bosque.importancias().items())
                print(f'{fps} fps {nombre} sin {tirador}: importancias {pesos}')


if __name__ == '__main__':
    main()
