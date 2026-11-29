"""Consolida la cobertura y los errores de RTMPose-hand en los tiros revisados."""

import argparse
import json
from collections import Counter
from math import dist
from pathlib import Path
from statistics import median, quantiles


TRACKING = "Continuidad + desacuerdo"
LANDMARKS = ("codo", "muneca", "medio")
VARIANTS = ("base-80", "adelantado-80")
CROP = "ajustado-rtmw-margen-15"
BALL_METHOD = "prioriza_025_con_respaldo"


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def distribution(values):
    p90 = quantiles(values, n=10, method="inclusive")[8] if len(values) > 1 else next(iter(values), None)
    return {"n": len(values), "mediana": median(values) if values else None,
            "p90": p90, "maximo": max(values, default=None)}


def landmarks(row, variant):
    if row is None or row["persona"] is None:
        return None, None, None
    hand = row["variantes"][variant]["1.0"]
    return row["cuerpo"]["codo"], hand[0], hand[9]


def read_prediction(current, previous, variant):
    points = landmarks(current, variant)
    if current is None or current["persona"] is None:
        return points, ["Falta detección de persona"]
    elbow, wrist, middle = points
    if None in points or wrist == elbow or wrist == middle:
        return points, ["Falta el ángulo al 80 %"]

    length = current["antebrazo"]
    rejected = []
    if previous is not None:
        prior = landmarks(previous, variant)[1:]
        mean_length = (length + previous["antebrazo"]) / 2 if None not in prior else None
        if not mean_length:
            rejected.append("Continuidad de muñeca y nudillo sin dato")
        elif max(dist(a, b) for a, b in zip(prior, points[1:])) / mean_length > 0.50:
            rejected.append("Continuidad de muñeca y nudillo")
    if not length:
        rejected.append("Desacuerdo entre muñecas sin dato")
    elif dist(wrist, current["cuerpo"]["muneca"]) / length > 0.25:
        rejected.append("Desacuerdo entre muñecas")
    return points, rejected


def view_profile(reserve, release, load):
    selection = load_json(reserve / "lectura-visual-calibrada" / "seleccion.json")
    predictions = load_json(reserve / "predicciones-latigazo.json")["cuadros"]
    coverage = {}
    for variant in VARIANTS:
        totals = {}
        shots = {}
        for shot, choice in selection.items():
            onset = release["tiros"][shot]["inicio"]
            start = choice["referencia"][0]
            phases = {
                "carga": choice["referencia"],
                "subida": range(choice["referencia"][-1] + 1, onset - 1),
                "alrededor_del_inicio": range(onset - 1, onset + 2),
            }
            rejected = {}
            run = longest = 0
            missing = Counter()
            for phase, indices in phases.items():
                count = totals.setdefault(phase, Counter())
                for frame in indices:
                    predicted, bad = read_prediction(predictions.get(f"{shot}/{frame}"),
                                                     predictions.get(f"{shot}/{frame - 1}"), variant)
                    count["cuadros"] += 1
                    for name, point in zip(LANDMARKS, predicted):
                        if point is None:
                            missing[name] += 1
                    if bad:
                        rejected[frame] = bad
                        run = 0
                    else:
                        count["lecturas"] += 1
                        run += 1
                        longest = max(longest, run)
            shots[shot] = {"ventana": [start, onset + 1], "rachas": longest,
                           "cuadros_rechazados": rejected, "puntos_ausentes": missing}
        coverage[variant] = {"fases": totals, "tiros": shots}
    return {"cobertura": coverage, "error_desde_carga": load["giro_desde_la_carga"][TRACKING],
            "error_puntos_desde_carga": load["error_puntos"],
            "error_puntos_alrededor_del_inicio": release["errores_de_puntos"],
            "pasos_alrededor_del_inicio": release["resumen"][TRACKING]}


def combined_rows(directory, name):
    first = load_json(directory / f"{name}-ampliacion.json")
    second = load_json(directory / f"{name}-verificacion.json")
    key = "cuadros" if name == "atras" else "tiros"
    if set(first[key]) & set(second[key]):
        raise ValueError("Se superponen las dos tandas traseras")
    return {**first[key], **second[key]}


def view_back(directory):
    frames = combined_rows(directory, "atras")
    ball = combined_rows(directory, "pelota")
    if frames.keys() != ball.keys():
        raise ValueError("Los tiros traseros de mano y pelota deben coincidir")
    n = len(frames)
    variants = {}
    for name in ("adelantado-80", "ajustado-rtmw", CROP):
        tips, normalized, gaps, middle = [], [], [], []
        visible = absent = crossings = comparable = 0
        gap_counts = Counter()
        by_tip = {}
        missed = []
        for shot, frame in frames.items():
            hand = frame["variantes"][name]
            length = frame["palma_rtmw_px"]
            for finger, inside in hand["puntas_dentro_del_recorte"].items():
                visible += 1
                if not inside:
                    missed.append({"tiro": shot, "punta": finger})
                error = hand["error_puntas_px"].get(finger)
                if error is None:
                    absent += 1
                    continue
                tips.append(error)
                bucket = by_tip.setdefault(finger, {"px": [], "fraccion_palma_rtmw": []})
                bucket["px"].append(error)
                if length:
                    normalized.append(error / length)
                    bucket["fraccion_palma_rtmw"].append(error / length)
            gaps.extend(hand["error_separacion_px"].values())
            gap_counts[len(hand["error_separacion_px"])] += 1
            comparable += hand["pares_de_puntas_comparables"]
            crossings += len(hand["permutaciones_por_cercania"])
            offset = ball[shot][BALL_METHOD]["dedo_medio"].get(name)
            if offset:
                middle.append(offset["error_radios"])
        variants[name] = {
            "puntas_dentro": [visible - len(missed), visible], "puntas_fuera": missed,
            "puntas_visibles_sin_coordenada": [absent, visible],
            "permutaciones_por_cercania": [crossings, comparable],
            "error_puntas_px": distribution(tips), "error_puntas_fraccion_palma_rtmw": distribution(normalized),
            "error_por_punta": {finger: {unit: distribution(values) for unit, values in group.items()}
                                for finger, group in by_tip.items()},
            "error_separacion_px": distribution(gaps),
            "tiros_por_cantidad_de_separaciones": {count: gap_counts[count] for count in (0, 1, 2)},
            "error_dedo_medio_radios": distribution(middle), "cobertura_dedo_medio": [len(middle), n],
        }
    controls = [row[BALL_METHOD] for row in ball.values()]
    return {"tiros": n, "centros_correctos": [sum(row["centro_correcto"] for row in controls), n],
            "asociaciones_cercanas_despues_de_soltar": [sum(row["asociacion_cercana_en_control"] for row in controls), n],
            "palma_rtmw_px": distribution([row["palma_rtmw_px"] for row in frames.values() if row["palma_rtmw_px"]]),
            "variantes": variants}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entrega", type=Path, help="carpeta con los cuatro JSON de mano y pelota desde atrás")
    parser.add_argument("--reserva", required=True, type=Path, help="carpeta con los JSON de la reserva de perfil")
    args = parser.parse_args()
    reserve = args.reserva
    load = load_json(reserve / "lectura-visual-calibrada" / "resultado-carga-base.json")
    release = load_json(reserve / "resultado-latigazo.json")
    result = {"perfil": view_profile(reserve, release, load), "atras": view_back(args.entrega)}
    path = args.entrega / "resumen.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
