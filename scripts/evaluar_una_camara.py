"""Medir concordancia de los chequeos monoculares con una referencia de dos vistas."""

from itertools import groupby
from math import isfinite
from statistics import mean

from piloto_chequeos import CHECK_RULES, MARGINS, judge_check


REGLAS = {regla['key']: regla for regla in CHECK_RULES}
CALIDADES = ('piloto', 'exploratoria', 'cuantitativa')


def numero(valor):
    """Representar medidas faltantes con None también al escribir JSON o CSV."""
    if valor is not None and isfinite(valor):
        return float(valor)
    return None


def veredicto(regla, valor):
    return judge_check(regla, {regla['key']: float('nan') if valor is None else valor})


def media(filas, campo):
    valores = [fila[campo] for fila in filas if fila[campo] is not None]
    return mean(valores) if valores else None


def evaluar(casos, calidad):
    """Devolver las medidas por tiro y una fila por método, vista y chequeo."""
    if calidad not in CALIDADES:
        raise ValueError(f'Calidad de referencia desconocida: {calidad}')
    cuantitativa = calidad == 'cuantitativa'
    detalles = []
    for caso in casos:
        chequeo = caso['chequeo']
        regla = REGLAS[chequeo]
        valor, referencia = numero(caso['valor']), numero(caso['referencia'])
        margen = MARGINS.get(chequeo)
        comparables = cuantitativa and valor is not None and referencia is not None
        error = abs(valor - referencia) if comparables else None
        estimado, esperado = veredicto(regla, valor), veredicto(regla, referencia)
        detalles.append(dict(
            caso, calidad_referencia=calidad, unidad=regla.get('unit', ''), margen=margen,
            valor=valor, referencia=referencia, error_abs=error,
            error_pct_margen=100 * error / margen if error is not None and margen else None,
            veredicto=estimado['state'], correccion=estimado['text'],
            veredicto_referencia=esperado['state'], correccion_referencia=esperado['text'],
        ))

    def clave(fila):
        return fila['metodo'], fila['vista'], fila['chequeo']

    resumen = []
    for (metodo, vista, chequeo), grupo in groupby(sorted(detalles, key=clave), key=clave):
        filas = list(grupo)
        pares = [(fila['veredicto_referencia'], fila['veredicto']) for fila in filas]
        con_veredictos = [(ref, observado) for ref, observado in pares
                          if ref != 'NA' and observado != 'NA']
        resumen.append(dict(
            metodo=metodo, vista=vista, chequeo=chequeo, calidad_referencia=calidad,
            unidad=filas[0]['unidad'], casos=len(filas),
            error_abs_medio=media(filas, 'error_abs'),
            error_pct_margen_medio=media(filas, 'error_pct_margen'),
            pares_con_medicion=sum(fila['error_abs'] is not None for fila in filas) if cuantitativa else None,
            falsas=con_veredictos.count(('ok', 'corregir')) if cuantitativa else None,
            base_falsas=sum(ref == 'ok' for ref, _ in con_veredictos) if cuantitativa else None,
            omitidas=con_veredictos.count(('corregir', 'ok')) if cuantitativa else None,
            base_omitidas=sum(ref == 'corregir' for ref, _ in con_veredictos) if cuantitativa else None,
            sin_veredicto=sum(observado == 'NA' for _, observado in pares),
            sin_veredicto_referencia=sum(ref == 'NA' for ref, _ in pares),
        ))
    return detalles, resumen
