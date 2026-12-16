import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from cazador.almacen import Almacen, ESQUEMA


def fila(uid="servir:1", **extra):
    datos = dict(uid=uid, fuente="servir", sector="Público", titulo="Analista SOC",
                 empresa="Entidad", url="https://example.test/1", ubicacion="Lima",
                 modalidad="", publicado="", cierre="", salario="", nivel="Junior",
                 puntaje=10, motivos="soc", texto="Descripción original", consultas=["SOC"])
    datos.update(extra)
    return datos


class AlmacenTests(unittest.TestCase):
    def setUp(self):
        scratch = Path.home() / "AppData/Local/hermes/cache/scratch"
        scratch.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name) / "data" / "ofertas.db"

    def abrir(self):
        almacen = Almacen(self.ruta)
        self.addCleanup(almacen.db.close)
        return almacen

    def test_migra_tabla_anterior_sin_perder_campos_y_persiste_texto(self):
        self.ruta.parent.mkdir()
        with sqlite3.connect(self.ruta) as db:
            db.execute(ESQUEMA)
            db.execute("INSERT INTO ofertas (uid,titulo,primera_vez,ultima_vez) VALUES (?,?,?,?)",
                       ("vieja:1", "Título conservado", "2026-01-01", "2026-01-01"))
        db.close()
        almacen = self.abrir()
        almacen.guardar([fila()], "2026-02-01T10:00:00+00:00")
        filas = {f["uid"]: f for f in almacen.listar()}
        self.assertEqual(filas["vieja:1"]["titulo"], "Título conservado")
        self.assertEqual(filas["servir:1"]["texto"], "Descripción original")
        self.assertEqual(filas["servir:1"]["consultas"], ["SOC"])
        self.assertTrue(filas["servir:1"]["actual"])
        self.assertFalse(filas["vieja:1"]["actual"])


    def test_corridas_vacias_no_borran_ofertas_ni_marcan_antiguas_como_nuevas(self):
        almacen = self.abrir()
        almacen.guardar([fila()], "2026-01-01T10:00:00+00:00")
        almacen.guardar([fila(titulo="SOC actualizado")], "2026-01-02T10:00:00+00:00")
        self.assertFalse(almacen.listar()[0]["nueva"])
        self.assertEqual(len(almacen.de_la_corrida("2026-01-02T10:00:00+00:00")), 1)
        almacen.guardar([], "2026-01-03T10:00:00+00:00",
                        fuentes=[{"id": "servir", "estado": "error", "error": "offline"}])
        datos = almacen.listar()
        self.assertEqual(len(datos), 1)
        self.assertFalse(datos[0]["actual"])
        self.assertFalse(datos[0]["nueva"])
        self.assertEqual(datos[0]["primera_vez"], "2026-01-01T10:00:00+00:00")
        self.assertEqual(datos[0]["ultima_vez"], "2026-01-02T10:00:00+00:00")
        historia = almacen.historial()
        self.assertEqual(len(historia), 3)
        self.assertEqual(historia[0]["total"], 0)
        self.assertEqual(historia[0]["fuentes"][0]["estado"], "error")
        self.assertEqual(almacen.db.execute("SELECT COUNT(*) FROM observaciones").fetchone()[0], 2)
        original = almacen.db.execute("SELECT datos FROM observaciones ORDER BY generado LIMIT 1").fetchone()[0]
        self.assertEqual(json.loads(original)["titulo"], "Analista SOC")


if __name__ == "__main__":
    unittest.main()
