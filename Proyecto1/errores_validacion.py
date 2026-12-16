"""Fase 5.2. Reproducir las alertas de validación sin ajustar el modelo."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

ENTREGA = Path(__file__).parent / "entregables" / "entrenamiento"
ARCHIVO = "errores_validacion.json"
GRUPOS = ["mapa_id", "estrategia"]
CELDAS = ["tn", "fp", "fn", "tp"]


def agrupar(valid, probabilidades, umbral):
    p = np.asarray(probabilidades, dtype=float)
    if p.shape != (len(valid),) or not np.all((p >= 0) & (p <= 1)) or not 0 <= umbral <= 1:
        raise ValueError("Probabilidades o umbral inválidos.")
    if valid.empty or not valid.pierde_vida.isin([0, 1]).all():
        raise ValueError("Se requieren estados con etiquetas binarias.")
    if valid.duplicated(["partida_id", "turno"]).any():
        raise ValueError("Hay estados duplicados en validación.")
    if valid[["partida_id", *GRUPOS]].isna().any(axis=None):
        raise ValueError("Falta la partida, el mapa o la estrategia de algún estado.")
    if valid.groupby("partida_id")[GRUPOS].nunique().gt(1).any(axis=None):
        raise ValueError("Una partida tiene varios mapas o estrategias.")
    real = valid.pierde_vida.to_numpy() == 1
    alerta = p >= umbral
    datos = valid[GRUPOS + ["partida_id"]].assign(
        tn=~real & ~alerta, fp=~real & alerta, fn=real & ~alerta, tp=real & alerta)
    return datos.groupby(GRUPOS, as_index=False, observed=True).agg(
        partidas=("partida_id", "nunique"), **{c: (c, "sum") for c in CELDAS})


def comprobar(grupos, ficha):
    if grupos.empty or grupos.duplicated(GRUPOS).any() or grupos.isna().any(axis=None):
        raise ValueError("Hay grupos duplicados o incompletos.")
    for c in ["partidas", *CELDAS]:
        if not pd.api.types.is_integer_dtype(grupos[c]) or grupos[c].lt(0).any():
            raise ValueError("Los conteos deben ser enteros no negativos.")
    estados = grupos[CELDAS].sum(axis=1)
    if (grupos.partidas < 1).any() or (estados < grupos.partidas).any():
        raise ValueError("Los conteos por grupo son incompatibles.")
    if (grupos.partidas.sum() != ficha["partidas_validacion"] or
            estados.sum() != ficha["estados_validacion"] or
            any(grupos[c].sum() != ficha["validacion"][c] for c in CELDAS)):
        raise ValueError("Los totales no coinciden con la validación registrada.")


def resumir(grupos, campo):
    tabla = grupos.groupby(campo, observed=True)[["partidas", *CELDAS]].sum()
    negativos = tabla.tn + tabla.fp
    positivos = tabla.tp + tabla.fn
    tabla["estados"] = positivos + negativos
    tabla["tasa_fp"] = tabla.fp.div(negativos.where(negativos > 0))
    tabla["tasa_fn"] = tabla.fn.div(positivos.where(positivos > 0))
    return tabla


def leer_grupos(ficha, carpeta=ENTREGA):
    informe = json.loads((carpeta / ARCHIVO).read_text(encoding="utf-8"))
    if (informe["modelo_sha256"] != ficha["sha256"]["candidato.joblib"]
            or informe["paquete_sha256"] != ficha["paquete_sha256"]
            or informe["umbral"] != ficha["validacion"]["umbral"]):
        raise ValueError("El desglose pertenece a otra ejecución de entrenamiento.")
    grupos = pd.DataFrame(informe["grupos"])
    comprobar(grupos, ficha)
    return grupos


def generar():
    # La interfaz solo necesita el desglose agregado. La regeneración usa el modelo local.
    import joblib
    from carga import CARPETA_LOCAL, cargar, empaquetar
    from integracion import integrar
    from preprocesamiento import desarrollo, matriz

    ficha = json.loads((ENTREGA / "verificacion.json").read_text(encoding="utf-8"))
    datos = empaquetar(CARPETA_LOCAL)
    archivo = ENTREGA / "candidato.joblib"
    huella = sha256(archivo.read_bytes()).hexdigest()
    if huella != ficha["sha256"]["candidato.joblib"] or sha256(datos).hexdigest() != ficha["paquete_sha256"]:
        raise ValueError("El modelo o los datos difieren de la entrega verificada.")
    modelo = joblib.load(archivo)
    if modelo["umbral"] != ficha["validacion"]["umbral"] or modelo["huella"] != ficha["paquete_sha256"]:
        raise ValueError("Revisa el umbral y el paquete del candidato.")
    tablas, docs = cargar(datos)
    base = integrar(tablas, docs["maze_layouts.json"])["estados"]
    _, valid = desarrollo(base)
    x = matriz(valid, tablas["pacman_states.csv"], modelo["planos"], modelo["etapa"])
    if list(x) != modelo["columnas"] or list(modelo["pipeline"].classes_) != [0, 1]:
        raise ValueError("El orden de columnas o de clases difiere del esperado.")
    p = modelo["pipeline"].predict_proba(x)[:, 1]
    grupos = agrupar(valid, p, modelo["umbral"])
    comprobar(grupos, ficha)
    informe = dict(modelo_sha256=huella, paquete_sha256=ficha["paquete_sha256"],
                   umbral=modelo["umbral"], grupos=grupos.to_dict("records"))
    (ENTREGA / ARCHIVO).write_text(json.dumps(informe, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    return grupos


if __name__ == "__main__":
    grupos = generar()
    for campo in GRUPOS:
        print(resumir(grupos, campo).to_string())
