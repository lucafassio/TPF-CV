import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import analisis_auto
from suelta_rfdetr import crear_estimador, estimar_desde_video


class SueltaOpcionalTest(unittest.TestCase):
    def probar(self, estimador, *, cuadro_suelta=None, error_habitual=None, vista='perfil',
               metodo_habitual='pelota', resultados=None, reutilizar=False):
        imagen = np.zeros((80, 60, 3), dtype=np.uint8)
        captura = Mock()
        posicion = 0

        def avanzar():
            nonlocal posicion
            posicion += 1
            return True

        captura.grab.side_effect = avanzar
        captura.get.side_effect = lambda propiedad: {
            cv2.CAP_PROP_FPS: 60, cv2.CAP_PROP_FRAME_COUNT: 30,
            cv2.CAP_PROP_POS_FRAMES: posicion,
        }[propiedad]
        captura.retrieve.return_value = (True, imagen)
        captura.read.return_value = (True, imagen)
        detector = Mock(return_value=[[0, 0, 60, 80]])
        cuerpo = Mock(return_value=(np.ones((1, 133, 2)), np.ones((1, 133))))
        modelos_cargados = analisis_auto.ModelosAnalisis((detector, cuerpo, Mock()), (Mock(), 'cpu'), Mock())
        with (
            patch('cv2.VideoCapture', return_value=captura),
            patch('demo_rodilla.cargar_modelos', return_value=(detector, cuerpo)) as cargar,
            patch('demo_perfil.analizar', return_value=(None, dict(resultados or {}))) as chequeos,
            patch.object(analisis_auto, '_cargar_pelota') as cargar_pelota,
            patch.object(analisis_auto, '_pelotas', return_value=[]),
            patch.object(analisis_auto, 'clasificar_vista', return_value=vista),
            patch.object(analisis_auto, 'detectar_suelta', return_value=(0.1, 'pose'),
                         side_effect=error_habitual) as habitual,
            patch.object(analisis_auto, '_refinar_suelta', return_value=(0.2, metodo_habitual)) as refinamiento,
        ):
            salida = analisis_auto.analizar_video('tiro.mp4', 'derecha', modelos=Path('modelos'),
                                                   estimador_suelta=estimador, cuadro_suelta=cuadro_suelta,
                                                   modelos_cargados=modelos_cargados if reutilizar else None)
            if reutilizar:
                cargar.assert_not_called()
                cargar_pelota.assert_not_called()
                self.assertIs(chequeos.call_args.kwargs['modelos_cargados'], modelos_cargados.poses)
                self.assertIs(chequeos.call_args.kwargs['pelota_mano'], modelos_cargados.pelota_mano)
        self.assertEqual(captura.retrieve.call_count, 5)
        captura.read.assert_not_called()
        return salida, chequeos, habitual, refinamiento

    def test_estimacion_experimental_llega_a_los_chequeos(self):
        estimador = Mock(return_value=15)
        salida, chequeos, habitual, refinamiento = self.probar(estimador, reutilizar=True)
        self.assertEqual((salida['suelta'], salida['metodo_suelta']), (0.25, 'pelota-rfdetr'))
        self.assertEqual(chequeos.call_args.args[2], 0.25)
        self.assertTrue(chequeos.call_args.kwargs['llegada_con_rfdetr'])
        estimador.assert_called_once()
        habitual.assert_not_called()
        refinamiento.assert_not_called()

    def test_default_y_abstencion_usan_el_flujo_habitual(self):
        for estimador in (None, Mock(return_value=None)):
            with self.subTest(estimador=estimador):
                salida, chequeos, habitual, refinamiento = self.probar(estimador)
                self.assertEqual((salida['suelta'], salida['metodo_suelta']), (0.2, 'pelota'))
                self.assertEqual(chequeos.call_args.args[2], 0.2)
                self.assertFalse(chequeos.call_args.kwargs['llegada_con_rfdetr'])
                habitual.assert_called_once()
                refinamiento.assert_called_once()

    def test_marca_manual_llega_a_los_chequeos_sin_usar_estimadores(self):
        estimador = Mock()
        salida, chequeos, habitual, refinamiento = self.probar(estimador, cuadro_suelta=0)
        self.assertEqual((salida['suelta'], salida['metodo_suelta']), (0, 'manual'))
        self.assertEqual(chequeos.call_args.args[2], 0)
        self.assertFalse(chequeos.call_args.kwargs['llegada_con_rfdetr'])
        estimador.assert_not_called()
        habitual.assert_not_called()
        refinamiento.assert_not_called()

    def test_los_avisos_sensibles_exigen_rfdetr_o_marca_manual(self):
        for vista, sensibles, otro in (
            ('perfil', ('codo-estirado', 'liberacion-frente'), 'rodilla'),
            ('atras', ('brazo-aro',), 'codo-cuerpo'),
        ):
            resultados = {clave: ('corregir', 12.0, 'Ajustá el gesto') for clave in (*sensibles, otro)}
            for metodo, estimador, cuadro in (
                ('pelota-rfdetr', Mock(return_value=15), None),
                ('manual', None, 0),
                ('pelota', None, None),
                ('pose', Mock(return_value=None), None),
            ):
                with self.subTest(vista=vista, metodo=metodo):
                    salida, *_ = self.probar(estimador, cuadro_suelta=cuadro, vista=vista,
                                             metodo_habitual=metodo, resultados=resultados)
                    self.assertEqual(salida['metodo_suelta'], metodo)
                    self.assertEqual(salida['resultados'].keys(), resultados.keys())
                    self.assertEqual(salida['resultados'][otro], resultados[otro])
                    for clave in sensibles:
                        if metodo in ('pelota', 'pose'):
                            estado, valor, detalle = salida['resultados'][clave]
                            self.assertEqual((estado, valor), ('NA', None))
                            self.assertIn('método de respaldo', detalle)
                        else:
                            self.assertEqual(salida['resultados'][clave], resultados[clave])

    def test_rechaza_marca_manual_fuera_del_video(self):
        for cuadro in (-1, 30, 0.5, True):
            with self.subTest(cuadro=cuadro), self.assertRaisesRegex(ValueError, 'cuadro de suelta manual'):
                self.probar(None, cuadro_suelta=cuadro)

    def test_ambos_estimadores_sin_marca_dejan_fallar_el_analisis(self):
        with self.assertRaisesRegex(ValueError, 'No se pudo ubicar la suelta'):
            self.probar(Mock(return_value=None), error_habitual=ValueError('No se pudo ubicar la suelta'))

    def test_rfdetr_requiere_cuda(self):
        with self.assertRaisesRegex(ValueError, 'requiere --dispositivo cuda'):
            crear_estimador('pesos.pth', 'cpu')

    def test_ultimo_lote_de_un_cuadro(self):
        captura = Mock()
        captura.get.return_value = 16.67
        captura.read.return_value = (True, np.zeros((20, 20, 3), dtype=np.uint8))
        deteccion = Mock(xyxy=np.array([[1, 1, 4, 4], [2, 2, 4, 4]]),
                         confidence=np.array([0.8, 0.9]), class_id=np.array([0, 1]))
        modelo = Mock()
        modelo.predict.side_effect = [[deteccion, deteccion], deteccion]
        with patch('suelta_rfdetr.estimar_suelta', return_value=1) as estimar:
            resultado = estimar_desde_video(modelo, 2, captura, 'derecha', lambda _: None, Mock(), 3)
        self.assertEqual(resultado, 1)
        filas, _ = estimar.call_args.args
        self.assertEqual([f['frame'] for f in filas], [0, 1, 2])
        self.assertEqual(filas[-1]['ball'], [[1, 1, 4, 4, 0.8, 0]])


if __name__ == '__main__':
    unittest.main()
