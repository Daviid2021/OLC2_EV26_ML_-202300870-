import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from streamlit.testing.v1 import AppTest

from vista_evaluacion import ENTREGA, ganador, leer_validacion
from errores_validacion import agrupar, comprobar, leer_grupos, resumir


class EvaluacionValidacion(unittest.TestCase):
    def test_desempate_y_referencia(self):
        tabla = pd.DataFrame([
            dict(modelo="Referencia", etapa="Referencia", f1=.9, roc_auc=.5),
            dict(modelo="A", etapa="1 Básica", f1=.7, roc_auc=.8),
            dict(modelo="B", etapa="4 BFS", f1=.7, roc_auc=.85),
            dict(modelo="C", etapa="4 BFS", f1=.6, roc_auc=.95),
        ])
        self.assertEqual(ganador(tabla).modelo, "B")

    def test_csv_modificado(self):
        with TemporaryDirectory() as directorio:
            ruta = Path(directorio)
            (ruta / "verificacion.json").write_bytes((ENTREGA / "verificacion.json").read_bytes())
            (ruta / "validacion.csv").write_bytes(b"archivo alterado")
            with self.assertRaisesRegex(ValueError, "cambió"):
                leer_validacion(ruta)

    def test_interfaz_sin_cargar_paquete(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=40).run()
        app.sidebar.radio[0].set_value("Evaluación").run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(len(app.metric), 5)
        self.assertEqual(len(app.get("arrow_vega_lite_chart")), 2)
        self.assertEqual(len(app.dataframe[0].value), 16)
        _, mejor, _ = leer_validacion()
        self.assertIn(mejor.modelo, app.subheader[0].value)
        self.assertEqual(app.metric[3].value, f"{mejor.f1:.2%}")
        app.radio(key="metrica_validacion").set_value("ROC-AUC").run()
        app.selectbox[0].set_value("4 Manhattan").run()
        app.checkbox[0].check().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        tabla = app.dataframe[0].value
        self.assertEqual(len(tabla), 4)
        self.assertEqual(set(tabla["Etapa"]), {"Referencia", "4 Manhattan"})
        self.assertIn(mejor.modelo, app.subheader[0].value)


class ErroresValidacion(unittest.TestCase):
    def test_umbral_inclusivo_y_clase_ausente(self):
        estados = pd.DataFrame(dict(partida_id=[1, 1, 2, 2], turno=[0, 1, 0, 1],
                                    mapa_id=["A", "A", "B", "B"], estrategia="evasivo",
                                    pierde_vida=[0, 0, 1, 1]))
        grupos = agrupar(estados, [.1, .5, .4, .5], .5)
        self.assertEqual(grupos[["tn", "fp", "fn", "tp"]].values.tolist(), [[1, 1, 0, 0], [0, 0, 1, 1]])
        tasas = resumir(grupos, "mapa_id")
        self.assertTrue(pd.isna(tasas.loc["A", "tasa_fn"]))
        self.assertTrue(pd.isna(tasas.loc["B", "tasa_fp"]))
        self.assertEqual(tasas.loc["B", "tasa_fn"], .5)

    def test_desglose_verificado(self):
        _, _, ficha = leer_validacion()
        grupos = leer_grupos(ficha)
        for campo in ("mapa_id", "estrategia"):
            resumen = resumir(grupos, campo)
            self.assertEqual(resumen.estados.sum(), ficha["estados_validacion"])
            self.assertEqual(resumen.partidas.sum(), ficha["partidas_validacion"])
        with self.assertRaises(ValueError):
            comprobar(grupos.assign(fp=grupos.fp+1), ficha)

    def test_filtros_en_interfaz(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=40).run()
        app.sidebar.radio[0].set_value("Evaluación").run()
        app.radio(key="vista_validacion").set_value("Análisis de errores").run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(app.dataframe[0].value.iloc[:, 1:].values.tolist(), [[10164, 2107], [1486, 4511]])
        self.assertEqual(len(app.get("arrow_vega_lite_chart")), 2)
        app.selectbox[0].set_value("M01").run()
        self.assertEqual([m.value for m in app.metric], ["420", "314"])
        app.selectbox[1].set_value("aleatorio").run()
        self.assertEqual([m.value for m in app.metric], ["84", "53"])
        self.assertEqual(len(app.get("arrow_vega_lite_chart")), 0)
        self.assertFalse(app.exception)
