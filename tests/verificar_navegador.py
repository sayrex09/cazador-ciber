"""Prueba real del panel en Edge. No inicia otra búsqueda de portales."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'data'/'qa'
OUT.mkdir(parents=True, exist_ok=True)


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width':1440,'height':1000}, locale='es-PE')
        errors=[]
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto('http://127.0.0.1:8766/',wait_until='networkidle')
        import sys
        if '--buscar' in sys.argv:
            generado_antes=page.request.get('http://127.0.0.1:8766/api/datos').json().get('generado')
            page.locator('#buscar').click()
            expect(page.locator('#buscar')).to_be_disabled(timeout=10000)
            expect(page.locator('#buscar')).to_be_enabled(timeout=240000)
            actualizado=page.request.get('http://127.0.0.1:8766/api/datos').json()
            assert actualizado.get('generado')!=generado_antes, 'La búsqueda no actualizó el resultado'
            assert all(f['estado'] in ('ok','vacia') for f in actualizado['fuentes']), actualizado['fuentes']
            expect(page.locator('#actualizacion')).to_contain_text('ofertas')
        expect(page.locator('#conteo')).to_contain_text('oferta')
        expect(page.locator('#orden')).to_have_value('entrada')
        expect(page.locator('#lima')).to_be_checked()
        assert page.evaluate("()=>[esLima('Surquillo, Lima'),esLima('LIMA'),esLima('Colima'),esLima(''),esLima('Remoto'),esLima('Arequipa')]")==[True,True,False,False,False,False]
        assert all('lima' in t.lower() for t in page.locator('.job .company').all_text_contents()), 'La vista inicial debe ser solo Lima'
        if page.locator('.job').count():
            assert page.locator('.job .badge.entry').first.inner_text()=='Junior'
        page.screenshot(path=str(OUT/'desktop.png'),full_page=True)
        assert page.locator('#buscar').is_visible()
        assert page.locator('#nivel').is_visible()
        assert page.locator('body').evaluate('(e)=>e.scrollWidth <= innerWidth'), 'Desktop overflow'
        actual = page.request.get('http://127.0.0.1:8766/api/datos').json()
        counts = {'ofertas_backend':len(actual.get('ofertas',[])),'filas_primera_pagina':page.locator('.job').count()}
        page.locator('#texto').fill('ZZZ_NO_COINCIDENCIAS_19831')
        assert page.locator('.job').count()==0
        assert page.get_by_text('No hay ofertas con estos filtros').is_visible() if actual.get('generado') else page.get_by_text('Tu búsqueda empieza aquí').is_visible()
        page.locator('#limpiar').click()
        page.locator('#entrada').check()
        niveles=page.locator('.job .badge.entry').all_text_contents()
        assert all(x=='Junior' for x in niveles)
        counts['entrada_filtrada']=page.locator('#conteo').inner_text()
        page.locator('#lima').check()
        import re
        esperadas=sum(o.get('nivel')=='Junior' and bool(re.search(r'\blima\b',o.get('ubicacion',''),flags=re.I)) for o in actual.get('ofertas',[]))
        assert int(page.locator('#conteo').inner_text().split()[0])==esperadas
        assert all('lima' in t.lower() for t in page.locator('.job .company').all_text_contents())
        counts['junior_lima']=esperadas
        page.locator('#limpiar').click()
        if page.locator('.job').count():
            first_title=page.locator('.job h2').first.inner_text()
            page.locator('.job').first.get_by_role('button',name='Guardar',exact=True).click()
            page.get_by_role('tab',name='Guardadas',exact=True).click()
            assert first_title in page.locator('#lista').inner_text()
            page.reload(wait_until='networkidle')
            page.get_by_role('tab',name='Guardadas',exact=True).click()
            assert first_title in page.locator('#lista').inner_text()
            page.locator('.job').filter(has_text=first_title).first.get_by_role('button',name='Guardada',exact=True).click()
            page.get_by_role('tab',name='Todas',exact=True).click()
            page.locator('.job').first.get_by_role('button',name='Marcar postulación',exact=True).click()
            page.get_by_role('tab',name='Postuladas',exact=True).click()
            assert page.locator('.job').count()==1
            page.locator('.job').first.get_by_role('button',name='Postulada',exact=True).click()
            page.get_by_role('tab',name='Todas',exact=True).click()
            page.locator('.job').first.locator('summary').click()
            assert page.locator('.detail-body').first.is_visible()
            page.locator('.job').first.locator('summary').click()
            export=page.request.get('http://127.0.0.1:8766/api/exportar')
            assert export.status==200
            assert export.body().startswith(b'\xef\xbb\xbf'), 'Excel CSV lacks BOM'
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path=str(OUT/'mobile.png'),full_page=True)
        assert page.locator('body').evaluate('(e)=>e.scrollWidth <= innerWidth'), 'Mobile overflow'
        assert page.locator('#buscar').is_visible()
        assert not errors, errors
        counts.update(js_errors=errors, desktop='1440x1000',mobile='390x844', seguimiento='persistencia y postulación comprobadas' if actual.get('ofertas') else 'sin ofertas para probar seguimiento')
        (OUT/'navegador.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(counts,ensure_ascii=False,indent=2))
        browser.close()


if __name__=='__main__':run()
