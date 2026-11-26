"""Reproduce la comparación exploratoria de seguimiento con las salidas del piloto."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter


SIGNALS = {
    "continuidad": ("Continuidad de muñeca y nudillo", 0.50),
    "continuidad_estricta": ("Continuidad estricta de muñeca y nudillo", 0.25),
    "munecas": ("Desacuerdo entre muñecas", 0.25),
    "recortes": ("Diferencia entre recortes", 12),
}
VARIANTS = {
    "Base 80 %": (),
    "Continuidad": ("continuidad",),
    "Desacuerdo": ("munecas",),
    "Recortes": ("recortes",),
    "Continuidad + desacuerdo": ("continuidad", "munecas"),
    "Continuidad + recortes": ("continuidad", "recortes"),
    "Desacuerdo + recortes": ("munecas", "recortes"),
    "Las tres señales": ("continuidad", "munecas", "recortes"),
    "Continuidad estricta": ("continuidad_estricta",),
}
CROPS = {0.72: 3, 0.80: 1, 0.88: 4}
MARKS = ("codo", "muneca", "medio")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def distance(first, second):
    return math.dist(first, second) if first is not None and second is not None else None


def read_frames(root, annotations):
    results = root / "resultados-preliminares"
    onsets = load_json(results / "inicios-latigazo.json")["latigazos"]
    manual = load_json(annotations)["cuadros"]
    with (results / "comparacion-ejes-por-cuadro.csv").open(encoding="utf-8-sig", newline="") as file:
        measures = list(csv.DictReader(file))
    with (results / "comparacion-segunda-pasada.csv").open(encoding="utf-8-sig", newline="") as file:
        repeated = {(row["tiro"], int(row["cuadro"])): float(row["medio_segunda"])
                    for row in csv.DictReader(file) if row["medio_segunda"]}
    for shot, onset in onsets.items():
        predictions = root / "procesamiento" / "predicciones" / shot / "cuadros.jsonl"
        with predictions.open(encoding="utf-8") as file:
            predictions = {row["cuadro"]: row for row in map(json.loads, file)}
        previous = None
        for row in sorted((row for row in measures if row["tiro"] == shot),
                          key=lambda row: int(row["cuadro"])):
            frame = int(row["cuadro"])
            pose = predictions[frame]
            hand = pose["manos"][CROPS[0.80]]["puntos"] if pose.get("manos") else None
            points = [pose["codo"], hand[0], hand[9]] if hand else [None] * 3
            marks = [manual[f"{shot}/{frame}"]["puntos"][point] for point in MARKS]
            marks = [point if isinstance(point, list) else None for point in marks]
            length = pose.get("antebrazo")
            wrist_gap = distance(points[1], pose.get("muneca"))
            motion = [None, None]
            adjacent = previous and previous["cuadro"] + 1 == frame
            if adjacent and length and previous["longitud"] and points[1] and previous["pose"][1]:
                mean_length = (length + previous["longitud"]) / 2
                motion = [distance(point, last) / mean_length
                          for point, last in zip(points[1:], previous["pose"][1:])]
            angles = {}
            for scale in (72, 80, 88):
                value = row[f"medio_{scale}"]
                angles[str(scale)] = float(value) if value else None
            spread = (max(angles.values()) - min(angles.values())
                      if None not in angles.values() else None)
            reference = float(row["medio_referencia"]) if row["medio_referencia"] else None
            movement = max(motion) if None not in motion else None
            current = {
                "tiro": shot, "cuadro": frame, "relativo": frame - onset,
                "angulo": angles["80"], "angulos_recortes": angles, "referencia": reference,
                "segunda": repeated.get((shot, frame)), "pose": points, "marcas": marks,
                "muneca_rtmw": pose.get("muneca"), "longitud": length, "lado": pose.get("lado"),
                "movimiento": motion, "inicio": not adjacent,
                "senales": {
                    "continuidad": movement,
                    "continuidad_estricta": movement,
                    "munecas": wrist_gap / length if wrist_gap is not None and length else None,
                    "recortes": spread,
                },
                "errores_px": [distance(point, mark) for point, mark in zip(points, marks)],
            }
            yield current
            previous = current


def reasons(row, checks):
    if row["angulo"] is None:
        return ["Falta el ángulo al 80 %"]
    failed = []
    for key in checks:
        name, limit = SIGNALS[key]
        value = row["senales"][key]
        if key.startswith("continuidad") and row["inicio"]:
            continue
        if value is None:
            failed.append(f"{name} sin dato")
        elif value > limit:
            failed.append(name)
    return failed


def adjacent_pairs(rows):
    return [(first, second) for first, second in zip(rows, rows[1:])
            if first["tiro"] == second["tiro"] and first["cuadro"] + 1 == second["cuadro"]]


def error(row):
    predicted, reference = row["angulo"], row["referencia"]
    return abs(predicted - reference) if predicted is not None and reference is not None else None


def change_errors(pairs):
    return [abs((second["angulo"] - first["angulo"]) -
                (second["referencia"] - first["referencia"])) for first, second in pairs]


def usable_lengths(rows, variant):
    longest = {row["tiro"]: 0 for row in rows}
    last_shot, last_frame, length = None, None, 0
    for row in rows:
        shot, frame = row["tiro"], row["cuadro"]
        if row["rechazos"][variant]:
            length = 0
        elif shot == last_shot and frame == last_frame + 1:
            length += 1
        else:
            length = 1
        longest[shot] = max(longest[shot], length)
        last_shot, last_frame = shot, frame
    return longest


def percentile90(values):
    if len(values) < 2:
        return next(iter(values), None)
    return quantiles(values, n=10, method="inclusive")[8]


def summarize(rows, variant):
    read = [row for row in rows if not row["rechazos"][variant]]
    comparable = [row for row in rows if row["error"] is not None]
    good = [row for row in comparable if row["error"] <= 10]
    severe = [row for row in comparable if row["error"] >= 30]
    pairs = adjacent_pairs(comparable)
    accepted_pairs = [(first, second) for first, second in pairs
                      if not first["rechazos"][variant] and not second["rechazos"][variant]]
    changes = change_errors(accepted_pairs)
    manual_changes = [(first, second) for first, second in accepted_pairs
                      if abs(second["referencia"] - first["referencia"]) >= 10]
    periods = usable_lengths(rows, variant)
    return {
        "lecturas": [len(read), len(rows)],
        "comparables": [sum(row["error"] is not None for row in read), len(comparable)],
        "utiles_perdidos": [sum(bool(row["rechazos"][variant]) for row in good), len(good)],
        "errores_grandes": [sum(not row["rechazos"][variant] for row in severe), len(severe)],
        "saltos_erroneos": [sum(change >= 30 for change in changes),
                            sum(change >= 30 for change in change_errors(pairs))],
        "pares_disponibles": [len(accepted_pairs), len(pairs)],
        "tramos_completos": [sum(count == sum(row["tiro"] == shot for row in rows)
                                 for shot, count in periods.items()), len(periods)],
        "tramos_por_tiro": periods,
        "cambios_aplanados": [sum(abs(second["angulo"] - first["angulo"]) <= 5
                                  for first, second in manual_changes), len(manual_changes)],
        "mediana_cambio": median(changes) if changes else None,
        "p90_cambio": percentile90(changes),
    }


def benchmark(rows, pilot, models):
    import cv2
    import numpy as np
    import onnxruntime as ort

    from piloto_inferencia import RTMPose, get_model_path, limit_threads

    cv2.setNumThreads(2)
    limit_threads(2)
    model = RTMPose(str(get_model_path("rtmpose_hand", models)), model_input_size=(256, 256),
                    backend="onnxruntime", device="cpu")
    if model.session.get_providers()[0] != "CPUExecutionProvider":
        raise RuntimeError("El benchmark requiere ONNX Runtime en CPU")

    def predict(image, row, scales):
        center = np.asarray(row["muneca_rtmw"])
        elapsed = perf_counter()
        for scale in scales:
            half_side = row["lado"] * scale / 2
            model(image, bboxes=[[*(center - half_side), *(center + half_side)]])
        return (perf_counter() - elapsed) * 1000

    scales = ((0.80,), (0.80, 0.72, 0.88))
    samples = [[], []]
    for index, row in enumerate(rows):
        path = pilot / "cuadros" / row["tiro"] / f"{row['cuadro']}.png"
        image = cv2.imread(str(path))
        if image is None:
            raise FileNotFoundError(path)
        if index == 0:
            for mode in scales * 5:
                predict(image, row, mode)
        for mode in (0, 1) if index % 2 == 0 else (1, 0):
            samples[mode].append(predict(image, row, scales[mode]))
    return {"equipo": "CPU, 2 hilos por sesión", "runtime": ort.__version__,
            "muestra": len(rows), "modelos_ms_por_cuadro": [
                {"llamadas_mano": len(mode), "mediana": median(values), "p90": percentile90(values)}
                for mode, values in zip(scales, samples)
            ], "mediana_extra_pareada_ms": median(b - a for a, b in zip(*samples))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("piloto", type=Path, help="carpeta de la validación de muñeca de perfil")
    parser.add_argument("--marcas", type=Path, required=True, help="exportación de los 120 cuadros")
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--cronometrar", metavar="MODELOS", type=Path,
                        help="medir RTMPose-hand en CPU con estos pesos ONNX")
    args = parser.parse_args()
    rows = list(read_frames(args.piloto, args.marcas))
    for row in rows:
        row["error"] = error(row)
        row["rechazos"] = {name: reasons(row, checks) for name, checks in VARIANTS.items()}
    groups = {
        "Todos los cuadros": rows,
        "Antes del latigazo": [row for row in rows if row["relativo"] < 0],
        "Últimos cuatro antes del latigazo": [row for row in rows if -4 <= row["relativo"] < 0],
    }
    payload = {
        "cuadros": rows, "senales": SIGNALS, "variantes": VARIANTS,
        "resumen": {group: {name: summarize(frames, name) for name in VARIANTS}
                    for group, frames in groups.items()},
        "tiempos": benchmark(rows, args.piloto, args.cronometrar) if args.cronometrar else None,
    }
    args.salida.mkdir(parents=True, exist_ok=True)
    (args.salida / "comparacion.json").write_text(
        json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8"
    )
    template = Path(__file__).with_suffix(".html")
    embedded = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    html = template.read_text(encoding="utf-8").replace("<!--DATOS_DEL_PILOTO-->", embedded)
    (args.salida / "prototipo-seguimiento-muneca.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main()
