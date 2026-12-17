import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import joblib
import pandas as pd
from streamlit.testing.v1 import AppTest

from carga import CARPETA_LOCAL
from distancias import caracteristicas, vecinos
from evaluacion_final import DESTINO
from prediccion import estimar
from vista_laberinto import cargar_mapas, escenario, preparar_estado, valores_iniciales


def abrir():
    return AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=180).run()


class Prediccion(unittest.TestCase):
    def test_mismo_pipeline_en_cinco_mapas(self):
        modelo = joblib.load(DESTINO / "modelo.joblib")
        clases = set()
        for mapa in cargar_mapas().values():
            posiciones = escenario(mapa)[0]
            for cerca in (False, True):
                if cerca:
                    adyacente = next(vecinos(mapa["filas"], *posiciones["Pac-Man"]))
                    for nombre in mapa["inicio_fantasmas"]:
                        posiciones[nombre] = adyacente
                estado = preparar_estado(mapa, posiciones, valores_iniciales(mapa))
                x = caracteristicas(pd.DataFrame([estado]), modelo["planos"], "BFS")
                esperado = modelo["pipeline"].predict_proba(x)[0, 1]
                resultado = estimar(estado)
                self.assertAlmostEqual(resultado["probabilidad"], esperado, places=12)
                self.assertEqual(resultado["clase"], int(esperado >= modelo["umbral"]))
                clases.add(resultado["clase"])
        self.assertEqual(clases, {0, 1})

    def test_integridad_antes_de_deserializar(self):
        with TemporaryDirectory() as carpeta, patch("prediccion.joblib.load") as cargar:
            destino = Path(carpeta)
            (destino / "prueba.json").write_bytes((DESTINO / "prueba.json").read_bytes())
            (destino / "modelo.joblib").write_bytes(b"incompleto")
            with self.assertRaisesRegex(ValueError, "cambió"):
                estimar({}, destino)
            cargar.assert_not_called()

    def test_resultado_se_invalida_al_editar(self):
        app = abrir()
        app.sidebar.radio[0].set_value("Predicción").run()
        app.button[-1].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertIn("Clase 0", app.subheader[-1].value)
        self.assertEqual(app.metric[-1].value, "41.16%")
        app.number_input(key="M01_tiempo_poder").set_value(2).run()
        self.assertTrue(app.button[-1].disabled)
        self.assertEqual(len(app.metric), 2)
        app.button[0].click().run()
        with patch("prediccion.estimar", side_effect=FileNotFoundError):
            app.button[-1].click().run()
            self.assertIn("modelo.joblib", app.error[0].value)
            self.assertFalse(app.exception)

    def test_navegacion_sin_datos(self):
        app = abrir()
        for vista in ("Exploración", "Entrenamiento", "Evaluación", "Predicción", "Datos"):
            app.sidebar.radio[0].set_value(vista).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.header[0].value, vista)
            if vista in ("Exploración", "Entrenamiento"):
                self.assertIn("Integrar y validar", app.info[0].value)

    @unittest.skipUnless(CARPETA_LOCAL.is_dir(), "Requiere paquete de desarrollo")
    def test_navegar_con_paquete_integrado(self):
        app = abrir()
        app.checkbox[0].check().run()
        app.button[0].click().run()
        self.assertFalse(app.exception)
        huella = app.session_state["paquete_integrado"]
        for vista in ("Entrenamiento", "Exploración", "Predicción", "Datos"):
            app.sidebar.radio[0].set_value(vista).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual(app.session_state["paquete_integrado"], huella)
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertNotIn("paquete_integrado", app.session_state)
        self.assertNotIn("datos_integrados", app.session_state)
