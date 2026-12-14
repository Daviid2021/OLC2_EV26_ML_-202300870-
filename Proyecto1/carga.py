"""Inspección de fuentes sin extracción de rutas del ZIP ni limpieza destructiva."""
import csv
import json
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pandas as pd

CLAVES = {
    "games.csv": ["partida_id"],
    "game_metadata.csv": ["partida_id"],
    "pacman_states.csv": ["partida_id", "turno"],
    "ghost_states.csv": ["partida_id", "turno", "fantasma"],
    "game_events.csv": ["partida_id", "evento_id"],
}
ARCHIVOS = [*CLAVES, "maze_layouts.json", "DICCIONARIO.md", "LEEME.md"]
CARPETA_LOCAL = Path(__file__).resolve().parents[2] / "GhostPredict_Estudiantes"


def empaquetar(carpeta):
    """Copiar los ocho archivos sin cambiar sus bytes. Fecha fija para un hash estable."""
    salida = BytesIO()
    with ZipFile(salida, "w") as paquete:
        for nombre in ARCHIVOS:
            paquete.writestr(ZipInfo(nombre), (carpeta / nombre).read_bytes(), compress_type=ZIP_DEFLATED)
    return salida.getvalue()


def guardar(datos, carpeta=Path(__file__).parent / "datos" / "originales"):
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / (sha256(datos).hexdigest() + ".zip")
    if not ruta.exists():
        ruta.write_bytes(datos)
    if ruta.read_bytes() != datos:
        raise ValueError("La copia del paquete no coincide con el original.")
    return ruta


def cargar(datos):
    tablas, textos = {}, {}
    with ZipFile(BytesIO(datos)) as zipfile:
        for nombre in ARCHIVOS:
            entradas = [i for i in zipfile.infolist() if not i.is_dir()
                        and PurePosixPath(i.filename).name == nombre]
            if len(entradas) != 1:
                raise ValueError(f"{nombre} aparece {len(entradas)} veces. Se espera una.")
            try:
                texto = zipfile.read(entradas[0]).decode("utf-8-sig")
                if nombre not in CLAVES:
                    textos[nombre] = json.loads(texto) if nombre.endswith(".json") else texto
                    continue
                filas = csv.reader(StringIO(texto), strict=True)
                columnas = next(filas, [])
                requeridas = set(CLAVES[nombre])
                if nombre == "pacman_states.csv":
                    requeridas.add("pierde_vida")
                if len(set(columnas)) != len(columnas) or not all(columnas):
                    raise ValueError("Encabezados vacíos o repetidos.")
                if requeridas.difference(columnas):
                    raise ValueError(f"Faltan columnas {sorted(requeridas.difference(columnas))}")
                for fila in filas:
                    if len(fila) != len(columnas):
                        raise ValueError(f"Ancho incorrecto en línea {filas.line_num}.")
                tablas[nombre] = pd.read_csv(StringIO(texto), dtype="string",
                                             keep_default_na=False, na_values=[""])
            except (ValueError, csv.Error) as error:
                raise ValueError(f"{nombre} — {error}") from error
    return tablas, textos


def auditar(tablas):
    resumen, variables = [], []
    for nombre, tabla in tablas.items():
        claves = CLAVES[nombre]
        vacios = tabla.apply(lambda s: s.str.strip().eq("").fillna(True))
        resumen.append(dict(fuente=nombre, filas=len(tabla), columnas=len(tabla.columns),
                            duplicados=int(tabla.duplicated().sum()),
                            claves_repetidas=int(tabla.duplicated(claves).sum()),
                            claves_incompletas=int(vacios[claves].any(axis=1).sum()),
                            claves_distintas=len(tabla.loc[~vacios[claves].any(axis=1), claves].drop_duplicates())))
        for campo in tabla:
            serie = tabla.loc[~vacios[campo], campo]
            numericos = pd.to_numeric(serie, errors="coerce").notna().sum()
            tipo = ("vacío" if serie.empty else "numérico" if numericos == len(serie)
                    else "mixto" if numericos else "texto")
            variables.append(dict(fuente=nombre, variable=campo, tipo_aparente=tipo,
                                  faltantes=int(vacios[campo].sum()),
                                  porcentaje=round(100*vacios[campo].mean(), 3) if len(tabla) else None,
                                  distintos=serie.nunique()))
    return pd.DataFrame(resumen), pd.DataFrame(variables)
