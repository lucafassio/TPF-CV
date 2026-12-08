"""Compara una red temporal chica sobre la trayectoria con las reglas de llegada.

Lee las trayectorias por tiro que arma `extraer.py` y los eventos de las reglas medidos sobre
la misma pose. Valida dejando un tirador afuera y escribe resultados y figura en esta carpeta.
"""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from torch import nn

MARGEN_MS = 100.0
HZ = 30
ANTES_S = 1.0
DESPUES_S = 0.5
CANALES = ('rodilla', 'pelvis', 'muneca')
RELATIVOS = ('pelvis', 'muneca')
CONTEOS = ('total', 'aciertos', 'falsos_avisos', 'omisiones', 'sentido_opuesto', 'abstenciones')
CAMBIOS = (-2, -1, 0, 1, 2)
REGLAS = ('pico', 'meseta_6', 'pelvis')
ENTRENABLES = ('temprana', 'habitual')
SEMILLAS = tuple(range(20))

CARPETA = Path(__file__).resolve().parent
REPO = CARPETA.parents[2]

# Redes de unos cientos de parametros: un hilo es mas rapido y no cambia los resultados.
torch.set_num_threads(1)


def rejilla(antes_s=ANTES_S, despues_s=DESPUES_S, hz=HZ):
    previos, siguientes = round(antes_s * hz), round(despues_s * hz)
    return np.arange(-previos, siguientes + 1) / hz


def remuestrear(tiempos, valores, centro_s, rel=None, max_hueco_s=0.1):
    """Interpolacion lineal en `centro_s + rel` con NaN fuera de rango o en huecos largos."""
    rel = rejilla() if rel is None else np.asarray(rel, float)
    instantes = centro_s + rel
    tiempos = np.asarray(tiempos, float)
    valores = np.asarray(valores, float)
    validos = np.isfinite(tiempos) & np.isfinite(valores)
    t, v = tiempos[validos], valores[validos]
    salida = np.full(len(instantes), np.nan)
    if not len(t):
        return salida
    dentro = (instantes >= t[0]) & (instantes <= t[-1])
    salida[dentro] = np.interp(instantes[dentro], t, v)
    # Un instante entre dos muestras demasiado separadas no se interpola.
    derecha = np.clip(np.searchsorted(t, instantes, side='left'), 1, len(t) - 1)
    exacto = np.isclose(t[np.clip(np.searchsorted(t, instantes), 0, len(t) - 1)], instantes, rtol=0, atol=1e-12)
    if len(t) > 1:
        hueco = (t[derecha] - t[derecha - 1]) > max_hueco_s + 1e-12
        salida[dentro & hueco & ~exacto] = np.nan
    return salida


def serie(tiro, corrimiento_cuadros=0, fps_origen=60.0):
    """Canales remuestreados alrededor de la suelta, con las alturas relativas a la suelta."""
    rel = rejilla()
    centro = tiro['suelta_s'] + corrimiento_cuadros / fps_origen
    cero = int(np.argmin(np.abs(rel)))
    filas = []
    for canal in CANALES:
        valores = remuestrear(tiro['tiempos'], tiro['canales'][canal], centro, rel)
        if canal in RELATIVOS:
            valores = valores - valores[cero]
        filas.append(valores)
    return np.array(filas)


def completa(X):
    X = np.asarray(X, float)
    return ~np.isnan(X).any(axis=tuple(range(1, X.ndim)))


def _estadistica(X):
    X = np.asarray(X, float)
    media = np.nanmean(X, axis=(0, 2))
    desvio = np.nanstd(X, axis=(0, 2))
    desvio = np.where(np.isfinite(desvio) & (desvio > 0), desvio, 1.0)
    return media[None, :, None], desvio[None, :, None]


def normalizar(X_entrenamiento, *otros):
    media, desvio = _estadistica(X_entrenamiento)
    return tuple((np.asarray(X, float) - media) / desvio for X in (X_entrenamiento, *otros))


def _faltante(valor):
    return valor is None or (isinstance(valor, float) and math.isnan(valor))


def aviso_desfase(ms, margen=MARGEN_MS):
    if _faltante(ms):
        return None
    if ms > margen:
        return 'temprana'
    if ms < -margen:
        return 'tardia'
    return 'en rango'


def distancia_intervalo(ms, desde_ms, hasta_ms):
    if any(_faltante(v) for v in (ms, desde_ms, hasta_ms)):
        return None
    if desde_ms <= ms <= hasta_ms:
        return 0.0
    return float(min(abs(ms - desde_ms), abs(ms - hasta_ms)))


def resultado(clase, aviso):
    if aviso is None:
        return 'abstenciones'
    if clase == 'habitual':
        return 'aciertos' if aviso == 'en rango' else 'falsos_avisos'
    if aviso == clase:
        return 'aciertos'
    return 'omisiones' if aviso == 'en rango' else 'sentido_opuesto'


def votar(avisos):
    votos = Counter(a for a in avisos if a is not None)
    if not votos:
        return None
    maximo = max(votos.values())
    empatados = sorted(a for a, n in votos.items() if n == maximo)
    return 'en rango' if len(empatados) > 1 and 'en rango' in empatados else empatados[0]


class RedTemporal(nn.Module):
    """Dos convoluciones en el tiempo y una salida lineal que conserva la posicion."""

    def __init__(self, canales, largo, filtros=8, ancho=5):
        super().__init__()
        self.convoluciones = nn.Sequential(
            nn.Conv1d(canales, filtros, ancho, padding=ancho // 2), nn.ReLU(),
            nn.Conv1d(filtros, filtros, ancho, padding=ancho // 2), nn.ReLU(),
        )
        self.salida = nn.Sequential(nn.Flatten(), nn.Dropout(0.2), nn.Linear(filtros * largo, 1))

    def forward(self, x):
        return self.salida(self.convoluciones(x)).squeeze(-1)


def _correr(X, corrimientos):
    """Recentra cada ejemplo k muestras mas tarde, repitiendo el borde."""
    largo = X.shape[-1]
    indices = np.clip(np.arange(largo)[None, :] + corrimientos[:, None], 0, largo - 1)
    return np.take_along_axis(X, indices[:, None, :].repeat(X.shape[1], axis=1), axis=2)


def entrenar(X, y, tarea, semilla=0, epocas=300, desplazamiento=2, relativos=()):
    """Ajusta una red chica y devuelve `predecir(X)`: probabilidad de temprana o ms del evento.

    `relativos`: canales medidos respecto de su valor en t=0; al correr la serie se vuelven a
    llevar a cero en la nueva suelta, como hace `serie` con la suelta movida.
    """
    if tarea not in ('clasificacion', 'regresion'):
        raise ValueError(f'Tarea desconocida: {tarea}')
    X = np.asarray(X, float)
    if X.ndim != 3 or not len(X) or np.isnan(X).any():
        raise ValueError('Se necesitan series completas de forma (N, C, T)')
    y = np.asarray(y, bool if tarea == 'clasificacion' else float)
    if len(y) != len(X):
        raise ValueError('X e y tienen largos distintos')
    if tarea == 'clasificacion' and (y.all() or not y.any()):
        raise ValueError('La clasificacion necesita tiros tempranos y habituales')
    if tarea == 'regresion' and not np.isfinite(y).all():
        raise ValueError('El objetivo de regresion tiene valores faltantes')

    media, desvio = _estadistica(X)
    relativos = list(relativos)
    centro = int(np.argmin(np.abs(rejilla())))
    if tarea == 'regresion':
        centro_y = float(y.mean())
        escala_y = float(y.std()) or 1.0
    torch.manual_seed(semilla)
    azar = np.random.default_rng(semilla)
    red = RedTemporal(X.shape[1], X.shape[2])
    optimizador = torch.optim.Adam(red.parameters(), lr=0.01, weight_decay=1e-3)
    if tarea == 'clasificacion':
        positivos = y.sum()
        perdida = nn.BCEWithLogitsLoss(pos_weight=torch.tensor((len(y) - positivos) / positivos, dtype=torch.float32))
    else:
        perdida = nn.SmoothL1Loss()

    red.train()
    for _ in range(epocas):
        corrimientos = azar.integers(-desplazamiento, desplazamiento + 1, len(X))
        corrida = _correr(X, corrimientos)
        if relativos:
            corrida[:, relativos] -= corrida[:, relativos, centro:centro + 1]
        entrada = (corrida - media) / desvio + azar.normal(0, 0.05, X.shape)
        if tarea == 'clasificacion':
            objetivo = y.astype(float)
        else:
            objetivo = (y - corrimientos * 1000 / HZ - centro_y) / escala_y
        optimizador.zero_grad()
        error = perdida(red(torch.tensor(entrada, dtype=torch.float32)),
                        torch.tensor(objetivo, dtype=torch.float32))
        error.backward()
        optimizador.step()
    red.eval()

    def predecir(X_nuevo):
        X_nuevo = (np.asarray(X_nuevo, float) - media) / desvio
        with torch.no_grad():
            salida = red(torch.tensor(X_nuevo, dtype=torch.float32)).numpy().astype(float)
        if tarea == 'clasificacion':
            return 1 / (1 + np.exp(-salida))
        return salida * escala_y + centro_y

    return predecir


def ridge(X, y, alfa=10.0):
    """Regresion lineal regularizada sobre la trayectoria aplanada: referencia sin red."""
    X = np.asarray(X, float)
    media, desvio = _estadistica(X)
    A = ((X - media) / desvio).reshape(len(X), -1)
    centro_y = float(np.mean(y))
    pesos = np.linalg.solve(A.T @ A + alfa * np.eye(A.shape[1]), A.T @ (np.asarray(y, float) - centro_y))

    def predecir(X_nuevo):
        B = ((np.asarray(X_nuevo, float) - media) / desvio).reshape(len(X_nuevo), -1)
        return B @ pesos + centro_y

    return predecir


def validar_por_tirador(tiros, ajustar, semillas=(0,), entrenable=None):
    """Entrena sin ningun tiro del tirador reservado y predice todos los suyos."""
    entrenable = entrenable or (lambda tiro: True)
    filas = []
    for tirador in sorted({t['tirador'] for t in tiros}):
        entrenamiento = [t for t in tiros if t['tirador'] != tirador and entrenable(t)]
        if not entrenamiento:
            raise ValueError(f'Sin tiros para entrenar al reservar a {tirador}')
        reservados = [t for t in tiros if t['tirador'] == tirador]
        for semilla in semillas:
            predictor = ajustar(entrenamiento, semilla)
            filas.extend(dict(t, semilla=semilla, tirador_reservado=tirador, valor=predictor(t))
                         for t in reservados)
    return filas


def contar(filas):
    conteos = {}
    for fila in filas:
        if fila['clase'] is None:
            continue
        clave = fila['metodo'], fila['tirador'], fila['clase']
        cuenta = conteos.setdefault(clave, dict.fromkeys(CONTEOS, 0))
        cuenta['total'] += 1
        cuenta[resultado(fila['clase'], fila['aviso'])] += 1
    return conteos


# Experimento con los tiros propios.

def leer_csv(ruta):
    with Path(ruta).open(encoding='utf-8-sig', newline='') as archivo:
        return list(csv.DictReader(archivo))


def escribir_csv(ruta, filas):
    with Path(ruta).open('w', encoding='utf-8', newline='') as archivo:
        tabla = csv.DictWriter(archivo, fieldnames=list(filas[0]), lineterminator='\n')
        tabla.writeheader()
        tabla.writerows(filas)


def _numero(texto):
    return float(texto) if texto not in (None, '') else None


def cargar_series(ruta, objetivo='rodilla'):
    """Tiros con series por corrimiento y el centro del intervalo visual elegido como objetivo."""
    tiros = []
    for tiro in json.loads(Path(ruta).read_text(encoding='utf-8')):
        tiro['tiempos'] = np.asarray(tiro['tiempos'], float)
        tiro['canales'] = {k: np.array([np.nan if v is None else v for v in vals], float)
                           for k, vals in tiro['canales'].items()}
        desde, hasta = tiro[f'{objetivo}_desde_ms'], tiro[f'{objetivo}_hasta_ms']
        tiro['objetivo_desde_ms'], tiro['objetivo_hasta_ms'] = desde, hasta
        tiro['objetivo_ms'] = None if desde is None else (desde + hasta) / 2
        tiro['X'] = {cambio: serie(tiro, cambio) for cambio in CAMBIOS}
        tiros.append(tiro)
    return tiros


def cargar_bosque():
    """Random Forest de la prueba anterior, importado solo si se usa (necesita scikit-learn)."""
    import sys
    sys.path.insert(0, str(CARPETA.parent / 'llegada-bosque'))
    import bosque
    return bosque


def ajustador(tarea, modelo='red', epocas=300, canales=CANALES, regla='pelvis'):
    """Devuelve `ajustar(entrenamiento, semilla)` para validar_por_tirador.

    `modelo`: 'red' o 'ridge' sobre la trayectoria; 'constante' (media del objetivo) y
    'calibrada' (recta sobre el desfase de `regla`) son referencias sin trayectoria.
    """
    indices = [CANALES.index(c) for c in canales]

    def ajustar(entrenamiento, semilla):
        if tarea == 'clasificacion':
            y = np.array([t['clase'] == 'temprana' for t in entrenamiento])
        else:
            y = np.array([t['objetivo_ms'] for t in entrenamiento], float)
        if modelo == 'constante':
            media = float(y.mean())
            return lambda tiro: {cambio: media for cambio in tiro['X']}
        if modelo == 'bosque':
            desfases = np.array([[t['reglas'][m][0] for m in REGLAS] for t in entrenamiento], float)
            bosque = cargar_bosque().Bosque(profundidad=2, semilla=semilla).ajustar(desfases, y)
            return lambda tiro: {cambio: bosque.predecir([[tiro['reglas'][m][cambio] for m in REGLAS]])[0]
                                 for cambio in CAMBIOS}
        if modelo == 'calibrada':
            pares = [(t['reglas'][regla][0], v) for t, v in zip(entrenamiento, y)
                     if t['reglas'][regla][0] is not None]
            pendiente, ordenada = np.polyfit(*np.array(pares, float).T, 1)
            return lambda tiro: {cambio: (None if v is None else float(pendiente * v + ordenada))
                                 for cambio, v in tiro['reglas'][regla].items()}
        X = np.array([t['X'][0][indices] for t in entrenamiento])
        relativos = [i for i, c in enumerate(canales) if c in RELATIVOS]
        predecir = ridge(X, y) if modelo == 'ridge' else entrenar(X, y, tarea, semilla, epocas,
                                                                     relativos=relativos)

        def predictor(tiro):
            return {cambio: (float(predecir(x[None, indices])[0]) if completa(x[None, indices])[0] else None)
                    for cambio, x in tiro['X'].items()}

        return predictor

    return ajustar


def puede_clasificar(tiro):
    return tiro['clase'] in ENTRENABLES and completa(tiro['X'][0][None])[0]


def puede_bosque(tiro):
    return tiro['clase'] in ENTRENABLES and all(tiro['reglas'][m][0] is not None for m in REGLAS)


def puede_regresar(tiro):
    return tiro['objetivo_ms'] is not None and completa(tiro['X'][0][None])[0]


MODELOS = ('bosque', 'red_clasificacion', 'red_evento', 'red_evento_sin_muneca', 'red_evento_rodilla',
           'lineal_evento', 'meseta_6_calibrada', 'pelvis_calibrada', 'constante_evento')
CLASIFICADORES = ('bosque', 'red_clasificacion')
EVENTOS = (*(f'regla_{m}' for m in REGLAS), *(m for m in MODELOS if m not in CLASIFICADORES), 'intervalo_visual')


def aviso_de(metodo, valor):
    if valor is None:
        return None
    if metodo == 'bosque':
        return valor
    if metodo == 'red_clasificacion':
        return 'temprana' if valor > 0.5 else 'en rango'
    return aviso_desfase(valor)


def predicciones(tiros, semillas=SEMILLAS, epocas=300):
    """Valor y aviso por (metodo, tiro, semilla, cambio) para los modelos ajustados."""
    modelos = {
        'bosque': (ajustador('clasificacion', 'bosque'), puede_bosque, semillas),
        'red_clasificacion': (ajustador('clasificacion', 'red', epocas), puede_clasificar, semillas),
        'red_evento': (ajustador('regresion', 'red', epocas), puede_regresar, semillas),
        'red_evento_sin_muneca': (ajustador('regresion', 'red', epocas, ('rodilla', 'pelvis')),
                                  puede_regresar, semillas),
        'red_evento_rodilla': (ajustador('regresion', 'red', epocas, ('rodilla',)), puede_regresar, semillas),
        'lineal_evento': (ajustador('regresion', 'ridge'), puede_regresar, (0,)),
        'meseta_6_calibrada': (ajustador('regresion', 'calibrada', regla='meseta_6'), puede_regresar, (0,)),
        'pelvis_calibrada': (ajustador('regresion', 'calibrada', regla='pelvis'), puede_regresar, (0,)),
        'constante_evento': (ajustador('regresion', 'constante'), puede_regresar, (0,)),
    }
    salida = {}
    for metodo, (ajustar, entrenable, sem) in modelos.items():
        for fila in validar_por_tirador(tiros, ajustar, sem, entrenable):
            for cambio, valor in fila['valor'].items():
                salida.setdefault((metodo, fila['tiro'], cambio), []).append(valor)
    return salida


def por_tiro(tiros, reglas, salida):
    """Una fila por tiro y metodo con la suelta sin mover."""
    filas = []
    for tiro in tiros:
        base = {'tiro': tiro['tiro'], 'tirador': tiro['tirador'], 'consigna': tiro['consigna'],
                'gesto_visual': tiro['gesto_visual'], 'clase': tiro['clase'], 'objetivo_ms': tiro['objetivo_ms']}
        for metodo in REGLAS:
            desfase = reglas[tiro['tiro'], metodo, 0]
            filas.append(dict(base, metodo=f'regla_{metodo}', valor=desfase, aviso=aviso_desfase(desfase),
                              semillas_temprana=None, semillas=None,
                              error_intervalo_ms=reglas.get((tiro['tiro'], metodo, 'distancia'))))
        centro = tiro['objetivo_ms']
        filas.append(dict(base, metodo='intervalo_visual', valor=centro, aviso=aviso_desfase(centro),
                          semillas_temprana=None, semillas=None,
                          error_intervalo_ms=distancia_intervalo(centro, tiro['objetivo_desde_ms'],
                                                                 tiro['objetivo_hasta_ms'])))
        for metodo in MODELOS:
            valores = salida[metodo, tiro['tiro'], 0]
            avisos = [aviso_de(metodo, v) for v in valores]
            validos = [v for v in valores if v is not None]
            valor = float(np.median(validos)) if validos and metodo != 'bosque' else None
            error = None
            if metodo not in CLASIFICADORES:
                error = distancia_intervalo(valor, tiro['objetivo_desde_ms'], tiro['objetivo_hasta_ms'])
            filas.append(dict(base, metodo=metodo, valor=valor, aviso=votar(avisos),
                              semillas_temprana=sum(a == 'temprana' for a in avisos), semillas=len(avisos),
                              error_intervalo_ms=error))
    return filas


def cargar_reglas(ruta):
    reglas = {}
    for fila in leer_csv(ruta):
        clave = fila['tiro'], fila['metodo']
        reglas[clave + (int(fila['cambio_cuadros']),)] = _numero(fila['evento_menos_suelta_ms'])
        if fila['cambio_cuadros'] == '0':
            reglas[clave + ('distancia',)] = _numero(fila['distancia_al_intervalo_visual_ms'])
    return reglas


def sensibilidad(tiros, reglas, salida):
    """Avisos con la suelta corrida sin reajustar, y si cambian respecto del original."""
    filas = []
    for tiro in tiros:
        for metodo in (*(f'regla_{m}' for m in REGLAS), *MODELOS):
            avisos = {}
            for cambio in CAMBIOS:
                if metodo.startswith('regla_'):
                    avisos[cambio] = aviso_desfase(reglas[tiro['tiro'], metodo[6:], cambio])
                else:
                    avisos[cambio] = votar(aviso_de(metodo, v) for v in salida[metodo, tiro['tiro'], cambio])
            filas.append({
                'tiro': tiro['tiro'], 'tirador': tiro['tirador'], 'clase': tiro['clase'], 'metodo': metodo,
                **{f'aviso_{c:+d}': avisos[c] for c in CAMBIOS},
                'cambia_1': int(any(avisos[c] != avisos[0] for c in (-1, 1))),
                'cambia_2': int(any(avisos[c] != avisos[0] for c in (-2, -1, 1, 2))),
            })
    return filas


def error_temporal(filas):
    """Distancia al intervalo visual (cada regla al suyo, los modelos al del objetivo) y orden.

    `orden_con_video` es la correlacion de Spearman entre el valor del metodo y el instante
    visual del objetivo en los tiros del tirador: mide si ordena los tiros como el video.
    """
    from scipy.stats import spearmanr

    resumen = []
    tiradores = sorted({f['tirador'] for f in filas})
    for metodo in EVENTOS:
        for tirador in (*tiradores, 'todos'):
            propias = [f for f in filas if f['metodo'] == metodo and tirador in ('todos', f['tirador'])]
            errores = [f['error_intervalo_ms'] for f in propias if f['error_intervalo_ms'] is not None]
            if not errores:
                continue
            pares = np.array([(f['valor'], f['objetivo_ms']) for f in propias
                              if f['valor'] is not None and f['objetivo_ms'] is not None], float)
            orden = spearmanr(*pares.T)[0] if tirador != 'todos' and len(pares) > 2 else math.nan
            resumen.append({
                'metodo': metodo, 'tirador': tirador, 'tiros': len(errores),
                'dentro_del_intervalo': sum(e == 0 for e in errores),
                'error_mediano_ms': round(float(np.median(errores)), 1),
                'error_medio_ms': round(float(np.mean(errores)), 1),
                'error_maximo_ms': round(float(np.max(errores)), 1),
                'orden_con_video': None if math.isnan(orden) else round(float(orden), 2),
            })
    return resumen


def resumen_conteos(filas):
    tabla = []
    for (metodo, tirador, clase), cuenta in sorted(contar(filas).items()):
        tabla.append({'metodo': metodo, 'tirador': tirador, 'clase': clase, **cuenta})
    return tabla


def totales(filas, sensible):
    """Una fila por metodo: aciertos por direccion, falsos avisos, abstenciones y estabilidad."""
    tabla = []
    for metodo in dict.fromkeys(f['metodo'] for f in filas):
        propias = [f for f in filas if f['metodo'] == metodo and f['clase']]
        cuenta = Counter((f['tirador'], f['clase'], resultado(f['clase'], f['aviso'])) for f in propias)
        tempranas = sum(n for (_, c, r), n in cuenta.items() if c == 'temprana' and r == 'aciertos')
        habituales_bien = sum(n for (_, c, r), n in cuenta.items() if c == 'habitual' and r == 'aciertos')
        total = Counter(f['clase'] for f in propias)
        cambios = [s for s in sensible if s['metodo'] == metodo and s['clase']]
        tabla.append({
            'metodo': metodo,
            'tempranas_avisadas': tempranas, 'tempranas': total['temprana'],
            'tempranas_p2': cuenta['P2', 'temprana', 'aciertos'],
            'falsos_avisos_habituales': sum(n for (_, c, r), n in cuenta.items() if c == 'habitual' and r == 'falsos_avisos'),
            'falsos_avisos_p3': cuenta['P3', 'habitual', 'falsos_avisos'], 'habituales': total['habitual'],
            'tardia_avisada': sum(n for (_, c, r), n in cuenta.items() if c == 'tardia' and r == 'aciertos'),
            'abstenciones': sum(n for (_, _, r), n in cuenta.items() if r == 'abstenciones'),
            'exactitud_balanceada': (round((tempranas / total['temprana'] + habituales_bien / total['habitual']) / 2, 2)
                                     if total['temprana'] and total['habitual'] else None),
            # La constante y la referencia visual no dependen de la marca de suelta.
            'confirmados_que_cambian_1': sum(s['cambia_1'] for s in cambios) if cambios and metodo != 'constante_evento' else None,
            'confirmados_que_cambian_2': sum(s['cambia_2'] for s in cambios) if cambios and metodo != 'constante_evento' else None,
        })
    return tabla


def redondear_filas(filas):
    return [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in f.items()} for f in filas]


def graficar(tiros, destino):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    rel = rejilla() * 1000
    grupos = (
        ('Habituales P1-P3', lambda t: t['clase'] == 'habitual', '#7a7a7a'),
        ('Tempranas P3', lambda t: t['clase'] == 'temprana' and t['tirador'] == 'P3', '#1e68a8'),
        ('Tempranas P2', lambda t: t['clase'] == 'temprana' and t['tirador'] == 'P2', '#cc6208'),
    )
    figura, ejes = plt.subplots(1, 2, figsize=(11, 4.2), sharex=True)
    for eje, canal, titulo in ((ejes[0], 0, 'Angulo de rodilla (grados)'),
                               (ejes[1], 1, 'Altura de pelvis respecto de la suelta (% del largo nariz-tobillo)')):
        for nombre, filtro, color in grupos:
            curvas = [t['X'][0][canal] for t in tiros if filtro(t)]
            for i, curva in enumerate(curvas):
                eje.plot(rel, curva, color=color, alpha=0.75, lw=1.2, label=nombre if i == 0 else None)
        eje.axvline(0, color='black', lw=0.8)
        eje.axvspan(-MARGEN_MS, MARGEN_MS, color='#dddddd', alpha=0.5, lw=0)
        eje.set_title(titulo, fontsize=10)
        eje.set_xlabel('Tiempo desde la suelta visual (ms)')
        eje.set_xlim(-700, 500)
    ejes[0].legend(fontsize=8, loc='lower right')
    figura.tight_layout()
    figura.savefig(destino, format='svg')
    plt.close(figura)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--series', type=Path, default=REPO / 'data/llegada-temporal/series.json')
    parser.add_argument('--reglas', type=Path, default=CARPETA / 'reglas.csv')
    parser.add_argument('--salida', type=Path, default=CARPETA)
    parser.add_argument('--epocas', type=int, default=300)
    parser.add_argument('--objetivo', choices=('rodilla', 'pelvis'), default='rodilla',
                        help='Intervalo visual que aprenden los modelos de evento')
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=True)

    tiros = cargar_series(args.series, args.objetivo)
    reglas = cargar_reglas(args.reglas)
    for tiro in tiros:
        tiro['reglas'] = {m: {c: reglas[tiro['tiro'], m, c] for c in CAMBIOS} for m in REGLAS}
    salida = predicciones(tiros, epocas=args.epocas)
    filas = por_tiro(tiros, reglas, salida)
    escribir_csv(args.salida / 'por-tiro.csv', redondear_filas(filas))
    escribir_csv(args.salida / 'resumen.csv', resumen_conteos(filas))
    escribir_csv(args.salida / 'error-temporal.csv', error_temporal(filas))
    sensible = sensibilidad(tiros, reglas, salida)
    escribir_csv(args.salida / 'sensibilidad.csv', sensible)
    escribir_csv(args.salida / 'totales.csv', totales(filas, sensible))
    if args.objetivo == 'rodilla':
        # La figura muestra la trayectoria, que no depende del objetivo.
        graficar(tiros, args.salida / 'trayectorias.svg')


if __name__ == '__main__':
    main()
