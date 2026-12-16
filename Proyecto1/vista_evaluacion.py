"""Comparación, análisis de errores y consulta de la prueba interna guardada."""
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from errores_validacion import leer_grupos, resumir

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
    seccion = st.radio("Evaluación", ["Comparación", "Análisis de errores", "Prueba interna"],
                       horizontal=True, label_visibility="collapsed", key="vista_validacion")
    if seccion == "Prueba interna":
        mostrar_prueba()
        return
    try:
        tabla, mejor, ficha = leer_validacion()
        partidas, estados = ficha["partidas_validacion"], ficha["estados_validacion"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        st.error(f"No se pudo verificar la entrega de entrenamiento. {error}")
        return

    st.caption(f"Entrega de entrenamiento · {partidas:,} partidas · {estados:,} estados de validación")
    if seccion == "Análisis de errores":
        mostrar_errores(mejor, ficha)
        return
    with st.container(border=True):
        st.subheader(f"Mejor modelo de validación · {mejor.modelo}")
        st.write(f"{mejor.etapa} · Umbral {mejor.umbral:.4f} · Selección por mayor F1 y desempate por ROC-AUC")
        for columna, (campo, etiqueta) in zip(st.columns(5), METRICAS.items()):
            columna.metric(etiqueta, f"{mejor[campo]:.2%}", help=AYUDA[campo])
        st.caption("Clase positiva · Se pierde al menos una vida durante los diez turnos siguientes.")

    st.subheader("Comparación de clasificadores")
    st.caption("Elige una métrica para actualizar las dos gráficas. El ganador se mantiene según el criterio de entrenamiento.")
    campo = st.radio("Métrica", list(METRICAS.values()), index=3, horizontal=True, key="metrica_validacion")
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


def mostrar_errores(mejor, ficha):
    try:
        grupos = leer_grupos(ficha)
    except (OSError, ValueError, KeyError, TypeError) as error:
        st.error(f"No se pudo verificar el desglose de validación. {error}")
        st.info("Para regenerarlo con el paquete original ejecuta Proyecto1/errores_validacion.py.")
        return
    st.subheader(f"Análisis de errores · {mejor.modelo}")
    st.caption(f"{mejor.etapa} · Umbral fijo {mejor.umbral:.4f} · Cada observación abarca los diez turnos siguientes.")
    mostrar_desglose(grupos)
    st.caption("Estos datos se usaron para elegir el modelo y el umbral, por lo que el rendimiento podría ser optimista.")


def mostrar_prueba():
    from evaluacion_final import DESTINO, leer_resultado

    try:
        informe = leer_resultado()
        m = informe["metricas"]
        grupos = pd.DataFrame(informe["grupos"])
        descargas = [("Métricas CSV", "prueba.csv", "text/csv"),
                     ("Errores CSV", "errores_prueba.csv", "text/csv"),
                     ("Informe PDF", "prueba.pdf", "application/pdf")]
        archivos = [(titulo, nombre, tipo, (DESTINO/nombre).read_bytes())
                    for titulo, nombre, tipo in descargas]
    except (OSError, KeyError, TypeError, ValueError) as error:
        st.error(f"No se pudo verificar la entrega final. {error}")
        return
    st.subheader(f"Prueba interna · {informe['modelo']} · {informe['etapa']}")
    st.caption(f"{informe['partidas']} partidas independientes · {informe['estados']:,} estados · "
               f"Umbral fijo {m['umbral']:.6f} · Resultado guardado sin reajuste")
    for col, (clave, etiqueta) in zip(st.columns(5), METRICAS.items()):
        col.metric(etiqueta, f"{m[clave]:.2%}", help=AYUDA[clave])
    for col, (titulo, nombre, tipo, datos) in zip(st.columns(3), archivos):
        col.download_button(titulo, datos, file_name=nombre, mime=tipo)
    st.caption("Las métricas superiores y las descargas cubren la prueba completa. Los filtros solo afectan al desglose.")
    mostrar_desglose(grupos)


def mostrar_desglose(grupos):
    a, b = st.columns(2)
    mapa = a.selectbox("Mapa", ["Todos", *sorted(grupos.mapa_id.unique())])
    if mapa != "Todos":
        grupos = grupos[grupos.mapa_id == mapa]
    estrategia = b.selectbox("Estrategia", ["Todas", *sorted(grupos.estrategia.unique())])
    if estrategia != "Todas":
        grupos = grupos[grupos.estrategia == estrategia]
    tn, fp, fn, tp = grupos[["tn", "fp", "fn", "tp"]].sum()
    negativos, positivos = tn+fp, fn+tp
    total = positivos+negativos
    st.caption(f"Selección actual · {grupos.partidas.sum():,} partidas · {total:,} estados")
    izquierda, derecha = st.columns([3, 2])
    with izquierda:
        st.markdown("**Matriz de confusión**")
        matriz = pd.DataFrame({"Resultado real": ["Sin pérdida (0)", "Con pérdida (1)"],
                               "Sin alerta (0)": [tn, fn], "Con alerta (1)": [fp, tp]})
        st.dataframe(matriz, hide_index=True, use_container_width=True)
        st.caption("Las filas muestran lo ocurrido y las columnas la predicción. La diagonal contiene los aciertos.")
    with derecha:
        st.markdown("**Distribución de clases reales**")
        for clase, cantidad in [("Sin pérdida", negativos), ("Con pérdida", positivos)]:
            proporcion = float(cantidad/total)
            st.progress(proporcion, text=f"{clase} · {cantidad:,} ({proporcion:.2%})")
    a, b = st.columns(2)
    for columna, titulo, cuenta, casos, descripcion in [
        (a, "Falsos positivos", fp, negativos, "Se emitió una alerta aunque no hubo pérdida de vida."),
        (b, "Falsos negativos", fn, positivos, "Se perdió al menos una vida sin que el modelo emitiera una alerta."),
    ]:
        with columna.container(border=True):
            st.metric(titulo, f"{cuenta:,}")
            st.write(descripcion)
            st.caption(f"{cuenta:,} de {casos:,} estados de esta clase ({cuenta/casos:.2%})."
                       if casos else "Tasa no disponible porque esta clase no aparece en el grupo.")

    st.subheader("Tasas de error por grupo")
    st.caption("La tasa de falsas alertas usa los estados sin pérdida. La tasa de omisiones usa los estados con pérdida.")
    for campo, titulo in [("mapa_id", "Mapa"), ("estrategia", "Estrategia")]:
        tabla = resumir(grupos, campo)
        if len(tabla) == 1:
            continue
        tabla.index.name = titulo
        tasas = tabla[["tasa_fp", "tasa_fn"]].mul(100).rename(
            columns={"tasa_fp": "Falsas alertas", "tasa_fn": "Omisiones"})
        st.markdown(f"**{titulo}**")
        st.bar_chart(tasas, stack=False, y_label="Porcentaje de su clase", height=270)
        conteos = tabla[["partidas", "estados", "fp", "fn"]].rename(
            columns={"partidas": "Partidas", "estados": "Estados", "fp": "FP", "fn": "FN"})
        st.dataframe(conteos.join(tasas), use_container_width=True,
                     column_config={c: st.column_config.NumberColumn(format="%.2f%%") for c in tasas})
        for etiqueta in tasas:
            serie = tasas[etiqueta].dropna()
            if len(serie) > 1:
                st.caption(f"{etiqueta} · Mayor tasa en {serie.idxmax()} ({serie.max():.2f} %). "
                           f"Menor tasa en {serie.idxmin()} ({serie.min():.2f} %).")
    if grupos.shape[0] == 1:
        st.caption("Selecciona Todos los mapas o Todas las estrategias para comparar grupos.")
    st.info("Las ventanas de diez turnos se solapan. Una pérdida de vida puede afectar a varios estados. "
            "Las partidas largas aportan más observaciones y las tasas de grupos pequeños pueden variar mucho.")
