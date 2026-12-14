"""Geometría compartida por lotes de entrenamiento y estados individuales."""
from collections import deque
from functools import lru_cache

import numpy as np
import pandas as pd

from limpieza import DIRECCIONES, FANTASMAS

NOMBRES = tuple(n.lower() for n in FANTASMAS)
POSICIONES = ["pacman"] + [n+"_ghost" for n in NOMBRES]
DIRECCION = ["direccion"] + [n+"_direccion_fantasma" for n in NOMBRES]
ESTADO = [n+"_estado_fantasma" for n in NOMBRES]
COORDENADAS = [p+"_"+e for p in POSICIONES for e in "xy"]
ACTUALES = ["vidas", "puntuacion", "comida_restante", "pildoras_restantes", "tiempo_poder"]
ENTRADAS = ["mapa_id", *COORDENADAS, *DIRECCION, *ESTADO, *ACTUALES]


def vecinos(filas, x, y):
    for a, b in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
        if 0 <= b < len(filas) and 0 <= a < len(filas[b]) and filas[b][a] == ".":
            yield a, b


@lru_cache(maxsize=10)
def caminos(filas):
    """BFS desde cada celda libre. Solo depende de la geometría fija del mapa."""
    ancho = len(filas[0])
    total = ancho * len(filas)
    dist = np.full((total, total), -1, dtype=np.int16)
    for y, fila in enumerate(filas):
        for x, celda in enumerate(fila):
            if celda != ".":
                continue
            inicio = y*ancho + x
            dist[inicio, inicio] = 0
            cola = deque([(x, y)])
            while cola:
                a, b = cola.popleft()
                for u, v in vecinos(filas, a, b):
                    destino = v*ancho + u
                    if dist[inicio, destino] == -1:
                        dist[inicio, destino] = dist[inicio, b*ancho+a] + 1
                        cola.append((u, v))
    dist.setflags(write=False)
    return dist


def calcular_distancias(base, planos):
    """Devuelve dos matrices con columnas Blinky, Pinky, Inky y Clyde."""
    if not base.mapa_id.isin(planos).all():
        raise ValueError("Mapa desconocido.")
    coords = base[COORDENADAS].to_numpy(dtype=float, na_value=np.nan)
    if not np.isfinite(coords).all() or (coords != np.floor(coords)).any():
        raise ValueError("Se necesitan coordenadas enteras para los cinco personajes.")
    x, y = coords[:, 0::2], coords[:, 1::2]
    bfs = np.empty((len(base), 4), dtype=np.int16)
    for clave, indices in base.groupby("mapa_id", observed=True).indices.items():
        filas = tuple(planos[clave])
        ancho = len(filas[0])
        a, b = x[indices], y[indices]
        if (a < 0).any() or (a >= ancho).any() or (b < 0).any() or (b >= len(filas)).any():
            raise ValueError("Posición fuera del laberinto.")
        posiciones = (b*ancho+a).astype(int)
        bfs[indices] = caminos(filas)[posiciones[:, :1], posiciones[:, 1:]]
    if (bfs < 0).any():
        raise ValueError("Posición sobre pared o sin camino transitable.")
    manhattan = abs(x[:, 1:]-x[:, :1]) + abs(y[:, 1:]-y[:, :1])
    return {"Manhattan": manhattan.astype(np.int16), "BFS": bfs}


def caracteristicas(base, planos, metodo="BFS"):
    """Lista explícita de predictores. Acepta también una sola fila sin etiqueta."""
    if metodo not in ("BFS", "Manhattan"):
        raise ValueError("Método de distancia desconocido.")
    datos = base[ENTRADAS]
    if not datos[DIRECCION].isin(DIRECCIONES).all(axis=None):
        raise ValueError("Dirección inválida.")
    if not datos[ESTADO].isin(["normal", "vulnerable"]).all(axis=None):
        raise ValueError("Estado de fantasma inválido.")
    salida = datos[COORDENADAS + DIRECCION + ESTADO + ACTUALES].copy()
    dist = calcular_distancias(datos, planos)[metodo]
    for i, nombre in enumerate(NOMBRES):
        salida["dist_"+nombre] = dist[:, i]
    vulnerables = datos[ESTADO].eq("vulnerable").to_numpy(dtype=bool)
    for grupo, mascara in [("amenaza", ~vulnerables), ("vulnerable", vulnerables)]:
        # Una distancia cero significa coincidencia de posiciones. Reservar -1 para ausencia.
        minimo = np.where(mascara, dist, np.inf).min(axis=1)
        salida["dist_min_"+grupo] = np.where(mascara.any(axis=1), minimo, -1).astype(int)
    salida["amenazas_a_4"] = ((dist <= 4) & ~vulnerables).sum(axis=1)
    salida["salidas"] = [len(list(vecinos(planos[m], x, y))) for m, x, y in
                         zip(datos.mapa_id, datos.pacman_x, datos.pacman_y)]
    return salida
