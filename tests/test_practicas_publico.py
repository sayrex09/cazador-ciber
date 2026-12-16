import unittest
from pathlib import Path

from cazador import practicas_publico as pp
from cazador.fuentes import FUENTES
from cazador.motor import _sin_duplicadas

FIX = Path(__file__).parent / 'fixtures'


class PublicoTests(unittest.TestCase):
    def test_tarjetas_reales(self):
        filas, total = pp._tarjetas((FIX / 'practicas_publico_lista.html').read_bytes())
        self.assertEqual((len(filas), total), (8, 8))
        f = filas[0]
        self.assertEqual((f['id'], f['empresa'], f['cierre'], f['ubicacion'], f['salario']),
                         ('72074', 'PROINVERSIÓN', '2026-12-28', 'Lima', '1500'))
        self.assertTrue(all(x['url'].startswith('https://www.practicas.pe/oferta-') for x in filas))

    def test_estructura_desconocida_no_es_cero_ofertas(self):
        with self.assertRaises(RuntimeError):
            pp._tarjetas(b'<html>Just a moment...</html>')

    def test_registrada(self):
        self.assertIn('practicas_publico', FUENTES)

    def test_misma_convocatoria_en_dos_agregadores_cuenta_una_vez(self):
        a = dict(uid='A:1', sector='Público', titulo='Convocatoria N° 030-2026: Practicante', empresa='MINISTERIO DEL AMBIENTE(MINAM)', cierre='')
        b = dict(uid='B:2', sector='Público', titulo='N° 030-2026: Practicante', empresa='MINISTERIO DEL AMBIENTE (MINAM)', cierre='2026-12-17')
        c = dict(uid='C:3', sector='Público', titulo='N° 030-2026: Practicante', empresa='SUNARP', cierre='2026-12-17')
        d = dict(uid='D:4', sector='Privado', titulo='N° 030-2026: Practicante', empresa='MINISTERIO DEL AMBIENTE(MINAM)', cierre='')
        r = _sin_duplicadas([a, b, c, d])
        self.assertEqual([x['uid'] for x in r], ['B:2', 'C:3', 'D:4'])


if __name__ == '__main__':
    unittest.main()
