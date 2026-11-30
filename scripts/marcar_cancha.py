'''Marca el punto de tiro y el centro del círculo blanco en el video original.'''

import argparse
import json
from pathlib import Path

import cv2
import numpy as np

import calibracion_cancha as cc
import piloto_common as pc
import triangulacion_tandas as tt


def marcar(imagen, marcas, cuadro):
    alto, ancho = imagen.shape[:2]
    escala = min(880 / alto, 1040 / ancho, 1.0)
    # Se conserva la resolución original para acercarse a la marca de piso.
    ancho_panel, alto_panel = round(ancho * escala), round(alto * escala)
    origen = np.zeros(2)
    escala_panel = np.array([ancho_panel / ancho, alto_panel / alto])
    centro = np.array([ancho / 2, alto / 2])
    cursor = centro.copy()
    zoom = 1
    punto = 'tiro'
    ventana = f'Marcas de cancha | cuadro {cuadro}'

    def clic(evento, x, y, flags, datos):
        nonlocal cursor
        if x < ancho_panel and y < alto_panel:
            cursor = origen + np.array([x, y]) / escala_panel
            if evento == cv2.EVENT_LBUTTONDOWN:
                marcas[punto] = {'cuadro': cuadro, 'xy': cursor.tolist()}

    cv2.namedWindow(ventana, cv2.WINDOW_AUTOSIZE)
    cv2.setMouseCallback(ventana, clic)
    try:
        while True:
            factor = escala * zoom
            tamano = np.minimum(np.rint(np.array([ancho_panel, alto_panel]) / factor).astype(int), [ancho, alto])
            origen = np.clip(np.rint(centro - tamano / 2).astype(int), 0, np.array([ancho, alto]) - tamano)
            x, y = origen
            w, h = tamano
            escala_panel = np.array([ancho_panel / w, alto_panel / h])
            panel = cv2.resize(imagen[y:y + h, x:x + w], (ancho_panel, alto_panel))
            for nombre, marca in marcas.items():
                if marca is not None and marca['cuadro'] == cuadro:
                    px = tuple(np.rint((np.array(marca['xy']) - origen) * escala_panel).astype(int))
                    cv2.drawMarker(panel, px, (0, 240, 255), cv2.MARKER_CROSS, 16, 2)
                    cv2.putText(panel, nombre, (px[0] + 8, px[1] - 8), cv2.FONT_HERSHEY_SIMPLEX,
                                0.55, (0, 240, 255), 2)
            panel = cv2.copyMakeBorder(panel, 0, 65, 0, max(0, 535 - ancho_panel), cv2.BORDER_CONSTANT)
            cv2.putText(panel, f'Marcando {punto} | clic para colocar | + / - acerca o aleja', (10, alto_panel + 23),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
            cv2.putText(panel, 'T punto de tiro | C circulo | D borrar | S guardar | Esc salir', (10, alto_panel + 48),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
            cv2.imshow(ventana, panel)
            tecla = cv2.waitKey(50) & 0xff
            if tecla == 27 or cv2.getWindowProperty(ventana, cv2.WND_PROP_VISIBLE) < 1:
                return False
            if tecla == ord('s'):
                return True
            if tecla in (ord('t'), ord('c')):
                punto = 'tiro' if tecla == ord('t') else 'circulo'
            if tecla == ord('d'):
                marcas[punto] = None
            if tecla in (ord('+'), ord('='), ord('-')):
                centro = cursor.copy()
                zoom = np.clip(zoom * (0.5 if tecla == ord('-') else 2), 1, 8)
    finally:
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tanda', type=int, required=True)
    parser.add_argument('--vista', choices=tt.VISTAS, required=True)
    parser.add_argument('--cuadro', type=int, help='número de cuadro desde cero; por defecto, cerca del segundo tiro')
    parser.add_argument('--clip', type=Path, help='video original si se guardó fuera de data/grabacion/clips')
    parser.add_argument('--marcas', type=Path, required=True, help='JSON al que se agregará o actualizará la vista')
    args = parser.parse_args()
    sessions = tt.leer_tandas(tt.GRABACION_DOCS / 'tandas.csv', tt.GRABACION_DOCS / 'tiros.csv', [args.tanda])
    if not sessions:
        parser.error('la tanda no figura en tandas.csv')
    session = sessions[0]
    view_dir = tt.view_dir(session, args.vista)
    body = pc.load_body_file(view_dir / 'cuerpo.jsonl')
    if not len(body['frames']):
        parser.error('primero correr la fase pose para la tanda')
    if not (view_dir / 'homografias.npz').exists():
        parser.error('primero correr la fase triangular para generar las homografías')
    homografias, size = tt.view_homographies(session, args.vista, body, False)
    disponibles = np.isfinite(homografias).all(axis=(1, 2))
    cuadros = body['frames'][disponibles]
    if not len(cuadros):
        parser.error('la vista no tiene cuadros que se puedan estabilizar')
    cuadro = args.cuadro
    if cuadro is None:
        objetivo = session['sueltas_perfil_s'][min(1, len(session['sueltas_perfil_s']) - 1)] - 1
        if args.vista == 'atras':
            objetivo += session['desfase_atras_s']
        cuadro = int(cuadros[np.argmin(abs(body['times'][disponibles] - objetivo))])
    elif cuadro not in cuadros:
        cercano = cuadros[np.argmin(abs(cuadros - cuadro))]
        parser.error(f'el cuadro {cuadro} no está estabilizado; el más cercano disponible es {cercano}')

    capture = cv2.VideoCapture(str(args.clip or tt.clip_path(session[args.vista])))
    try:
        capture.set(cv2.CAP_PROP_POS_FRAMES, cuadro)
        ok, imagen = capture.read()
    finally:
        capture.release()
    if not ok or imagen.shape[:2][::-1] != size:
        parser.error(f'no se pudo leer el cuadro {cuadro} con el tamaño original {size}')
    datos = json.loads(args.marcas.read_text(encoding='utf-8-sig')) if args.marcas.exists() else {}
    marcas = datos.setdefault(str(args.tanda), {}).setdefault(args.vista, {})
    if marcar(imagen, marcas, cuadro):
        cc.escribir_json(args.marcas, datos)


if __name__ == '__main__':
    main()
