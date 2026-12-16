"""Regresiones con estructuras mínimas capturadas el 24/11/2026.
Los títulos y campos de las muestras proceden de respuestas reales guardadas
separadamente en data/diagnostico_conectores; no son resultados generados.
"""
from cazador import fuentes
import json
import requests
import pytest


class Replay:
    """Reproduce respuestas guardadas sin acceder a Internet en pytest."""
    def __init__(self, *respuestas):
        self.respuestas = iter(respuestas)
        self.llamadas = []

    def request(self, metodo, url, **kwargs):
        self.llamadas.append((metodo, url, kwargs))
        cuerpo = next(self.respuestas)
        estado, cuerpo = cuerpo if isinstance(cuerpo, tuple) else (200, cuerpo)
        r = requests.Response()
        r.status_code = estado
        r.url = url
        r.encoding = "utf-8"
        r._content = (json.dumps(cuerpo) if isinstance(cuerpo, dict) else cuerpo).encode("utf-8")
        return r

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)


SERVIR_FORM = '''<form id="frmLstOfertsLabo">
<input name="javax.faces.ViewState" value="state-1">
<button id="frmLstOfertsLabo:j_idt46">Buscar</button>
<button id="frmLstOfertsLabo:j_idt62">Sig.</button></form>'''

SERVIR_CARD = '''<div class="col-sm-12 cuadro-vacantes">
<div class="titulo-vacante">COORDINADOR/A DE INNOVACIÓN Y PLATAFORMA</div>
<div class="nombre-entidad">CENTRAL DE COMPRAS PUBLICAS - PERU COMPRAS</div>
<span class="sub-titulo">Ubicación:</span><span>LIMA - SAN ISIDRO</span>
<span class="sub-titulo">Número de Convocatoria:</span><span>D.LEG 1057 - DETERMINADO (NECESIDAD TRANSITORIA)-015</span>
<span class="sub-titulo">Cantidad de Vacantes:</span><span>1</span>
<span class="sub-titulo">Remuneración:</span><span>S/. 12,000.00</span>
<span class="sub-titulo">Fecha Inicio de Publicación:</span><span>11/11/2026</span>
<span class="sub-titulo">Fecha Fin de Publicación:</span><span>24/11/2026</span>
</div>'''


def parcial(html, state="state-2"):
    return ('<?xml version="1.0"?><partial-response><changes>'
            '<update id="frmLstOfertsLabo"><![CDATA[' + html + ']]></update>'
            '<update id="j_id1:javax.faces.ViewState:0"><![CDATA[' + state + ']]></update>'
            '</changes></partial-response>')


def test_servir_parse_recupera_html_dentro_de_cdata():
    resultados = list(fuentes._servir_parse(parcial(SERVIR_CARD)))
    assert len(resultados) == 1
    titulo, empresa, campos = resultados[0]
    assert titulo == "COORDINADOR/A DE INNOVACIÓN Y PLATAFORMA"
    assert empresa == "CENTRAL DE COMPRAS PUBLICAS - PERU COMPRAS"
    assert campos["Fecha Fin de Publicación"] == "24/11/2026"


def test_servir_no_convierte_consulta_en_evidencia_de_perfil():
    s = Replay(SERVIR_FORM, '<partial-response><changes/></partial-response>', parcial(SERVIR_CARD))
    [oferta] = fuentes.servir(s, ["ciberseguridad"], 1, 0)
    assert oferta.consultas == {"ciberseguridad"}
    assert "ciberseguridad" not in oferta.texto.lower()
    assert oferta.cierre == "2026-11-24"


COMPUTRABAJO_CARD = '''<article class="box_offer sel" data-id="1418E8AF6E57967E61373E686DCF3405">
<h2><a class="js-o-link" href="/ofertas-de-trabajo/oferta-de-trabajo-de-docente-en-ciberseguridad-y-hacking-etico-en-los-olivos-1418E8AF6E57967E61373E686DCF3405#lc=ListOffers-Score4-0">Docente en Ciberseguridad y Hacking ético</a></h2>
<p class="dFlex vm_fx fs16 fc_base mt5"><span class="fx_none mr10"><span class="fwB">4,6</span><span class="star"></span></span><a class="fc_base t_ellipsis" offer-grid-article-company-url="">Universidad de Ciencias y Humanidades</a></p>
<p class="fs16 fc_base mt5"><span class="mr10">Los Olivos, Lima</span></p>
<p class="fs13 fc_aux mt15">Hace 2 horas</p></article>'''


def test_computrabajo_no_confunde_calificacion_con_ubicacion():
    [oferta] = fuentes.computrabajo(Replay(COMPUTRABAJO_CARD), ["ciberseguridad"], 1, 0)
    assert oferta.ubicacion == "Los Olivos, Lima"
    assert oferta.empresa == "Universidad de Ciencias y Humanidades"
    assert oferta.id_externo == "1418E8AF6E57967E61373E686DCF3405"
    assert "#" not in oferta.url


def test_servir_actualiza_perfil_por_keyup_antes_de_buscar():
    keyup = '<partial-response><changes><update id="javax.faces.ViewState"><![CDATA[state-keyup]]></update></changes></partial-response>'
    s = Replay(SERVIR_FORM, keyup, parcial(SERVIR_CARD))
    ofertas = fuentes.servir(s, ["ciberseguridad"], 1, 0)
    evento = s.llamadas[1][2]["data"]
    assert evento["javax.faces.source"] == "frmLstOfertsLabo:txtPerfil"
    assert evento["javax.faces.behavior.event"] == "keyup"
    assert evento["javax.faces.partial.execute"] == "frmLstOfertsLabo:txtPerfil"
    assert s.llamadas[2][2]["data"]["javax.faces.ViewState"] == "state-keyup"
    assert len(ofertas) == 1


def test_linkedin_desactivado_no_hace_solicitudes():
    s = Replay()
    with pytest.raises(RuntimeError, match="(?i)desactivado.*condiciones"):
        fuentes.linkedin(s, ["ciberseguridad"], 1, 0)
    assert s.llamadas == []


# Selección mínima del JSON real /search/jobs?query=security con expansiones.
GOB_JOBS = [
    {"id": "m365-security-compliance-engineer-msp-fluent-english-datasolved-consulting-group-remote", "attributes": {
        "title": "M365 Security & Compliance Engineer (Msp, Fluent English)",
        "remote": True, "remote_modality": "remote_local", "countries": ["Remoto"],
        "location_regions": {"data": [{"id": "south_america", "attributes": {"name": "South America"}}]},
        "location_tenants": {"data": [{"id": "mexico", "attributes": {"name": "Mexico"}}]},
        "company": {"data": {"attributes": {"name": "DataSolved Consulting Group"}}},
        "published_at": 1795219989, "min_salary": 3500, "max_salary": 4500,
    }, "links": {"public_url": "https://www.getonbrd.com/jobs/m365-security-compliance-engineer-msp-fluent-english-datasolved-consulting-group-remote"}},
    {"id": "full-stack-developer-blueworks-crm-remote", "attributes": {
        "title": "Full-Stack Developer", "remote": True, "remote_modality": "remote_local", "countries": ["Remoto"],
        "location_regions": {"data": []},
        "location_tenants": {"data": [{"id": "peru", "attributes": {"name": "Perú"}}]},
    }},
    {"id": "ingeniero-a-de-ciberseguridad-aws-security-hub-fortinet-zt-bc-tecnologia-remote", "attributes": {
        "title": "Ingeniero/a de Ciberseguridad AWS Security Hub – Fortinet Zt", "remote": True,
        "remote_modality": "remote_local", "countries": ["Remoto"], "location_regions": {"data": []},
        "location_tenants": {"data": [{"id": "chile", "attributes": {"name": "Chile"}}]},
    }},
]


def test_getonbrd_remote_local_acepta_peru_y_sudamerica_no_solo_chile():
    s = Replay({"data": GOB_JOBS, "meta": {"page": 1, "total_pages": 1}})
    ofertas = fuentes.getonbrd(s, ["security"], 1, 0)
    assert {o.id_externo for o in ofertas} == {GOB_JOBS[0]["id"], GOB_JOBS[1]["id"]}
    assert ofertas[0].empresa == "DataSolved Consulting Group"
    assert ofertas[0].salario == "USD 3500–4500"
    assert "Remoto" in ofertas[0].modalidad
    assert "South America" in ofertas[0].ubicacion


@pytest.mark.parametrize("conector,cuerpo", [
    (fuentes.servir, '<html><title>Just a moment...</title></html>'),
    (fuentes.computrabajo, '<html><title>Just a moment...</title></html>'),
    (fuentes.bumeran, {"message": "unexpected shape"}),
    (fuentes.getonbrd, {"message": "unexpected shape"}),
])
def test_respuesta_inesperada_no_se_reporta_como_cero_ofertas(conector, cuerpo):
    with pytest.raises(RuntimeError, match="(?i)(estructura|formulario|respuesta|bloqueo)"):
        conector(Replay(cuerpo), ["ciberseguridad"], 1, 0)


def test_servir_error_jsf_no_es_cero_resultados():
    error = '<partial-response><error><error-name>javax.faces.application.ViewExpiredException</error-name><error-message><![CDATA[view expired]]></error-message></error></partial-response>'
    with pytest.raises(RuntimeError, match="(?i)(expir|sesión|JSF)"):
        fuentes._servir_post(Replay(error), "old-state", "frmLstOfertsLabo:j_idt46", "ciberseguridad")


@pytest.mark.parametrize("estado", [403, 429, 503])
def test_servir_preserva_error_http_inicial(estado):
    with pytest.raises(requests.HTTPError) as exc:
        fuentes.servir(Replay((estado, "access denied")), ["ciberseguridad"], 1, 0)
    assert exc.value.response.status_code == estado


def test_getonbrd_respeta_paginas_y_paginacion_del_api():
    s = Replay(
        {"data": [GOB_JOBS[0]], "meta": {"page": 1, "total_pages": 2}},
        {"data": [GOB_JOBS[1]], "meta": {"page": 2, "total_pages": 2}},
    )
    ofertas = fuentes.getonbrd(s, ["security"], 2, 0)
    assert len(ofertas) == 2
    assert [x[2]["params"]["page"] for x in s.llamadas] == [1, 2]
