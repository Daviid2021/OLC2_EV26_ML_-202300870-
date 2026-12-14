"""Vista de análisis exploratorio. Solo recibe estados de entrenamiento."""
import numpy as np
import streamlit as st
from matplotlib.figure import Figure

from distancias import DIRECCION, ESTADO, NOMBRES
from exploracion import por_grupo


def descargar(tabla, nombre):
    st.download_button("Descargar "+nombre.replace("_", " ")+" · CSV",
                       tabla.to_csv(index=False).encode("utf-8-sig"), nombre+".csv", "text/csv")


def mostrar(train, comparacion, ranking, corr, por_mapa, fuentes, variables):
    st.caption("Solo entrenamiento · cada fila corresponde a un estado antes del siguiente movimiento.")
    a, b, c = st.columns(3)
    a.metric("Estados", f"{len(train):,}")
    b.metric("Pérdida de vida", f"{train.pierde_vida.mean():.2%}")
    c.metric("Sin pérdida", f"{1-train.pierde_vida.mean():.2%}")
    with st.expander("Calidad de las fuentes originales de entrenamiento"):
        st.dataframe(fuentes, hide_index=True, use_container_width=True)
        st.dataframe(variables, hide_index=True, use_container_width=True)
        descargar(variables, "calidad_entrenamiento")
    vista = st.radio("Análisis", ["Clases y grupos", "Variables", "Correlaciones", "Distancias", "Selección"],
                     horizontal=True)
    if vista == "Clases y grupos":
        st.subheader("Distribución del objetivo")
        conteo = train.pierde_vida.value_counts().sort_index().rename("Estados")
        st.table(conteo.to_frame().assign(porcentaje=100*conteo/len(train)))
        for campo, titulo in [("mapa_id", "Mapa"), ("estrategia", "Estrategia"), ("amenazas_a_4", "Amenazas a cuatro pasos o menos")]:
            resumen = por_grupo(train, campo)
            st.subheader(titulo)
            st.bar_chart((100*resumen.tasa).rename("Pérdida de vida (%)"))
            st.dataframe(resumen, use_container_width=True)
            st.caption(f"Mayor proporción en {resumen.tasa.idxmax()} ({resumen.tasa.max():.1%}). "
                       f"Menor en {resumen.tasa.idxmin()} ({resumen.tasa.min():.1%}).")
        st.info("Las partidas largas aportan más estados. Las ventanas de diez turnos se solapan. "
                "Las diferencias entre grupos describen asociaciones, sin establecer causalidad.")
    elif vista == "Variables":
        numericas = train.select_dtypes(include="number").drop(
            columns=["partida_id", "pierde_vida", "sesion_codigo_sesion"], errors="ignore")
        st.subheader("Distribuciones numéricas")
        st.dataframe(numericas.describe().T)
        campo = st.selectbox("Variable numérica", sorted(numericas.columns))
        if campo in ("dist_min_amenaza", "dist_min_vulnerable", "dist_comida", "dist_pildora"):
            st.caption("−1 indica ausencia del grupo o recurso. Los nulos se excluyen del histograma.")
        bordes = np.histogram_bin_edges(train[campo].dropna().astype(float), bins=25)
        fig = Figure(figsize=(8, 3.5), layout="constrained")
        ax = fig.subplots()
        for clase, grupo in train.groupby("pierde_vida"):
            serie = grupo[campo].dropna().astype(float)
            if len(serie):
                ax.hist(serie, bins=bordes, weights=np.full(len(serie), 100/len(serie)),
                        alpha=.65, label=f"Clase {clase}")
        ax.set(xlabel=campo, ylabel="% dentro de cada clase")
        ax.legend()
        st.pyplot(fig)
        st.dataframe(train.groupby("pierde_vida")[campo].describe())
        st.subheader("Categorías y clase")
        categoria = st.selectbox("Variable categórica", ["estrategia", "mapa_id", *DIRECCION, *ESTADO])
        st.dataframe(por_grupo(train, categoria))
    elif vista == "Correlaciones":
        st.subheader("Correlación de Pearson")
        fig = Figure(figsize=(10, 9), layout="constrained")
        ax = fig.subplots()
        imagen = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
        ax.set_xticks(range(len(corr)), corr.columns, rotation=90, fontsize=8)
        ax.set_yticks(range(len(corr)), corr.index, fontsize=8)
        fig.colorbar(imagen, ax=ax, shrink=.7)
        st.pyplot(fig)
        st.caption("Valores cercanos a −1 o 1 indican asociación lineal. El código −1 de ausencia "
                   "puede reforzar asociaciones con el tiempo de poder.")
        descargar(corr.reset_index(names="variable"), "correlaciones")
    elif vista == "Distancias":
        st.subheader("Manhattan frente al camino transitable más corto")
        mapa = st.selectbox("Mapa del laberinto", ["Todos", *por_mapa.mapa_id.unique()])
        if mapa != "Todos":
            train = train.loc[train.mapa_id == mapa]
            comparacion = por_mapa.loc[por_mapa.mapa_id == mapa]
        st.caption(f"{len(train):,} estados de entrenamiento · {train.partida_id.nunique():,} partidas")
        st.bar_chart(comparacion.set_index("fantasma")[["Manhattan", "BFS"]])
        st.dataframe(comparacion, hide_index=True)
        st.caption("Las barras muestran medias en celdas. La subestimación es el porcentaje de estados "
                   "donde atravesar solo celdas libres requiere más pasos que la diferencia de coordenadas.")
        minimo = train[["dist_"+n for n in NOMBRES]].min(axis=1)
        valido = train.dist_min_registrada.notna()
        errores = int((train.dist_min_registrada[valido] != minimo[valido]).sum())
        st.write(f"En {errores:,} de {valido.sum():,} mediciones disponibles, la distancia mínima "
                 "registrada difiere de la recalculada con BFS.")
        descargar(comparacion, "distancias" if mapa == "Todos" else f"distancias_{mapa}")
        descargar(por_mapa, "distancias_por_mapa")
    else:
        st.subheader("Asociación de cada predictor con la clase")
        st.write("El estadístico F de ANOVA compara la diferencia entre medias de las clases con "
                 "la variación interna. Las categorías se representan con indicadores binarios.")
        st.bar_chart(ranking.head(10).set_index("variable"))
        st.dataframe(ranking, hide_index=True, use_container_width=True)
        st.caption("Un valor alto no demuestra utilidad adicional al combinar variables. Esta tabla es "
                   "descriptiva. La selección del modelo se ajustará dentro de cada partición cruzada.")
        descargar(ranking, "anova")
