"""SUNAT vía Practicas.pe y criterio de perfil Ingeniería de Sistemas e Informática."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cazador.fuentes import Oferta
from test_fuentes import Replay

FIX = Path(__file__).with_name('fixtures')
LISTA = (FIX / 'practicas_sunat.html').read_text(encoding='utf-8')
CON = (FIX / 'practicas_sunat_detalle_con.html').read_text(encoding='utf-8')
SIN = (FIX / 'practicas_sunat_detalle_sin.html').read_text(encoding='utf-8')


def test_real_listado_sunat_tiene_solo_concluidos_y_no_descarga_detalles():
    from cazador.practicas_pe import practicas_sunat
    s = Replay(LISTA)
    assert practicas_sunat(s, [], 1, 0) == []
    assert [c[1] for c in s.llamadas] == ['https://www.practicas.pe/pre-profesional-en-sunat-300.html']


def test_vigente_sunat_conserva_carrera_cierre_y_enlace_de_origen():
    # Muestra controlada: SOLO se cambia el estado de una tarjeta real concluida.
    from cazador.practicas_pe import practicas_sunat
    s = Replay(LISTA.replace('Concluido', 'Vigente', 1), CON)
    [o] = practicas_sunat(s, [], 1, 0)
    assert o.fuente == 'Practicas.pe (SUNAT)'
    assert o.empresa == 'SUNAT'
    assert o.sector == 'Público'
    assert o.id_externo == '70740'
    assert o.cierre == '2026-11-05'
    assert 'INGENIERÍA DE SISTEMAS' in o.texto
    assert o.modalidad.endswith('Profesional · Presencial') or 'Profesional' in o.modalidad


def test_fuente_sunat_registrada():
    from cazador.fuentes import FUENTES
    assert 'practicas_sunat' in FUENTES


class PerfilTiTests(unittest.TestCase):
    def setUp(self):
        scratch = Path.home() / 'AppData/Local/hermes/cache/scratch'
        scratch.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        config = dict(palabras_fuertes=['ciberseguridad'], palabras_medias=[], palabras_excluidas=['vigilante'],
                      puntaje_minimo=4, consultas={}, paginas_por_consulta=1, pausa_segundos=0,
                      fuentes_perfil_ti=['practicas_sunat'],
                      palabras_perfil_ti=['ingenieria de sistemas', 'ingenieria de computacion y sistemas', 'informatica'])
        (self.root / 'config.json').write_text(json.dumps(config), encoding='utf-8')

    def oferta(self, fuente, id_, texto, titulo='Convocatoria N° 7: Practicante de Soporte'):
        return Oferta(fuente=fuente, sector='Público', id_externo=id_, titulo=titulo, empresa='SUNAT',
                      url='https://example.test/' + id_, texto=texto)

    def buscar(self, ofertas):
        from cazador import motor
        class Ses:
            def close(self): pass
        fuentes = {'practicas_sunat': lambda *a: [o for o in ofertas if o.fuente == 'Practicas.pe (SUNAT)'],
                   'practicas_bcp': lambda *a: [o for o in ofertas if o.fuente == 'Practicas.pe (BCP)']}
        with patch.object(motor, 'FUENTES', fuentes), patch.object(motor, 'sesion', Ses):
            return motor.buscar(self.root, fuentes=['practicas_sunat', 'practicas_bcp'])

    def test_sunat_acepta_sistemas_aunque_no_sea_ciberseguridad_y_lo_explica(self):
        r = self.buscar([self.oferta('Practicas.pe (SUNAT)', 'a', 'Egresado de INGENIERÍA INDUSTRIAL, INGENIERÍA DE SISTEMAS'),
                         self.oferta('Practicas.pe (SUNAT)', 'b', 'Egresado de CONTABILIDAD, DERECHO')])
        [o] = r['ofertas']
        self.assertIn('ingenieria de sistemas', o['motivos'].lower().replace('í', 'i'))
        self.assertIn('perfil', o['motivos'].lower())
        self.assertEqual(o['nivel'], 'Prácticas')
        self.assertEqual(next(f for f in r['fuentes'] if f['id'] == 'practicas_sunat')['aceptadas'], 1)

    def test_el_criterio_de_perfil_no_se_aplica_a_otras_fuentes(self):
        r = self.buscar([self.oferta('Practicas.pe (BCP)', 'c', 'Egresado de INGENIERÍA DE SISTEMAS')])
        self.assertEqual(r['ofertas'], [])

    def test_perfil_no_rescata_exclusiones_ni_palabras_parciales(self):
        r = self.buscar([self.oferta('Practicas.pe (SUNAT)', 'd', 'Vigilante con informatica', titulo='Vigilante'),
                         self.oferta('Practicas.pe (SUNAT)', 'e', 'Requiere ofimática y sistemática')])
        self.assertEqual(r['ofertas'], [])
