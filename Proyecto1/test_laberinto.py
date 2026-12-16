import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from streamlit.testing.v1 import AppTest

from carga import CARPETA_LOCAL
from limpieza import MAPAS
from distancias import ENTRADAS, ESTADO
from vista_laberinto import (RECURSO, cargar_mapas, colocar, escenario, preparar_estado,
                             valores_iniciales)


class Laberinto(unittest.TestCase):
    def test_estado_observable_en_cada_mapa(self):
        for mapa in cargar_mapas().values():
            posiciones = escenario(mapa)[0]
            valores = valores_iniciales(mapa)
            valores.update(pierde_vida=1, partida_id=12)
            fila = preparar_estado(mapa, posiciones, valores)
            self.assertEqual(list(fila), ENTRADAS)
            self.assertEqual(fila["pacman_x"], posiciones["Pac-Man"][0])
            valores.update(comida_restante=0, pildoras_restantes=0, vidas=1, tiempo_poder=13,
                           puntuacion=fila["comida_restante"]*10 + 400)
            valores.update(dict.fromkeys(ESTADO, "vulnerable"))
            self.assertEqual(preparar_estado(mapa, posiciones, valores)["vidas"], 1)

    def test_errores_de_estado(self):
        mapa = cargar_mapas()["M02"]
        posiciones = escenario(mapa)[0]
        valores = valores_iniciales(mapa)
        for cambio in [dict(vidas=0), dict(vidas=4), dict(puntuacion=-1), dict(puntuacion=200),
                       dict(comida_restante=82), dict(pildoras_restantes=5), dict(tiempo_poder=14),
                       dict(tiempo_poder=1), dict(direccion="W"), dict(vidas=True),
                       dict(blinky_estado_fantasma="vulnerable"), dict(inky_estado_fantasma="otro"),
                       dict(pildoras_restantes=3, tiempo_poder=1, puntuacion=50),
                       dict(comida_restante=80, puntuacion=0)]:
            with self.subTest(cambio=cambio), self.assertRaises(ValueError):
                preparar_estado(mapa, posiciones, {**valores, **cambio})
        with self.assertRaisesRegex(ValueError, "pared"):
            preparar_estado(mapa, {**posiciones, "Clyde": (0, 0)}, valores)

    def test_editar_y_restablecer_un_solo_mapa(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()
        app.sidebar.radio[0].set_value("Predicción").run()
        app.number_input(key="M01_vidas").set_value(2).run()
        app.selectbox[0].set_value("M02").run()
        app.number_input(key="M02_tiempo_poder").set_value(5).run()
        self.assertIn("píldora", app.error[0].value)
        app.number_input(key="M02_pildoras_restantes").set_value(3)
        app.number_input(key="M02_puntuacion").set_value(50).run()
        self.assertFalse(app.exception)
        self.assertTrue(app.success)
        for campo in ESTADO:
            self.assertEqual(app.selectbox(key="M02_"+campo).value, "vulnerable")
        app.selectbox(key="M02_direccion").set_value("O").run()
        app.selectbox(key="M02_inky_estado_fantasma").set_value("normal").run()
        self.assertIn("Inky", app.error[0].value)
        app.button[0].click().run()
        self.assertTrue(app.success)
        self.assertEqual(app.selectbox(key="M02_direccion").value, "E")
        self.assertEqual(app.number_input(key="M02_tiempo_poder").value, 0)
        app.selectbox[0].set_value("M01").run()
        self.assertEqual(app.number_input(key="M01_vidas").value, 2)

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

    def test_colocar_solo_al_seleccionado(self):
        for clave, mapa in cargar_mapas().items():
            iniciales = escenario(mapa)[0]
            for nombre in iniciales:
                destino = (13, 1) if nombre != "Pinky" else (13, 11)
                evento = dict(mapa=clave, personaje=nombre, x=destino[0], y=destino[1])
                nuevas = colocar(mapa, iniciales, nombre, evento)
                self.assertEqual(nuevas, {**iniciales, nombre: destino})
                self.assertEqual(list(nuevas.values()).count(destino), 2)
                self.assertEqual(iniciales, escenario(mapa)[0])

    def test_rechazar_pared_limites_y_clic_desactualizado(self):
        mapa = cargar_mapas()["M01"]
        iniciales = escenario(mapa)[0]
        clic = dict(mapa="M01", personaje="Blinky", x=13, y=1)
        for cambio in [dict(x=0), dict(x=-1), dict(x=15), dict(y=13), dict(y=-1),
                       dict(x=True), dict(y=1.5), dict(mapa="M02"), dict(personaje="Pinky")]:
            with self.subTest(cambio=cambio), self.assertRaises(ValueError):
                colocar(mapa, iniciales, "Blinky", {**clic, **cambio})
        self.assertEqual(iniciales, escenario(mapa)[0])

    def test_evento_del_tablero_y_memoria_por_mapa(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()
        app.sidebar.radio[0].set_value("Predicción").run()
        app.selectbox[1].set_value("Blinky").run()
        # AppTest no ofrece click para componentes HTML. Enviamos su evento JSON.
        tablero = app.get("component_instance")[0].proto
        estados = app._tree.get_widget_states()
        evento = dict(mapa="M01", personaje="Blinky", x=13, y=1)
        estados.widgets.add(id=tablero.id, json_value=json.dumps(evento))
        app._run(estados)
        for clave, fila in [("M01", 1), ("M02", 11), ("M01", 1)]:
            app.selectbox[0].set_value(clave).run()
            self.assertFalse(app.exception)
            datos = json.loads(app.get("component_instance")[0].proto.json_args)
            self.assertEqual(datos["posiciones"]["Blinky"], [13, fila])
            tabla = app.table[0].value.set_index("Personaje")
            self.assertEqual(tabla.loc["Blinky", "Fila (y)"], fila)
        app.button[0].click().run()
        self.assertEqual(app.session_state["posiciones_por_mapa"]["M01"]["Blinky"], (13, 11))

    def test_cambiar_mapas_sin_cargar_datos(self):
        app = AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=45).run()
        app.sidebar.radio[0].set_value("Predicción").run()
        for clave, esperado in zip(MAPAS, ["83", "81", "81", "82", "82"]):
            app.selectbox[0].set_value(clave).run()
            self.assertFalse(app.exception)
            self.assertFalse(app.error)
            self.assertEqual([m.value for m in app.metric], [esperado, "4"])
            self.assertEqual(len(app.get("component_instance")), 1)
        app.checkbox[0].uncheck()
        app.checkbox[1].uncheck().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox[0].value, "M05")
        self.assertEqual(app.metric[0].value, "82")
