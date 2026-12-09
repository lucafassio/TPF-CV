"""Compara regla de pelvis, Random Forest, mini red y regresion lineal con variables de forma.

Lee las trayectorias que arma `../llegada-temporal/extraer.py` y los eventos de las reglas medidos
sobre la misma pose. Suma variables con nombre de forma, velocidad y encadenamiento del movimiento,
valida dejando un tirador afuera y repite todo con las entradas barajadas dentro de cada tirador
para ver si el ganador supera al azar de elegir entre muchas combinaciones.
"""
import argparse
import copy
import itertools
import math
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch
from torch import nn

CARPETA = Path(__file__).resolve().parent
PILOTO = CARPETA.parent
REPO = PILOTO.parents[1]
sys.path[:0] = [str(PILOTO / 'llegada-temporal'), str(PILOTO / 'llegada-bosque')]

import temporal  # noqa: E402

GRUPOS = {
    'tiempos': ('pico_ms', 'meseta_ms', 'pelvis_ms'),
    'forma': ('fondo_rodilla', 'meseta_rodilla', 'amplitud_extension'),
    'velocidad': ('velocidad_maxima', 'momento_velocidad_ms', 'duracion_extension_ms'),
    'encadenamiento': ('rodilla_pelvis_ms', 'piernas_muneca_ms'),
}
VARIABLES = tuple(v for grupo in GRUPOS.values() for v in grupo)
RELATIVAS_SUELTA = ('pico_ms', 'meseta_ms', 'pelvis_ms', 'momento_velocidad_ms')
UMBRAL_EXTENSION = 0.9
UMBRAL_MUNECA = 0.1
SEMILLAS = temporal.SEMILLAS
CASI_TODAS = 0.95
MARGEN_MS = temporal.MARGEN_MS
CAMBIOS = temporal.CAMBIOS
ENTRENABLES = temporal.ENTRENABLES
# Desempate final: a igual resultado y variables, gana el modelo mas simple.
COMPLEJIDAD = {'regla': 0, 'lineal': 1, 'bosque': 2, 'red': 3}
TARDIA = 'T6-02'

torch.set_num_threads(1)


def combinaciones(grupos=tuple(GRUPOS)):
    grupos = tuple(grupos)
    return [c for r in range(1, len(grupos) + 1) for c in itertools.combinations(grupos, r)]


# Variables de cada tiro.

def _cruce(rel, valores, desde, nivel):
    """Primer instante desde `desde` en que `valores` alcanza `nivel`, interpolado."""
    for i in range(desde, len(valores)):
        if valores[i] >= nivel:
            if i == desde or valores[i] == nivel:
                return float(rel[i])
            a, b = valores[i - 1], valores[i]
            return float(rel[i - 1] + (nivel - a) / (b - a) * (rel[i] - rel[i - 1]))
    return math.nan


def variables_curva(X, rel=None):
    """Forma y velocidad de la rodilla y comienzo de subida de la muneca en una curva (3, T)."""
    rel = temporal.rejilla() if rel is None else np.asarray(rel, float)
    X = np.asarray(X, float)
    rodilla, muneca = X[0], X[2]
    tol = 1e-9
    previo = (rel >= -1 - tol) & (rel <= tol)
    ventana = (rel >= -1 - tol) & (rel <= 0.5 + tol)
    salida = dict.fromkeys(('fondo_rodilla', 'meseta_rodilla', 'amplitud_extension', 'fin_rodilla_ms',
                            'duracion_extension_ms', 'velocidad_maxima', 'momento_velocidad_ms',
                            'inicio_muneca_ms'), math.nan)

    if not np.isnan(rodilla[ventana]).any() and previo.any():
        candidatos = np.flatnonzero(previo)
        i_fondo = int(candidatos[np.argmin(rodilla[candidatos])])
        t_fondo = rel[i_fondo]
        despues = np.flatnonzero(ventana & (np.arange(len(rel)) >= i_fondo))
        fondo = float(rodilla[i_fondo])
        meseta = float(rodilla[despues].max())
        amplitud = meseta - fondo
        salida.update(fondo_rodilla=fondo, meseta_rodilla=meseta, amplitud_extension=amplitud)
        if amplitud > 0:
            fin = 1000 * _cruce(rel, rodilla, i_fondo, fondo + UMBRAL_EXTENSION * amplitud)
            pendientes = np.diff(rodilla[i_fondo:]) / np.diff(rel[i_fondo:])
            mayor = int(np.argmax(pendientes))
            salida.update(
                fin_rodilla_ms=fin, duracion_extension_ms=fin - 1000 * t_fondo,
                velocidad_maxima=float(pendientes[mayor]),
                momento_velocidad_ms=float(1000 * (rel[i_fondo + mayor] + rel[i_fondo + mayor + 1]) / 2),
            )

    if not np.isnan(muneca[previo]).any() and previo.any():
        candidatos = np.flatnonzero(previo)
        i_min = int(candidatos[np.argmin(muneca[candidatos])])
        cero = int(np.argmin(np.abs(rel)))
        subida = float(muneca[cero] - muneca[i_min])
        if subida > 0:
            salida['inicio_muneca_ms'] = 1000 * _cruce(rel, muneca, i_min, muneca[i_min] + UMBRAL_MUNECA * subida)
    return salida


def _a_float(valor):
    return math.nan if valor is None else float(valor)


def variables(curva, reglas):
    pelvis = _a_float(reglas['pelvis'])
    fin = curva['fin_rodilla_ms']
    return {
        'pico_ms': _a_float(reglas['pico']), 'meseta_ms': _a_float(reglas['meseta_6']), 'pelvis_ms': pelvis,
        **{v: float(curva[v]) for v in GRUPOS['forma'] + GRUPOS['velocidad']},
        'rodilla_pelvis_ms': pelvis - fin,
        # max() con NaN depende del orden de los argumentos: se propaga a mano.
        'piernas_muneca_ms': (math.nan if math.isnan(fin) or math.isnan(pelvis)
                              else curva['inicio_muneca_ms'] - max(fin, pelvis)),
    }


# Reglas con umbral.

def _exactitud(prediccion, y):
    return (prediccion[y].mean() + (~prediccion[~y]).mean()) / 2


def ajustar_umbral_sentido(x, y, pelvis=None):
    """Umbral y sentido sobre una variable con la mejor exactitud balanceada.

    Sin `pelvis`, la variable se ajusta sola. Con `pelvis` (desfase de la regla en cada tiro) se
    ajusta la regla combinada: aviso si la pelvis o la variable lo marcan, con las abstenciones de
    la pelvis como error. Entre empates gana el umbral que marca menos tiros, asi una variable que
    no ayuda deja la regla de pelvis como estaba.
    """
    x = np.asarray(x, float)
    y = np.asarray(y, bool)
    if pelvis is None:
        validos = np.isfinite(x)
        x, y = x[validos], y[validos]
    if y.all() or not y.any():
        raise ValueError('El umbral necesita tiros tempranos y habituales')
    valores = np.unique(x[np.isfinite(x)])
    if not len(valores):
        return 0.0, 'mayor'
    candidatos = np.concatenate([[valores[0] - 1], (valores[:-1] + valores[1:]) / 2, [valores[-1] + 1]])
    clases = ['temprana' if v else 'habitual' for v in y]
    mejor = ((-1.0,), None, None)
    for sentido in ('mayor', 'menor'):
        for umbral in candidatos:
            prediccion = x > umbral if sentido == 'mayor' else x < umbral
            if pelvis is None:
                puntaje = (_exactitud(prediccion, y),)
            else:
                avisos = [aviso_pelvis_mas(p, v, umbral, sentido) for p, v in zip(pelvis, x)]
                puntaje = (exactitud_balanceada(clases, avisos), -int(prediccion.sum()))
            if puntaje > tuple(m + 1e-12 for m in mejor[0]):
                mejor = (puntaje, float(umbral), sentido)
    return mejor[1], mejor[2]


def aviso_pelvis_mas(pelvis_ms, valor, umbral, sentido, margen=MARGEN_MS):
    aviso = temporal.aviso_desfase(pelvis_ms, margen)
    if aviso != 'en rango':
        return aviso
    if valor is not None and math.isfinite(valor):
        if (valor > umbral) if sentido == 'mayor' else (valor < umbral):
            return 'temprana'
    return 'en rango'


def exactitud_balanceada(clases, avisos):
    aciertos = {'temprana': [], 'habitual': []}
    for clase, aviso in zip(clases, avisos):
        if clase in aciertos:
            aciertos[clase].append(aviso == ('temprana' if clase == 'temprana' else 'en rango'))
    if not all(aciertos.values()):
        return None
    return float((np.mean(aciertos['temprana']) + np.mean(aciertos['habitual'])) / 2)


# Mini red de evento con variables.

class RedEventoVariables(nn.Module):
    """Las convoluciones de la red temporal y las variables sumadas antes de la salida lineal."""

    def __init__(self, canales, largo, n_variables, filtros=8, ancho=5):
        super().__init__()
        self.convoluciones = nn.Sequential(
            nn.Conv1d(canales, filtros, ancho, padding=ancho // 2), nn.ReLU(),
            nn.Conv1d(filtros, filtros, ancho, padding=ancho // 2), nn.ReLU(),
        )
        self.abandono = nn.Dropout(0.2)
        self.salida = nn.Linear(filtros * largo + n_variables, 1)

    def forward(self, x, v):
        h = torch.cat([self.convoluciones(x).flatten(1), v], dim=1)
        return self.salida(self.abandono(h)).squeeze(-1)


def entrenar_evento(X, V, y, semilla=0, epocas=300, desplazamiento=2, relativos=(), variables_tiempo=()):
    """Ajusta la red sobre curva y variables y devuelve `predecir(X, V)` en ms."""
    X = np.asarray(X, float)
    V = np.asarray(V, float)
    y = np.asarray(y, float)
    if X.ndim != 3 or not len(X):
        raise ValueError('Se necesitan series de forma (N, C, T)')
    if V.ndim != 2:
        raise ValueError('Las variables tienen que tener forma (N, k)')
    if not (len(X) == len(V) == len(y)):
        raise ValueError('X, V e y tienen largos distintos')
    if np.isnan(X).any() or np.isnan(V).any():
        raise ValueError('Hay valores faltantes en la curva o en las variables')
    if not np.isfinite(y).all():
        raise ValueError('El objetivo tiene valores faltantes')

    media, desvio = temporal._estadistica(X)
    media_v = V.mean(axis=0) if V.shape[1] else np.zeros(0)
    desvio_v = V.std(axis=0) if V.shape[1] else np.ones(0)
    desvio_v = np.where(desvio_v > 0, desvio_v, 1.0)
    relativos, variables_tiempo = list(relativos), list(variables_tiempo)
    centro = int(np.argmin(np.abs(temporal.rejilla(hz=temporal.HZ))))
    centro_y, escala_y = float(y.mean()), float(y.std()) or 1.0
    torch.manual_seed(semilla)
    azar = np.random.default_rng(semilla)
    red = RedEventoVariables(X.shape[1], X.shape[2], V.shape[1])
    optimizador = torch.optim.Adam(red.parameters(), lr=0.01, weight_decay=1e-3)
    perdida = nn.SmoothL1Loss()

    red.train()
    for _ in range(epocas):
        corrimientos = azar.integers(-desplazamiento, desplazamiento + 1, len(X))
        corrida = temporal._correr(X, corrimientos)
        if relativos:
            corrida[:, relativos] -= corrida[:, relativos, centro:centro + 1]
        movidas = V.copy()
        if variables_tiempo:
            movidas[:, variables_tiempo] -= corrimientos[:, None] * 1000 / temporal.HZ
        entrada = (corrida - media) / desvio + azar.normal(0, 0.05, X.shape)
        objetivo = (y - corrimientos * 1000 / temporal.HZ - centro_y) / escala_y
        optimizador.zero_grad()
        error = perdida(red(torch.tensor(entrada, dtype=torch.float32),
                            torch.tensor((movidas - media_v) / desvio_v, dtype=torch.float32)),
                        torch.tensor(objetivo, dtype=torch.float32))
        error.backward()
        optimizador.step()
    red.eval()

    def predecir(X_nuevo, V_nuevo):
        entrada = (np.asarray(X_nuevo, float) - media) / desvio
        extra = (np.asarray(V_nuevo, float).reshape(len(entrada), -1) - media_v) / desvio_v
        with torch.no_grad():
            salida = red(torch.tensor(entrada, dtype=torch.float32), torch.tensor(extra, dtype=torch.float32))
        return salida.numpy().astype(float) * escala_y + centro_y

    return predecir


# Barajado, orden y prueba barajada.

ENTRADAS = ('X', 'reglas', 'variables')


def barajar_por_tirador(tiros, semilla):
    """Permuta curva, reglas y variables entre los tiros de cada tirador; clases y objetivo quedan."""
    azar = np.random.default_rng(semilla)
    salida = [dict(t) for t in tiros]
    for tirador in sorted({t['tirador'] for t in tiros}):
        indices = [i for i, t in enumerate(tiros) if t['tirador'] == tirador]
        for destino, origen in zip(indices, azar.permutation(indices)):
            for campo in ENTRADAS:
                salida[destino][campo] = copy.deepcopy(tiros[int(origen)][campo])
    return salida


def ordenar(filas):
    def clave(par):
        posicion, fila = par
        exactitud, cambian = fila['exactitud_balanceada'], fila['confirmados_que_cambian_1']
        return (exactitud is None, -(exactitud or 0.0), fila['falsos_avisos_habituales'],
                cambian is None, cambian or 0, fila['variables'], fila['complejidad'], posicion)

    return [fila for _, fila in sorted(enumerate(filas), key=clave)]


def prueba_barajada(puntaje, maximos, casi_todas=CASI_TODAS):
    maximos = list(maximos)
    if not maximos:
        raise ValueError('Sin repeticiones barajadas')
    superadas = sum(m < puntaje for m in maximos)
    return {'superadas': superadas, 'repeticiones': len(maximos),
            'proporcion': superadas / len(maximos), 'cuenta': superadas / len(maximos) >= casi_todas}


# Candidatos.

def candidatos():
    """(nombre, familia, grupos o variable) de todas las combinaciones fijadas antes de correr."""
    lista = [('regla_pelvis', 'regla', ())]
    otras = [v for g, vs in GRUPOS.items() if g != 'tiempos' for v in vs]
    lista += [(f'pelvis+{v}', 'regla', (v,)) for v in otras]
    lista += [('bosque:' + '+'.join(c), 'bosque', c) for c in combinaciones()]
    lista += [('red:curva', 'red', ())]
    lista += [('red:curva+' + '+'.join(c), 'red', c) for c in combinaciones()]
    lista += [('lineal:curva', 'lineal', ())]
    return lista


def columnas(grupos):
    return [v for g in grupos for v in GRUPOS[g]]


def contar_variables(familia, extra):
    if familia == 'regla':
        return 1 + len(extra)
    curva = len(temporal.CANALES) if familia in ('red', 'lineal') else 0
    return curva + len(columnas(extra))


def _fila_variables(tiro, cambio, nombres):
    return np.array([tiro['variables'][cambio][v] for v in nombres], float)


def ajustador(familia, extra, epocas=300):
    """Devuelve `ajustar(entrenamiento, semilla)` -> predictor(tiros) -> [{cambio: aviso o ms}].

    Los predictores reciben todos los tiros reservados juntos: el bosque y la red predicen en
    lote, que es mucho mas rapido que de a un tiro.
    """
    if familia == 'regla':
        def ajustar(entrenamiento, semilla):
            if not extra:
                return lambda tiros: [{c: temporal.aviso_desfase(t['reglas']['pelvis'][c]) for c in CAMBIOS}
                                      for t in tiros]
            variable = extra[0]
            umbral, sentido = ajustar_umbral_sentido(
                [t['variables'][0][variable] for t in entrenamiento], [t['clase'] == 'temprana' for t in entrenamiento],
                pelvis=[t['reglas']['pelvis'][0] for t in entrenamiento])
            return lambda tiros: [{c: aviso_pelvis_mas(t['reglas']['pelvis'][c], t['variables'][c][variable],
                                                       umbral, sentido) for c in CAMBIOS} for t in tiros]
        return ajustar

    nombres = columnas(extra)

    def lote(tiros):
        pares = [(i, c) for i in range(len(tiros)) for c in CAMBIOS]
        V = np.array([_fila_variables(tiros[i], c, nombres) for i, c in pares]).reshape(len(pares), -1)
        return pares, V

    if familia == 'bosque':
        def ajustar(entrenamiento, semilla):
            X = np.array([_fila_variables(t, 0, nombres) for t in entrenamiento])
            y = np.array([t['clase'] == 'temprana' for t in entrenamiento])
            modelo = temporal.cargar_bosque().Bosque(profundidad=2, semilla=semilla).ajustar(X, y)

            def predictor(tiros):
                pares, V = lote(tiros)
                salida = [{} for _ in tiros]
                for (i, c), aviso in zip(pares, modelo.predecir(V)):
                    salida[i][c] = aviso
                return salida

            return predictor
        return ajustar

    relativos = [i for i, c in enumerate(temporal.CANALES) if c in temporal.RELATIVOS]
    de_tiempo = [i for i, v in enumerate(nombres) if v in RELATIVAS_SUELTA]

    def ajustar(entrenamiento, semilla):
        X = np.array([t['X'][0] for t in entrenamiento])
        y = np.array([t['objetivo_ms'] for t in entrenamiento], float)
        if familia == 'lineal':
            lineal = temporal.ridge(X, y)
            prediccion = lambda x, v: lineal(x)  # noqa: E731
        else:
            V = np.array([_fila_variables(t, 0, nombres) for t in entrenamiento]).reshape(len(X), -1)
            prediccion = entrenar_evento(X, V, y, semilla, epocas, relativos=relativos, variables_tiempo=de_tiempo)

        def predictor(tiros):
            pares, V = lote(tiros)
            X = np.array([tiros[i]['X'][c] for i, c in pares])
            completos = ~np.isnan(X).any(axis=(1, 2)) & ~np.isnan(V).any(axis=1)
            valores = np.full(len(pares), np.nan)
            if completos.any():
                valores[completos] = prediccion(X[completos], V[completos])
            salida = [{} for _ in tiros]
            for (i, c), ok, valor in zip(pares, completos, valores):
                salida[i][c] = float(valor) if ok else None
            return salida

        return predictor

    return ajustar


def validar(tiros, ajustar, semillas, puede):
    """Valores por (tiro, cambio) y semilla, entrenando sin ningun tiro del tirador reservado."""
    crudas = {}
    for tirador in sorted({t['tirador'] for t in tiros}):
        entrenamiento = [t for t in tiros if t['tirador'] != tirador and puede(t)]
        if not entrenamiento:
            raise ValueError(f'Sin tiros para entrenar al reservar a {tirador}')
        reservados = [t for t in tiros if t['tirador'] == tirador]
        for semilla in semillas:
            for tiro, valores in zip(reservados, ajustar(entrenamiento, semilla)(reservados)):
                for cambio, valor in valores.items():
                    crudas.setdefault((tiro['tiro'], cambio), []).append(valor)
    return crudas


def entrenable(familia, extra):
    nombres = columnas(extra) if familia != 'regla' else []
    if familia in ('regla', 'bosque'):
        return lambda t: t['clase'] in ENTRENABLES and not np.isnan(_fila_variables(t, 0, nombres)).any()
    return lambda t: (t['objetivo_ms'] is not None and not np.isnan(t['X'][0]).any()
                      and not np.isnan(_fila_variables(t, 0, nombres)).any())


def aviso_de(familia, valor):
    if familia in ('regla', 'bosque'):
        return valor
    return temporal.aviso_desfase(valor)


def predicciones(tiros, semillas=SEMILLAS, epocas=300):
    """Avisos por (metodo, tiro, cambio) votados entre semillas, y valor mediano en ms."""
    salida = {}
    for nombre, familia, extra in candidatos():
        sem = semillas if familia in ('bosque', 'red') else (0,)
        crudas = validar(tiros, ajustador(familia, extra, epocas), sem, entrenable(familia, extra))
        for (tiro, cambio), valores in crudas.items():
            avisos = [aviso_de(familia, v) for v in valores]
            numeros = [v for v in valores if isinstance(v, float)]
            salida[nombre, tiro, cambio] = {
                'aviso': temporal.votar(avisos),
                'valor': float(np.median(numeros)) if numeros else None,
                'semillas_temprana': sum(a == 'temprana' for a in avisos), 'semillas': len(avisos),
            }
    return salida


def cambia(salida, nombre, tiro, cambios):
    """Si el aviso del tiro cambia al mover la suelta los cuadros de `cambios`."""
    original = salida[nombre, tiro, 0]['aviso']
    return any(salida[nombre, tiro, c]['aviso'] != original for c in cambios)


def por_tiro(tiros, salida):
    filas = []
    for nombre, familia, _ in candidatos():
        for tiro in tiros:
            if (nombre, tiro['tiro'], 0) not in salida:
                continue
            p = salida[nombre, tiro['tiro'], 0]
            filas.append({'metodo': nombre, 'familia': familia, 'tiro': tiro['tiro'], 'tirador': tiro['tirador'],
                          'consigna': tiro['consigna'], 'gesto_visual': tiro['gesto_visual'], 'clase': tiro['clase'],
                          'objetivo_ms': tiro['objetivo_ms'], **p})
    return filas


def sensibilidad(tiros, salida):
    filas = []
    for nombre, _, _ in candidatos():
        for tiro in tiros:
            if (nombre, tiro['tiro'], 0) not in salida:
                continue
            avisos = {c: salida[nombre, tiro['tiro'], c]['aviso'] for c in CAMBIOS}
            filas.append({
                'metodo': nombre, 'tiro': tiro['tiro'], 'tirador': tiro['tirador'], 'clase': tiro['clase'],
                **{f'aviso_{c:+d}': avisos[c] for c in CAMBIOS},
                'cambia_1': int(cambia(salida, nombre, tiro['tiro'], (-1, 1))),
                'cambia_2': int(cambia(salida, nombre, tiro['tiro'], (-2, -1, 1, 2))),
            })
    return filas


def tabla(tiros, salida):
    """Una fila por candidato con aciertos por direccion, falsos avisos, abstenciones y estabilidad."""
    filas = []
    for nombre, familia, extra in candidatos():
        if (nombre, tiros[0]['tiro'], 0) not in salida:
            continue
        avisos = {t['tiro']: salida[nombre, t['tiro'], 0]['aviso'] for t in tiros}
        confirmados = [t for t in tiros if t['clase']]
        cuenta = Counter((t['tirador'], t['clase'], temporal.resultado(t['clase'], avisos[t['tiro']]))
                         for t in confirmados)
        total = Counter(t['clase'] for t in confirmados)
        dudosos_p1 = [t for t in tiros if t['clase'] is None and t['tirador'] == 'P1']
        filas.append({
            'metodo': nombre, 'familia': familia, 'grupos': '+'.join(extra),
            'variables': contar_variables(familia, extra),
            'complejidad': COMPLEJIDAD[familia],
            'exactitud_balanceada': exactitud_balanceada([t['clase'] for t in confirmados],
                                                         [avisos[t['tiro']] for t in confirmados]),
            'tempranas_avisadas': sum(n for (_, c, r), n in cuenta.items() if c == 'temprana' and r == 'aciertos'),
            'tempranas': total['temprana'],
            'tempranas_p2': cuenta['P2', 'temprana', 'aciertos'],
            'tempranas_p3': cuenta['P3', 'temprana', 'aciertos'],
            'falsos_avisos_habituales': sum(n for (_, c, r), n in cuenta.items()
                                            if c == 'habitual' and r == 'falsos_avisos'),
            'habituales_en_rango': sum(n for (_, c, r), n in cuenta.items() if c == 'habitual' and r == 'aciertos'),
            'habituales': total['habitual'],
            'abstenciones_confirmados': sum(n for (_, _, r), n in cuenta.items() if r == 'abstenciones'),
            'tardias_avisadas': sum(n for (_, c, r), n in cuenta.items() if c == 'tardia' and r == 'aciertos'),
            'aviso_t6_02': avisos.get(TARDIA),
            'avisos_dudosos_p1': sum(avisos[t['tiro']] not in ('en rango', None) for t in dudosos_p1),
            'abstenciones_dudosos_p1': sum(avisos[t['tiro']] is None for t in dudosos_p1),
            'dudosos_p1': len(dudosos_p1),
            'confirmados_que_cambian_1': sum(cambia(salida, nombre, t['tiro'], (-1, 1)) for t in confirmados),
            'confirmados_que_cambian_2': sum(cambia(salida, nombre, t['tiro'], (-2, -1, 1, 2)) for t in confirmados),
        })
    return filas


def preparar(tiros, reglas):
    for tiro in tiros:
        tiro['reglas'] = {m: {c: reglas[tiro['tiro'], m, c] for c in CAMBIOS} for m in temporal.REGLAS}
        tiro['variables'] = {c: variables(variables_curva(tiro['X'][c]),
                                          {m: tiro['reglas'][m][c] for m in temporal.REGLAS}) for c in CAMBIOS}
    return tiros


def _repeticion(argumentos):
    tiros, semilla, epocas = argumentos
    torch.set_num_threads(1)
    barajados = barajar_por_tirador(tiros, semilla)
    filas = ordenar(tabla(barajados, predicciones(barajados, epocas=epocas)))
    mejor = filas[0]
    return {'repeticion': semilla, 'mejor_metodo': mejor['metodo'],
            'mejor_exactitud': mejor['exactitud_balanceada'],
            'regla_pelvis': next(f['exactitud_balanceada'] for f in filas if f['metodo'] == 'regla_pelvis')}


def graficar(filas, barajadas, destino):
    """Exactitud balanceada de cada combinacion contra la mejor de cada corrida barajada."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    familias = (('regla', 'Regla de pelvis (sola y con umbral)', '#7a7a7a'), ('bosque', 'Random Forest', '#2e8b57'),
                ('red', 'Mini red de evento', '#1e68a8'), ('lineal', 'Regresion lineal', '#cc6208'))
    figura, eje = plt.subplots(figsize=(9, 4.2))
    maximos = sorted(float(b['mejor_exactitud']) for b in barajadas)
    eje.axhspan(min(maximos), max(maximos), color='#dddddd', lw=0,
                label='Mejor combinacion con las entradas barajadas (20 corridas)')
    for posicion, (familia, nombre, color) in enumerate(familias):
        valores = [float(f['exactitud_balanceada']) for f in filas if f['familia'] == familia]
        azar = np.random.default_rng(posicion)
        eje.scatter(posicion + azar.uniform(-0.15, 0.15, len(valores)), valores, color=color, s=28,
                    alpha=0.8, label=None)
    pelvis = next(float(f['exactitud_balanceada']) for f in filas if f['metodo'] == 'regla_pelvis')
    eje.axhline(pelvis, color='black', lw=0.8, ls='--', label='Regla de pelvis (aviso vigente)')
    eje.set_xticks(range(len(familias)), [nombre for _, nombre, _ in familias])
    eje.set_ylabel('Exactitud balanceada con un tirador afuera')
    eje.set_ylim(0.3, 1.04)
    eje.legend(fontsize=8, loc='lower left')
    figura.tight_layout()
    figura.savefig(destino, format='svg')
    plt.close(figura)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--series', type=Path, default=REPO / 'data/llegada-temporal/series.json')
    parser.add_argument('--reglas', type=Path, default=PILOTO / 'llegada-temporal/reglas.csv')
    parser.add_argument('--salida', type=Path, default=CARPETA)
    parser.add_argument('--epocas', type=int, default=300)
    parser.add_argument('--repeticiones', type=int, default=20, help='Corridas con las entradas barajadas')
    parser.add_argument('--procesos', type=int, default=8)
    parser.add_argument('--solo-figura', action='store_true',
                        help='Redibuja la figura con los CSV ya escritos en --salida')
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)
    if args.solo_figura:
        graficar(temporal.leer_csv(args.salida / 'candidatos.csv'), temporal.leer_csv(args.salida / 'barajada.csv'),
                 args.salida / 'exactitud.svg')
        return

    tiros = preparar(temporal.cargar_series(args.series, 'rodilla'), temporal.cargar_reglas(args.reglas))
    temporal.escribir_csv(args.salida / 'variables.csv', temporal.redondear_filas([
        {'tiro': t['tiro'], 'tirador': t['tirador'], 'consigna': t['consigna'], 'clase': t['clase'],
         **t['variables'][0]} for t in tiros]))

    with ProcessPoolExecutor(args.procesos) as grupo:
        barajadas = grupo.map(_repeticion, [(tiros, 1000 + r, args.epocas) for r in range(args.repeticiones)])
        salida = predicciones(tiros, epocas=args.epocas)
        filas = ordenar(tabla(tiros, salida))
        barajadas = list(barajadas)

    temporal.escribir_csv(args.salida / 'por-tiro.csv', temporal.redondear_filas(por_tiro(tiros, salida)))
    temporal.escribir_csv(args.salida / 'sensibilidad.csv', sensibilidad(tiros, salida))
    temporal.escribir_csv(args.salida / 'candidatos.csv', temporal.redondear_filas(
        [dict(f, puesto=i + 1) for i, f in enumerate(filas)]))
    temporal.escribir_csv(args.salida / 'barajada.csv', temporal.redondear_filas(barajadas))
    graficar(filas, barajadas, args.salida / 'exactitud.svg')
    ganador = filas[0]
    pelvis = next(f for f in filas if f['metodo'] == 'regla_pelvis')
    prueba = prueba_barajada(ganador['exactitud_balanceada'], [b['mejor_exactitud'] for b in barajadas])
    temporal.escribir_csv(args.salida / 'ganador.csv', temporal.redondear_filas([{
        'ganador': ganador['metodo'], 'exactitud_balanceada': ganador['exactitud_balanceada'],
        'regla_pelvis': pelvis['exactitud_balanceada'],
        # Orden total: el ganador supera a la pelvis si queda delante en el mismo criterio.
        'supera_regla_pelvis': filas.index(ganador) < filas.index(pelvis), **prueba,
    }]))


if __name__ == '__main__':
    main()
