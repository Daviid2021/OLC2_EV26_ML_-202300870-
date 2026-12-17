"""Inferencia local con el modelo final, sin volver a ajustar el pipeline."""
from math import isfinite

import joblib
import pandas as pd
import streamlit as st

from evaluacion_final import DESTINO, leer_resultado, probabilidades
from preprocesamiento import ETAPAS, matriz
from vista_laberinto import cargar_mapas, mostrar_laberinto


def estimar(estado, destino=DESTINO):
    # Comprobar la huella antes de abrir el artefacto local de la entrega.
    ficha = leer_resultado(destino)
    modelo = joblib.load(destino / "modelo.joblib")
    etapa = modelo["etapa"]
    umbral = float(modelo["umbral"])
    if (etapa not in ETAPAS[1:] or etapa != ficha["etapa"]
            or modelo["modelo"] != ficha["modelo"] or modelo["columnas"] != ficha["entradas"]
            or not 0 <= umbral <= 1 or umbral != ficha["metricas"]["umbral"]):
        raise ValueError("La configuración del modelo y el informe final no coinciden.")
    clave = estado["mapa_id"]
    if list(modelo["planos"][clave]) != cargar_mapas()[clave]["filas"]:
        raise ValueError("El mapa del editor difiere del utilizado en entrenamiento.")
    # La misma matriz que en evaluación aplica la geometría de la etapa elegida.
    x = matriz(pd.DataFrame([estado]), None, modelo["planos"], etapa)
    p = float(probabilidades(modelo, x)[0])
    if not isfinite(p) or not 0 <= p <= 1:
        raise ValueError("Probabilidad fuera de rango.")
    return dict(modelo=modelo["modelo"], etapa=etapa, probabilidad=p,
                umbral=umbral, clase=int(p >= umbral))


def mostrar_prediccion():
    estado = mostrar_laberinto()
    if not st.button("Estimar riesgo", type="primary", disabled=estado is None):
        return
    try:
        with st.spinner("Verificando el modelo y calculando el riesgo…"):
            resultado = estimar(estado)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, ImportError, EOFError) as error:
        st.error("No se pudo estimar el riesgo. Revisa modelo.joblib y prueba.json en "
                 f"entregables/final y las versiones de requirements.txt. Detalle — {error}")
        return
    with st.container(border=True):
        clase = resultado["clase"]
        etiqueta = "Pierde al menos una vida" if clase else "No pierde vidas"
        st.subheader(f"Clase {clase} · {etiqueta}")
        st.caption(f"{resultado['modelo']} · Etapa {resultado['etapa']} · {estado['mapa_id']} · Próximos 10 turnos")
        riesgo, corte = st.columns(2)
        riesgo.metric("Probabilidad de perder una vida", f"{resultado['probabilidad']:.2%}")
        corte.metric("Umbral de decisión", f"{resultado['umbral']:.2%}")
        st.write("La clase es 1 cuando la probabilidad alcanza o supera el umbral elegido en validación.")
        st.info("Es una estimación basada en partidas simuladas. Puede haber falsas alarmas "
                "o pérdidas de vida sin alerta. El resultado futuro sigue siendo incierto.")
