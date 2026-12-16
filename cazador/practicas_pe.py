"""Listados BCP y BBVA en Practicas.pe; agregador, no portales de los bancos."""
import json
import re
import time
from datetime import datetime
from urllib.parse import urljoin,urlsplit
from bs4 import BeautifulSoup

BCP_URL='https://www.practicas.pe/pre-profesional-en-bcp-25.html'
FUENTE='Practicas.pe (BCP)'
SUNAT_URL='https://www.practicas.pe/pre-profesional-en-sunat-300.html'
BBVA_URL='https://www.practicas.pe/pre-profesional-en-bbva-banco-continental-194.html'


def _limpio(texto):
    return ' '.join((texto or '').split())


def _tarjetas(html, base_url=BCP_URL, empresa_default='BANCO DE CREDITO(BCP)'):
    soup=BeautifulSoup(html,'html.parser')
    seccion=soup.select_one('section.convocatorias')
    if not seccion:
        raise RuntimeError('Practicas.pe: estructura no reconocida o bloqueo; no se asume cero ofertas')
    filas=[]
    for card in seccion.select('article'):
        titulo=card.select_one('h3 a[href]')
        estado=card.select_one('h3 span')
        if not titulo or not estado:
            raise RuntimeError('Practicas.pe: estructura de tarjeta desconocida')
        url=urljoin(base_url,titulo['href'])
        parsed=urlsplit(url)
        match=re.fullmatch(r'/oferta-[a-zA-Z0-9-]+-(\d+)\.html',parsed.path)
        if parsed.scheme!='https' or parsed.hostname!='www.practicas.pe' or not match:
            raise RuntimeError('Practicas.pe: enlace de convocatoria no reconocido')
        valores={}
        for p in card.select('p'):
            texto=_limpio(p.get_text(' ',strip=True))
            for campo in ('Entidad:','Se requiere:'):
                if texto.startswith(campo):
                    valores[campo]=texto.removeprefix(campo).strip()
        badges=[_limpio(b.get_text(' ',strip=True)) for b in card.select('.badge')]
        texto=card.get_text(' ',strip=True)
        fecha=re.search(r'Finaliza\s+el\s+(\d{2}/\d{2}/\d{4})',texto,re.I)
        cierre=datetime.strptime(fecha.group(1),'%d/%m/%Y').date().isoformat() if fecha else ''
        filas.append({'id':match.group(1),'titulo':_limpio(titulo.get_text(' ',strip=True)),
                      'url':url,'vigente':_limpio(estado.get_text()).lower()=='vigente',
                      'empresa':valores.get('Entidad:',empresa_default),
                      'resumen':valores.get('Se requiere:',''),
                      'ubicacion':badges[0] if badges else '',
                      'modalidad':' · '.join(badges[1:]),'cierre':cierre})
    return filas


def _detalle(html):
    soup=BeautifulSoup(html,'html.parser')
    secciones=soup.select('.requisitos,.condiciones-contrato')
    if not secciones:
        raise RuntimeError('Practicas.pe: no se pudieron leer los requisitos del aviso')
    texto='\n'.join(_limpio(s.get_text(' ',strip=True)) for s in secciones)
    publicado=''
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            dato=json.loads(script.get_text(),strict=False)
            if isinstance(dato,dict) and dato.get('@type')=='JobPosting':
                publicado=datetime.fromisoformat(str(dato['datePosted']).replace('Z','+00:00')).date().isoformat()
                break
        except (ValueError,TypeError,KeyError):
            continue
    # validThrough de JSON-LD puede ser un plazo SEO: solo usar el cierre visible.
    return texto,publicado


def _banco(s, url, fuente, empresa, pausa, sector='Privado'):
    from .fuentes import Oferta
    response=s.get(url,timeout=30)
    response.raise_for_status()
    filas=_tarjetas(response.content, base_url=url, empresa_default=empresa)
    ofertas=[]
    for f in filas:
        if not f['vigente']:
            continue
        time.sleep(pausa)
        response=s.get(f['url'],timeout=30)
        response.raise_for_status()
        texto,publicado=_detalle(response.content)
        ofertas.append(Oferta(fuente=fuente,sector=sector,id_externo=f['id'],
                              titulo=f['titulo'],empresa=f['empresa'],url=f['url'],
                              ubicacion=f['ubicacion'],modalidad=f['modalidad'],
                              publicado=publicado,cierre=f['cierre'],
                              texto=f['resumen']+'\n'+texto))
    return ofertas


def practicas_bcp(s,consultas,paginas,pausa):
    return _banco(s,BCP_URL,FUENTE,'BANCO DE CREDITO(BCP)',pausa)


def practicas_sunat(s,consultas,paginas,pausa):
    return _banco(s,SUNAT_URL,'Practicas.pe (SUNAT)','SUNAT',pausa,sector='Público')


def practicas_bbva(s,consultas,paginas,pausa):
    return _banco(s,BBVA_URL,'Practicas.pe (BBVA)','BBVA BANCO CONTINENTAL',pausa)
