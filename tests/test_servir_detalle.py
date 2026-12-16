"""Detalle mínimo extraído de la convocatoria real de Perú Compras."""
from cazador import fuentes
from test_fuentes import Replay, SERVIR_FORM, SERVIR_CARD, parcial

DETALLE = '''<form id="frmRegresar" action="/DifusionOfertasExterno/faces/consultas/detalle_ofertas_laborales.xhtml">
<input name="frmRegresar" value="frmRegresar"><input name="javax.faces.ViewState" value="detalle-vs">
<button name="frmRegresar:j_idt30">Volver a la lista</button></form>
<form id="frmDetaOferLabo"><div id="idDatosConvocatoria"><span class="sp-aviso0">COORDINADOR/A DE INNOVACIÓN Y PLATAFORMA</span>
<ul><li><span>FORMACIÓN ACADÉMICA - PERFIL:</span><span>TÍTULO PROFESIONAL UNIVERSITARIO EN INGENIERÍA DE SISTEMAS, Y EGRESADO DE MAESTRÍA EN SEGURIDAD DE LA INFORMACIÓN / CIBERSEGURIDAD</span></li></ul>
</div></form>'''


def test_detalle_recupera_perfil_real_y_regresa_con_viewstate_nuevo():
    regreso=SERVIR_FORM.replace('state-1','state-regreso')
    s=Replay(DETALLE,regreso)
    texto, html, vs=fuentes._servir_detalle(s,'state-busqueda','frmLstOfertsLabo:idPnlRepeatPuestos:0:j_idt78','ciberseguridad')
    assert 'SEGURIDAD DE LA INFORMACIÓN / CIBERSEGURIDAD' in texto
    assert vs=='state-regreso'
    assert 'frmLstOfertsLabo' in html
    assert s.llamadas[0][2]['data']['javax.faces.ViewState']=='state-busqueda'
    assert 'javax.faces.partial.ajax' not in s.llamadas[0][2]['data']
    assert s.llamadas[1][2]['data']['javax.faces.ViewState']=='detalle-vs'


def test_servir_enriquece_la_oferta_antes_de_puntuarla():
    boton='<button name="frmLstOfertsLabo:idPnlRepeatPuestos:0:j_idt78" title="¡Ver más!">¡Ver más!</button>'
    card=SERVIR_CARD.rstrip().removesuffix('</div>') + boton + '</div>'
    s=Replay(SERVIR_FORM,'<partial-response><changes/></partial-response>',parcial(card),DETALLE,SERVIR_FORM)
    [oferta]=fuentes.servir(s,['ciberseguridad'],1,0)
    assert 'SEGURIDAD DE LA INFORMACIÓN / CIBERSEGURIDAD' in oferta.texto
    assert '__detalle' not in oferta.texto
    assert oferta.titulo=='Coordinador/A De Innovación Y Plataforma'
