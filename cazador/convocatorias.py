"""Convocatorias de Trabajo (agregador del Estado): prácticas y CAS de TI en Lima.

Es un agregador, no el portal oficial de cada entidad: confirma las bases originales.
Respeta su robots.txt y no usa login.
"""
import re
import time
import unicodedata
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from bs4 import BeautifulSoup

URL = 'https://www.convocatoriasdetrabajo.com/buscar-trabajos-en-LIMA-15.html'
CONTRATOS = ('PRÁCTICAS', 'CAS', '728')
CARRERAS = (18, 11, 115, 12, 87)  # Sistemas, Informática, Software, Computación, Telecom/Redes
# CAS y 728 mezclan carreras: se conservan solo títulos de TI (los de prácticas ya vienen por carrera).
TI = re.compile(r'inform|sistemas|seguridad de la informacion|ciberseg|tecnolog|datos|program|desarroll|software|redes|'
                r'infraestructura|digital|plataforma|soporte|\bti\b|telecom|base de datos|analista de|gobierno de datos|web')
FUENTE = 'Convocatorias de Trabajo'
MESES = {'ene': 1, 'feb': 2, 'mar': 3, 'abr': 4, 'may': 5, 'jun': 6, 'jul': 7, 'ago': 8,
         'set': 9, 'sep': 9, 'oct': 10, 'nov': 11, 'dic': 12}


def _t(nodo):
    return ' '.join(nodo.get_text(' ', strip=True).split()) if nodo else ''


def _fecha(texto):
    m = re.search(r'(\d{1,2})\s+([a-záéíóú]{3})\w*\s+(\d{4})', texto.lower())
    if not m or m.group(2) not in MESES:
        return ''
    return f'{int(m.group(3)):04d}-{MESES[m.group(2)]:02d}-{int(m.group(1)):02d}'


def _tarjetas(html):
    soup = BeautifulSoup(html, 'html.parser')
    if not soup.select_one('.wrap-convocatoria'):
        raise RuntimeError('Convocatorias de Trabajo: estructura no reconocida o bloqueo; no se asume cero ofertas')
    filas = []
    for card in soup.select('article.convocatoria'):
        enlace = card.select_one('h2.convocatoria__title a[href]')
        if not enlace:
            raise RuntimeError('Convocatorias de Trabajo: estructura de tarjeta desconocida')
        url = enlace['href']
        p = urlsplit(url)
        m = re.search(r'-(\d+)\.html$', p.path)
        if p.scheme != 'https' or p.hostname != 'www.convocatoriasdetrabajo.com' or not m:
            raise RuntimeError('Convocatorias de Trabajo: enlace de convocatoria no reconocido')
        valores = {_t(i.select_one('.item__title')): _t(i.select_one('.item__value')) for i in card.select('.item')}
        vigencia = next((_t(s) for s in card.select('span') if _t(s).startswith('Vigente hasta')), '')
        estado = _t(card.select_one('.main__pills'))
        filas.append({
            'id': m.group(1), 'titulo': _t(enlace), 'url': url,
            'empresa': _t(card.select_one('.convocatoria__logo h3')),
            'resumen': _t(card.select_one('.convocatoria__title').find_next_sibling('p')),
            'contrato': valores.get('Contrato', ''),
            'cierre': _fecha(vigencia), 'ubicacion': valores.get('Departamento', ''),
            'salario': valores.get('Sueldo', ''), 'vigente': estado.lower().startswith('finaliza')})
    return filas


def _detalle(html):
    r = BeautifulSoup(html, 'html.parser').select_one('.requisitos')
    if not r:
        raise RuntimeError('Convocatorias de Trabajo: no se pudieron leer los requisitos')
    return _t(r)


def _sin_tildes(t):
    return ''.join(c for c in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(c) != 'Mn')


def convocatorias_trabajo(s, consultas, paginas, pausa):
    from .fuentes import Oferta
    robots = RobotFileParser()
    robots.parse(s.get('https://www.convocatoriasdetrabajo.com/robots.txt', timeout=30).text.splitlines())
    vistas, ofertas, fallos = {}, [], 0
    for contrato in CONTRATOS:
        for carrera in CARRERAS:
            time.sleep(pausa)
            r = s.get(URL, params={'carrera': carrera, 'contrato': contrato, 'nivel_estudios': 0, 'sort': ''}, timeout=30)
            r.raise_for_status()
            for f in _tarjetas(r.content):
                if f['vigente'] and f['id'] not in vistas:
                    vistas[f['id']] = (f, contrato)
    for f, contrato in vistas.values():
        if contrato != 'PRÁCTICAS' and not TI.search(_sin_tildes(f['titulo'])):
            continue
        if not robots.can_fetch('*', f['url']):
            continue
        time.sleep(pausa)
        d = s.get(f['url'], timeout=30)
        d.raise_for_status()
        ofertas.append(Oferta(fuente=FUENTE, sector='Público', id_externo=f['id'], titulo=f['titulo'],
                              empresa=f['empresa'], url=f['url'], ubicacion=f['ubicacion'],
                              modalidad=f['contrato'] or contrato, salario=f['salario'], cierre=f['cierre'],
                              texto=f['resumen'] + '\n' + _detalle(d.content)))
    return ofertas
