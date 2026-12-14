import unittest

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from distancias import DIRECCION, ESTADO, POSICIONES
from entrenamiento import CONFIGURACIONES, MODELOS, elegir_umbral, experimentar, metricas
from preprocesamiento import ETAPAS


def muestra():
    rng = np.random.default_rng(4)
    n = 180
    base = pd.DataFrame(dict(partida_id=np.repeat(range(1, 31), 6), turno=np.tile(range(6), 30),
                             pierde_vida=np.tile([0, 1], n//2), mapa_id="A",
                             vidas=rng.integers(1, 4, n), tiempo_poder=rng.integers(0, 14, n),
                             comida_restante=rng.integers(0, 20, n),
                             pildoras_restantes=rng.integers(0, 5, n), puntuacion=rng.integers(0, 500, n)))
    for personaje in POSICIONES:
        base[personaje+"_x"] = rng.integers(0, 5, n)
        base[personaje+"_y"] = rng.integers(0, 5, n)
    for campo in DIRECCION:
        base[campo] = rng.choice(list("NSEO"), n)
    for campo in ESTADO:
        base[campo] = rng.choice(["normal", "vulnerable"], n)
    return base, base.astype("string"), {"A": ["....."]*5}


class Experimentos(unittest.TestCase):
    def test_umbral_validacion(self):
        y = np.array([0, 1, 0, 1, 1])
        p = np.array([.1, .4, .5, .6, .8])
        corte = elegir_umbral(y, p)
        self.assertEqual(corte, .4)
        self.assertEqual(metricas(y, p, corte)["f1"], max(f1_score(y, p >= u) for u in p))
        self.assertEqual(metricas(y, p, corte)["fp"], 1)

    def test_experimento_completo(self):
        progreso = []
        candidato, informes = experimentar(*muestra(), progreso=lambda a, t: progreso.append(a))
        self.assertEqual(progreso, sorted(progreso))
        self.assertEqual(progreso[-1], 1)
        tabla = informes["validacion"]
        self.assertEqual(len(tabla), 16)
        self.assertEqual(tabla.iloc[0].roc_auc, .5)
        self.assertEqual(candidato["criterio"][0], tabla.iloc[1:].f1.max())
        self.assertEqual(candidato["columnas"], list(candidato["pipeline"].feature_names_in_))
        self.assertNotIn("partida_id", candidato["columnas"])
        self.assertEqual(informes["folds"].partida_id.nunique(), 21)
        self.assertEqual(len(informes["folds"]), 21)
        self.assertEqual(set(informes["folds"].fold), {1, 2, 3})
        config = informes["configuraciones"]
        for nombre in MODELOS:
            self.assertGreaterEqual(len(CONFIGURACIONES[nombre]), 3)
            for etapa in ETAPAS:
                grupo = config[(config.modelo == nombre) & (config.etapa == etapa)]
                self.assertEqual(grupo.elegida.sum(), 1)
                if etapa in ETAPAS[3:]:
                    self.assertGreaterEqual(grupo.configuracion.nunique(), 3)
                self.assertTrue(grupo.auc_media.between(0, 1).all())
        self.assertTrue(informes["seleccion"].incluida.any())
        self.assertTrue((~informes["seleccion"].incluida).any())
