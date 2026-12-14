import unittest

import numpy as np
import pandas as pd

from distancias import (ACTUALES, DIRECCION, ENTRADAS, ESTADO, NOMBRES, calcular_distancias,
                        caracteristicas)
from exploracion import analizar, comparar_por_mapa, particionar, preparar_eda, resumen_particiones


def ejemplo():
    fila = dict(mapa_id="A", pacman_x=0, pacman_y=0)
    fila.update(dict.fromkeys(ACTUALES, 1))
    fila.update(dict.fromkeys(ESTADO, "normal"))
    fila.update(dict.fromkeys(DIRECCION, "N"))
    for n in NOMBRES:
        fila[n+"_ghost_x"] = 4
        fila[n+"_ghost_y"] = 0
    return pd.DataFrame([fila])


PLANOS = {"A": ["..#..", "..#..", "....."]}


class Geometria(unittest.TestCase):
    def test_mismas_posiciones_en_mapas_distintos(self):
        planos = {**PLANOS, "B": ["....."]*3}
        estados = pd.concat([ejemplo(), ejemplo().assign(mapa_id="B")], ignore_index=True)
        resumen = comparar_por_mapa(estados, planos)
        self.assertEqual(len(resumen), 8)
        self.assertTrue(resumen.Manhattan.eq(4).all())
        self.assertTrue(resumen.loc[resumen.mapa_id == "A", "BFS"].eq(8).all())
        self.assertTrue(resumen.loc[resumen.mapa_id == "B", "BFS"].eq(4).all())

    def test_paredes_y_bordes(self):
        x = ejemplo()
        dist = calcular_distancias(x, PLANOS)
        np.testing.assert_array_equal(dist["Manhattan"], [[4]*4])
        np.testing.assert_array_equal(dist["BFS"], [[8]*4])
        self.assertEqual(caracteristicas(x, PLANOS).salidas.iloc[0], 2)
        self.assertEqual(caracteristicas(x, PLANOS, "Manhattan").amenazas_a_4.iloc[0], 4)
        self.assertEqual(caracteristicas(x, PLANOS).amenazas_a_4.iloc[0], 0)
        for valor in (-1, 2, 5, 1.5, np.nan):
            with self.assertRaises(ValueError):
                calcular_distancias(x.assign(pacman_x=valor), PLANOS)

    def test_ausencia_y_coincidencia(self):
        x = ejemplo()
        x[ESTADO] = "vulnerable"
        x["blinky_ghost_x"] = 0
        salida = caracteristicas(x, PLANOS).iloc[0]
        self.assertEqual(salida.dist_min_amenaza, -1)
        self.assertEqual(salida.dist_min_vulnerable, 0)
        self.assertEqual(salida.amenazas_a_4, 0)

    def test_misma_transformacion_sin_fuga(self):
        x = pd.concat([ejemplo(), ejemplo().assign(pacman_y=2)], ignore_index=True)
        x.index = [13, 9]
        completo = x.assign(pierde_vida=[0, 1], turno=9, partida_id=4, semilla=777,
                            resultado_final="victoria", dist_min_registrada=999, hist_muerte=5)
        lote = caracteristicas(completo, PLANOS)
        individual = caracteristicas(x.loc[[9], ENTRADAS], PLANOS)
        pd.testing.assert_frame_equal(lote.loc[[9]], individual)
        self.assertTrue(set(lote).isdisjoint(set(completo)-set(ENTRADAS)))
        self.assertNotIn("mapa_id", lote)


class Particiones(unittest.TestCase):
    def test_eda_aislado_de_validacion_y_prueba(self):
        base = pd.concat([ejemplo()]*30, ignore_index=True)
        base["partida_id"] = np.repeat(range(10), 3)
        base["turno"] = [0, 1, 2]*10
        base["pacman_y"] = [0, 1, 2]*10
        base["pierde_vida"] = [0, 1, 1]*10
        textos = {"maze_layouts.json": {"mapas": [{"mapa_id": "A", "filas": PLANOS["A"]}]}}
        fuente = pd.DataFrame({"partida_id": range(10), "estrategia": "evasivo"}).astype("string")
        original = preparar_eda(base, {"games.csv": fuente}, textos)
        registro = original[0]
        reserva = registro.loc[registro.conjunto != "Entrenamiento", "partida_id"]
        base.loc[base.partida_id.isin(reserva), ["pacman_x", "pierde_vida"]] = [999, 8]
        fuente.loc[fuente.partida_id.astype(int).isin(reserva), "estrategia"] = pd.NA
        modificado = preparar_eda(base, {"games.csv": fuente}, textos)
        for antes, despues in zip(original[2]+original[3], modificado[2]+modificado[3]):
            pd.testing.assert_frame_equal(antes, despues)
        self.assertEqual(len(original[2][0]), 21)
        self.assertEqual(original[3][0].filas.iloc[0], 7)

    def test_grupos_y_reproducibilidad(self):
        base = pd.DataFrame({"partida_id": np.repeat(range(1530), 2), "turno": [0, 1]*1530})
        grupos = particionar(base)
        pd.testing.assert_frame_equal(grupos, particionar(base.sample(frac=1, random_state=34)))
        self.assertTrue(grupos.partida_id.is_unique)
        resumen = resumen_particiones(base, grupos)
        self.assertEqual(resumen.partidas.tolist(), [1071, 229, 230])
        self.assertEqual(resumen.estados.sum(), len(base))
        with self.assertRaises(ValueError):
            particionar(pd.concat([base, base]))

    def test_analisis(self):
        x = pd.concat([ejemplo().assign(pacman_y=y) for y in [0, 1, 1, 2, 2, 0]], ignore_index=True)
        train, distancias, ranking, corr = analizar(x.assign(pierde_vida=["0","1"]*3), PLANOS)
        self.assertEqual(len(train), 6)
        self.assertEqual(len(distancias), 4)
        self.assertIn("dist_blinky", set(ranking.variable))
        self.assertNotIn("pierde_vida", set(ranking.variable))
        self.assertIn("pierde_vida", corr.columns)
