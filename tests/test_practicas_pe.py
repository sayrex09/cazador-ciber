"""Muestras reales del listado BCP: una vigente y una concluida."""
from pathlib import Path
from test_fuentes import Replay
import pytest

FIX=Path(__file__).with_name('fixtures')


def test_tarjetas_separan_vigente_y_concluida_sin_incluir_publicidad():
    from cazador.practicas_pe import _tarjetas
    filas=_tarjetas((FIX/'practicas_bcp.html').read_text(encoding='utf-8'))
    assert len(filas)==2
    assert filas[0]['id']=='71506'
    assert filas[0]['vigente'] is True
    assert filas[0]['titulo']=='Convocatoria para Practicante de Cuentas Especiales'
    assert filas[0]['ubicacion']=='Lima'
    assert filas[1]['vigente'] is False
    assert filas[0]['cierre']==''


def test_bloqueo_no_se_presenta_como_cero_vacantes():
    from cazador.practicas_pe import _tarjetas
    with pytest.raises(RuntimeError,match='estructura'):
        _tarjetas('<html>Access denied</html>')


def test_detalle_usa_solo_requisitos_no_publicidad_ni_plazo_seo():
    from cazador.practicas_pe import _detalle
    html=(FIX/'practicas_bcp_detalle.html').read_text(encoding='utf-8')
    texto,publicado=_detalle(html)
    assert 'Estudiante de 7mo u 8vo ciclo de Derecho' in texto
    assert 'procesos judiciales' in texto
    assert publicado=='2026-11-18'
    assert 'validThrough' not in texto


def test_conector_consulta_solo_el_detalle_vigente():
    from cazador.practicas_pe import practicas_bcp
    s=Replay((FIX/'practicas_bcp.html').read_text(encoding='utf-8'),(FIX/'practicas_bcp_detalle.html').read_text(encoding='utf-8'))
    [o]=practicas_bcp(s,[],2,0)
    assert len(s.llamadas)==2
    assert o.id_externo=='71506'
    assert o.fuente=='Practicas.pe (BCP)'
    assert o.sector=='Privado'
    assert o.publicado=='2026-11-18'
    assert o.cierre=='' # La página visible dice que la entidad no especifica plazo.
    assert o.ubicacion=='Lima'
    assert 'Derecho' in o.texto


def test_conector_esta_registrado():
    from cazador.fuentes import FUENTES
    assert 'practicas_bcp' in FUENTES


def test_bbva_reusa_parser_y_recupera_programa_vigente_con_cierre_real():
    from cazador.practicas_pe import practicas_bbva
    s=Replay((FIX/'practicas_bbva.html').read_text(encoding='utf-8'),(FIX/'practicas_bbva_detalle.html').read_text(encoding='utf-8'))
    [o]=practicas_bbva(s,[],2,0)
    assert len(s.llamadas)==2
    assert s.llamadas[0][1]=='https://www.practicas.pe/pre-profesional-en-bbva-banco-continental-194.html'
    assert o.id_externo=='70942'
    assert o.fuente=='Practicas.pe (BBVA)'
    assert o.empresa=='BBVA BANCO CONTINENTAL'
    assert o.titulo=='Programa de Prácticas 2027-I'
    assert o.cierre=='2026-11-30'
    assert 'un año de graduarse' in o.texto
    assert o.sector=='Privado'


def test_fuente_bbva_registrada_junto_a_bcp_y_mef():
    from cazador.fuentes import FUENTES
    assert {'practicas_bbva','practicas_bcp','mef_practicas'}<=FUENTES.keys()
