"""Prepara las marcas independientes y contrasta los tres eventos con pose RTMW."""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import cv2
import numpy as np


METODOS = ("pico", "meseta_6", "pelvis")
LIMITES = (
    ("rodilla_desde", "rodilla_hasta"),
    ("pelvis_desde", "pelvis_hasta"),
)
CENTROS = {"1": 510, "2": 495, "5": 520}
CONTROL = "T6-02"


def leer_csv(ruta):
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


def escribir_csv(ruta, filas):
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        csv_out = csv.DictWriter(archivo, fieldnames=list(filas[0]))
        csv_out.writeheader()
        csv_out.writerows(filas)


def gesto(marca):
    if not all(marca[campo] for par in LIMITES for campo in par):
        return "Dudoso"
    suelta_desde, suelta_hasta = (int(marca[k]) for k in ("contacto_desde", "contacto_hasta"))
    intervalos = [
        (int(marca[desde]) - suelta_hasta, int(marca[hasta]) - suelta_desde)
        for desde, hasta in LIMITES
    ]
    # Seis cuadros nominales a 60 fps. La evaluación automática usa los tiempos del archivo.
    if all(inicio > 6 for inicio, _ in intervalos):
        return "Temprana confirmada"
    if all(fin < -6 for _, fin in intervalos):
        return "Tardía confirmada"
    if all(inicio >= -6 and fin <= 6 for inicio, fin in intervalos):
        return "Habitual"
    return "Dudoso"


def preparar_marcas(lectura, registro):
    tomas = {r["id"]: r for r in leer_csv(registro / "tiros.csv")}
    videos = {r["tanda"]: r["archivo_perfil"] for r in leer_csv(registro / "tandas.csv")}
    filas = []
    for marca in leer_csv(lectura):
        toma = tomas[marca["tiro"]]
        grupo = toma["tanda"]
        filas.append({
            "tiro": marca["tiro"], "tirador": toma["tirador"], "consigna": toma["consigna"],
            "gesto_observado": gesto(marca), "uso": "reserva principal" if grupo in ("1", "2") else "reserva adicional",
            "video": videos[grupo], "mano": "izquierda" if grupo == "1" else "derecha",
            "ultimo_contacto_desde": marca["contacto_desde"], "ultimo_contacto_hasta": marca["contacto_hasta"],
            "primer_cuadro_separado_claro": marca["separado"],
            "fin_extension_rodilla_desde": marca["rodilla_desde"], "fin_extension_rodilla_hasta": marca["rodilla_hasta"],
            "fin_subida_pelvis_desde": marca["pelvis_desde"], "fin_subida_pelvis_hasta": marca["pelvis_hasta"],
            "visibilidad_mano_pelota": "Visible", "visibilidad_rodilla_y_pelvis": (
                "Fin visible como intervalo" if marca["rodilla_desde"] else "Fin no localizable"
            ),
            "observacion": marca["observacion"],
        })
    return filas


def extraer(marcas, clips, modelos, salida, dispositivo):
    from analisis_auto import ESCANEO_HZ, interpolar_cajas
    from demo_perfil import leer_pose
    from demo_rodilla import cargar_modelos

    salida.mkdir(parents=True, exist_ok=True)
    pendientes = [m for m in marcas if not (salida / (m["tiro"] + ".npz")).exists()]
    if not pendientes:
        return
    cv2.setNumThreads(1)
    if dispositivo == "cuda":
        import onnxruntime
        onnxruntime.set_default_logger_severity(3)
    detector, cuerpo = cargar_modelos(modelos, 3, dispositivo)
    for marca in pendientes:
        tiro = marca["tiro"]
        ruta = salida / (tiro + ".npz")
        grupo = tiro.split("-")[0][1:]
        centro = 645 if tiro == "T1-06" else CENTROS[grupo]
        captura = cv2.VideoCapture(str(clips / marca["video"]))
        fps = captura.get(cv2.CAP_PROP_FPS)
        if not 59 <= fps <= 61:
            raise ValueError(f"{tiro}: se esperaba un original de 60 fps")
        primero = int(marca["ultimo_contacto_desde"]) - 55
        ultimo = int(marca["ultimo_contacto_hasta"]) + 34
        cuadros = np.arange(primero, ultimo + 1)
        anclas = []
        cajas = []
        paso = round(fps / ESCANEO_HZ)
        try:
            captura.set(cv2.CAP_PROP_POS_FRAMES, primero)
            for cuadro in cuadros:
                if not captura.grab():
                    raise ValueError(f"{tiro}: faltó el cuadro {cuadro}")
                if cuadro % paso != 0:
                    continue
                ok, imagen = captura.retrieve()
                if not ok:
                    raise ValueError(f"{tiro}: no se pudo leer el cuadro {cuadro}")
                candidatas = np.asarray(detector(imagen)).reshape(-1, 4)
                centros = (candidatas[:, 0] + candidatas[:, 2]) / 2
                altura = candidatas[:, 3] - candidatas[:, 1]
                validas = np.flatnonzero((np.abs(centros - centro) < 145)
                                        & (candidatas[:, 3] > 1200) & (altura > 330))
                if validas.size:
                    i = validas[np.argmin(np.abs(centros[validas] - centro))]
                    anclas.append(cuadro)
                    cajas.append(candidatas[i])
            if len(anclas) < 2 or max(np.diff(anclas)) > 3 * paso:
                raise ValueError(f"{tiro}: seguimiento insuficiente de la persona")
            interpolar = interpolar_cajas(anclas, cajas)
            tiempos, poses, _ = leer_pose(
                captura, primero, ultimo, range(primero, ultimo + 1), (), (detector, cuerpo),
                marca["mano"], caja_para=interpolar,
            )
        finally:
            captura.release()
        if len(cuadros) != len(tiempos) or not np.all(np.diff(tiempos) > 0):
            raise ValueError(f"{tiro}: faltan tiempos consecutivos")
        np.savez_compressed(ruta, cuadros=cuadros, tiempos=tiempos, poses=poses, fps=fps,
                            cuadros_cajas=anclas, cajas=cajas)
        print(tiro, len(cuadros), f"{len(anclas)} cajas", flush=True)


def comparar(marcas, poses, salida, control_marcas=None, control_pose=None):
    from comparar import NORMAL, SIN, VERDAD, evaluar
    from demo_perfil import pc

    if control_marcas is not None and control_pose is not None:
        fila = next(r for r in leer_csv(control_marcas) if r["tiro"] == CONTROL)
        fila["uso"] = "ajuste previo"
        marcas = [*marcas, fila]
    principales = []
    for marca in marcas:
        tiro = marca["tiro"]
        ruta = control_pose if tiro == CONTROL else poses / f"{tiro}.npz"
        with np.load(ruta) as archivo:
            datos = dict(archivo)
        if marca.get("mano") == "izquierda":
            # El comparador original espera la pierna de tiro en el canal derecho.
            # Intercambiar ambos lados conserva los promedios bilaterales de pelvis y tobillos.
            izquierda = (pc.LEFT_HIP, pc.LEFT_KNEE, pc.LEFT_ANKLE)
            derecha = (pc.RIGHT_HIP, pc.RIGHT_KNEE, pc.RIGHT_ANKLE)
            datos["poses"][:, izquierda + derecha] = datos["poses"][:, derecha + izquierda]
        tiempos = dict(zip(datos["cuadros"], datos["tiempos"]))
        filas = [fila for fila in evaluar(marca, datos)
                 if fila["metodo"] in METODOS and fila["escenario"] == "visual y perturbaciones"]
        for fila in filas:
            fila["variacion_contacto_cuadros"] = (
                fila["cuadro_suelta"] - min(max(fila["cuadro_suelta"], fila["suelta_visual_desde"]), fila["suelta_visual_hasta"])
            )
            fila["aviso"] = fila["aviso_100_ms"]
            for columna in ("aviso_75_ms", "aviso_100_ms", "aviso_125_ms", "aviso_150_ms"):
                del fila[columna]
        escribir_csv(salida / f"sensibilidad-{tiro}.csv", filas)
        for cadencia in (30, 60):
            for metodo in METODOS:
                escenarios = [f for f in filas if f["pose_fps"] == cadencia and f["metodo"] == metodo]
                base = next(f for f in escenarios if f["cambio_cuadros"] == 0 and f["rejilla"] == "anclada a la marca")
                esperado = VERDAD.get(base["gesto_visual"])
                aviso = base["aviso"]
                if esperado is None:
                    resultado = "sin referencia confirmada"
                elif aviso == SIN:
                    resultado = "abstenciones"
                elif aviso == esperado:
                    resultado = "aciertos"
                elif aviso == NORMAL:
                    resultado = "omisiones"
                else:
                    resultado = "falsos avisos" if esperado == NORMAL else "sentido opuesto"
                base["resultado"] = resultado
                for rejilla in ("anclada a la marca", "fija"):
                    for perturbacion in (0, 1, 2):
                        cambios = {f["aviso"] for f in escenarios if f["rejilla"] == rejilla
                                   and abs(f["variacion_contacto_cuadros"]) <= perturbacion}
                        base[f"cambia_{rejilla}_{perturbacion}"] = int(cambios != {aviso})
                evento = base["cuadro_evento"]
                medida = "fin_subida_pelvis" if metodo == "pelvis" else "fin_extension_rodilla"
                desde, hasta = (marca[f"{medida}_{limite}"] for limite in ("desde", "hasta"))
                if evento is not None and desde and int(desde) in tiempos and int(hasta) in tiempos:
                    limite = min(max(evento, int(desde)), int(hasta))
                    distancia = (tiempos[evento] - tiempos[limite]) * 1000
                    base["distancia_al_intervalo_visual_ms"] = round(distancia, 2)
                else:
                    base["distancia_al_intervalo_visual_ms"] = None
                principales.append(base)
    escribir_csv(salida / "por-tiro.csv", principales)
    categorias = ("aciertos", "falsos avisos", "omisiones", "sentido opuesto",
                  "abstenciones", "sin referencia confirmada")
    grupos = {}
    campos = ("tirador", "uso", "gesto_visual", "pose_fps", "metodo")
    cambios = [c for c in principales[0] if c.startswith("cambia_")]
    for fila in principales:
        clave = tuple(fila[c] for c in campos)
        cuenta = grupos.setdefault(clave, Counter())
        cuenta[fila["resultado"]] += 1
        cuenta.update({c: fila[c] for c in cambios})
    escribir_csv(salida / "resumen.csv", [
        dict(zip(campos, clave)) | {k: cuenta[k] for k in (*categorias, *cambios)}
        for clave, cuenta in sorted(grupos.items())
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raiz", type=Path, help="Raíz del repositorio")
    parser.add_argument("lectura", type=Path)
    parser.add_argument("salida", type=Path)
    parser.add_argument("--poses", type=Path)
    parser.add_argument("--aplicar", action="store_true")
    parser.add_argument("--dispositivo", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--control-marcas", type=Path)
    parser.add_argument("--control-pose", type=Path)
    args = parser.parse_args()
    if (args.control_marcas is None) != (args.control_pose is None):
        parser.error("el control requiere sus marcas y su pose")
    args.salida.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(args.raiz / "scripts"))
    local = args.lectura.parent.parent / "llegada-regla-simple"
    anterior = local if (local / "comparar.py").exists() else args.raiz / "docs/piloto/llegada-regla-simple"
    sys.path.insert(0, str(anterior))
    marcas = preparar_marcas(args.lectura, args.raiz / "docs/grabacion")
    escribir_csv(args.salida / "marcas.csv", marcas)
    if args.aplicar:
        poses = args.poses or args.salida / "poses"
        extraer(marcas, args.raiz / "data/grabacion/clips", args.raiz / "data/modelos", poses, args.dispositivo)
        comparar(marcas, poses, args.salida, args.control_marcas, args.control_pose)


if __name__ == "__main__":
    main()
