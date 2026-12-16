import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cazador.fuentes import Oferta


class SesionFalsa:
    def __init__(self):
        self.cerrada = False

    def close(self):
        self.cerrada = True


class MotorTests(unittest.TestCase):
    def setUp(self):
        scratch = Path.home() / "AppData/Local/hermes/cache/scratch"
        scratch.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.config = dict(palabras_fuertes=["soc", "ciberseguridad"], palabras_medias=["redes"],
                           palabras_excluidas=["vigilante"], puntaje_minimo=4,
                           consultas={"servir": ["SOC"], "bumeran": ["soc"]},
                           paginas_por_consulta=2, pausa_segundos=0)
        self.escribir_config()

    def escribir_config(self):
        (self.root / "config.json").write_text(json.dumps(self.config), encoding="utf-8")

    def oferta(self, id="1", **campos):
        datos = dict(fuente="SERVIR", sector="Público", id_externo=id,
                     titulo="Analista SOC junior", empresa="Entidad", url="https://example.test/1",
                     texto="Funciones de ciberseguridad", consultas={"SOC"})
        datos.update(campos)
        return Oferta(**datos)

    def test_busqueda_genera_json_csv_y_metadatos_filtrados(self):
        from cazador import motor
        mensajes = []
        sesiones = []

        def crear_sesion():
            sesion = SesionFalsa()
            sesiones.append(sesion)
            return sesion

        def servir(sesion, consultas, paginas, pausa):
            self.assertEqual(consultas, ["SOC"])
            self.assertEqual(paginas, 2)
            self.assertEqual(pausa, 0)
            return [self.oferta(), self.oferta("2", titulo="Vigilante", texto="")]

        with patch.object(motor, "FUENTES", {"servir": servir}), patch.object(motor, "sesion", crear_sesion):
            resultado = motor.buscar(self.root, progreso=mensajes.append)
        self.assertEqual(resultado["resumen"], dict(total=1, nuevas=1, publicas=1, privadas=0))
        oferta = resultado["ofertas"][0]
        self.assertEqual(oferta["nivel"], "Junior")
        self.assertEqual(oferta["texto"], "Funciones de ciberseguridad")
        self.assertEqual(oferta["consultas"], ["SOC"])
        self.assertTrue(oferta["actual"])
        self.assertTrue(mensajes)
        self.assertTrue(sesiones[0].cerrada)
        self.assertEqual(resultado["fuentes"][0]["id"], "servir")
        self.assertEqual(resultado["fuentes"][0]["total"], 2)
        self.assertEqual(resultado["fuentes"][0]["aceptadas"], 1)
        self.assertEqual(resultado["fuentes"][0]["estado"], "ok")
        self.assertEqual(json.loads((self.root / "data/resultado.json").read_text(encoding="utf-8")), resultado)
        self.assertTrue((self.root / "data/ofertas.csv").read_bytes().startswith(b"\xef\xbb\xbf"))
        with (self.root / "data/ofertas.csv").open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.DictReader(archivo))
        self.assertEqual(filas[0]["titulo"], oferta["titulo"])
        for ruta in resultado["archivos"].values():
            self.assertTrue(Path(ruta).is_file())


    def test_fuente_fallida_y_fuente_vacia_conservan_historial_no_verificado(self):
        from cazador import motor
        def servir(*args):
            return [self.oferta()]
        def bumeran(*args):
            return [self.oferta("9", fuente="Bumeran", sector="Privado")]
        with patch.object(motor, "FUENTES", {"servir": servir, "bumeran": bumeran}), patch.object(motor, "sesion", SesionFalsa):
            primero = motor.buscar(self.root)
            def fallar(*args):
                raise RuntimeError("Sin conexión")
            with patch.dict(motor.FUENTES, {"servir": fallar, "bumeran": lambda *args: []}):
                segundo = motor.buscar(self.root)
        self.assertEqual(len(segundo["ofertas"]), 2)
        self.assertEqual(segundo["resumen"]["nuevas"], 0)
        self.assertTrue(all(not f["actual"] for f in segundo["ofertas"]))
        self.assertTrue(all(f["ultima_vez"] == primero["generado"] for f in segundo["ofertas"]))
        estados = {e["id"]: e for e in segundo["fuentes"]}
        self.assertEqual(estados["servir"]["estado"], "error")
        self.assertIn("Sin conexión", estados["servir"]["error"])
        self.assertEqual(estados["bumeran"]["estado"], "vacia")
        self.assertEqual(estados["bumeran"]["aceptadas"], 0)


    def test_concurrencia_limitada_a_tres_con_sesiones_independientes(self):
        from cazador import motor
        import threading
        import time
        barrera = threading.Barrier(3)
        bloqueo = threading.Lock()
        activas = 0
        maximas = 0
        sesiones = []
        def fuente(sesion, *args):
            nonlocal activas, maximas
            with bloqueo:
                activas += 1
                maximas = max(maximas, activas)
                numero = len(sesiones)
                sesiones.append(sesion)
            try:
                if numero < 3:
                    barrera.wait(timeout=2)
                time.sleep(0.02)
                return []
            finally:
                with bloqueo:
                    activas -= 1
        registro = {f"fuente{i}": fuente for i in range(5)}
        with patch.object(motor, "FUENTES", registro), patch.object(motor, "sesion", SesionFalsa):
            resultado = motor.buscar(self.root)
        self.assertEqual(maximas, 3)
        self.assertEqual(len({id(s) for s in sesiones}), 5)
        self.assertTrue(all(s.cerrada for s in sesiones))
        self.assertTrue(all(e["estado"] == "vacia" for e in resultado["fuentes"]))


    def test_deduplica_por_uid_combina_consultas_y_descarta_cierres_conocidos(self):
        from cazador import motor
        ofertas = [self.oferta(texto="", consultas={"SOC"}),
                   self.oferta(texto="Funciones ciberseguridad", salario="S/ 5000", consultas={"Seguridad"}),
                   self.oferta("2"), self.oferta("3", cierre="2000-01-01"),
                   self.oferta("4", cierre="01/01/2000"), self.oferta("5", cierre="desconocido")]
        with patch.object(motor, "FUENTES", {"servir": lambda *args: ofertas}), patch.object(motor, "sesion", SesionFalsa):
            resultado = motor.buscar(self.root)
        self.assertEqual({f["uid"] for f in resultado["ofertas"]}, {"SERVIR:1", "SERVIR:2", "SERVIR:5"})
        primera = next(f for f in resultado["ofertas"] if f["uid"] == "SERVIR:1")
        self.assertEqual(primera["consultas"], ["SOC", "Seguridad"])
        self.assertEqual(primera["texto"], "Funciones ciberseguridad")
        self.assertEqual(primera["salario"], "S/ 5000")
        self.assertEqual(resultado["fuentes"][0]["aceptadas"], 3)
        self.assertEqual(resultado["resumen"]["total"], 3)


    def test_omite_linkedin_por_defecto_y_respeta_fuentes_configuradas(self):
        from cazador import motor
        llamadas = []
        def fuente(nombre):
            def ejecutar(*args):
                llamadas.append(nombre)
                return []
            return ejecutar
        registro = {n: fuente(n) for n in ("servir", "bumeran", "linkedin")}
        with patch.object(motor, "FUENTES", registro), patch.object(motor, "sesion", SesionFalsa):
            motor.buscar(self.root)
            self.assertNotIn("linkedin", llamadas)
            self.assertEqual(set(llamadas), {"servir", "bumeran"})
            llamadas.clear()
            self.config["fuentes"] = ["bumeran"]
            self.escribir_config()
            motor.buscar(self.root)
            self.assertEqual(llamadas, ["bumeran"])
            llamadas.clear()
            motor.buscar(self.root, fuentes=["servir", "servir"])
            self.assertEqual(llamadas, ["servir"])
            llamadas.clear()
            resultado = motor.buscar(self.root, fuentes=[])
            self.assertEqual(llamadas, [])
            self.assertEqual(resultado["fuentes"], [])


    def test_csv_neutraliza_formulas_sin_alterar_json(self):
        from cazador import motor
        ataques = ["=SOC()", "+SOC", "-SOC", "@SOC", "  =SOC()", "\tSOC", "\rSOC", "\n=SOC()"]
        ofertas = [self.oferta(str(i), titulo=t, empresa="+Entidad", texto="soc")
                   for i, t in enumerate(ataques)]
        with patch.object(motor, "FUENTES", {"servir": lambda *args: ofertas}), patch.object(motor, "sesion", SesionFalsa):
            resultado = motor.buscar(self.root)
        self.assertEqual({f["titulo"] for f in resultado["ofertas"]}, set(ataques))
        with (self.root / "data/ofertas.csv").open(encoding="utf-8-sig", newline="") as archivo:
            filas = list(csv.DictReader(archivo))
        self.assertEqual({f["titulo"] for f in filas}, {"'" + t for t in ataques})
        self.assertTrue(all(f["empresa"] == "'+Entidad" for f in filas))


    def test_exports_atomicos_conservan_archivo_anterior_si_reemplazo_falla(self):
        from cazador import motor
        import os
        ofertas = [self.oferta()]
        with patch.object(motor, "FUENTES", {"servir": lambda *args: ofertas}), patch.object(motor, "sesion", SesionFalsa):
            with patch("os.replace", wraps=os.replace) as reemplazos:
                motor.buscar(self.root)
            self.assertGreaterEqual(reemplazos.call_count, 2)
            for llamada in reemplazos.call_args_list:
                temporal, destino = map(Path, llamada.args)
                self.assertEqual(temporal.parent, destino.parent)
            for nombre in ("resultado.json", "ofertas.csv"):
                with self.subTest(nombre=nombre):
                    destino = self.root / "data" / nombre
                    anterior = destino.read_bytes()
                    reemplazar = os.replace
                    def fallar(origen, objetivo):
                        if Path(objetivo) == destino:
                            raise PermissionError("Archivo bloqueado")
                        return reemplazar(origen, objetivo)
                    with patch("os.replace", side_effect=fallar):
                        with self.assertRaisesRegex(PermissionError, "bloqueado"):
                            motor.buscar(self.root)
                    self.assertEqual(destino.read_bytes(), anterior)
                    self.assertEqual(list((self.root / "data").glob("*.tmp")), [])


    def test_cierre_recien_detectado_y_cierre_historico_se_conservan_fuera_de_ofertas(self):
        from cazador import motor
        from cazador.almacen import Almacen
        ofertas = [self.oferta(cierre="2999-01-01")]
        with patch.object(motor, "FUENTES", {"servir": lambda *args: ofertas}), patch.object(motor, "sesion", SesionFalsa):
            motor.buscar(self.root)
            ofertas[:] = [self.oferta(cierre="2000-01-01")]
            resultado = motor.buscar(self.root)
            self.assertEqual(resultado["ofertas"], [])
            self.assertEqual(resultado["resumen"]["total"], 0)
            self.assertEqual(resultado["fuentes"][0]["aceptadas"], 0)
            self.assertEqual(resultado["cerradas"][0]["uid"], "SERVIR:1")
            self.assertTrue(resultado["cerradas"][0]["cerrada"])
            ofertas.clear()
            posterior = motor.buscar(self.root)
        self.assertEqual(posterior["ofertas"], [])
        self.assertFalse(posterior["cerradas"][0]["actual"])
        almacen = Almacen(self.root / "data/ofertas.db")
        try:
            self.assertEqual(almacen.listar()[0]["cierre"], "2000-01-01")
            self.assertEqual(len(almacen.historial()), 3)
        finally:
            almacen.db.close()


    def test_error_de_cierre_de_sesion_no_aborta_otras_fuentes(self):
        from cazador import motor
        class SesionConError(SesionFalsa):
            def close(self):
                raise RuntimeError("Error cerrando sesión")
        sesiones = iter([SesionConError(), SesionFalsa()])
        with patch.object(motor, "FUENTES", {"servir": lambda *args: [], "bumeran": lambda *args: []}), patch.object(motor, "sesion", lambda: next(sesiones)):
            resultado = motor.buscar(self.root)
        self.assertEqual(len(resultado["fuentes"]), 2)
        self.assertEqual(sum(e["estado"] == "error" for e in resultado["fuentes"]), 1)
        self.assertEqual(sum(e["estado"] == "vacia" for e in resultado["fuentes"]), 1)


    def test_sin_resultados_exporta_cabeceras_completas_y_resumen_cero(self):
        from cazador import motor
        with patch.object(motor, "FUENTES", {"servir": lambda *args: []}), patch.object(motor, "sesion", SesionFalsa):
            resultado = motor.buscar(self.root)
        self.assertEqual(resultado["ofertas"], [])
        self.assertEqual(resultado["resumen"], dict(total=0, nuevas=0, publicas=0, privadas=0))
        with (self.root / "data/ofertas.csv").open(encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            self.assertTrue({"nivel", "puntaje", "texto", "ultima_vez", "actual", "nueva"}.issubset(lector.fieldnames))
            self.assertEqual(list(lector), [])


if __name__ == "__main__":
    unittest.main()
