"""Fase 6.2.2. Editor de estados observables por mapa y sesión."""
import json
from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from distancias import ACTUALES, COORDENADAS, DIRECCION, ENTRADAS, ESTADO
from limpieza import CATEGORIAS, DIRECCIONES, FANTASMAS, MAPAS, RANGOS, validar_mapas

RECURSO = Path(__file__).parent / "recursos" / "laberintos.json"
COLORES = {"Pac-Man": "#ffda45", "Blinky": "#ff7279", "Pinky": "#ff9dd5",
           "Inky": "#57e3e4", "Clyde": "#ffad54"}
MARCAS = {"Pac-Man": "J", "Blinky": "B", "Pinky": "P", "Inky": "I", "Clyde": "C"}
tablero = declare_component("tablero_ghostpredict", path=str(RECURSO.parent / "tablero"))
ETIQUETAS = {"vidas": "Vidas", "puntuacion": "Puntuación", "comida_restante": "Comida restante",
             "pildoras_restantes": "Píldoras restantes", "tiempo_poder": "Turnos de poder"}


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


def valores_iniciales(mapa):
    _, pildoras, comida = escenario(mapa)
    return {**dict.fromkeys(DIRECCION, "N"), "direccion": "E", **dict.fromkeys(ESTADO, "normal"),
            "vidas": 3, "puntuacion": 0, "comida_restante": len(comida),
            "pildoras_restantes": len(pildoras), "tiempo_poder": 0}


def limites(campo, iniciales):
    if campo in ("comida_restante", "pildoras_restantes"):
        return 0, iniciales[campo]
    return RANGOS[campo]


def validar_posicion(mapa, x, y):
    if (type(x) is not int or type(y) is not int
            or not 0 <= x < mapa["ancho"] or not 0 <= y < mapa["alto"]):
        raise ValueError("Selecciona una posición dentro del mapa.")
    if mapa["filas"][y][x] != ".":
        raise ValueError("Esa posición es una pared. Elige un pasillo.")


def preparar_estado(mapa, posiciones, valores):
    """Validar y ordenar exclusivamente los campos observables de distancias.ENTRADAS."""
    iniciales = valores_iniciales(mapa)
    fila = {"mapa_id": mapa["mapa_id"]}
    for i, nombre in enumerate(("Pac-Man", *FANTASMAS)):
        punto = posiciones.get(nombre)
        if not isinstance(punto, (tuple, list)) or len(punto) != 2:
            raise ValueError(f"Falta la posición de {nombre}.")
        validar_posicion(mapa, *punto)
        fila.update(zip(COORDENADAS[2*i:2*i+2], punto))
        if valores.get(DIRECCION[i]) not in DIRECCIONES:
            raise ValueError(f"Selecciona una dirección válida para {nombre}.")
        fila[DIRECCION[i]] = valores[DIRECCION[i]]
    for campo in ACTUALES:
        minimo, maximo = limites(campo, iniciales)
        valor = valores.get(campo)
        if type(valor) is not int or valor < minimo or (maximo is not None and valor > maximo):
            rango = f"entre {minimo} y {maximo}" if maximo is not None else "no negativo"
            raise ValueError(f"{ETIQUETAS[campo]} requiere un entero {rango}.")
        fila[campo] = valor
    consumidas = iniciales["pildoras_restantes"] - fila["pildoras_restantes"]
    if fila["tiempo_poder"] and not consumidas:
        raise ValueError("Para activar el poder debe haberse consumido al menos una píldora.")
    for nombre, campo in zip(FANTASMAS, ESTADO):
        if valores.get(campo) not in CATEGORIAS["estado_fantasma"]:
            raise ValueError(f"Selecciona la vulnerabilidad de {nombre}.")
        if valores[campo] == "vulnerable" and not fila["tiempo_poder"]:
            raise ValueError(f"{nombre} requiere poder activo para ser vulnerable.")
        if valores[campo] == "normal" and fila["tiempo_poder"]:
            raise ValueError(f"Con poder activo, selecciona vulnerable para {nombre}.")
        fila[campo] = valores[campo]
    base = puntos_recursos(iniciales, fila)
    extra = fila["puntuacion"] - base
    if extra < 0 or extra % 200 or (extra and not consumidas):
        regla = " más 200 por cada fantasma comido" if consumidas else ""
        raise ValueError(f"La puntuación debe ser {base} por los recursos consumidos{regla}.")
    return {campo: fila[campo] for campo in ENTRADAS}


def puntos_recursos(iniciales, valores):
    return (10 * (iniciales["comida_restante"] - valores["comida_restante"])
            + 50 * (iniciales["pildoras_restantes"] - valores["pildoras_restantes"]))


def colocar(mapa, posiciones, seleccionado, evento):
    """Aplicar solo clics del mapa y personaje activos. Cada ficha ocupa su propia entrada."""
    if (not isinstance(evento, dict) or evento.get("mapa") != mapa["mapa_id"]
            or seleccionado not in MARCAS or evento.get("personaje") != seleccionado):
        raise ValueError("El mapa o personaje cambió. Selecciona de nuevo la celda.")
    x, y = evento.get("x"), evento.get("y")
    validar_posicion(mapa, x, y)
    return {**posiciones, seleccionado: (x, y)}


def registrar_clic(mapa, clave_widget):
    clave = mapa["mapa_id"]
    posiciones = st.session_state["posiciones_por_mapa"]
    try:
        posiciones[clave] = colocar(mapa, posiciones[clave], st.session_state["personaje_activo"],
                                    st.session_state[clave_widget])
    except ValueError as error:
        st.session_state["aviso_posicion"] = str(error)


def restablecer(mapa):
    clave = mapa["mapa_id"]
    st.session_state["posiciones_por_mapa"][clave] = escenario(mapa)[0]
    st.session_state["valores_por_mapa"].pop(clave, None)
    for campo, valor in valores_iniciales(mapa).items():
        st.session_state[f"{clave}_{campo}"] = valor
    st.session_state.pop("aviso_posicion", None)
    st.session_state["personaje_activo"] = "Pac-Man"


def sincronizar_poder(clave):
    estado = "vulnerable" if st.session_state[f"{clave}_tiempo_poder"] else "normal"
    for campo in ESTADO:
        st.session_state[f"{clave}_{campo}"] = estado


def editar_variables(mapa, posiciones):
    clave = mapa["mapa_id"]
    iniciales = valores_iniciales(mapa)
    # Streamlit retira los widgets ocultos al cambiar de mapa. Guardar una copia independiente.
    memoria = st.session_state.setdefault("valores_por_mapa", {})
    valores = memoria.setdefault(clave, iniciales.copy())
    for campo, valor in valores.items():
        st.session_state.setdefault(f"{clave}_{campo}", valor)

    st.subheader("Estado actual")
    for zona, campo in zip(st.columns(5), ACTUALES):
        minimo, maximo = limites(campo, iniciales)
        opciones = dict(on_change=sincronizar_poder, args=(clave,)) if campo == "tiempo_poder" else {}
        valores[campo] = zona.number_input(ETIQUETAS[campo], min_value=minimo, max_value=maximo,
                                           step=1, key=f"{clave}_{campo}", **opciones)
    st.caption(f"Puntos por recursos consumidos · {puntos_recursos(iniciales, valores)}. "
               "Suma 200 por cada fantasma comido. Cambiar los turnos de poder actualiza los cuatro fantasmas.")
    st.subheader("Última dirección y vulnerabilidad")
    st.caption("N · Norte   /   S · Sur   /   O · Oeste   /   E · Este")
    for zona, nombre, campo in zip(st.columns(5), ("Pac-Man", *FANTASMAS), DIRECCION):
        valores[campo] = zona.selectbox(f"Dirección de {nombre}", DIRECCIONES, key=f"{clave}_{campo}")
    for zona, nombre, campo in zip(st.columns(5)[1:], FANTASMAS, ESTADO):
        valores[campo] = zona.selectbox(f"Estado de {nombre}", CATEGORIAS["estado_fantasma"],
                                        key=f"{clave}_{campo}")
    st.button(f"Restablecer {clave}", on_click=restablecer, args=(mapa,))
    try:
        fila = preparar_estado(mapa, posiciones, valores)
    except ValueError as error:
        st.error(str(error))
        return None
    st.success("Estado válido para el mapa " + clave)
    return fila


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
        b.metric("Píldoras iniciales", len(pildoras))
        st.caption("La comida y las píldoras son referencias iniciales. Colocar una ficha no consume recursos.")
    with zona:
        widget = "tablero_" + clave
        tablero(clave=clave, filas=mapa["filas"], posiciones=personajes, seleccionado=activo,
                marcas=MARCAS, colores=COLORES, pildoras=sorted(pildoras), comida=sorted(comida),
                coordenadas=coordenadas, puntos=puntos, key=widget,
                on_change=lambda: registrar_clic(mapa, widget))
    return editar_variables(mapa, personajes)
