import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import calibracion_cancha as cc
import triangulacion as tr
import triangulacion_tandas as tt


def proyectar_camara(centro, objetivo, focal, size):
    frente = objetivo - centro
    frente /= np.linalg.norm(frente)
    derecha = np.cross(frente, [0, 0, 1])
    derecha /= np.linalg.norm(derecha)
    Q = np.stack([derecha, np.cross(frente, derecha), frente])
    return tr.projection_matrix(tr.intrinsics(focal, *size), Q, -Q @ centro), Q


class TestCalibracionCancha(unittest.TestCase):
    def test_ejemplo_de_seis_tandas_pasa_por_el_flujo_de_calibracion(self):
        csv_path = tt.GRABACION_DOCS / 'mediciones_cancha_ejemplo.csv'
        sesiones = tt.leer_tandas(tt.GRABACION_DOCS / 'tandas.csv', tt.GRABACION_DOCS / 'tiros.csv')
        mediciones = cc.leer_mediciones(csv_path)
        self.assertEqual(set(mediciones), {s['tanda'] for s in sesiones})
        marcas, esperado = {}, {}
        aleatorio = np.random.default_rng(42)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for s in sesiones:
                tanda = s['tanda']
                centros, tiro = cc.geometria_cancha(mediciones[tanda])
                if tanda == 1:
                    tiro[1] *= -1
                # Ubica el círculo en el piso, delante del tirador desde atrás.
                rumbo = tiro[:2] - centros[1, :2]
                distancia = mediciones[tanda][cc.CAMPO_DISTANCIA] / 100
                circulo = tiro + np.r_[distancia * rumbo / np.linalg.norm(rumbo), 0]
                puntos = tiro + aleatorio.uniform([-0.4, -0.35, 0.2], [0.4, 0.35, 2.2], (25, 133, 3))
                size = (1920, 1920)
                cuadros = 500 + np.arange(len(puntos)) * 2
                reloj_perfil = 9 + np.arange(len(puntos)) / 30
                marcas[str(tanda)] = {}
                for i, vista in enumerate(tt.VISTAS):
                    centro = centros[i]
                    objetivo = (tiro + circulo) / 2 + [0, 0, 1.0]
                    P, Q = proyectar_camara(centro, objetivo, 1380 + 80 * i, size)
                    if i == 0:
                        esperado[str(tanda)] = (puntos[:, :23] - centro) @ Q.T
                    xy = tr.project(P, puntos.reshape(-1, 3)).reshape(puntos.shape[:-1] + (2,))
                    ruta = base / 'cache' / str(tanda) / vista
                    ruta.mkdir(parents=True)
                    # Una traslación de 7 px entre la imagen original y la estabilizada.
                    H = np.eye(3)
                    H[0, 2] = 7
                    np.savez(ruta / 'homografias.npz', frames=cuadros, size=size,
                             homographies=np.repeat(H[None], len(cuadros), axis=0))
                    reloj = reloj_perfil + (s['desfase_atras_s'] if i else 0)
                    with (ruta / 'cuerpo.jsonl').open('w', encoding='utf-8') as archivo:
                        for frame, tiempo, uv in zip(cuadros, reloj, xy):
                            fila = {'frame': int(frame), 'time_s': tiempo, 'box': [0, 0, 100, 100],
                                    'points': (uv - [7, 0]).tolist(), 'scores': [1] * 133}
                            archivo.write(json.dumps(fila) + '\n')
                    marcas[str(tanda)][vista] = {
                        nombre: {'cuadro': int(cuadros[0]), 'xy': (tr.project(P, pos[None])[0] - [7, 0]).tolist()}
                        for nombre, pos in [('tiro', tiro), ('circulo', circulo)]
                    }
            marcas_path = base / 'marcas.json'
            cc.escribir_json(marcas_path, marcas)
            with patch.object(tt, 'OUT_DIR', base / 'cache'), patch.object(tt, 'CALIBRACION_DIR', base):
                tt.ejecutar_calibracion(sesiones, False, csv_path, marcas_path, 'ejemplo')
                informe = json.loads((base / 'ejemplo' / 'verificacion.json').read_text(encoding='utf-8'))
                for tanda, datos in informe['tandas'].items():
                    self.assertEqual(datos['verificacion']['estado'], 'aceptada')
                    self.assertEqual(datos['calibracion']['referencia'], 'exploratoria')
                    with np.load(base / 'ejemplo' / tanda / 'esqueleto_3d.npz') as esqueleto:
                        np.testing.assert_allclose(esqueleto['points'], esperado[tanda], atol=1e-5)
                        self.assertEqual(esqueleto['unidad_3d'].item(), 'm')
                self.assertEqual(len(informe['tandas']), 6)

                marcas['1']['perfil']['circulo'] = None
                cc.escribir_json(marcas_path, marcas)
                tt.ejecutar_calibracion(sesiones[:2], False, csv_path, marcas_path, 'cancha')
                informe = json.loads((base / 'cancha' / 'verificacion.json').read_text(encoding='utf-8'))
                sin_circulo, con_circulo = (informe['tandas'][str(t)] for t in (1, 2))
                self.assertEqual(sin_circulo['verificacion']['estado'], 'sin_verificar')
                self.assertEqual(sin_circulo['verificacion']['vistas_sin_circulo'], ['perfil'])
                self.assertEqual(sin_circulo['calibracion']['referencia'], 'exploratoria')
                self.assertEqual(con_circulo['calibracion']['referencia'], 'cuantitativa_piso')

                otro_csv = base / 'otras-medidas.csv'
                otro_csv.write_text(csv_path.read_text().replace(',80,Datos inventados', ',100,Datos inventados'), encoding='utf-8')
                tt.ejecutar_calibracion(sesiones[1:2], False, otro_csv, marcas_path, 'cancha')
                actual = json.loads((base / 'cancha' / 'verificacion.json').read_text(encoding='utf-8'))['tandas']['2']
                self.assertEqual(actual['verificacion']['estado'], 'rechazada')
                self.assertEqual(actual['calibracion']['referencia'], 'exploratoria')
                self.assertEqual(actual['focal_px'], con_circulo['focal_px'])


if __name__ == '__main__':
    unittest.main()
