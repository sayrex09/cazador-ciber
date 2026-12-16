import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch


class WebTests(unittest.TestCase):
    def setUp(self):
        from cazador.web import crear_servidor
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.server = crear_servidor(self.root, 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def get(self, path):
        return urllib.request.urlopen(self.base + path)

    def test_home_has_filters_and_no_external_scripts(self):
        with self.get('/') as response:
            body = response.read().decode()
        self.assertIn('Buscar ofertas', body)
        self.assertIn('id="nivel"', body)
        self.assertIn('Prácticas del MEF', body)
        self.assertIn('Practicas.pe · BCP', body)
        self.assertIn('unete.sunat.gob.pe', body)
        self.assertNotIn('src="https://', body)

    def test_empty_data_is_honest(self):
        data = json.load(self.get('/api/datos'))
        self.assertEqual(data['ofertas'], [])
        self.assertFalse(data['generado'])

    def test_reads_saved_results(self):
        (self.root/'data').mkdir()
        data = {'generado':'2026-11-24', 'ofertas':[{'titulo':'SOC Junior'}]}
        (self.root/'data'/'resultado.json').write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(json.load(self.get('/api/datos')), data)

    def test_post_requires_local_token(self):
        request = urllib.request.Request(self.base+'/api/buscar', data=b'{}', headers={'Content-Type':'application/json'})
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(request)
        self.assertEqual(raised.exception.code, 403)

    def test_search_runs_in_background_and_reads_back(self):
        home = self.get('/').read().decode()
        import re
        token = re.search(r'name="api-token" content="([^"]+)"', home).group(1)
        event = threading.Event()
        def search(root, progreso=None):
            event.set()
            return {'ofertas': []}
        with patch('cazador.web.ejecutar_busqueda', search):
            request = urllib.request.Request(self.base+'/api/buscar', data=b'{}', headers={'X-Cazador-Token':token, 'Content-Type':'application/json'})
            with urllib.request.urlopen(request) as response:
                self.assertEqual(response.status, 202)
            self.assertTrue(event.wait(3))
        self.assertIn('ejecutando', json.load(self.get('/api/estado')))

    def test_cv_sin_analisis_es_honesto_y_con_analisis_no_expone_rutas(self):
        self.assertEqual(json.load(self.get('/api/cv')), {'disponible': False})
        (self.root/'data').mkdir(exist_ok=True)
        analisis = {'mercado': {'con_descripcion': 5}, 'brechas': [], 'archivos': {'json': 'C:/privado'}, 'cv': {'fuente': 'C:/privado/cv.pdf', 'caracteres': 10}}
        (self.root/'data'/'cv_analisis.json').write_text(json.dumps(analisis), encoding='utf-8')
        datos = json.load(self.get('/api/cv'))
        self.assertTrue(datos['disponible'])
        self.assertEqual(datos['mercado']['con_descripcion'], 5)
        self.assertNotIn('C:/privado', json.dumps(datos))

    def test_panel_incluye_seccion_cv_y_la_busqueda_intenta_analizarlo(self):
        self.assertIn('Mi CV frente al mercado', self.get('/').read().decode())
        llamadas = []
        with patch('cazador.web.ejecutar_busqueda', lambda root, progreso=None: {'ofertas': []}), \
                patch('cazador.web.analizar_cv', lambda root: llamadas.append(root)):
            import re
            token = re.search(r'name="api-token" content="([^"]+)"', self.get('/').read().decode()).group(1)
            request = urllib.request.Request(self.base+'/api/buscar', data=b'{}', headers={'X-Cazador-Token': token, 'Content-Type': 'application/json'})
            urllib.request.urlopen(request).close()
            import time
            for _ in range(50):
                if llamadas:
                    break
                time.sleep(0.1)
        self.assertEqual(llamadas, [self.root])

    def test_unknown_path_not_exposed(self):
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.get('/config.json')
        self.assertEqual(raised.exception.code, 404)

    def test_missing_csv_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.get('/api/exportar')
        self.assertEqual(raised.exception.code, 404)

    def test_rejects_host_rebinding(self):
        request = urllib.request.Request(self.base+'/', headers={'Host':'evil.example'})
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(request)
        self.assertEqual(raised.exception.code, 403)
