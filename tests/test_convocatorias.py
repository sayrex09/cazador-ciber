import unittest
from pathlib import Path
from cazador import convocatorias as c
from cazador.fuentes import FUENTES

FIX = Path(__file__).parent / 'fixtures'


class ConvocatoriasTests(unittest.TestCase):
    def test_tarjetas_reales(self):
        filas = c._tarjetas((FIX / 'convocatorias_lista.html').read_bytes())
        self.assertEqual(len(filas), 7)
        f = filas[0]
        self.assertEqual((f['id'], f['empresa'], f['cierre'], f['ubicacion'], f['salario'], f['vigente']),
                         ('651047', 'PROINVERSIÓN', '2026-12-28', 'Lima', 'S/. 1500', True))
        self.assertIn('Tecnologías de la Información', f['titulo'])
        self.assertTrue(all(x['url'].startswith('https://www.convocatoriasdetrabajo.com/') for x in filas))

    def test_detalle_trae_requisitos(self):
        t = c._detalle((FIX / 'convocatorias_detalle.html').read_bytes())
        self.assertIn('Angular', t)

    def test_estructura_desconocida_no_es_cero_ofertas(self):
        with self.assertRaises(RuntimeError):
            c._tarjetas(b'<html>Just a moment...</html>')

    def test_registrada(self):
        self.assertIn('convocatorias', FUENTES)


if __name__ == '__main__':
    unittest.main()


class CasTests(unittest.TestCase):
    def test_cas_lista_y_detalle_traen_cursos_exigidos(self):
        filas = c._tarjetas((FIX / 'convocatorias_cas_lista.html').read_bytes())
        sbn = next(f for f in filas if 'Seguridad de la Información' in f['titulo'])
        self.assertEqual((sbn['contrato'], sbn['salario'], sbn['cierre']), ('CAS', 'S/. 6000', '2026-12-21'))
        t = c._detalle((FIX / 'convocatorias_cas_detalle.html').read_bytes())
        self.assertIn('Curso en ISO/IEC 27001', t)

    def test_filtro_de_titulo_ti_deja_ti_y_quita_administrativos(self):
        ok = lambda t: bool(c.TI.search(c._sin_tildes(t)))
        self.assertTrue(ok('CAS N° 046: Especialista de Seguridad de la Información'))
        self.assertTrue(ok('PROGRAMADOR JAVA'))
        self.assertFalse(ok('CAS N° 002: AUXILIAR ADMINISTRATIVO'))
        self.assertFalse(ok('CAS N° 80: ANALISTA EN ADMINISTRACIÓN DE PERSONAS'))
