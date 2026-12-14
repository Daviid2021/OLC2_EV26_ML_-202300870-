"""Particiones por partida y análisis descriptivo exclusivo del entrenamiento."""
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.feature_selection import f_classif
from sklearn.model_selection import train_test_split

from distancias import NOMBRES, calcular_distancias, caracteristicas
from carga import CARPETA_LOCAL, auditar, cargar, empaquetar, guardar

SEMILLA = 2026
CONJUNTOS = ("Entrenamiento", "Validación", "Prueba")


def particionar(base):
    if base.partida_id.isna().any() or base.duplicated(["partida_id", "turno"]).any():
        raise ValueError("Se requieren estados únicos con partida identificada.")
    ids = sorted(base.partida_id.unique())
    if len(ids) < 7:
        raise ValueError("Se necesitan al menos siete partidas para esta partición.")
    train, resto = train_test_split(ids, test_size=0.30, random_state=SEMILLA)
    valid, prueba = train_test_split(resto, test_size=0.50, random_state=SEMILLA)
    grupos = dict(zip(CONJUNTOS, (train, valid, prueba)))
    if any(set(a) & set(b) for a, b in combinations(grupos.values(), 2)):
        raise ValueError("Las particiones comparten partidas.")
    return pd.DataFrame([{"partida_id": i, "conjunto": nombre, "semilla": SEMILLA}
                         for nombre, lista in grupos.items() for i in sorted(lista)])


def resumen_particiones(base, registro):
    if not registro.partida_id.is_unique or set(registro.partida_id) != set(base.partida_id):
        raise ValueError("La asignación de partidas no coincide con los estados.")
    totales = base.groupby("partida_id").size()
    tabla = registro.assign(estados=registro.partida_id.map(totales))
    resumen = tabla.groupby("conjunto").agg(partidas=("partida_id", "size"), estados=("estados", "sum"))
    return resumen.reindex(CONJUNTOS).assign(porcentaje=lambda t: 100*t.partidas/len(registro))


def por_grupo(train, campo):
    resumen = train.groupby(campo, dropna=False).agg(
        partidas=("partida_id", "nunique"), estados=("pierde_vida", "size"),
        positivos=("pierde_vida", "sum"), tasa=("pierde_vida", "mean"))
    resumen["negativos"] = resumen.estados - resumen.positivos
    return resumen


def comparar(train, planos):
    d = calcular_distancias(train, planos)
    m, b = d["Manhattan"], d["BFS"]
    diferencia = b-m
    if (diferencia < 0).any():
        raise ValueError("La distancia ortogonal excede el camino mínimo.")
    return pd.DataFrame({"fantasma": NOMBRES, "Manhattan": m.mean(axis=0), "BFS": b.mean(axis=0),
                         "diferencia_media": diferencia.mean(axis=0),
                         "subestimacion_pct": 100*(diferencia > 0).mean(axis=0),
                         "diferencia_maxima": diferencia.max(axis=0)})


def comparar_por_mapa(train, planos):
    tablas = []
    for mapa, grupo in train.groupby("mapa_id", observed=True):
        datos = comparar(grupo, planos)
        datos.insert(0, "mapa_id", mapa)
        datos.insert(1, "estados", len(grupo))
        tablas.append(datos)
    return pd.concat(tablas, ignore_index=True)


def relevancia(x, y):
    """ANOVA descriptivo. No persiste un filtro ni elige variables de los folds."""
    if not x.index.equals(y.index) or set(y.unique()) != {0, 1}:
        raise ValueError("Se requieren ambas clases y los mismos índices.")
    codificado = pd.get_dummies(x, dtype=float).astype(float)
    if codificado.isna().any(axis=None):
        raise ValueError("Faltan entradas observables para el análisis ANOVA.")
    activas = codificado.nunique() > 1
    puntajes = pd.Series(np.nan, index=codificado.columns, name="F")
    if activas.any():
        puntajes.loc[activas] = f_classif(codificado.loc[:, activas], y)[0]
    return puntajes.rename_axis("variable").reset_index().sort_values("F", ascending=False)


def analizar(train, planos):
    train = train.copy()
    train["pierde_vida"] = train.pierde_vida.astype(int)
    x = caracteristicas(train, planos)
    nuevas = x.columns.difference(train.columns)
    train = train.join(x[nuevas])
    correlaciones = train[list(x.select_dtypes("number").columns) + ["pierde_vida"]].corr()
    return train, comparar(train, planos), relevancia(x, train.pierde_vida), correlaciones


def preparar_eda(base, tablas, textos):
    registro = particionar(base)
    resumen = resumen_particiones(base, registro)
    ids = registro.loc[registro.conjunto == "Entrenamiento", "partida_id"]
    train = base.loc[base.partida_id.isin(ids)]
    originales = {k: t.loc[t.partida_id.astype(int).isin(ids)] for k, t in tablas.items()}
    planos = {m["mapa_id"]: m["filas"] for m in textos["maze_layouts.json"]["mapas"]}
    analisis = (*analizar(train, planos), comparar_por_mapa(train, planos))
    return registro, resumen, analisis, auditar(originales)


def exportar_local():
    from integracion import integrar

    datos = empaquetar(CARPETA_LOCAL)
    huella = guardar(datos).stem
    tablas, textos = cargar(datos)
    base = integrar(tablas, textos["maze_layouts.json"])["estados"]
    registro, resumen, analisis, calidad = preparar_eda(base, tablas, textos)
    train, comparacion, ranking, corr, por_mapa = analisis
    destino = Path(__file__).parent / "datos" / "fase3" / huella
    destino.mkdir(parents=True, exist_ok=True)
    informes = {"particiones": registro, "resumen": resumen.reset_index(),
                "distancias_por_mapa": por_mapa,
                "distancias": comparacion, "anova": ranking, "correlaciones": corr.reset_index(names="variable"),
                "fuentes": calidad[0], "variables": calidad[1],
                "descriptivos": train.select_dtypes("number").describe().T.reset_index(names="variable")}
    for campo in ("mapa_id", "estrategia", "amenazas_a_4", "pierde_vida"):
        informes[campo] = por_grupo(train, campo).reset_index()
    for nombre, tabla in informes.items():
        tabla.to_csv(destino / (nombre+".csv"), index=False, encoding="utf-8-sig")
    print(resumen)
    print("Resultados en", destino)


if __name__ == "__main__":
    exportar_local()
