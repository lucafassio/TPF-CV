"""Generate the poster inset from the fixed-profile RF-DETR acquisition of T6-02."""
import argparse
import csv
import json
from pathlib import Path
import sys


CARPETA = Path(__file__).resolve().parent
REPO = CARPETA.parents[2]


def extraer_series(adquisicion):
    import numpy as np

    sys.path[:0] = [str(REPO / 'docs/piloto/llegada-automatica'), str(REPO / 'scripts')]
    from evaluar import extraer, pelvis_ms

    datos = json.loads(adquisicion.read_text(encoding='utf-8'))
    modo = next(m for m in datos['medidas'] if m['origen'] == 'rfdetr_activado')
    if (datos['marca']['tiro'], modo['metodo'], modo['vista']) != ('T6-02', 'pelota-rfdetr', 'perfil'):
        raise ValueError('Se esperaba la corrida RF-DETR de perfil de T6-02')
    lectura = modo['evaluaciones']['0']
    pico = round(lectura['vigente'][1], 2)
    pelvis = round(pelvis_ms(lectura, datos['mano'])[0], 2)
    with (REPO / 'docs/piloto/llegada-automatica/por-tiro.csv').open(encoding='utf-8', newline='') as fuente:
        oficial = next(f for f in csv.DictReader(fuente) if f['tiro'] == 'T6-02' and f['modo'] == modo['origen']
                       and f['cambio_cuadros'] == '0')
    if (pico, pelvis) != (float(oficial['pico_ms']), float(oficial['pelvis_ms'])):
        raise ValueError('Los eventos difieren de la planilla del ensayo')
    tiempos = np.asarray(lectura['tiempos'])
    tiempos_p = np.asarray(lectura['pelvis_tiempos'])
    ancla = tiempos_p[lectura['pelvis_indice']]
    grados = extraer.canales(np.asarray(lectura['poses'], float), datos['mano'])['rodilla']
    altura = extraer.canales(np.asarray(lectura['pelvis_poses'], float), datos['mano'])['pelvis']
    altura -= altura[lectura['pelvis_indice']]
    filas = []
    for variable, unidad, evento, t, valores in [('rodilla', 'grados', pico, tiempos, grados),
                                                 ('pelvis', '% L respecto de la suelta', pelvis, tiempos_p, altura)]:
        filas.extend(dict(serie=variable, unidad=unidad, tiempo_ms=f'{ms:.2f}', valor=f'{y:.5f}',
                          evento=int(abs(ms - evento) < 0.01)) for ms, y in zip(1000 * (t - ancla), valores))
    return filas


def dibujar(filas):
    def x(ms):
        return 74 + (float(ms) + 500) * 114 / 650

    def texto(x_pos, y_pos, contenido, atributos=''):
        return f'<text x="{x_pos}" y="{y_pos}" {atributos}>{contenido}</text>'

    piezas = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 195 72" role="img">',
              '<title>T6-02, curvas de rodilla y pelvis del ensayo con RF-DETR</title>',
              '<desc>El pico de rodilla ocurre +33,3 ms y la pelvis termina de subir −266,7 ms respecto de la suelta.</desc>',
              '<g font-family="Bahnschrift, Segoe UI, sans-serif" font-size="8.5" fill="#14201f">',
              texto(0, 8, 'T6-02 · RF-DETR, perfil fijado', 'font-weight="700"'),
              f'<rect x="{x(-100):.2f}" y="12" width="{x(100)-x(-100):.2f}" height="47" fill="#dcebe5"/>',
              f'<path d="M{x(0):.2f} 11V60" stroke="#14201f" stroke-width=".75"/>']
    for variable, etiqueta, color, arriba, rango in [
            ('rodilla', ('Pico de rodilla (°)',), '#c2461b', 13, (100, 185)),
            ('pelvis', ('Fin de subida', 'de pelvis (Δ % L)'), '#17685a', 37, (-12, 2))]:
        puntos = [(float(f['tiempo_ms']), float(f['valor'])) for f in filas if f['serie'] == variable
                  and -500 <= float(f['tiempo_ms']) <= 150]
        evento = next(f for f in filas if f['serie'] == variable and int(f['evento']))
        bajo, alto = rango

        def y(valor):
            return arriba + 18 - (float(valor) - bajo) * 18 / (alto - bajo)

        for linea, rotulo in enumerate(etiqueta):
            piezas.append(texto(0, arriba + 5 + 9 * linea, rotulo))
        instante = f'{float(evento["tiempo_ms"]):+.1f}'.replace('.', ',').replace('-', '−')
        piezas.extend([texto(0, arriba + 5 + 9 * len(etiqueta), instante + ' ms',
                            f'font-weight="700" fill="{color}"'),
                      f'<path d="M74 {arriba + 18}H188" stroke="#cbd3ca" stroke-width=".5"/>',
                      f'<path d="M'+ 'L'.join(f'{x(t):.2f} {y(v):.2f}' for t, v in puntos)
                      + f'" fill="none" stroke="{color}" stroke-width="1.4"/>',
                      f'<circle cx="{x(evento["tiempo_ms"]):.2f}" cy="{y(evento["valor"]):.2f}" r="2.1" fill="{color}"/>'])
    for ms, etiqueta in [(-500, '−500'), (-250, '−250'), (0, '0 · suelta')]:
        piezas.append(texto(round(x(ms), 2), 69, etiqueta, 'text-anchor="middle"'))
    piezas.extend([texto(193, 69, 'ms', 'text-anchor="end"'), '</g></svg>'])
    return '\n'.join(piezas) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adquisicion', type=Path, help='T6-02.json del protocolo de llegada automática')
    args = parser.parse_args()
    datos = CARPETA / 'pelvis-t602.csv'
    if args.adquisicion:
        filas = extraer_series(args.adquisicion)
        with datos.open('w', encoding='utf-8', newline='') as salida:
            escritor = csv.DictWriter(salida, fieldnames=filas[0], lineterminator='\n')
            escritor.writeheader()
            escritor.writerows(filas)
    else:
        with datos.open(encoding='utf-8', newline='') as entrada:
            filas = list(csv.DictReader(entrada))
    (CARPETA / 'img/pelvis-t602.svg').write_text(dibujar(filas), encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
