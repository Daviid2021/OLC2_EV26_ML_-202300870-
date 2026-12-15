"""Comprueba la ejecución completa con el paquete local, sin ajuste ni prueba final."""
import json
from hashlib import sha256
from importlib.metadata import version
from argparse import ArgumentParser
from pathlib import Path
from platform import python_version

import joblib
import numpy as np
import pandas as pd

from carga import CARPETA_LOCAL, cargar, empaquetar
from entrenamiento import CONFIGURACIONES, MODELOS, RUTA, SEMILLA, estimador, experimentar, metricas
from integracion import integrar
from preprocesamiento import ETAPAS, desarrollo, matriz, pliegues

ENTREGA = Path(__file__).parent / "entregables" / "entrenamiento"
TOLERANCIA_CV = 1e-6


def verificar_folds(train, registro):
    if not registro.partida_id.is_unique or set(registro.partida_id) != set(train.partida_id):
        raise ValueError("El registro de folds debe cubrir cada partida de entrenamiento exactamente una vez.")
    for numero, (_, indices) in enumerate(pliegues(train), 1):
        esperadas = set(train.iloc[indices].partida_id)
        registradas = set(registro.loc[registro.fold == numero, "partida_id"])
        if esperadas != registradas:
            raise ValueError(f"El fold {numero} difiere de la partición reproducida.")


def verificar_experimentos(resultados, ajustes):
    claves = ["modelo", "etapa"]
    candidatos = resultados[resultados.etapa != "Referencia"]
    esperadas = {(m, e) for m in MODELOS for e in ETAPAS}
    if (len(resultados) != len(esperadas)+1 or candidatos.duplicated(claves).any()
            or set(zip(candidatos.modelo, candidatos.etapa)) != esperadas
            or set(zip(ajustes.modelo, ajustes.etapa)) != esperadas):
        raise ValueError("Comparación incompleta o duplicada.")
    if not resultados.semilla.eq(SEMILLA).all() or not ajustes.semilla.eq(SEMILLA).all():
        raise ValueError("La semilla no coincide con el protocolo.")
    for fila in candidatos.itertuples():
        grupo = ajustes[(ajustes.modelo == fila.modelo) & (ajustes.etapa == fila.etapa)]
        opciones = CONFIGURACIONES[fila.modelo]
        if fila.etapa in ETAPAS[:3]:
            opciones = opciones[:1]
        configuraciones = {json.dumps(c, sort_keys=True) for c in opciones}
        if len(grupo) != len(opciones) or set(grupo.configuracion) != configuraciones:
            raise ValueError(f"Configuraciones incompletas para {fila.modelo} en {fila.etapa}.")
        auc = grupo[["auc_fold_1", "auc_fold_2", "auc_fold_3"]].to_numpy()
        if not ((auc >= 0) & (auc <= 1)).all() or not np.allclose(
                auc.mean(axis=1), grupo.auc_media, atol=1e-12, rtol=0):
            raise ValueError("ROC-AUC inconsistente en los folds.")
        elegida = grupo[grupo.elegida]
        if (len(elegida) != 1 or elegida.iloc[0].configuracion != fila.configuracion
                or not np.allclose([elegida.iloc[0].auc_media, fila.auc_cv],
                                   grupo.auc_media.max(), atol=1e-12, rtol=0)):
            raise ValueError("La configuración elegida no coincide con el mejor ajuste.")
    return candidatos.sort_values(["f1", "roc_auc"], ascending=False).iloc[0]


def verificar_candidato(modelo, ganador, x, y):
    pipe = modelo["pipeline"]
    if (modelo["modelo"] != ganador.modelo or modelo["etapa"] != ganador.etapa
            or modelo["semilla"] != SEMILLA or modelo["configuracion"] != ganador.configuracion
            or not isinstance(pipe["modelo"], type(estimador(ganador.modelo)))):
        raise ValueError("El candidato no coincide con el ganador de validación.")
    parametros = pipe["modelo"].get_params()
    if parametros["random_state"] != SEMILLA or any(
            parametros[k] != v for k, v in json.loads(ganador.configuracion).items()):
        raise ValueError("Parámetros del clasificador alterados.")
    if list(x) != modelo["columnas"] or list(pipe.feature_names_in_) != list(x):
        raise ValueError("Las columnas de entrada o su orden cambiaron.")
    if list(pipe.classes_) != [0, 1] or not 0 <= modelo["umbral"] <= 1:
        raise ValueError("Clases o umbral inválidos.")
    p = pipe.predict_proba(x)[:, 1]
    valores = metricas(y, p, modelo["umbral"])
    for campo, valor in valores.items():
        if not np.isclose(ganador[campo], valor, rtol=0, atol=1e-12):
            raise ValueError(f"No se reprodujo {campo} en validación.")
    return {k: float(v) if k not in ("tn", "fp", "fn", "tp") else int(v) for k, v in valores.items()}


def comparar_repeticion(ruta, informes):
    diferencias = {}
    for nombre, nuevo in informes.items():
        anterior = pd.read_csv(ruta / f"{nombre}.csv", float_precision="round_trip")
        cv = [c for c in anterior if c.startswith("auc_fold_") or c in ("auc_media", "auc_cv")]
        for c in cv:
            np.testing.assert_allclose(anterior[c], nuevo[c], atol=TOLERANCIA_CV, rtol=0)
            diferencias[f"{nombre}.{c}"] = float(np.nanmax(abs(anterior[c].to_numpy()-nuevo[c].to_numpy())))
        campos = [c for c in anterior if c not in ("segundos", "segundos_ajuste_medio") and c not in cv]
        pd.testing.assert_frame_equal(anterior[campos], nuevo[campos].reset_index(drop=True),
                                      check_dtype=False, atol=1e-10, rtol=1e-10)
    return diferencias


def verificar(datos, repetir=False, entrega=False):
    huella = sha256(datos).hexdigest()
    ruta = ENTREGA if entrega else RUTA / huella / "completa"
    archivos = ["validacion.csv", "configuraciones.csv", "folds.csv", "seleccion.csv", "candidato.joblib"]
    if not all((ruta / f).is_file() for f in archivos):
        raise ValueError("Faltan archivos. Ejecuta los tres clasificadores juntos para este paquete.")
    hashes = {f: sha256((ruta/f).read_bytes()).hexdigest() for f in archivos}
    if entrega:
        manifiesto = json.loads((ruta / "verificacion.json").read_text(encoding="utf-8"))
        if manifiesto["sha256"] != hashes or manifiesto["paquete_sha256"] != huella:
            raise ValueError("Los archivos de la entrega o los datos de desarrollo cambiaron.")
    resultados = pd.read_csv(ruta / "validacion.csv", float_precision="round_trip")
    ajustes = pd.read_csv(ruta / "configuraciones.csv", float_precision="round_trip")
    ganador = verificar_experimentos(resultados, ajustes)
    tablas, documentos = cargar(datos)
    mapas = documentos["maze_layouts.json"]
    base = integrar(tablas, mapas)["estados"]
    train, valid = desarrollo(base)
    verificar_folds(train, pd.read_csv(ruta / "folds.csv"))
    # Se carga exclusivamente el artefacto local de confianza, nunca un Joblib del ZIP.
    modelo = joblib.load(ruta / "candidato.joblib")
    planos = {m["mapa_id"]: m["filas"] for m in mapas["mapas"]}
    if modelo["huella"] != huella or modelo["planos"] != planos:
        raise ValueError("El candidato no corresponde a este paquete y estos mapas.")
    x = matriz(valid, tablas["pacman_states.csv"], planos, ganador.etapa)
    valores = verificar_candidato(modelo, ganador, x, valid.pierde_vida)
    diferencias = {}
    if repetir:
        _, nuevos = experimentar(base, tablas["pacman_states.csv"], planos,
                                  progreso=lambda avance, texto: print(f"{avance:.0%} {texto}", flush=True))
        diferencias = comparar_repeticion(ruta, nuevos)
    seleccion = pd.read_csv(ruta / "seleccion.csv")
    columnas = modelo["pipeline"][:-1].get_feature_names_out().tolist()
    if ganador.etapa in ETAPAS[2:]:
        incluidas = seleccion[(seleccion.modelo == ganador.modelo) &
                              (seleccion.etapa == ganador.etapa) & seleccion.incluida]
        if incluidas.variable.tolist() != columnas:
            raise ValueError("La selección registrada difiere de la transformación guardada.")
    return ruta, dict(paquete_sha256=huella, repeticion_completa=repetir, semilla=SEMILLA, modelo=ganador.modelo,
                      etapa=ganador.etapa, configuracion=json.loads(ganador.configuracion),
                      partidas_entrenamiento=int(train.partida_id.nunique()),
                      partidas_validacion=int(valid.partida_id.nunique()), estados_validacion=len(valid),
                      entradas=list(x), columnas_transformadas=columnas, validacion=valores,
                      python=python_version(), versiones={n: version(n) for n in
                      ["pandas", "numpy", "scikit-learn", "joblib", "scipy"]},
                      sha256=hashes, tolerancia_auc_cv=TOLERANCIA_CV, diferencias_maximas_cv=diferencias)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--repetir", action="store_true", help="Reentrenar y contrastar los cuatro registros.")
    cli.add_argument("--entrega", action="store_true", help="Comprobar el paquete de entrega sin modificarlo.")
    args = cli.parse_args()
    ruta, reporte = verificar(empaquetar(CARPETA_LOCAL), args.repetir, args.entrega)
    if not args.entrega:
        salida = ruta / ("verificacion.json" if args.repetir else "verificacion_rapida.json")
        salida.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
        print(salida)
    print("Verificación correcta", reporte["modelo"], reporte["validacion"])
