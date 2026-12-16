from pathlib import Path
import pytest
from test_fuentes import Replay

FIX = Path(__file__).with_name('fixtures')
INDEX='''<a href="procesos_practicas2025.php?estado=VIGENTES">VIGENTES</a><a href="procesos_practicas2026.php?estado=VIGENTES">VIGENTES</a><a href="procesos_practicas2026.php?estado=CONCLUIDAS">CONCLUIDAS</a>'''


def test_mef_consulta_solo_ultimo_periodo_vigente_y_acepta_lista_vacia_real():
    from cazador.mef import mef_practicas
    s=Replay(INDEX,(FIX/'mef_vigentes.html').read_text(encoding='utf-8'))
    assert mef_practicas(s,[],2,0)==[]
    urls=[llamada[1] for llamada in s.llamadas]
    assert len(urls)==2
    assert urls[-1]=='https://www.mef.gob.pe/convocas/procesos_practicas2026.php?estado=VIGENTES'
    assert not any('CONCLUIDAS' in u for u in urls)


def test_filas_conservan_id_real_y_estado_concluido():
    from cazador.mef import _filas
    filas=_filas((FIX/'mef_concluidas.html').read_text(encoding='utf-8'))
    assert filas[0]['convocatoria']=='1-2026'
    assert filas[0]['documento']=='1033896'
    assert filas[0]['titulo']=='Practicas Profesionales en Economia'
    assert filas[0]['cerrada'] is True


def test_mef_no_publica_concluidas_ni_consulta_sus_pdfs():
    from cazador.mef import mef_practicas
    s=Replay(INDEX,(FIX/'mef_concluidas.html').read_text(encoding='utf-8'))
    assert mef_practicas(s,[],2,0)==[]
    assert len(s.llamadas)==2


def test_mef_no_confunde_bloqueo_con_tabla_vacia():
    from cazador.mef import mef_practicas
    with pytest.raises(RuntimeError,match='tabla no reconocida'):
        mef_practicas(Replay(INDEX,'<html>Access denied</html>'),[],2,0)


def test_bases_extraen_texto_real_desde_el_iframe_publico(monkeypatch):
    from cazador import mef
    url='https://apps4.mineco.gob.pe/ConvMEF/Visor/LSWEB/index?ID_DOC=1033907'
    pdf_url='https://apps4.mineco.gob.pe/ConvMEF/Visor/Reporte/ViewDPF.aspx?ID_DOC=MQAwADMAMwA5ADAANwA='
    s=Replay('<iframe src="'+pdf_url+'"></iframe>')
    vistos=[]
    def descargar(sesion,url):
        vistos.append(url)
        return (FIX/'mef_bases_1033907_p1.pdf').read_bytes()
    monkeypatch.setattr(mef,'_descargar_pdf',descargar,raising=False)
    texto=mef._bases(s,url)
    assert 'INGENIERÍA DE SISTEMAS' in texto
    assert vistos==[pdf_url]


def test_bases_no_se_descargan_de_host_externo():
    from cazador.mef import _bases
    s=Replay('<iframe src="https://evil.example/file.pdf"></iframe>')
    with pytest.raises(RuntimeError,match='visor'):
        _bases(s,'https://apps4.mineco.gob.pe/ConvMEF/Visor/LSWEB/index?ID_DOC=1033907')
    assert len(s.llamadas)==1


def test_convocatoria_vigente_incluye_bases_y_enlace_oficial(monkeypatch):
    # Estado modificado SOLO en esta muestra de unidad; no es un aviso real vigente.
    from cazador import mef
    html=(FIX/'mef_concluidas.html').read_text(encoding='utf-8').replace('Concluidas','Vigentes')
    from bs4 import BeautifulSoup
    soup=BeautifulSoup(html,'html.parser')
    for row in soup.select('tbody > tr')[1:]:row.decompose()
    s=Replay(INDEX,str(soup))
    monkeypatch.setattr(mef,'_bases',lambda *_:'Requisitos de las bases de la muestra controlada')
    [o]=mef.mef_practicas(s,[],1,0)
    assert o.fuente=='MEF Prácticas'
    assert o.sector=='Público'
    assert o.id_externo=='1033896'
    assert o.url=='https://apps4.mineco.gob.pe/ConvMEF/Visor/LSWEB/index?ID_DOC=1033896'
    assert o.texto=='Requisitos de las bases de la muestra controlada'
    assert o.modalidad=='Prácticas · Conv. 1-2026'


def test_fuente_mef_esta_registrada():
    from cazador.fuentes import FUENTES
    assert 'mef_practicas' in FUENTES


def test_indice_respeta_base_href_del_portal_real():
    from cazador.mef import mef_practicas
    indice='<base href="https://www.mef.gob.pe/"><a href="convocas/procesos_practicas2026.php?estado=VIGENTES">VIGENTES</a>'
    s=Replay(indice,(FIX/'mef_vigentes.html').read_text(encoding='utf-8'))
    assert mef_practicas(s,[],1,0)==[]
    assert s.llamadas[-1][1]=='https://www.mef.gob.pe/convocas/procesos_practicas2026.php?estado=VIGENTES'
