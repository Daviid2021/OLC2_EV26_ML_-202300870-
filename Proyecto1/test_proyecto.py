import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from streamlit.testing.v1 import AppTest

from carga import CLAVES, auditar, cargar, guardar


def paquete(omitir=None):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as z:
        for fuente, claves in CLAVES.items():
            if fuente == omitir:
                continue
            campos = claves + (["pierde_vida"] if fuente == "pacman_states.csv" else [])
            fila = ",".join(["1"] * len(campos)) + ",\n"
            z.writestr("datos/"+fuente, ",".join(campos)+",extra\n"+fila*2)
        z.writestr("maze_layouts.json", "{}")
        for nombre in ["DICCIONARIO.md", "LEEME.md"]:
            z.writestr(nombre, "Prueba")
    return buffer.getvalue()


class Pruebas(unittest.TestCase):
    def test_original(self):
        datos = paquete()
        with TemporaryDirectory() as tmp:
            self.assertEqual(guardar(datos, Path(tmp)).read_bytes(), datos)
        tablas, _ = cargar(datos)
        fuentes, variables = auditar(tablas)
        self.assertEqual(fuentes.duplicados.sum(), 5)
        self.assertEqual(variables.faltantes.sum(), 10)
        self.assertEqual(tablas["pacman_states.csv"].pierde_vida.tolist(), ["1", "1"])

    def test_falta_fuente(self):
        with self.assertRaisesRegex(ValueError, "games.csv"):
            cargar(paquete("games.csv"))

    def test_interfaz(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=20)
        self.assertFalse(app.exception)
        self.assertEqual(app.title[0].value, "GhostPredict")
