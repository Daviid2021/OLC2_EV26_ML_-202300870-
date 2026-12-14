import unittest

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier

from preprocesamiento import (BASICAS, CATEGORICAS, ETAPAS, construir_pipeline,
                              desarrollo, matriz, pliegues)


class Preparacion(unittest.TestCase):
    def test_partidas_aisladas(self):
        base = pd.DataFrame({"partida_id": np.repeat(range(1, 101), 4), "turno": [0, 1, 2, 3]*100,
                             "pierde_vida": ["0", "1"]*200})
        train, valid = desarrollo(base)
        self.assertEqual((train.partida_id.nunique(), valid.partida_id.nunique()), (70, 15))
        self.assertFalse(set(train.partida_id) & set(valid.partida_id))
        reserva = ~base.partida_id.isin(set(train.partida_id) | set(valid.partida_id))
        base.loc[reserva, "pierde_vida"] = "no disponible"
        for a, b in zip(desarrollo(base), (train, valid)):
            pd.testing.assert_frame_equal(a, b)
        folds = pliegues(train)
        self.assertEqual(len(folds), 3)
        for a, b in folds:
            self.assertFalse(set(train.iloc[a].partida_id) & set(train.iloc[b].partida_id))
        self.assertEqual(sorted(np.concatenate([b for _, b in folds])), list(range(len(train))))

    def test_comparacion_basica(self):
        fila = dict.fromkeys(BASICAS, 1)
        base = pd.DataFrame([fila]).assign(partida_id=7, turno=0, pierde_vida=1, hist_muerte=0, vidas=3)
        crudos = base.astype("string").assign(vidas="-5")
        simple = matriz(base, crudos, {}, ETAPAS[0])
        limpia = matriz(base, crudos, {}, ETAPAS[1])
        self.assertTrue(pd.isna(simple.vidas.iloc[0]))
        self.assertEqual(limpia.vidas.iloc[0], 3)
        self.assertEqual(list(simple), BASICAS)
        self.assertEqual(list(limpia), BASICAS)

    def test_ajuste_solo_en_entrenamiento(self):
        x = pd.DataFrame({c: ["N", "S", "N", "S"] for c in CATEGORICAS})
        x["vidas"] = [1, 2, np.nan, 999]
        pipe = construir_pipeline(x, DummyClassifier(), True, False)
        pipe.fit(x.iloc[:3], [0, 1, 0])
        pipe.predict(x.iloc[3:].assign(direccion="desconocida"))
        num = pipe["columnas"].named_transformers_["num"]
        self.assertEqual(num["imputacion"].statistics_[0], 1.5)
        self.assertEqual(num["escala"].mean_[0], 1.5)
