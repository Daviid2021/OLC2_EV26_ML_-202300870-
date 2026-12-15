import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from entrenamiento import CONFIGURACIONES, MODELOS
from preprocesamiento import ETAPAS
from verificar_entrenamiento import comparar_repeticion, verificar_experimentos, verificar_folds


class Verificacion(unittest.TestCase):
    def test_repeticion_con_tolerancia_solo_en_cv(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta)
            tabla = pd.DataFrame([dict(auc_media=.85, segundos=10, f1=.71, tp=100)])
            tabla.to_csv(ruta/"control.csv", index=False)
            nuevo = tabla.assign(auc_media=.85000003, segundos=18)
            delta = comparar_repeticion(ruta, {"control": nuevo})
            self.assertAlmostEqual(delta["control.auc_media"], 3e-8)
            for alterado in [nuevo.assign(auc_media=.85001), nuevo.assign(f1=.71001), nuevo.assign(tp=101)]:
                with self.assertRaises(AssertionError):
                    comparar_repeticion(ruta, {"control": alterado})

    def test_folds_duplicados(self):
        train = pd.DataFrame({"partida_id": [1, 2]})
        registro = pd.DataFrame({"partida_id": [1, 2, 2], "fold": [1, 2, 3]})
        with self.assertRaisesRegex(ValueError, "exactamente una vez"):
            verificar_folds(train, registro)

    def test_configuraciones_y_auc(self):
        resultados = [dict(modelo="Clase mayoritaria", etapa="Referencia", semilla=2026)]
        ajustes = []
        for modelo in MODELOS:
            for etapa in ETAPAS:
                configs = CONFIGURACIONES[modelo]
                for i, config in enumerate(configs if etapa in ETAPAS[3:] else configs[:1]):
                    datos = dict(modelo=modelo, etapa=etapa, semilla=2026,
                                 configuracion=json.dumps(config, sort_keys=True))
                    ajustes.append(dict(**datos, elegida=i==0, auc_media=.7,
                                        auc_fold_1=.7, auc_fold_2=.8, auc_fold_3=.6))
                    if i == 0:
                        resultados.append(dict(**datos, f1=.6, roc_auc=.7, auc_cv=.7))
        tabla, cv = pd.DataFrame(resultados), pd.DataFrame(ajustes)
        verificar_experimentos(tabla, cv)
        with self.assertRaises(ValueError):
            verificar_experimentos(tabla, cv.iloc[:-1])
        with self.assertRaises(ValueError):
            verificar_experimentos(tabla, cv.assign(auc_fold_1=.1))
        with self.assertRaises(ValueError):
            verificar_experimentos(tabla.iloc[:-1], cv)
