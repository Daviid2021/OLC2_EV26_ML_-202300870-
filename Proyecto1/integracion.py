"""Una fila por (partida_id, turno). El historial termina en el turno observado."""
from pathlib import Path

import pandas as pd

from limpieza import EVENTOS, FANTASMAS, limpiar, validar_mapas

CLAVE = ["partida_id", "turno"]


def historial(estados, eventos):
    # Primero resumir todos los eventos simultáneos. Los turnos sin eventos
    # heredan el último acumulado de su propia partida, nunca de la siguiente.
    conteos = eventos.groupby(["partida_id", "turno_evento", "evento"]).size().unstack(fill_value=0)
    conteos = conteos.reindex(columns=EVENTOS, fill_value=0).sort_index()
    conteos = conteos.groupby(level=0).cumsum().add_prefix("hist_").reset_index()
    fechas = conteos.rename(columns={"turno_evento": "turno"}).sort_values("turno")
    orden = estados[CLAVE].sort_values("turno")
    acumulado = pd.merge_asof(orden, fechas, on="turno", by="partida_id", direction="backward")
    columnas = ["hist_"+e for e in EVENTOS]
    acumulado[columnas] = acumulado[columnas].fillna(0).astype("int64")
    return acumulado


def referencias(izquierda, derecha, claves, nombre):
    cruce = izquierda[claves].drop_duplicates().merge(
        derecha[claves].drop_duplicates(), how="outer", on=claves, indicator=True, validate="1:1")
    return dict(comparacion=nombre, solo_izquierda=int(cruce._merge.eq("left_only").sum()),
                solo_derecha=int(cruce._merge.eq("right_only").sum()),
                coincidencias=int(cruce._merge.eq("both").sum()))


def integrar(tablas, documento):
    comida, salidas = validar_mapas(documento)
    fuentes, resumen, detalle = limpiar(tablas)
    p, g = fuentes["pacman_states.csv"], fuentes["ghost_states.csv"]
    juegos, meta = fuentes["games.csv"], fuentes["game_metadata.csv"]
    eventos = fuentes["game_events.csv"]
    relaciones = [
        referencias(p, juegos, ["partida_id"], "Estados / partidas"),
        referencias(juegos, meta, ["partida_id"], "Partidas / metadatos"),
        referencias(juegos, eventos, ["partida_id"], "Partidas / eventos"),
        referencias(p, g, CLAVE, "Estados / grupos de fantasmas"),
        referencias(juegos, pd.DataFrame({"mapa_id": list(comida)}), ["mapa_id"], "Partidas / mapas"),
    ]
    # Nunca incorporar campos finales o semilla. Metadatos de sesión identificados por prefijo.
    inicio = juegos[["partida_id", "mapa_id", "estrategia", "prob_mov_fantasma",
                     "agresividad", "vidas_iniciales"]].rename(columns={"mapa_id": "mapa_partida"})
    base = p.merge(inicio, how="left", on="partida_id", validate="m:1")
    sesion = meta.set_index("partida_id").add_prefix("sesion_")
    base = base.join(sesion, on="partida_id", validate="m:1")
    base = base.merge(historial(p, eventos), on=CLAVE, how="left", validate="1:1")
    # Solo se aceptan posiciones transitables. La tabla de vecinos permite
    # corregir movimientos_validos sin aprender nada del resto de partidas.
    def consultar(m, x, y):
        return pd.Series([salidas.get(k) for k in zip(m, x, y)], index=x.index, dtype="Int64")

    vecinos = consultar(base.mapa_id, base.pacman_x, base.pacman_y)
    problemas = pd.DataFrame({
        "partida_ausente": ~base.partida_id.isin(juegos.partida_id),
        "mapa_inconsistente": base.mapa_id.ne(base.mapa_partida).fillna(True),
        "posicion_pacman": vecinos.isna(),
    })
    cambios = {}
    def corregir(campo, nuevo):
        anterior = base[campo]
        distintos = anterior.ne(nuevo).fillna(anterior.isna() != nuevo.isna())
        cambios[campo] = int(distintos.sum())
        base[campo] = nuevo

    corregir("movimientos_validos", vecinos.fillna(base.movimientos_validos))
    corregir("poder_activo", base.tiempo_poder.gt(0).astype("Int64"))
    # Reconstrucción de contadores desde el mapa inicial y los eventos hasta t.
    corregir("vidas", (base.vidas_iniciales - base.hist_muerte).astype("Int64"))
    corregir("pildoras_restantes", (4 - base.hist_poder).astype("Int64"))
    corregir("comida_restante", (base.mapa_id.map(comida) - base.hist_comida).astype("Int64"))
    problemas["recursos_inconsistentes"] = (~base.vidas.between(1, 3) |
        ~base.pildoras_restantes.between(0, 4) | base.comida_restante.lt(0)).fillna(True)
    for distancia, recurso in [("dist_pildora", "pildoras_restantes"), ("dist_comida", "comida_restante")]:
        d = base[distancia]
        corregir(distancia, d.mask(d.eq(-1) & base[recurso].gt(0)).mask(base[recurso].eq(0), -1))

    ancho = g.set_index(CLAVE+["fantasma"]).unstack("fantasma")
    ancho.columns = [f"{nombre.lower()}_{campo}" for campo, nombre in ancho.columns]
    ancho["cantidad_fantasmas"] = g.groupby(CLAVE).size()
    base = base.join(ancho, on=CLAVE, validate="1:1")
    problemas["grupo_incompleto"] = base.cantidad_fantasmas.ne(4)
    for nombre in FANTASMAS:
        prefijo = nombre.lower()+"_"
        x, y = (base.get(prefijo+"ghost_"+eje, pd.Series(pd.NA, index=base.index)) for eje in "xy")
        problemas[prefijo+"posicion"] = consultar(base.mapa_id, x, y).isna()

    descartar = problemas.any(axis=1)
    descartes = pd.concat([base[CLAVE], problemas], axis=1).loc[descartar]
    final = base.loc[~descartar].drop(columns=["cantidad_fantasmas", "mapa_partida"])
    if len(base) != len(p) or final.duplicated(CLAVE).any():
        raise ValueError("Se alteró la cardinalidad de los estados.")
    # El detalle distingue el saneamiento de cada tabla del resultado de los cruces.
    detalle["nulos_limpieza"] = [int(fuentes[f][c].isna().sum()) for f,c in zip(detalle.fuente, detalle.variable)]
    detalle["correcciones_cruce"] = [cambios.get(c, 0) if f == "pacman_states.csv" else 0
                                     for f,c in zip(detalle.fuente, detalle.variable)]
    nulos = final.isna().sum().rename_axis("variable").reset_index(name="nulos_finales")
    return {"estados": final.reset_index(drop=True), "fuentes_limpias": resumen, "variables_limpias": detalle,
            "referencias": pd.DataFrame(relaciones), "descartes": descartes, "faltantes_integrados": nulos}


def exportar_local():
    from carga import CARPETA_LOCAL, cargar, empaquetar, guardar

    datos = empaquetar(CARPETA_LOCAL)
    original = guardar(datos)
    tablas, textos = cargar(datos)
    resultado = integrar(tablas, textos["maze_layouts.json"])
    destino = Path(__file__).parent / "datos" / "fase2" / original.stem
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in resultado.items():
        tabla.to_csv(destino / (nombre+".csv"), index=False, encoding="utf-8-sig")
    print(resultado["fuentes_limpias"].to_string(index=False))
    print("Estados conservados", len(resultado["estados"]))
    print("Estados descartados", len(resultado["descartes"]))
    print("Resultados en", destino)


if __name__ == "__main__":
    exportar_local()
