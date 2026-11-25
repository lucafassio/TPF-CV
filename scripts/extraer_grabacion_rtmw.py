"""Extraer poses 2D cerca de las sueltas anotadas en la grabación."""

import argparse
import csv
from pathlib import Path

VISTAS = ('perfil', 'trasera', 'variable')
ANTES_SUELTA = 1.75
DESPUES_SUELTA = 0.55


def main():
    import piloto_inferencia as inferencia

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path, help='carpeta con tandas.csv, tiros.csv y clips/')
    parser.add_argument('--modelos', type=Path, default=inferencia.MODELS_DIR)
    parser.add_argument('--stride', type=int, default=4)
    parser.add_argument('--threads', type=int, default=6)
    parser.add_argument('--directml', action='store_true', help='usar ONNX Runtime DirectML')
    parser.add_argument('--vistas', nargs='+', default=VISTAS, choices=VISTAS)
    parser.add_argument('--tandas', nargs='+', help='números de las tandas a procesar')
    args = parser.parse_args()
    if args.stride < 1 or args.threads < 1:
        parser.error('stride y threads deben ser positivos')
    if args.directml and 'DmlExecutionProvider' not in inferencia.ort.get_available_providers():
        parser.error('DirectML requiere onnxruntime-directml')

    with (args.base / 'tandas.csv').open(encoding='utf-8-sig', newline='') as archivo:
        tandas = list(csv.DictReader(archivo))
    with (args.base / 'tiros.csv').open(encoding='utf-8-sig', newline='') as archivo:
        tiros = list(csv.DictReader(archivo))

    inferencia.MODELS_DIR = args.modelos
    inferencia.load_expected_hashes()
    inferencia.limit_threads(args.threads, directml=args.directml)
    detector = inferencia.YOLOX(str(inferencia.get_model_path('yolox')),
                               model_input_size=(640, 640), backend='onnxruntime', device='cpu')
    pose = inferencia.RTMPose(str(inferencia.get_model_path('rtmw')),
                             model_input_size=(192, 256), backend='onnxruntime', device='cpu')
    for vista in args.vistas:
        for tanda in tandas:
            numero = tanda['tanda']
            if args.tandas and numero not in args.tandas:
                continue
            sueltas = [float(tiro[f'suelta_{vista}_s']) for tiro in tiros if tiro['tanda'] == numero]
            ventanas = [(suelta - ANTES_SUELTA, suelta + DESPUES_SUELTA) for suelta in sueltas]
            salida = args.base / 'rtmw' / numero / vista
            salida.mkdir(parents=True, exist_ok=True)
            inferencia.run_body(args.base / 'clips' / tanda[f'archivo_{vista}'], salida,
                               args.stride, detector, pose, ventanas=ventanas)


if __name__ == '__main__':
    main()
