"""Fase 4.1. Mismas partidas y columnas permitidas para cada comparación."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_selection import SelectPercentile, f_classif
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from distancias import ACTUALES, COORDENADAS, DIRECCION, ESTADO, caracteristicas
from exploracion import CONJUNTOS, SEMILLA, particionar
from limpieza import convertir

CLAVE = ["partida_id", "turno"]
CATEGORICAS = DIRECCION + ESTADO
BASICAS = COORDENADAS + CATEGORICAS + ACTUALES
ETAPAS = ("1 Básica", "2 Ampliada", "3 Selección", "4 Manhattan", "4 BFS")
RECONSTRUIDAS = ["vidas", "comida_restante", "pildoras_restantes"]


def desarrollo(base):
    """Descartar la prueba antes de construir matrices o leer las etiquetas."""
    asignacion = particionar(base)
    partes = []
    for conjunto in CONJUNTOS[:2]:
        ids = asignacion.loc[asignacion.conjunto == conjunto, "partida_id"]
        parte = base.loc[base.partida_id.isin(ids)].sort_values(CLAVE).reset_index(drop=True)
        if not parte.pierde_vida.isin(["0", "1", 0, 1]).all():
            raise ValueError("Etiqueta fuera del dominio.")
        parte["pierde_vida"] = parte.pierde_vida.astype(int)
        if parte.pierde_vida.nunique() != 2:
            raise ValueError(f"{conjunto} necesita ambas clases.")
        partes.append(parte)
    return tuple(partes)


def pliegues(train):
    y = train.pierde_vida
    grupos = train.partida_id
    cv = StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEMILLA)
    indices = list(cv.split(train, y, grupos))
    for ajuste, evaluacion in indices:
        if set(grupos.iloc[ajuste]) & set(grupos.iloc[evaluacion]):
            raise ValueError("Partidas repetidas entre ajuste y evaluación.")
        if any(y.iloc[i].nunique() != 2 for i in (ajuste, evaluacion)):
            raise ValueError("Cada fold necesita ambas clases para calcular ROC-AUC.")
    return indices


def matriz(parte, originales, planos, etapa):
    if etapa not in ETAPAS:
        raise ValueError("Etapa desconocida.")
    if etapa in ETAPAS[3:]:
        x = caracteristicas(parte, planos, etapa.split()[1])
    else:
        x = parte[BASICAS].copy()
        if etapa == ETAPAS[0]:
            # Recuperar el estado previo a las correcciones por historial.
            filas = originales.loc[originales.partida_id.str.strip().isin(
                parte.partida_id.astype(str).unique()), CLAVE + RECONSTRUIDAS].drop_duplicates()
            crudos = pd.DataFrame({c: convertir(c, filas[c]) for c in filas}).drop_duplicates()
            unidos = parte[CLAVE].merge(crudos, how="left", on=CLAVE, validate="1:1", indicator=True)
            if not unidos._merge.eq("both").all():
                raise ValueError("Faltan observaciones originales para la comparación básica.")
            for c in RECONSTRUIDAS:
                x[c] = unidos[c].to_numpy(dtype=float, na_value=np.nan)
    for c in CATEGORICAS:
        x[c] = x[c].astype(object).where(x[c].notna(), np.nan)
    return x


def construir_pipeline(x, modelo, escalar, seleccionar):
    """Todo estimador que aprende de los datos se clona dentro de cada fold."""
    numericas = [c for c in x if c not in CATEGORICAS]
    numeros = Pipeline([
        ("imputacion", SimpleImputer(strategy="median", keep_empty_features=True)),
        ("escala", StandardScaler() if escalar else "passthrough"),
    ])
    categorias = Pipeline([
        ("imputacion", SimpleImputer(strategy="most_frequent", keep_empty_features=True)),
        ("indicadores", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    columnas = ColumnTransformer([("num", numeros, numericas), ("cat", categorias, CATEGORICAS)])
    return Pipeline([
        ("columnas", columnas),
        ("seleccion", SelectPercentile(f_classif, percentile=75) if seleccionar else "passthrough"),
        ("modelo", modelo),
    ])
