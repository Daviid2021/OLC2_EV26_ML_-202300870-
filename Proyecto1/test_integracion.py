import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from carga import ARCHIVOS, CARPETA_LOCAL, cargar, empaquetar, guardar
from integracion import CLAVE, historial, integrar
from limpieza import convertir, validar_mapas


class Reglas(unittest.TestCase):
    def test_dominios(self):
        def convertir_lista(campo, valores):
            return convertir(campo, pd.Series(valores, dtype="string")).tolist()

        self.assertEqual(convertir_lista("dist_pildora", ["-1", "6 bloques", "-3"]), [-1, 6, pd.NA])
        self.assertEqual(convertir_lista("direccion", [" n ", "X"]), ["N", pd.NA])
        self.assertEqual(convertir_lista("poder_activo", ["Sí", "No"]), [1, 0])
        self.assertEqual(convertir_lista("estado_fantasma", ["nomral", "VULNREABLE"]), ["normal", "vulnerable"])
        self.assertEqual(convertir_lista("tiempo_poder", ["13 turnos", "14"]), [13, pd.NA])
        with self.assertRaisesRegex(ValueError, "Etiqueta"):
            convertir_lista("pierde_vida", ["2"])

    def test_eventos_simultaneos_y_futuros(self):
        estados = pd.DataFrame({"partida_id": [1, 1, 1, 2], "turno": [0, 3, 4, 4]})
        eventos = pd.DataFrame({"partida_id": [1, 1, 1, 1], "turno_evento": [5, 3, 3, 3],
                                "evento": ["muerte", "poder", "fantasma_comido", "fantasma_comido"]})
        h = historial(estados, eventos).set_index(CLAVE)
        self.assertEqual(len(h), 4)
        self.assertEqual(h.hist_muerte.sum(), 0)
        self.assertEqual(h.loc[(1, 3), "hist_fantasma_comido"], 2)
        self.assertEqual(h.loc[(1, 4), "hist_poder"], 1)
        self.assertEqual(h.loc[(1, 0)].sum(), 0)
        self.assertEqual(h.loc[(2, 4)].sum(), 0)

    def test_mapa_invalido(self):
        with self.assertRaises(ValueError):
            validar_mapas({"mapas": []})


@unittest.skipUnless(all((CARPETA_LOCAL / n).is_file() for n in ARCHIVOS), "Requiere el paquete v1 local.")
class PaqueteOficial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        datos = empaquetar(CARPETA_LOCAL)
        with TemporaryDirectory() as tmp:
            ruta = guardar(datos, Path(tmp))
            cls.tablas, textos = cargar(ruta.read_bytes())
        cls.documento = textos["maze_layouts.json"]
        cls.resultado = integrar(cls.tablas, cls.documento)

    def test_cardinalidad_y_etiquetas(self):
        base = self.resultado["estados"]
        original = self.tablas["pacman_states.csv"].drop_duplicates().copy()
        original[CLAVE] = original[CLAVE].astype("Int64")
        self.assertEqual(len(original), 138234)
        self.assertEqual(len(base), 124373)
        self.assertEqual(base.partida_id.nunique(), 1530)
        self.assertFalse(base.duplicated(CLAVE).any())
        self.assertEqual(len(self.resultado["descartes"])+len(base), len(original))
        etiquetas = original.set_index(CLAVE).pierde_vida
        self.assertTrue(base.set_index(CLAVE).pierde_vida.equals(etiquetas.reindex(base.set_index(CLAVE).index)))
        self.assertFalse(any("final" in c or "semilla" in c for c in base))
        self.assertEqual(self.resultado["referencias"][["solo_izquierda","solo_derecha"]].sum().sum(), 0)

    def test_consistencia(self):
        base = self.resultado["estados"]
        self.assertTrue((base.vidas == 3-base.hist_muerte).all())
        self.assertTrue((base.pildoras_restantes == 4-base.hist_poder).all())
        self.assertTrue((base.dist_pildora.eq(-1) == base.pildoras_restantes.eq(0)).all())
        self.assertTrue(base.movimientos_validos.between(1, 4).all())
        for n in ["blinky", "pinky", "inky", "clyde"]:
            self.assertTrue(base[n+"_ghost_x"].notna().all())
            self.assertTrue(base[n+"_ghost_y"].notna().all())

    def test_conflicto_de_clave(self):
        tablas = dict(self.tablas)
        juegos = tablas["games.csv"]
        extra = juegos.iloc[[0]].copy()
        extra["mapa_id"] = "M01" if extra.mapa_id.iloc[0] != "M01" else "M02"
        tablas["games.csv"] = pd.concat([juegos, extra], ignore_index=True)
        with self.assertRaisesRegex(ValueError, "incompatibles"):
            integrar(tablas, self.documento)
