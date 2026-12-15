import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from streamlit.testing.v1 import AppTest

from vista_evaluacion import ENTREGA, ganador, leer_validacion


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
        app.main.radio[0].set_value("ROC-AUC").run()
        app.selectbox[0].set_value("4 Manhattan").run()
        app.checkbox[0].check().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        tabla = app.dataframe[0].value
        self.assertEqual(len(tabla), 4)
        self.assertEqual(set(tabla["Etapa"]), {"Referencia", "4 Manhattan"})
        self.assertIn(mejor.modelo, app.subheader[0].value)
