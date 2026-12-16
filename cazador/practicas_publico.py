"""Practicas.pe, sector público: prácticas de TI en Lima (agregador, no portal oficial).

Respeta su robots.txt, sin login. Confirma siempre las bases en la entidad.
"""
import re
import time
from datetime import datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .practicas_pe import _detalle, _limpio

URL = 'https://www.practicas.pe/pre-y-profesionales-sector-publico-gobierno.php'
FUENTE = 'Practicas.pe (Público)'
CARRERAS = (18, 11, 115, 12)  # Sistemas, Informática, Software, Computación
LIMA = 15
MAX_PAGINAS = 5


def _tarjetas(html):
    soup = BeautifulSoup(html, 'html.parser')
    barra = soup.select_one('section.pagination')
    if not barra:
        raise RuntimeError('Practicas.pe (Público): estructura no reconocida o bloqueo; no se asume cero ofertas')
    total = re.search(r'Resultados:\s*(\d+)', barra.get_text(' ', strip=True))
    filas = []
    for card in barra.find_parent('div').find_all('article', recursive=False):
        enlace = card.select_one('h3 a[href]')
        if not enlace:
            raise RuntimeError('Practicas.pe (Público): estructura de tarjeta desconocida')
        url = enlace['href']
        p = urlsplit(url)
        m = re.fullmatch(r'/oferta-[a-zA-Z0-9-]+-(\d+)\.html', p.path)
        if p.scheme != 'https' or p.hostname != 'www.practicas.pe' or not m:
            raise RuntimeError('Practicas.pe (Público): enlace de convocatoria no reconocido')
        valores = {}
        for pr in card.select('p'):
            t = _limpio(pr.get_text(' ', strip=True))
            for campo in ('Entidad:', 'Pueden postular:'):
                if t.startswith(campo):
                    valores[campo] = t.removeprefix(campo).strip()
        badges = [_limpio(x.get_text(' ', strip=True)) for x in card.select('.badge')]
        fecha = next((re.search(r'(\d{2}/\d{2}/\d{4})', x) for x in badges if x.startswith('Finaliza')), None)
        filas.append({'id': m.group(1), 'titulo': _limpio(enlace.get_text(' ', strip=True)), 'url': url,
                      'empresa': valores.get('Entidad:', ''), 'resumen': valores.get('Pueden postular:', ''),
                      'ubicacion': badges[0] if badges else '',
                      'salario': badges[1] if len(badges) > 1 and badges[1].isdigit() else '',
                      'modalidad': ' · '.join(x for x in badges[2:4]),
                      'cierre': datetime.strptime(fecha.group(1), '%d/%m/%Y').date().isoformat() if fecha else ''})
    return filas, int(total.group(1)) if total else len(filas)


def practicas_publico(s, consultas, paginas, pausa):
    from .fuentes import Oferta
    vistas = {}
    for carrera in CARRERAS:
        for pagina in range(1, MAX_PAGINAS + 1):
            time.sleep(pausa)
            r = s.get(URL, params={'carrera': carrera, 'departamento': LIMA, 'page': pagina,
                                   'sort': '1-fecha_publicacion'}, timeout=30)
            r.raise_for_status()
            filas, total = _tarjetas(r.content)
            for f in filas:
                vistas.setdefault(f['id'], f)
            if not filas or len(vistas) >= total and pagina * len(filas) >= total:
                break
    ofertas = []
    for f in vistas.values():
        time.sleep(pausa)
        d = s.get(f['url'], timeout=30)
        d.raise_for_status()
        texto, publicado = _detalle(d.content)
        ofertas.append(Oferta(fuente=FUENTE, sector='Público', id_externo=f['id'], titulo=f['titulo'],
                              empresa=f['empresa'], url=f['url'], ubicacion=f['ubicacion'], modalidad=f['modalidad'],
                              salario=f['salario'], publicado=publicado, cierre=f['cierre'],
                              texto=f['resumen'] + '\n' + texto))
    return ofertas
