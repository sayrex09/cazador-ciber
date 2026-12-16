"""Prácticas del MEF: fuente pública enlazada por el wrapper institucional."""
import re
import time
from urllib.parse import urljoin, urlsplit, parse_qs
from bs4 import BeautifulSoup

INDEX = 'https://www.mef.gob.pe/convocas/index_practicas.php'
WRAPPER = 'https://www.mef.gob.pe/es/?option=com_wrapper&language=es-ES&Itemid=102782&lang=es-ES&view=wrapper'


def _pagina(s, url):
    r=s.get(url,timeout=30)
    r.raise_for_status()
    r.encoding='utf-8'
    return r.text


def _filas(html):
    soup=BeautifulSoup(html,'html.parser')
    tabla=next((t for t in soup.select('table.tabla') if t.find('thead') and 'Convocatoria' in t.get_text()),None)
    if not tabla:
        raise RuntimeError('MEF Prácticas: tabla no reconocida; consulta el portal oficial')
    filas=[]
    for row in tabla.select('tbody > tr'):
        celdas=row.find_all('td',recursive=False)
        if len(celdas)<2:
            continue
        link=celdas[1].select_one('a[value]')
        if not link or not re.fullmatch(r'\d+',link.get('value','')):
            raise RuntimeError('MEF Prácticas: una convocatoria no tiene bases reconocibles')
        titulo=' '.join(link.get_text(' ',strip=True).split())
        texto=row.get_text(' ',strip=True).lower()
        filas.append({'convocatoria':celdas[0].get_text(' ',strip=True),
                      'titulo':titulo,'documento':link['value'],
                      'cerrada':any(p in texto for p in ('concluid','desiert','cancelad'))})
    return filas


def _descargar_pdf(s, url):
    limite=20*1024*1024
    with s.get(url,timeout=30,stream=True) as r:
        r.raise_for_status()
        contenido=bytearray()
        for bloque in r.iter_content(65536):
            contenido.extend(bloque)
            if len(contenido)>limite:
                raise RuntimeError('MEF Prácticas: las bases superan 20 MiB; revisa el visor oficial')
    if not contenido.startswith(b'%PDF-'):
        raise RuntimeError('MEF Prácticas: el visor no devolvió un PDF; puede requerir revisión manual')
    return bytes(contenido)


def _bases(s, visor):
    from io import BytesIO
    from pypdf import PdfReader
    soup=BeautifulSoup(_pagina(s,visor),'html.parser')
    frame=soup.select_one('iframe[src]')
    url=urljoin(visor,frame['src']) if frame else ''
    parsed=urlsplit(url)
    if parsed.scheme!='https' or parsed.hostname!='apps4.mineco.gob.pe' or not parsed.path.startswith('/ConvMEF/Visor/Reporte/'):
        raise RuntimeError('MEF Prácticas: visor de bases no reconocido')
    lector=PdfReader(BytesIO(_descargar_pdf(s,url)))
    if lector.is_encrypted or len(lector.pages)>60:
        raise RuntimeError('MEF Prácticas: bases cifradas o de más de 60 páginas; revisa el original')
    texto='\n'.join(p.extract_text() or '' for p in lector.pages)
    if len(texto.strip())<60:
        raise RuntimeError('MEF Prácticas: bases sin texto legible; requieren revisión manual, no se asume cero coincidencias')
    return texto


def mef_practicas(s, consultas, paginas, pausa):
    html=_pagina(s,INDEX)
    soup=BeautifulSoup(html,'html.parser')
    opciones=[]
    base=soup.select_one('base[href]')
    origen=urljoin(INDEX,base['href']) if base else INDEX
    for a in soup.select('a[href]'):
        url=urljoin(origen,a['href'])
        parsed=urlsplit(url)
        match=re.fullmatch(r'/convocas/procesos_practicas(\d{4})\.php',parsed.path)
        if parsed.hostname=='www.mef.gob.pe' and parsed.scheme=='https' and match and parse_qs(parsed.query).get('estado')==['VIGENTES']:
            opciones.append((int(match.group(1)),url))
    if not opciones:
        raise RuntimeError('MEF Prácticas: índice no reconocido; no se asume que no haya convocatorias')
    _,url=max(opciones)
    time.sleep(pausa)
    from .fuentes import Oferta
    ofertas=[]
    for fila in _filas(_pagina(s,url)):
        if fila['cerrada']:
            continue
        visor='https://apps4.mineco.gob.pe/ConvMEF/Visor/LSWEB/index?ID_DOC='+fila['documento']
        time.sleep(pausa)
        texto=_bases(s,visor)
        ofertas.append(Oferta(fuente='MEF Prácticas',sector='Público',id_externo=fila['documento'],
                              titulo=fila['titulo'],empresa='Ministerio de Economía y Finanzas (MEF)',
                              url=visor,modalidad='Prácticas · Conv. '+fila['convocatoria'],
                              texto=texto))
    return ofertas
