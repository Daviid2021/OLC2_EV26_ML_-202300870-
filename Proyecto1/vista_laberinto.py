"""Fase 6.2.1. Edición de posiciones por mapa y sesión."""
import json
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from limpieza import FANTASMAS, MAPAS, validar_mapas

RECURSO = Path(__file__).parent / "recursos" / "laberintos.json"
COLORES = {"Pac-Man": "#ffda45", "Blinky": "#ff7279", "Pinky": "#ff9dd5",
           "Inky": "#57e3e4", "Clyde": "#ffad54"}
MARCAS = {"Pac-Man": "J", "Blinky": "B", "Pinky": "P", "Inky": "I", "Clyde": "C"}
tablero = declare_component("tablero_ghostpredict", path=str(RECURSO.parent / "tablero"))


def cargar_mapas(ruta=RECURSO):
    config = json.loads(ruta.read_text(encoding="utf-8"))
    planos = config.pop("planos")
    mapas = {clave: dict(config, mapa_id=clave, filas=filas) for clave, filas in planos.items()}
    validar_mapas({"mapas": list(mapas.values())})
    return mapas


def escenario(mapa):
    personajes = {"Pac-Man": tuple(mapa["inicio_pacman"])}
    personajes.update({n: tuple(mapa["inicio_fantasmas"][n]) for n in FANTASMAS})
    libres = {(x, y) for y, fila in enumerate(mapa["filas"])
              for x, simbolo in enumerate(fila) if simbolo == "."}
    pildoras = set(map(tuple, mapa["pildoras"]))
    comida = libres - pildoras - set(personajes.values())
    return personajes, pildoras, comida


def colocar(mapa, posiciones, seleccionado, evento):
    """Aplicar solo clics del mapa y personaje activos. Cada ficha ocupa su propia entrada."""
    if (not isinstance(evento, dict) or evento.get("mapa") != mapa["mapa_id"]
            or seleccionado not in MARCAS or evento.get("personaje") != seleccionado):
        raise ValueError("El mapa o personaje cambió. Selecciona de nuevo la celda.")
    x, y = evento.get("x"), evento.get("y")
    if (type(x) is not int or type(y) is not int
            or not 0 <= x < mapa["ancho"] or not 0 <= y < mapa["alto"]):
        raise ValueError("Selecciona una posición dentro del mapa.")
    if mapa["filas"][y][x] != ".":
        raise ValueError("Esa posición es una pared. Elige un pasillo.")
    return {**posiciones, seleccionado: (x, y)}


def registrar_clic(mapa, clave_widget):
    clave = mapa["mapa_id"]
    posiciones = st.session_state["posiciones_por_mapa"]
    try:
        posiciones[clave] = colocar(mapa, posiciones[clave], st.session_state["personaje_activo"],
                                    st.session_state[clave_widget])
    except ValueError as error:
        st.session_state["aviso_posicion"] = str(error)


def mostrar_laberinto():
    try:
        mapas = cargar_mapas()
    except (OSError, ValueError, TypeError, KeyError) as error:
        st.error(f"No se pudieron validar los cinco laberintos. Revisa recursos/laberintos.json. {error}")
        return
    st.caption("Selecciona un personaje y haz clic en un pasillo para colocarlo. Los fantasmas pueden compartir celda.")
    zona, controles = st.columns([1.45, 1], gap="large")
    with controles:
        clave = st.selectbox("Mapa", MAPAS, key="mapa_prediccion")
        mapa = mapas[clave]
        iniciales, pildoras, comida = escenario(mapa)
        memoria = st.session_state.setdefault("posiciones_por_mapa", {})
        personajes = memoria.setdefault(clave, iniciales)
        activo = st.selectbox("Personaje", list(MARCAS), key="personaje_activo")
        st.caption(f"{mapa['ancho']} columnas × {mapa['alto']} filas · Origen (0, 0) arriba a la izquierda")
        aviso = st.session_state.pop("aviso_posicion", None)
        if aviso:
            st.warning(aviso)
        st.markdown("**Posiciones actuales**")
        st.table([{"Marca": MARCAS[n], "Personaje": n, "Columna (x)": x, "Fila (y)": y}
                  for n, (x, y) in personajes.items()])
        coordenadas = st.checkbox("Mostrar coordenadas", value=True)
        puntos = st.checkbox("Mostrar puntos de comida", value=True)
        a, b = st.columns(2)
        a.metric("Comida inicial", len(comida))
        b.metric("Píldoras de poder", len(pildoras))
        st.caption("La comida y las píldoras son referencias iniciales. Colocar una ficha no consume recursos.")
    with zona:
        widget = "tablero_" + clave
        tablero(clave=clave, filas=mapa["filas"], posiciones=personajes, seleccionado=activo,
                marcas=MARCAS, colores=COLORES, pildoras=sorted(pildoras), comida=sorted(comida),
                coordenadas=coordenadas, puntos=puntos, key=widget,
                on_change=lambda: registrar_clic(mapa, widget))
