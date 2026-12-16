import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from streamlit.testing.v1 import AppTest

from carga import CARPETA_LOCAL
from limpieza import MAPAS
from vista_laberinto import RECURSO, cargar_mapas, escenario


class Laberinto(unittest.TestCase):
    def test_recursos_y_personajes(self):
        mapas = cargar_mapas()
        self.assertEqual(set(mapas), set(MAPAS))
        self.assertEqual(len({tuple(m["filas"]) for m in mapas.values()}), 5)
        for clave, esperado in zip(MAPAS, [83, 81, 81, 82, 82]):
            mapa = mapas[clave]
            personajes, pildoras, comida = escenario(mapa)
            self.assertEqual(len(personajes), 5)
            self.assertEqual(len(pildoras), 4)
            self.assertEqual(len(comida), esperado)
            ocupadas = set(personajes.values()) | pildoras
            self.assertFalse(comida & ocupadas)
            libres = {(x, y) for y, fila in enumerate(mapa["filas"])
                      for x, valor in enumerate(fila) if valor == "."}
            self.assertEqual(ocupadas | comida, libres)

    @unittest.skipUnless((CARPETA_LOCAL / "maze_layouts.json").exists(), "Requiere los mapas originales")
    def test_coinciden_con_los_originales(self):
        documento = json.loads((CARPETA_LOCAL / "maze_layouts.json").read_text(encoding="utf-8"))
        mapas = cargar_mapas()
        for original in documento["mapas"]:
            self.assertEqual(mapas[original["mapa_id"]], original)

    def test_pared_invalida(self):
        datos = json.loads(RECURSO.read_text(encoding="utf-8"))
        datos["inicio_pacman"] = [0, 0]
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "mapas.json"
            ruta.write_text(json.dumps(datos), encoding="utf-8")
            with self.assertRaises(ValueError):
                cargar_mapas(ruta)

    def test_cambiar_mapas_sin_cargar_datos(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()
        app.sidebar.radio[0].set_value("Predicción").run()
        for clave, esperado in zip(MAPAS, ["83", "81", "81", "82", "82"]):
            app.selectbox[0].set_value(clave).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual([m.value for m in app.metric], [esperado, "4"])
            self.assertEqual(len(app.get("imgs")), 1)
        app.checkbox[0].uncheck()
        app.checkbox[1].uncheck().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox[0].value, "M05")
        self.assertEqual(app.metric[0].value, "82")
