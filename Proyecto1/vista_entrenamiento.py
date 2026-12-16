"""Control de las ejecuciones y registro de validación de la fase 4."""
import pandas as pd
import streamlit as st

from entrenamiento import CONFIGURACIONES, MODELOS, RUTA, SEMILLA, ejecutar


def mostrar_entrenamiento(datos, huella):
    st.caption(f"Semilla {SEMILLA} · 3 folds por partida · 4 etapas · prueba interna excluida del entrenamiento")
    st.write("Selecciona los clasificadores. Cada uno se evalúa con limpieza básica, "
             "limpieza ampliada, selección ANOVA y dos alternativas de distancia con ajuste.")
    nombres = st.multiselect("Clasificadores", MODELOS, default=list(MODELOS))
    with st.expander("Configuraciones y criterio de elección"):
        st.write("Las tres primeras etapas usan la primera configuración. La última compara "
                 "las tres por ROC-AUC media en validación cruzada. En validación independiente "
                 "se ajusta el umbral por F1 y se desempata entre modelos por ROC-AUC.")
        for nombre in nombres:
            st.write(nombre)
            parametros = pd.DataFrame(CONFIGURACIONES[nombre]).astype("string").fillna("Sin ponderar")
            st.dataframe(parametros, hide_index=True)
    if st.button("Iniciar entrenamiento", type="primary", disabled=not nombres):
        barra = st.progress(0.0, text="Preparando las partidas…")
        destino, _ = ejecutar(datos, nombres, lambda avance, mensaje: barra.progress(avance, text=mensaje))
        st.session_state["ultimo_entrenamiento"] = destino.name
        st.success("Entrenamiento terminado. Los registros se guardaron localmente.")
    carpeta = RUTA / huella
    series = sorted(p.name for p in carpeta.glob("*") if (p/"candidato.joblib").is_file())
    if not series:
        st.info("Aún no hay experimentos para este paquete.")
        return
    ultimo = st.session_state.get("ultimo_entrenamiento")
    serie = st.selectbox("Resultados guardados", series, index=series.index(ultimo) if ultimo in series else 0)
    if serie != "completa":
        st.warning("Comparación parcial. La entrega requiere los tres modelos.")
    ruta = carpeta / serie
    tabla = pd.read_csv(ruta / "validacion.csv")
    ganador = tabla.iloc[1:].sort_values(["f1", "roc_auc"], ascending=False).iloc[0]
    st.subheader(f"Candidato de validación · {ganador.modelo}")
    st.caption(ganador.etapa)
    a, b, c = st.columns(3)
    a.metric("F1", f"{ganador.f1:.4f}")
    b.metric("ROC-AUC", f"{ganador.roc_auc:.4f}")
    c.metric("Umbral", f"{ganador.umbral:.4f}")
    st.dataframe(tabla[["modelo", "etapa", "auc_cv", "f1_a_05", "f1", "roc_auc", "umbral", "segundos"]],
                 hide_index=True, use_container_width=True)
    st.caption("F1 a 0,5 usa un umbral común. F1 usa el umbral elegido en validación. "
               "Las celdas vacías de la referencia corresponden a pasos que no requiere.")
    for archivo, titulo in [("validacion", "Métricas de validación"), ("configuraciones", "Búsqueda por fold"),
                             ("seleccion", "Variables seleccionadas"), ("folds", "Partidas de cada fold")]:
        with st.expander(titulo):
            fichero = ruta / (archivo+".csv")
            st.dataframe(pd.read_csv(fichero), hide_index=True)
            st.download_button("Descargar "+titulo.lower(), fichero.read_bytes(), fichero.name, "text/csv")
