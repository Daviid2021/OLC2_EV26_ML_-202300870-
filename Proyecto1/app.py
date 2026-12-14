from zipfile import BadZipFile

import streamlit as st

from carga import auditar, cargar, guardar

st.set_page_config(page_title="GhostPredict", layout="wide")
st.title("GhostPredict")
st.header("Datos · inspección de fuentes")
st.write("Carga el paquete de desarrollo para revisar sus claves y campos antes de integrar las tablas.")
archivo = st.file_uploader("GhostPredict_Estudiantes.zip", type="zip")
if archivo is None:
    st.info("Se esperan cinco archivos CSV, los mapas JSON, el diccionario y las instrucciones.")
    st.stop()


@st.cache_data(show_spinner="Comprobando las fuentes…", max_entries=1)
def inspeccionar(datos):
    ruta = guardar(datos)
    tablas, textos = cargar(datos)
    return ruta.stem, *auditar(tablas), textos


try:
    huella, fuentes, variables, documentos = inspeccionar(archivo.getvalue())
except (OSError, ValueError, BadZipFile, RuntimeError) as error:
    st.error(f"No se pudo procesar el paquete. {error}")
    st.stop()
st.caption(f"SHA-256 del original · {huella}")
st.subheader("Inventario antes de la limpieza")
st.dataframe(fuentes, hide_index=True, use_container_width=True)
st.caption("Los duplicados cuentan las repeticiones posteriores a la primera fila. Las claves aún no están normalizadas.")
st.subheader("Calidad por variable")
opcion = st.selectbox("Fuente", fuentes.fuente)
st.dataframe(variables[variables.fuente == opcion], hide_index=True, use_container_width=True)
st.caption("El tipo se infiere de los valores presentes. Los campos vacíos o con solo espacios cuentan como faltantes.")
for nombre, tabla in (("fuentes", fuentes), ("variables", variables)):
    st.download_button(f"Descargar {nombre} en CSV", tabla.to_csv(index=False).encode("utf-8-sig"),
                       f"{nombre}.csv", "text/csv")
for nombre, contenido in documentos.items():
    with st.expander(nombre):
        if nombre.endswith(".json"):
            st.json(contenido)
        else:
            st.text(contenido)
