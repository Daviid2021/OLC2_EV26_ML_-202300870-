"""Experimentos locales de GhostPredict. No se evalúa la prueba interna aquí."""
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import GridSearchCV
from sklearn.tree import DecisionTreeClassifier

from carga import CARPETA_LOCAL, cargar, empaquetar, guardar
from exploracion import SEMILLA
from integracion import integrar
from preprocesamiento import ETAPAS, construir_pipeline, desarrollo, matriz, pliegues

LOG, ARBOL, BOSQUE = "Regresión logística", "Árbol de decisión", "Random Forest"
MODELOS = (LOG, ARBOL, BOSQUE)
RUTA = Path(__file__).parent / "datos" / "fase4"
CONFIGURACIONES = {
    LOG: [dict(C=1.0, class_weight=None), dict(C=0.1, class_weight="balanced"),
          dict(C=10.0, class_weight="balanced")],
    ARBOL: [dict(max_depth=d, min_samples_leaf=m, max_leaf_nodes=h)
            for d, m, h in [(8, 20, 128), (12, 10, 512), (16, 5, 1024)]],
    BOSQUE: [dict(n_estimators=n, max_depth=d, max_features=f)
             for n, d, f in [(40, 10, "sqrt"), (60, 14, "log2"), (80, 18, 0.4)]],
}


def estimador(nombre):
    return {
        LOG: LogisticRegression(solver="liblinear", max_iter=1000, random_state=SEMILLA),
        ARBOL: DecisionTreeClassifier(random_state=SEMILLA),
        BOSQUE: RandomForestClassifier(random_state=SEMILLA, n_jobs=4),
    }[nombre]


def elegir_umbral(y, p):
    precision, recall, cortes = precision_recall_curve(y, p)
    suma = precision + recall
    f = np.divide(2*precision*recall, suma, out=np.zeros_like(suma), where=suma > 0)
    # El último punto de la curva no tiene umbral. Desempate por cercanía a 0.5.
    mejores = np.flatnonzero(f[:-1] == f[:-1].max())
    return float(cortes[mejores[np.argmin(abs(cortes[mejores]-0.5))]])


def metricas(y, p, umbral):
    pred = (p >= umbral).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return dict(umbral=umbral, accuracy=accuracy_score(y, pred),
                precision=precision_score(y, pred, zero_division=0),
                recall=recall_score(y, pred, zero_division=0),
                f1=f1_score(y, pred, zero_division=0), roc_auc=roc_auc_score(y, p),
                tn=tn, fp=fp, fn=fn, tp=tp)


def ajustar(x, y, folds, nombre, etapa):
    opciones = CONFIGURACIONES[nombre] if etapa in ETAPAS[3:] else CONFIGURACIONES[nombre][:1]
    grilla = [{"modelo__"+k: [v] for k, v in config.items()} for config in opciones]
    pipe = construir_pipeline(x, estimador(nombre), nombre == LOG, etapa in ETAPAS[2:])
    busqueda = GridSearchCV(pipe, grilla, scoring="roc_auc", cv=folds, refit=True,
                            n_jobs=1, error_score="raise")
    inicio = perf_counter()
    busqueda.fit(x, y)
    tiempo = perf_counter()-inicio
    resultados = busqueda.cv_results_
    registros = []
    for i, config in enumerate(opciones):
        registros.append(dict(modelo=nombre, etapa=etapa, semilla=SEMILLA,
                              configuracion=json.dumps(config, sort_keys=True),
                              elegida=i == busqueda.best_index_,
                              segundos_ajuste_medio=resultados["mean_fit_time"][i],
                              auc_media=resultados["mean_test_score"][i],
                              **{f"auc_fold_{j+1}": resultados[f"split{j}_test_score"][i]
                                 for j in range(len(folds))}))
    return busqueda.best_estimator_, registros, tiempo


def experimentar(base, originales, planos, nombres=MODELOS, progreso=lambda *args: None):
    if not nombres or not set(nombres).issubset(MODELOS) or len(nombres) != len(set(nombres)):
        raise ValueError("Selecciona clasificadores válidos sin repetir.")
    train, valid = desarrollo(base)
    folds = pliegues(train)
    y, v = train.pierde_vida, valid.pierde_vida
    referencia = DummyClassifier(strategy="most_frequent").fit(train[["vidas"]], y)
    p = referencia.predict_proba(valid[["vidas"]])[:, 1]
    filas = [dict(modelo="Clase mayoritaria", etapa="Referencia", semilla=SEMILLA,
                  f1_a_05=metricas(v, p, .5)["f1"], **metricas(v, p, .5))]
    registros, seleccion, candidato = [], [], None
    asignaciones = []
    for j, (_, indices) in enumerate(folds, start=1):
        asignaciones.extend(dict(partida_id=i, fold=j) for i in train.iloc[indices].partida_id.unique())
    total = len(ETAPAS)*len(nombres)
    for i, etapa in enumerate(ETAPAS):
        x = matriz(train, originales, planos, etapa)
        xv = matriz(valid, originales, planos, etapa)
        for j, nombre in enumerate(nombres):
            progreso((i*len(nombres)+j)/total, f"{etapa} · {nombre}")
            pipe, registros_cv, tiempo = ajustar(x, y, folds, nombre, etapa)
            registros.extend(registros_cv)
            elegido = next(r for r in registros_cv if r["elegida"])
            p = pipe.predict_proba(xv)[:, 1]
            umbral = elegir_umbral(v, p)
            resultado = metricas(v, p, umbral)
            filas.append(dict(modelo=nombre, etapa=etapa, semilla=SEMILLA, segundos=tiempo,
                              configuracion=elegido["configuracion"], auc_cv=elegido["auc_media"],
                              f1_a_05=f1_score(v, p >= .5, zero_division=0), **resultado))
            if etapa in ETAPAS[2:]:
                selector = pipe["seleccion"]
                seleccion.append(pd.DataFrame(dict(
                    variable=pipe["columnas"].get_feature_names_out(), incluida=selector.get_support(),
                    F=selector.scores_, etapa=etapa, modelo=nombre)))
            criterio = (resultado["f1"], resultado["roc_auc"])
            if candidato is None or criterio > candidato["criterio"]:
                candidato = dict(modelo=nombre, etapa=etapa, criterio=criterio, umbral=umbral,
                                 pipeline=pipe, columnas=list(x), semilla=SEMILLA, planos=planos,
                                 configuracion=elegido["configuracion"])
    progreso(1.0, "Validación terminada")
    informes = {"validacion": pd.DataFrame(filas), "configuraciones": pd.DataFrame(registros),
                "seleccion": pd.concat(seleccion, ignore_index=True), "folds": pd.DataFrame(asignaciones)}
    return candidato, informes


def ejecutar(datos, nombres=MODELOS, progreso=lambda *args: None):
    huella = guardar(datos).stem
    tablas, textos = cargar(datos)
    documento = textos["maze_layouts.json"]
    base = integrar(tablas, documento)["estados"]
    planos = {m["mapa_id"]: m["filas"] for m in documento["mapas"]}
    candidato, informes = experimentar(base, tablas["pacman_states.csv"], planos, nombres, progreso)
    candidato["huella"] = huella
    # Una ejecución parcial no debe reemplazar la comparación completa.
    serie = "completa" if set(nombres) == set(MODELOS) else "parcial_"+"".join(
        str(i) for i, n in enumerate(MODELOS) if n in nombres)
    destino = RUTA / huella / serie
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in informes.items():
        tabla.to_csv(destino / (nombre+".csv"), index=False, encoding="utf-8-sig")
    joblib.dump(candidato, destino / "candidato.joblib", compress=3)
    return destino, informes


if __name__ == "__main__":
    ruta, informes = ejecutar(empaquetar(CARPETA_LOCAL),
                              progreso=lambda avance, texto: print(f"{avance:.0%} {texto}", flush=True))
    print(informes["validacion"][["modelo", "etapa", "f1", "roc_auc", "umbral"]].to_string(index=False))
    print("Resultados en", ruta)
