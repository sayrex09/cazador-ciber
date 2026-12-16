"""Fuentes de ofertas. Cada fuente devuelve una lista de Oferta; los errores
de una fuente no detienen a las demás (los maneja __main__)."""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from urllib.parse import quote, quote_plus

import requests
from bs4 import BeautifulSoup

from .filtro import normalizar


UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)


@dataclass
class Oferta:
    fuente: str
    sector: str  # "Público" | "Privado"
    id_externo: str
    titulo: str
    empresa: str
    url: str
    ubicacion: str = ""
    modalidad: str = ""
    publicado: str = ""  # ISO yyyy-mm-dd
    cierre: str = ""  # ISO, solo convocatorias públicas
    salario: str = ""
    texto: str = ""  # descripción o pistas usadas para el puntaje
    consultas: set[str] = field(default_factory=set)

    @property
    def uid(self) -> str:
        return f"{self.fuente}:{self.id_externo}"


def sesion() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "es-PE,es;q=0.9"})
    return s


def _limpio(t: str) -> str:
    return re.sub(r"\s+", " ", t or "").strip()


def _slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", normalizar(t)).strip("-")


def _fecha_dmy(t: str, sep: str = "/") -> str:
    try:
        return datetime.strptime(_limpio(t)[:10], f"%d{sep}%m{sep}%Y").date().isoformat()
    except ValueError:
        return ""


def _fecha_relativa(t: str, hoy: date | None = None) -> str:
    """'Hace 3 días', 'Ayer', 'Hace 5 horas' -> ISO."""
    hoy = hoy or date.today()
    t = normalizar(t)
    if "ayer" in t:
        return (hoy - timedelta(days=1)).isoformat()
    if "hoy" in t or "hora" in t or "minuto" in t:
        return hoy.isoformat()
    m = re.search(r"(\d+)\s*dia", t)
    if m:
        return (hoy - timedelta(days=int(m.group(1)))).isoformat()
    m = re.search(r"(\d+)\s*(semana|mes)", t)
    if m:
        dias = int(m.group(1)) * (7 if m.group(2) == "semana" else 30)
        return (hoy - timedelta(days=dias)).isoformat()
    return ""


# --------------------------------------------------------------- SERVIR
SERVIR_URL = "https://app.servir.gob.pe/DifusionOfertasExterno/faces/consultas/ofertas_laborales.xhtml"
_F = "frmLstOfertsLabo"


def _servir_post(s, vs, boton, perfil, evento=None):
    data = {
        "javax.faces.partial.ajax": "true",
        "javax.faces.source": boton,
        "javax.faces.partial.execute": "@all",
        "javax.faces.partial.render": f"{_F}:mensaje {_F}",
        boton: boton,
        _F: _F,
        f"{_F}:modalidadAcceso": "03",
        f"{_F}:txtPerfil": perfil,
        f"{_F}:cboDep_focus": "",
        f"{_F}:cboDep_input": "",
        f"{_F}:txtPuesto": "",
        f"{_F}:autocompletar_input": "",
        f"{_F}:autocompletar_hinput": "",
        f"{_F}:txtNroConv": "",
        "javax.faces.ViewState": vs,
    }
    if evento:
        data["javax.faces.partial.execute"] = boton
        data["javax.faces.behavior.event"] = evento
        data["javax.faces.partial.event"] = evento
        data.pop("javax.faces.partial.render", None)
    r = s.post(SERVIR_URL, data=data, timeout=45,
               headers={"Faces-Request": "partial/ajax", "X-Requested-With": "XMLHttpRequest"})
    r.raise_for_status()
    try:
        raiz = ET.fromstring(r.text)
    except ET.ParseError as exc:
        raise RuntimeError("SERVIR: respuesta AJAX inválida; posible sesión expirada o bloqueo") from exc
    if raiz.tag != "partial-response" or raiz.find("error") is not None or raiz.find("redirect") is not None:
        raise RuntimeError("SERVIR: error JSF o sesión expirada; vuelve a consultar más tarde")
    estados = [u.text for u in raiz.iter("update") if "javax.faces.ViewState" in u.get("id", "") and u.text]
    return r.text, (estados[-1] if estados else vs)


def _servir_botones(html):
    """Ids de los botones Buscar y Sig. (PrimeFaces los numera, pueden cambiar)."""
    soup = BeautifulSoup(html, "html.parser")
    ids = {}
    for b in soup.select(f"button[id^='{_F}:']"):
        texto = _limpio(b.get_text())
        if texto in ("Buscar", "Sig.") and texto not in ids:
            ids[texto] = b["id"]
    return ids


def _servir_parse(html):
    if "<partial-response" in html:
        raiz = ET.fromstring(html)
        html = "".join(u.text or "" for u in raiz.iter("update") if u.get("id") == _F)
    soup = BeautifulSoup(html, "html.parser")
    for caja in soup.select("div.cuadro-vacantes"):
        titulo = _limpio(caja.select_one(".titulo-vacante").get_text())
        entidad = _limpio(caja.select_one(".nombre-entidad").get_text())
        campos = {}
        for sub in caja.select("span.sub-titulo"):
            valor = sub.find_next_sibling("span")
            campos[_limpio(sub.get_text()).rstrip(":")] = _limpio(valor.get_text()) if valor else ""
        boton = caja.select_one('button[title="¡Ver más!"][name]')
        if boton:
            campos['__detalle'] = boton['name']
        yield titulo, entidad, campos


def _servir_detalle(s, vs, boton, perfil):
    """Abre la ficha real y regresa al listado conservando su nuevo ViewState."""
    data = {_F: _F, 'javax.faces.ViewState': vs, boton: boton,
            f'{_F}:modalidadAcceso': '03', f'{_F}:txtPerfil': perfil,
            f'{_F}:txtPuesto': '', f'{_F}:cboDep_input': '',
            f'{_F}:autocompletar_input': '', f'{_F}:autocompletar_hinput': '',
            f'{_F}:txtNroConv': ''}
    response = s.post(SERVIR_URL, data=data, timeout=45)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    detalle = soup.find(id='idDatosConvocatoria')
    regreso = soup.find('form', id='frmRegresar')
    if not detalle or not regreso:
        raise RuntimeError('SERVIR: no se pudo leer el detalle real de la convocatoria')
    for nodo in detalle.select('script,style'):
        nodo.decompose()
    texto = _limpio(detalle.get_text(' ', strip=True))
    retorno = {i['name']: i.get('value', '') for i in regreso.select('input[name]')}
    button = regreso.select_one('button[name]')
    if not button:
        raise RuntimeError('SERVIR: no se pudo regresar al listado después del detalle')
    retorno[button['name']] = button['name']
    url = SERVIR_URL.rsplit('/', 1)[0] + '/detalle_ofertas_laborales.xhtml'
    response = s.post(url, data=retorno, timeout=45)
    response.raise_for_status()
    lista = response.text
    state = BeautifulSoup(lista, 'html.parser').find('input', {'name': 'javax.faces.ViewState'})
    if not state or not _servir_botones(lista).get('Buscar'):
        raise RuntimeError('SERVIR: el listado no se pudo restaurar tras leer el detalle')
    return texto, lista, state['value']


def servir(s, consultas, paginas, pausa):
    respuesta = s.get(SERVIR_URL, timeout=45)
    respuesta.raise_for_status()
    html = respuesta.text
    botones = _servir_botones(html)
    estado = BeautifulSoup(html, "html.parser").find("input", {"name": "javax.faces.ViewState"})
    if not estado or not estado.get("value") or "Buscar" not in botones:
        raise RuntimeError("SERVIR: formulario no reconocido; posible bloqueo o cambio de estructura")
    vs = estado["value"]
    ofertas: dict[str, Oferta] = {}
    for consulta in consultas:
        # El campo tiene un listener keyup de JSF; sincronizar el modelo antes
        # del botón evita reutilizar el perfil de una búsqueda anterior.
        _, vs = _servir_post(s, vs, f"{_F}:txtPerfil", consulta, evento="keyup")
        time.sleep(pausa)
        texto, vs = _servir_post(s, vs, botones["Buscar"], consulta)
        for pagina in range(paginas * 3):  # 10 por página; las públicas son pocas
            for titulo, entidad, c in _servir_parse(texto):
                conv = c.get("Número de Convocatoria", "")
                oid = _slug(f"{entidad}-{conv}-{titulo}")
                o = ofertas.get(oid) or Oferta(
                    fuente="SERVIR", sector="Público", id_externo=oid, titulo=titulo.title(),
                    empresa=entidad.title(), url=SERVIR_URL,
                    ubicacion=c.get("Ubicación", "").title(),
                    publicado=_fecha_dmy(c.get("Fecha Inicio de Publicación", "")),
                    cierre=_fecha_dmy(c.get("Fecha Fin de Publicación", "")),
                    salario=c.get("Remuneración", ""),
                    modalidad=f"Conv. {conv} · {c.get('Cantidad de Vacantes', '?')} vacante(s)",
                )
                o.consultas.add(consulta)
                # La consulta solo indica procedencia. El puntaje usa la ficha real.
                if oid not in ofertas:
                    o.texto = ' | '.join(f'{k}: {v}' for k, v in c.items() if not k.startswith('__'))
                    if c.get('__detalle'):
                        time.sleep(pausa)
                        perfil, restaurado, vs = _servir_detalle(s, vs, c['__detalle'], consulta)
                        o.texto += '\n' + perfil
                        botones.update(_servir_botones(restaurado))
                ofertas[oid] = o
            m = re.search(r"P[aá]gina\s*(\d+)\s*de\s*(\d+)", texto)
            if not m or int(m.group(1)) >= int(m.group(2)):
                break
            time.sleep(pausa)
            texto, vs = _servir_post(s, vs, botones["Sig."], consulta)
        time.sleep(pausa)
    return list(ofertas.values())


# --------------------------------------------------------- Computrabajo
def computrabajo(s, consultas, paginas, pausa):
    base = "https://pe.computrabajo.com"
    ofertas = {}
    for consulta in consultas:
        for p in range(1, paginas + 1):
            url = f"{base}/trabajo-de-{consulta}" + (f"?p={p}" if p > 1 else "")
            r = s.get(url, timeout=30)
            if r.status_code == 404:
                break
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            cajas = soup.select("article.box_offer")
            if not cajas and not re.search(r"no (?:se )?(?:encontraron|hay|existen).*?(?:ofertas|empleos|resultados)",
                                           normalizar(soup.get_text(" ", strip=True))):
                raise RuntimeError("Computrabajo: estructura no reconocida o bloqueo; no se asume cero ofertas")
            for a in cajas:
                enlace = a.select_one("a.js-o-link")
                if not enlace:
                    continue
                ps = a.find_all("p", recursive=False)
                empresa = ps[0].get_text(" ", strip=True) if ps else ""
                empresa = re.sub(r"^\d+,\d\s*", "", empresa)  # quita la calificación "4,1"
                ubic = a.select_one("p:not(.dFlex) > span.mr10:not(.fx_none)")
                fecha = a.select_one("p.fc_aux")
                oid = a.get("data-id") or a.get("id")
                ofertas.setdefault(oid, Oferta(
                    fuente="Computrabajo", sector="Privado", id_externo=oid,
                    titulo=_limpio(enlace.get_text()), empresa=_limpio(empresa),
                    url=base + enlace["href"].split("#")[0],
                    ubicacion=_limpio(ubic.get_text()) if ubic else "",
                    publicado=_fecha_relativa(fecha.get_text()) if fecha else "",
                ))
            if len(cajas) < 20:
                break
            time.sleep(pausa)
        time.sleep(pausa)
    return list(ofertas.values())


# -------------------------------------------------------------- Bumeran
def bumeran(s, consultas, paginas, pausa):
    api = "https://www.bumeran.com.pe/api/avisos/searchV2"
    hdr = {"x-site-id": "BMPE", "Referer": "https://www.bumeran.com.pe/"}
    ofertas = {}
    for consulta in consultas:
        for p in range(paginas):
            r = s.post(f"{api}?pageSize=50&page={p}&sort=RECIENTES", headers=hdr, timeout=30, json={
                "filtros": [], "busquedaExtendida": False, "tipoDetalle": "full",
                "withHome": False, "internacional": False, "query": consulta,
            })
            r.raise_for_status()
            datos = r.json()
            if not isinstance(datos, dict) or not isinstance(datos.get("content"), list):
                raise RuntimeError("Bumeran: respuesta con estructura inesperada")
            for a in datos.get("content", []):
                oid = str(a["id"])
                empresa = "Confidencial" if a.get("confidencial") else (a.get("empresa") or "")
                ofertas.setdefault(oid, Oferta(
                    fuente="Bumeran", sector="Privado", id_externo=oid, titulo=_limpio(a.get("titulo")),
                    empresa=_limpio(empresa),
                    url=f"https://www.bumeran.com.pe/empleos/{_slug(a.get('titulo', ''))}-{oid}.html",
                    ubicacion=a.get("localizacion") or "",
                    modalidad=" · ".join(x for x in (a.get("modalidadTrabajo"), a.get("tipoTrabajo")) if x),
                    publicado=_fecha_dmy(a.get("fechaPublicacion", ""), "-"),
                    texto=BeautifulSoup(a.get("detalle") or "", "html.parser").get_text(" "),
                ))
            if (p + 1) * 50 >= datos.get("total", 0):
                break
            time.sleep(pausa)
        time.sleep(pausa)
    return list(ofertas.values())


# ------------------------------------------------------------- LinkedIn
def linkedin(s, consultas, paginas, pausa):
    """Conserva la API, pero nunca automatiza el acceso a LinkedIn."""
    raise RuntimeError(
        "LinkedIn desactivado: sus condiciones no permiten este scraping; "
        "usa la búsqueda manual o una API expresamente autorizada."
    )


# ------------------------------------------------------------ GetOnBoard
def getonbrd(s, consultas, paginas, pausa):
    """API pública de Get on Board (LatAm). Solo Perú o 100 % remoto."""
    api = "https://www.getonbrd.com/api/v0/search/jobs"
    ofertas = {}
    for consulta in consultas:
        for pagina in range(1, paginas + 1):
            r = s.get(api, params={"query": consulta, "per_page": 100, "page": pagina,
                                  "expand[]": ["company", "location_regions", "location_tenants"]}, timeout=30)
            r.raise_for_status()
            datos = r.json()
            if not isinstance(datos, dict) or not isinstance(datos.get("data"), list):
                raise RuntimeError("GetOnBoard: respuesta con estructura inesperada")
            for d in datos["data"]:
                a = d["attributes"]
                paises = a.get("countries") or []
                regiones = (a.get("location_regions") or {}).get("data") or []
                destinos = (a.get("location_tenants") or {}).get("data") or []
                nombres = [x.get("attributes", {}).get("name", "") for x in destinos + regiones]
                ids = {normalizar(str(x.get("id", ""))) for x in destinos + regiones}
                remoto_total = a.get("remote") and a.get("remote_modality") == "fully_remote"
                remoto_peru = a.get("remote") and ("peru" in ids or "south_america" in ids)
                if not ({normalizar(p) for p in paises} & {"peru"} or remoto_total or remoto_peru):
                    continue
                empresa = ((a.get("company") or {}).get("data") or {}).get("attributes", {}).get("name", "")
                texto = " ".join(str(a.get(k) or "") for k in ("description", "functions", "desirable", "category_name"))
                sal = ""
                if a.get("min_salary") or a.get("max_salary"):
                    sal = f"USD {a.get('min_salary') or '?'}–{a.get('max_salary') or '?'}"
                ofertas.setdefault(d["id"], Oferta(
                    fuente="GetOnBoard", sector="Privado", id_externo=d["id"], titulo=_limpio(a.get("title")),
                    empresa=empresa, url=f"https://www.getonbrd.com/jobs/{d['id']}",
                    ubicacion=", ".join(dict.fromkeys(paises + nombres)),
                    modalidad={"fully_remote": "Remoto global", "remote_local": "Remoto con restricción geográfica",
                               "no_remote": "Presencial"}.get(a.get("remote_modality"), a.get("remote_modality") or ""),
                    publicado=date.fromtimestamp(a["published_at"]).isoformat() if a.get("published_at") else "",
                    salario=sal, texto=BeautifulSoup(texto, "html.parser").get_text(" "),
                ))
            if not datos["data"] or pagina >= (datos.get("meta") or {}).get("total_pages", pagina):
                break
            time.sleep(pausa)
        time.sleep(pausa)
    return list(ofertas.values())


from .mef import mef_practicas
from .practicas_pe import practicas_bcp, practicas_bbva, practicas_sunat
from .convocatorias import convocatorias_trabajo
from .practicas_publico import practicas_publico

FUENTES = {
    "convocatorias": convocatorias_trabajo,
    "practicas_publico": practicas_publico,
    "practicas_sunat": practicas_sunat,
    "practicas_bbva": practicas_bbva,
    "practicas_bcp": practicas_bcp,
    "mef_practicas": mef_practicas,
    "servir": servir,
    "computrabajo": computrabajo,
    "bumeran": bumeran,
    "linkedin": linkedin,
    "getonbrd": getonbrd,
}
