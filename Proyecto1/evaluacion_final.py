"""Fase 5.3. Congelar la solución validada y medir una sola vez la prueba interna."""
import json
from hashlib import sha256
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from carga import CARPETA_LOCAL, cargar, empaquetar
from entrenamiento import metricas
from errores_validacion import agrupar
from exploracion import CONJUNTOS, particionar
from integracion import integrar
from preprocesamiento import desarrollo, matriz
from verificar_entrenamiento import ENTREGA, verificar

DESTINO = Path(__file__).parent / "entregables" / "final"
RESULTADO = "prueba.json"


def huella(ruta):
    return sha256(ruta.read_bytes()).hexdigest()


def leer_resultado(destino=DESTINO):
    reporte = json.loads((destino / RESULTADO).read_text(encoding="utf-8"))
    if huella(destino / "modelo.joblib") != reporte["modelo_sha256"]:
        raise ValueError("El modelo final cambió desde la evaluación.")
    return reporte


def seleccionar_prueba(base, train, valid):
    registro = particionar(base)
    ids = set(registro.loc[registro.conjunto == CONJUNTOS[2], "partida_id"])
    usados = set(train.partida_id) | set(valid.partida_id)
    if (not ids or ids & usados or set(train.partida_id) & set(valid.partida_id)
            or ids | usados != set(base.partida_id)):
        raise ValueError("Las partidas no están separadas correctamente.")
    return base.loc[base.partida_id.isin(ids)].sort_values(["partida_id", "turno"])


def probabilidades(modelo, x):
    pipe = modelo["pipeline"]
    if list(x) != modelo["columnas"] or list(pipe.feature_names_in_) != list(x):
        raise ValueError("Se alteró el orden de las variables.")
    if list(pipe.classes_) != [0, 1]:
        raise ValueError("No se identificó la clase positiva.")
    return pipe.predict_proba(x)[:, 1]


def congelar(destino, ficha, valid, originales):
    origen = ENTREGA / "candidato.joblib"
    archivo = destino / "modelo.joblib"
    esperado = ficha["sha256"]["candidato.joblib"]
    if huella(origen) != esperado:
        raise ValueError("El candidato no coincide con el artefacto verificado.")
    candidato = joblib.load(origen)
    if (candidato["umbral"] != ficha["validacion"]["umbral"]
            or candidato["columnas"] != ficha["entradas"]
            or candidato["etapa"] != ficha["etapa"] or candidato["modelo"] != ficha["modelo"]):
        raise ValueError("El candidato no coincide con la selección de validación.")
    x = matriz(valid, originales, candidato["planos"], candidato["etapa"])
    antes = probabilidades(candidato, x)
    # Copia exacta, sin volver a ajustar ni serializar los estimadores.
    if not archivo.exists():
        with archivo.open("xb") as salida:
            salida.write(origen.read_bytes())
    if huella(archivo) != esperado:
        raise ValueError("Existe un modelo final distinto. No se sobrescribirá.")
    modelo = joblib.load(archivo)
    despues = probabilidades(modelo, x)
    corte = modelo["umbral"]
    if (not np.allclose(antes, despues, atol=1e-12, rtol=0)
            or not np.array_equal(antes >= corte, despues >= corte)):
        raise ValueError("Las predicciones cambiaron al recargar el modelo.")
    return modelo, float(np.max(np.abs(antes-despues)))


def guardar_una_vez(destino, calcular):
    # Reservar la ejecución antes de inferir. Un fallo interrumpido exige revisión.
    if (destino / RESULTADO).exists():
        raise FileExistsError("La prueba interna ya se evaluó.")
    temporal = destino / "prueba.en_proceso"
    with temporal.open("x", encoding="utf-8") as salida:
        if (destino / RESULTADO).exists():
            raise FileExistsError("Ya existe otra evaluación final.")
        reporte = calcular()
        json.dump(reporte, salida, ensure_ascii=False, indent=2, allow_nan=False)
        salida.write("\n")
    temporal.rename(destino / RESULTADO)
    return reporte


def evaluar(destino=DESTINO):
    if (destino / RESULTADO).exists():
        return leer_resultado(destino)
    if (destino / "prueba.en_proceso").exists():
        raise RuntimeError("Hay una evaluación en curso o interrumpida. Revisa el registro.")
    datos = empaquetar(CARPETA_LOCAL)
    _, ficha = verificar(datos, entrega=True)
    tablas, documentos = cargar(datos)
    base = integrar(tablas, documentos["maze_layouts.json"])["estados"]
    train, valid = desarrollo(base)
    prueba = seleccionar_prueba(base, train, valid)
    destino.mkdir(parents=True, exist_ok=True)
    originales = tablas["pacman_states.csv"]
    modelo, diferencia = congelar(destino, ficha, valid, originales)
    x = matriz(prueba, originales, modelo["planos"], modelo["etapa"])
    corte = modelo["umbral"]

    def medir():
        p = probabilidades(modelo, x)
        y = prueba.pierde_vida.astype(int)
        grupos = agrupar(prueba.assign(pierde_vida=y), p, corte)
        valores = metricas(y, p, corte)
        return dict(modelo=modelo["modelo"], etapa=modelo["etapa"], semilla=modelo["semilla"],
                    configuracion=ficha["configuracion"], modelo_sha256=huella(destino / "modelo.joblib"),
                    paquete_sha256=ficha["paquete_sha256"], versiones=ficha["versiones"],
                    entradas=list(x), columnas_transformadas=ficha["columnas_transformadas"],
                    partidas_entrenamiento=ficha["partidas_entrenamiento"],
                    partidas_validacion=ficha["partidas_validacion"],
                    registros_recarga=len(valid), diferencia_maxima_recarga=diferencia,
                    partidas=int(prueba.partida_id.nunique()), estados=len(prueba),
                    metricas={k: int(v) if k in ("tn", "fp", "fn", "tp") else float(v)
                              for k, v in valores.items()}, grupos=grupos.to_dict("records"))

    return guardar_una_vez(destino, medir)


if __name__ == "__main__":
    from reporte_final import exportar

    informe = evaluar()
    exportar(informe, DESTINO)
    print("Prueba interna", informe["metricas"])
    print(DESTINO)
