"""Fase 6.1. Vista estática y selección del escenario inicial."""
import json
from pathlib import Path

import streamlit as st
from matplotlib.figure import Figure
from matplotlib.patches import Circle, FancyBboxPatch, RegularPolygon

from limpieza import FANTASMAS, MAPAS, validar_mapas

RECURSO = Path(__file__).parent / "recursos" / "laberintos.json"
COLORES = {"Pac-Man": "#ffda45", "Blinky": "#ff7279", "Pinky": "#ff9dd5",
           "Inky": "#57e3e4", "Clyde": "#ffad54"}
MARCAS = {"Pac-Man": "J", "Blinky": "B", "Pinky": "P", "Inky": "I", "Clyde": "C"}
FONDO = "#09172d"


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


def dibujar(mapa, coordenadas=True, mostrar_comida=True):
    personajes, pildoras, comida = escenario(mapa)
    ancho, alto = mapa["ancho"], mapa["alto"]
    fig = Figure(figsize=(8, 7), dpi=110, facecolor=FONDO)
    ax = fig.add_axes([0.065, 0.025, 0.91, 0.91] if coordenadas else [0.02, 0.02, 0.96, 0.96])
    ax.set(xlim=(-0.5, ancho-0.5), ylim=(alto-0.5, -0.5), aspect="equal", facecolor=FONDO)
    for borde in ax.spines.values():
        borde.set_visible(False)
    if coordenadas:
        ax.set_xticks(range(ancho))
        ax.set_yticks(range(alto))
        ax.xaxis.tick_top()
        ax.tick_params(colors="#aec5e0", labelsize=10, length=0, pad=7)
    else:
        ax.set_axis_off()

    for y, fila in enumerate(mapa["filas"]):
        for x, valor in enumerate(fila):
            if valor == "#":
                ax.add_patch(FancyBboxPatch((x-.47, y-.47), .94, .94,
                             boxstyle="round,pad=0,rounding_size=0.12",
                             facecolor="#194780", edgecolor="#3574c2", linewidth=.9))
            elif (x, y) in pildoras:
                ax.add_patch(Circle((x, y), .25, color="#533e21"))
                ax.add_patch(Circle((x, y), .16, facecolor="#ffc461", edgecolor="#fff0ba"))
            elif mostrar_comida and (x, y) in comida:
                ax.add_patch(Circle((x, y), .065, color="#dae4f4"))

    for nombre, pos in personajes.items():
        color = COLORES[nombre]
        marcador = (Circle(pos, .39, color=color) if nombre == "Pac-Man" else
                    RegularPolygon(pos, 6, radius=.44, color=color))
        ax.add_patch(marcador)
        ax.text(*pos, MARCAS[nombre], ha="center", va="center", color=FONDO,
                fontsize=14, fontweight="bold")
    return fig


def mostrar_laberinto():
    try:
        mapas = cargar_mapas()
    except (OSError, ValueError, TypeError, KeyError) as error:
        st.error(f"No se pudieron validar los cinco laberintos. Revisa recursos/laberintos.json. {error}")
        return
    st.caption("Estado inicial del laberinto · Selecciona un mapa para explorar sus pasillos y recursos.")
    tablero, controles = st.columns([1.45, 1], gap="large")
    with controles:
        clave = st.selectbox("Mapa", MAPAS, key="mapa_prediccion")
        mapa = mapas[clave]
        personajes, pildoras, comida = escenario(mapa)
        st.caption(f"{mapa['ancho']} columnas × {mapa['alto']} filas · Origen (0, 0) arriba a la izquierda")
        a, b = st.columns(2)
        a.metric("Comida inicial", len(comida))
        b.metric("Píldoras de poder", len(pildoras))
        st.markdown("**Posiciones iniciales**")
        st.table([{"Marca": MARCAS[n], "Personaje": n, "Columna (x)": x, "Fila (y)": y}
                  for n, (x, y) in personajes.items()])
        coordenadas = st.checkbox("Mostrar coordenadas", value=True)
        puntos = st.checkbox("Mostrar puntos de comida", value=True)
        st.caption("Las paredes son azules, la comida son puntos blancos y las píldoras son círculos dorados.")
    with tablero:
        st.pyplot(dibujar(mapa, coordenadas, puntos), use_container_width=True,
                  bbox_inches=None, facecolor=FONDO, dpi=110)
