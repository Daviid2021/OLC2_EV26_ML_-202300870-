"""Reglas deterministas del diccionario v1. No se estiman parámetros estadísticos."""
import pandas as pd

from carga import CLAVES

FANTASMAS = ("Blinky", "Pinky", "Inky", "Clyde")
MAPAS = tuple(f"M0{i}" for i in range(1, 6))
EVENTOS = ("comida", "poder", "fantasma_comido", "muerte", "victoria")
DIRECCIONES = tuple("NSOE")
CATEGORIAS = {
    "mapa_id": MAPAS, "estrategia": ("aleatorio", "recolector", "evasivo", "hibrido"),
    "resultado_final": ("derrota", "victoria", "limite"),
    "direccion": DIRECCIONES, "direccion_fantasma": DIRECCIONES,
    "fantasma": FANTASMAS, "estado_fantasma": ("normal", "vulnerable"),
    "evento": EVENTOS, "actor": ("Pacman", *FANTASMAS),
    "tema_visual": ("azul", "clasico", "neon"), "resolucion": ("720p", "1080p", "1440p"),
    "control": ("teclado", "mando"), "idioma": ("es", "en", "pt"),
}
RANGOS = {
    "partida_id": (1, None), "turno": (0, 179), "evento_id": (1, None),
    "turno_evento": (1, 180), "valor": (0, 200), "vidas_iniciales": (3, 3),
    "turnos_finales": (1, 180), "puntuacion_final": (0, None), "vidas_finales": (0, 3),
    "semilla_simulacion": (None, None), "volumen": (0, 100), "codigo_sesion": (100000, 999999),
    "pacman_x": (0, 14), "pacman_y": (0, 12), "ghost_x": (0, 14), "ghost_y": (0, 12),
    "vidas": (1, 3), "puntuacion": (0, None), "comida_restante": (0, None),
    "pildoras_restantes": (0, 4), "tiempo_poder": (0, 13), "dist_comida": (-1, None),
    "dist_pildora": (-1, None), "movimientos_validos": (1, 4),
    "dist_min_registrada": (0, None), "fantasmas_cercanos": (0, 4), "poder_activo": (0, 1),
}
UNIDADES = {"valor": "pts", "tiempo_poder": "turnos", "dist_comida": "bloques",
            "dist_pildora": "bloques", "dist_min_registrada": "bloques"}


def convertir(campo, serie):
    if campo == "pierde_vida":
        if not serie.isin(["0", "1"]).all():
            raise ValueError("Etiqueta inválida. Se detuvo la carga para conservar el objetivo.")
        return serie
    s = serie.str.strip().replace("", pd.NA)
    if campo in CATEGORIAS:
        valores = {v.casefold(): v for v in CATEGORIAS[campo]}
        if campo == "estado_fantasma":
            valores.update(nomral="normal", vulnreable="vulnerable")
        return s.str.casefold().map(valores).astype("string")
    if campo == "poder_activo":
        s = s.str.casefold().replace({"sí": "1", "no": "0"})
    if campo in UNIDADES:
        s = s.str.replace(r"\s+" + UNIDADES[campo] + "$", "", regex=True)
    if campo in RANGOS:
        inferior, superior = RANGOS[campo]
        n = pd.to_numeric(s.where(s.str.fullmatch(r"-?\d+")), errors="coerce")
        if inferior is not None:
            n = n.where(n >= inferior)
        if superior is not None:
            n = n.where(n <= superior)
        return n.astype("Int64")
    if campo in ("prob_mov_fantasma", "agresividad", "ruido_aleatorio"):
        n = pd.to_numeric(s, errors="coerce")
        if campo == "ruido_aleatorio":
            return n.where(n.ge(0) & n.lt(1))
        permitidos = [0.5, 0.7, 0.9] if campo == "prob_mov_fantasma" else [0.55, 0.75, 0.95]
        return n.where(n.isin(permitidos))
    raise ValueError(f"Columna sin regla en el diccionario v1 — {campo}")


def limpiar(tablas):
    fuentes, resumen, detalle = {}, [], []
    for nombre, claves in CLAVES.items():
        original = tablas[nombre]
        filas = original.drop_duplicates()
        t = pd.DataFrame({c: convertir(c, filas[c]) for c in filas})
        if t[claves].isna().any(axis=None):
            raise ValueError(f"{nombre} contiene claves inválidas. No se imputan.")
        if nombre == "game_events.csv":
            puntos = t.evento.map({"comida": 10, "poder": 50, "fantasma_comido": 200, "victoria": 0})
            valido = t.valor.eq(puntos) | (t.evento.eq("muerte") & t.valor.between(0, 2))
            t["valor"] = t.valor.where(valido)
            if t[["turno_evento", "evento"]].isna().any(axis=None):
                raise ValueError("Evento sin turno o tipo válido. No se puede ordenar el historial.")
        for c in t:
            detalle.append(dict(fuente=nombre, variable=c, nulos_antes=int(original[c].isna().sum()),
                                fuera_dominio=int((filas[c].notna() & t[c].isna()).sum()),
                                normalizados=int((filas[c] != t[c].astype("string")).sum())))
        t = t.drop_duplicates()
        if t.duplicated(claves).any():
            conflicto = t.loc[t.duplicated(claves, keep=False), claves].iloc[0].to_dict()
            raise ValueError(f"{nombre} tiene valores incompatibles para la clave {conflicto}.")
        fuentes[nombre] = t.reset_index(drop=True)
        resumen.append(dict(fuente=nombre, antes=len(original), despues=len(t),
                            duplicados_exactos=len(original)-len(filas),
                            duplicados_normalizados=len(filas)-len(t)))
    return fuentes, pd.DataFrame(resumen), pd.DataFrame(detalle)


def validar_mapas(documento):
    mapas, comida, salidas = {}, {}, {}
    for m in documento["mapas"]:
        clave, filas = m["mapa_id"], m["filas"]
        if (clave not in MAPAS or clave in mapas or m["ancho"] != 15 or m["alto"] != 13
                or len(filas) != 13 or any(len(f) != 15 or set(f)-set("#.") for f in filas)):
            raise ValueError(f"Mapa inválido o duplicado — {clave}")
        libres = {(x, y) for y, fila in enumerate(filas) for x, letra in enumerate(fila) if letra == "."}
        inicio = m["inicio_fantasmas"]
        ocupadas = {tuple(p) for p in [m["inicio_pacman"], *inicio.values(), *m["pildoras"]]}
        if (set(inicio) != set(FANTASMAS) or len(m["pildoras"]) != 4
                or len(set(map(tuple, m["pildoras"]))) != 4 or not ocupadas <= libres):
            raise ValueError(f"Posiciones iniciales inválidas en {clave}.")
        mapas[clave] = filas
        comida[clave] = len(libres - ocupadas)
        for x, y in libres:
            salidas[clave, x, y] = sum(p in libres for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
    if set(mapas) != set(MAPAS):
        raise ValueError("Deben existir los cinco mapas M01 a M05.")
    return comida, salidas
