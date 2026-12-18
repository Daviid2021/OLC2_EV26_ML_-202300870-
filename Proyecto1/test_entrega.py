"""Controles de entrega sin leer el paquete de desarrollo ni reevaluar la prueba."""
import json
import unittest
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from sklearn.pipeline import Pipeline

from evaluacion_final import DESTINO, huella, leer_resultado
from prediccion import estimar
from verificar_entrenamiento import ENTREGA, verificar_experimentos
from vista_laberinto import cargar_mapas, escenario, preparar_estado, valores_iniciales


class Entrega(unittest.TestCase):
    def test_versiones_del_modelo(self):
        for paquete, esperada in leer_resultado()["versiones"].items():
            with self.subTest(paquete=paquete):
                self.assertEqual(version(paquete), esperada)

    def test_consistencia_de_entregables(self):
        registro = json.loads((ENTREGA / "verificacion.json").read_text(encoding="utf-8"))
        for archivo, esperada in registro["sha256"].items():
            self.assertEqual(huella(ENTREGA / archivo), esperada, archivo)
        final = leer_resultado()
        self.assertEqual(final["modelo_sha256"], registro["sha256"]["candidato.joblib"])
        self.assertEqual(final["paquete_sha256"], registro["paquete_sha256"])
        ganador = verificar_experimentos(pd.read_csv(ENTREGA / "validacion.csv"),
                                        pd.read_csv(ENTREGA / "configuraciones.csv"))
        self.assertEqual((ganador.modelo, ganador.etapa), (final["modelo"], final["etapa"]))
        self.assertAlmostEqual(ganador.umbral, final["metricas"]["umbral"], places=12)
        for ruta in (ENTREGA / "validacion.pdf", DESTINO / "prueba.pdf"):
            self.assertTrue(ruta.read_bytes().startswith(b"%PDF-"), ruta.name)
        for archivo in ("prueba.csv", "errores_prueba.csv"):
            self.assertFalse(pd.read_csv(DESTINO / archivo).empty)
        self.assertTrue((Path(__file__).parent / "recursos/tablero/index.html").is_file())

    def test_inferencia_sin_ajuste_ni_campos_futuros(self):
        mapa = cargar_mapas()["M01"]
        posiciones = escenario(mapa)[0]
        valores = valores_iniciales(mapa)
        estado = preparar_estado(mapa, posiciones, valores)
        extras = dict(pierde_vida=1, partida_id=777, puntuacion_final=999, turno_evento=180,
                      semilla_simulacion=12, vidas_finales=0, resultado_final="derrota")
        filtrado = preparar_estado(mapa, posiciones, {**valores, **extras})
        self.assertEqual(estado, filtrado)
        self.assertTrue(set(extras).isdisjoint(leer_resultado()["entradas"]))
        with patch.object(Pipeline, "fit", side_effect=AssertionError("Ajuste en inferencia")):
            a = estimar(estado)
            b = estimar(filtrado)
        self.assertEqual(a["clase"], b["clase"])
        self.assertAlmostEqual(a["probabilidad"], b["probabilidad"], places=12)
