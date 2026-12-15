"""Fase 5.1. Lectura de métricas de validación de la entrega verificada."""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

ENTREGA = Path(__file__).parent / "entregables" / "entrenamiento"
METRICAS = {
    "accuracy": "Exactitud", "precision": "Precisión", "recall": "Recall",
    "f1": "F1", "roc_auc": "ROC-AUC",
}
AYUDA = {
    "accuracy": "Proporción de estados clasificados correctamente.",
    "precision": "De los estados con alerta, proporción en que se perdió una vida.",
    "recall": "De los estados con pérdida de vida, proporción detectada por el modelo.",
    "f1": "Media armónica de precisión y recall.",
    "roc_auc": "Capacidad para ordenar los estados positivos por encima de los negativos a distintos umbrales.",
}


def ganador(tabla):
    candidatos = tabla.loc[tabla.etapa != "Referencia"]
    if candidatos.empty:
        raise ValueError("No hay clasificadores entrenados para comparar.")
    return candidatos.sort_values(["f1", "roc_auc"], ascending=False).iloc[0]


def leer_validacion(carpeta=ENTREGA):
    ficha = json.loads((carpeta / "verificacion.json").read_text(encoding="utf-8"))
    datos = (carpeta / "validacion.csv").read_bytes()
    if sha256(datos).hexdigest() != ficha["sha256"]["validacion.csv"]:
        raise ValueError("El CSV de validación cambió desde su verificación.")
    columnas = ["modelo", "etapa", *METRICAS, "umbral"]
    tabla = pd.read_csv(BytesIO(datos), usecols=columnas, float_precision="round_trip")[columnas]
    valores = tabla[[*METRICAS, "umbral"]]
    if tabla.isna().any(axis=None) or not ((valores >= 0) & (valores <= 1)).all(axis=None):
        raise ValueError("Hay métricas ausentes o fuera del intervalo de 0 a 1.")
    if tabla.duplicated(["modelo", "etapa"]).any():
        raise ValueError("Hay resultados repetidos para un mismo modelo y etapa.")
    mejor = ganador(tabla)
    if (mejor.modelo, mejor.etapa) != (ficha["modelo"], ficha["etapa"]):
        raise ValueError("El ganador de validación no coincide con el manifiesto.")
    return tabla, mejor, ficha


def mostrar_evaluacion():
    try:
        tabla, mejor, ficha = leer_validacion()
        partidas, estados = ficha["partidas_validacion"], ficha["estados_validacion"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        st.error(f"No se pudo verificar la entrega de entrenamiento. {error}")
        return

    st.caption(f"Entrega de entrenamiento · {partidas:,} partidas · {estados:,} estados de validación "
               "· Prueba interna reservada")
    with st.container(border=True):
        st.subheader(f"Mejor modelo de validación · {mejor.modelo}")
        st.write(f"{mejor.etapa} · Umbral {mejor.umbral:.4f} · Selección por mayor F1 y desempate por ROC-AUC")
        for columna, (campo, etiqueta) in zip(st.columns(5), METRICAS.items()):
            columna.metric(etiqueta, f"{mejor[campo]:.2%}", help=AYUDA[campo])
        st.caption("Clase positiva · Se pierde al menos una vida durante los diez turnos siguientes.")

    st.subheader("Comparación de clasificadores")
    st.caption("Elige una métrica para actualizar las dos gráficas. El ganador se mantiene según el criterio de entrenamiento.")
    campo = st.radio("Métrica", list(METRICAS.values()), index=3, horizontal=True)
    clave = next(k for k, etiqueta in METRICAS.items() if etiqueta == campo)
    st.caption(AYUDA[clave])
    candidatos = tabla.loc[tabla.etapa != "Referencia"]
    izquierda, derecha = st.columns(2)
    with izquierda:
        st.markdown("**Por etapa y modelo**")
        series = candidatos.pivot(index="etapa", columns="modelo", values=clave)
        st.bar_chart(series.mul(100), stack=False, y_label=f"{campo} (%)", x_label="Etapa", height=320)
    with derecha:
        st.markdown("**Por clasificador frente a la referencia**")
        etapas = candidatos.etapa.unique().tolist()
        etapa = st.selectbox("Etapa", etapas, index=etapas.index(mejor.etapa))
        grupo = tabla.loc[tabla.etapa.isin(["Referencia", etapa])]
        barras = grupo.set_index("modelo")[clave].mul(100).rename(f"{campo} (%)")
        st.bar_chart(barras, horizontal=True, height=235, color="#087F79")
    st.caption("La referencia siempre predice la clase mayoritaria. Manhattan y BFS son alternativas de la etapa 4.")

    st.subheader("Resultados de validación")
    st.caption("Cada fila usa su propio umbral. La ROC-AUC se calcula a partir de las probabilidades.")
    solo_etapa = st.checkbox("Mostrar solo la etapa seleccionada y la referencia")
    filas = grupo if solo_etapa else tabla
    orden = filas.sort_values(["f1", "roc_auc"], ascending=False)
    vista = orden.rename(columns={"modelo": "Modelo", "etapa": "Etapa", "umbral": "Umbral", **METRICAS})
    formatos = {"Umbral": st.column_config.NumberColumn(format="%.4f")}
    for nombre in METRICAS.values():
        vista[nombre] = vista[nombre] * 100
        formatos[nombre] = st.column_config.NumberColumn(format="%.2f%%")
    st.dataframe(vista, column_config=formatos, hide_index=True, use_container_width=True)
