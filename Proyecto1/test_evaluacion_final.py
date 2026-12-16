import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from evaluacion_final import DESTINO, evaluar, guardar_una_vez, huella, leer_resultado, seleccionar_prueba
from preprocesamiento import desarrollo


class PruebaFinal(unittest.TestCase):
    def test_reportes_guardados(self):
        informe = leer_resultado()
        resumen = pd.read_csv(DESTINO / "prueba.csv").iloc[0]
        grupos = pd.read_csv(DESTINO / "errores_prueba.csv")
        self.assertEqual(grupos.partidas.sum(), informe["partidas"])
        self.assertEqual(informe["estados"], sum(int(resumen[c]) for c in ["tn", "fp", "fn", "tp"]))
        for campo, valor in informe["metricas"].items():
            self.assertAlmostEqual(resumen[campo], valor)
        for c in ["tn", "fp", "fn", "tp"]:
            self.assertEqual(grupos[c].sum(), informe["metricas"][c])
        self.assertTrue((DESTINO / "prueba.pdf").read_bytes().startswith(b"%PDF"))

    def test_interfaz_solo_consulta(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=40).run()
        with patch("evaluacion_final.evaluar", side_effect=AssertionError("Evaluación repetida")):
            app.sidebar.radio[0].set_value("Evaluación").run()
            app.radio(key="vista_validacion").set_value("Prueba interna").run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(len(app.get("download_button")), 3)
            self.assertEqual(app.metric[3].value, "70.08%")
            self.assertEqual(app.dataframe[0].value.iloc[:, 1:].values.tolist(), [[10449, 2080], [1648, 4366]])
            app.selectbox[0].set_value("M05").run()
            self.assertEqual([m.value for m in app.metric[-2:]], ["539", "414"])
            self.assertEqual(app.metric[3].value, "70.08%")

    def test_partidas_independientes(self):
        base = pd.DataFrame({"partida_id": list(range(1, 101))*2, "turno": [0]*100+[1]*100,
                             "pierde_vida": [0]*100+[1]*100})
        train, valid = desarrollo(base)
        prueba = seleccionar_prueba(base, train, valid)
        self.assertEqual(prueba.partida_id.nunique(), 15)
        self.assertFalse(set(prueba.partida_id) & set(train.partida_id))
        self.assertFalse(set(prueba.partida_id) & set(valid.partida_id))
        with self.assertRaises(ValueError):
            seleccionar_prueba(base, pd.concat([train, prueba.iloc[:1]]), valid)

    def test_recuperacion_sin_repetir(self):
        with TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            modelo = ruta / "modelo.joblib"
            modelo.write_bytes(b"ejemplo")
            reporte = {"modelo_sha256": huella(modelo)}
            guardar_una_vez(ruta, lambda: reporte)
            with self.assertRaises(FileExistsError):
                guardar_una_vez(ruta, lambda: self.fail("Se repitió la prueba"))
            with patch("evaluacion_final.empaquetar", side_effect=AssertionError):
                self.assertEqual(evaluar(ruta), reporte)
            modelo.write_bytes(b"otro")
            with self.assertRaises(ValueError):
                evaluar(ruta)

    def test_interrupcion_bloquea_otra_ejecucion(self):
        with TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            def interrumpir():
                raise RuntimeError("interrumpido")
            with self.assertRaises(RuntimeError):
                guardar_una_vez(ruta, interrumpir)
            with self.assertRaisesRegex(RuntimeError, "interrumpida"):
                evaluar(ruta)
