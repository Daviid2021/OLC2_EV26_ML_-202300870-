from zipfile import BadZipFile

import streamlit as st

from carga import CARPETA_LOCAL, auditar, cargar, empaquetar, guardar
from integracion import integrar

st.set_page_config(page_title="GhostPredict", layout="wide")
st.title("GhostPredict")
secciones = {
    "Datos": "Revisa las fuentes y pulsa Integrar y validar para habilitar el análisis y el entrenamiento.",
    "Exploración": "Examina las distribuciones y relaciones en las partidas de entrenamiento.",
    "Entrenamiento": "Compara clasificadores con las mismas particiones y consulta los experimentos guardados.",
    "Evaluación": "Consulta la validación, los errores y la prueba interna de la entrega guardada.",
    "Predicción": "Configura un estado y estima si se perderá al menos una vida en los próximos diez turnos.",
}
vista = st.sidebar.radio("Sección", list(secciones))
st.sidebar.divider()
st.sidebar.markdown("**Paquete de desarrollo**")
integrado = st.session_state.get("paquete_integrado")
st.sidebar.caption(f"Integrado · {integrado[:12]}" if integrado else "Pendiente de integración")
st.sidebar.caption("Evaluación y Predicción usan los archivos de la entrega y funcionan sin cargar el ZIP.")
st.header(vista)
st.caption(secciones[vista])
if vista == "Predicción":
    from prediccion import mostrar_prediccion

    mostrar_prediccion()
    st.stop()

if vista == "Evaluación":
    from vista_evaluacion import mostrar_evaluacion

    mostrar_evaluacion()
    st.stop()


@st.cache_data(show_spinner="Comprobando las fuentes…", max_entries=1)
def inspeccionar(datos):
    ruta = guardar(datos)
    tablas, textos = cargar(datos)
    return ruta.stem, *auditar(tablas), textos


@st.cache_data(show_spinner="Validando dominios y uniendo fuentes…", max_entries=1)
def procesar(datos):
    tablas, textos = cargar(datos)
    return integrar(tablas, textos["maze_layouts.json"])


@st.cache_data(show_spinner="Analizando las partidas de entrenamiento…", max_entries=1)
def explorar(datos):
    from exploracion import preparar_eda

    base = procesar(datos)["estados"]
    tablas, textos = cargar(datos)
    return preparar_eda(base, tablas, textos)


if vista in ("Exploración", "Entrenamiento"):
    if not integrado:
        st.info("Abre Datos, selecciona el paquete y pulsa Integrar y validar.")
        st.stop()
    datos = st.session_state["datos_integrados"]
    huella = integrado

if vista == "Entrenamiento":
    from vista_entrenamiento import mostrar_entrenamiento

    try:
        mostrar_entrenamiento(datos, huella)
    except (ValueError, KeyError, OSError, RuntimeError) as error:
        st.error(f"No se pudo completar el entrenamiento. {error}")
    st.stop()


if vista == "Exploración":
    from vista_exploracion import descargar, mostrar

    try:
        registro, resumen, analisis, calidad = explorar(datos)
    except (ValueError, KeyError, TypeError) as error:
        st.error(f"No fue posible analizar el paquete. {error}")
        st.stop()
    with st.expander("Particiones por partida y control de fuga"):
        st.dataframe(resumen)
        st.caption(f"Semilla {registro.semilla.iloc[0]} · 0 partidas compartidas · prueba excluida del análisis")
        descargar(registro, "particiones")
    mostrar(*analisis, *calidad)
    st.stop()

if integrado:
    datos = st.session_state["datos_integrados"]
    if st.button("Cambiar paquete"):
        for clave in ("paquete_integrado", "datos_integrados", "ultimo_entrenamiento"):
            st.session_state.pop(clave, None)
        st.rerun()
else:
    local = CARPETA_LOCAL.is_dir() and st.checkbox("Usar la carpeta local GhostPredict_Estudiantes")
    if local:
        st.caption(str(CARPETA_LOCAL))
    else:
        archivo = st.file_uploader("GhostPredict_Estudiantes.zip", type="zip")
        if archivo is None:
            st.info("Se esperan cinco archivos CSV, los mapas JSON, el diccionario y las instrucciones.")
            st.stop()
    try:
        datos = empaquetar(CARPETA_LOCAL) if local else archivo.getvalue()
    except (OSError, ValueError, RuntimeError) as error:
        st.error(f"No se pudo leer el paquete. {error}")
        st.stop()

try:
    huella, fuentes, variables, documentos = inspeccionar(datos)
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


st.divider()
st.header("Integración y limpieza")
if integrado or st.button("Integrar y validar", type="primary"):
    try:
        resultado = procesar(datos)
    except (ValueError, KeyError, TypeError, IndexError) as error:
        st.error(f"Revisa la estructura y el diccionario del paquete. Detalle — {error}")
        st.stop()
    if not integrado:
        st.session_state["datos_integrados"] = datos
        st.session_state["paquete_integrado"] = huella
        st.rerun()
    st.success("Paquete integrado. Ya puedes abrir Exploración o Entrenamiento.")
    base, descartes = resultado["estados"], resultado["descartes"]
    a, b, c, d = st.columns(4)
    a.metric("Partidas conservadas", f"{base.partida_id.nunique():,}")
    b.metric("Estados únicos", f"{len(base)+len(descartes):,}")
    c.metric("Conservados", f"{len(base):,}")
    d.metric("Descartados", f"{len(descartes):,}")
    st.caption("Un estado puede tener varias causas de descarte. Los duplicados se cuentan por separado.")
    st.dataframe(descartes.iloc[:, 2:].sum().rename("Incidencias").to_frame())
    for clave, titulo in [
        ("fuentes_limpias", "Registros antes y después de deduplicar"),
        ("variables_limpias", "Normalización y correcciones por campo"),
        ("referencias", "Claves con y sin correspondencia"),
        ("descartes", "Estados descartados y motivos"),
        ("faltantes_integrados", "Faltantes tras la integración"),
        ("estados", "Estados integrados"),
    ]:
        tabla = resultado[clave]
        with st.expander(titulo, expanded=clave == "fuentes_limpias"):
            if clave == "variables_limpias":
                st.caption("Los nulos iniciales incluyen duplicados. Las demás cifras usan filas deduplicadas.")
            if clave == "estados":
                st.caption("Vista de las primeras 100 filas. El CSV incluye todas las filas y contiene metadatos de auditoría.")
            st.dataframe(tabla.head(100), hide_index=True, use_container_width=True)
            st.download_button(f"Descargar {titulo.lower()} · CSV", tabla.to_csv(index=False).encode("utf-8-sig"),
                               clave+".csv", "text/csv", key=clave)
