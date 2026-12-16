"""Verifica el panel sobre el último resultado real de las fuentes indicadas."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(channel='msedge',headless=True)
        page=browser.new_page(viewport={'width':1366,'height':900})
        errores=[]
        page.on('pageerror',lambda e:errores.append(str(e)))
        page.goto('http://127.0.0.1:8766/',wait_until='networkidle')
        datos=page.request.get('http://127.0.0.1:8766/api/datos').json()
        fuente=next(f for f in datos['fuentes'] if f['id']=='practicas_bbva')
        assert 'Practicas.pe (BBVA)' in page.locator('#fuente option').all_text_contents(), 'Falta filtro BBVA'
        page.locator('#limpiar').click()
        page.select_option('#fuente','Practicas.pe (BBVA)')
        relevantes=sum(o['fuente']=='Practicas.pe (BBVA)' for o in datos['ofertas'])
        assert page.locator('.job').count()==min(20,relevantes)
        assert page.get_by_role('link',name='Practicas.pe · BBVA',exact=True).get_attribute('href')=='https://www.practicas.pe/pre-profesional-en-bbva-banco-continental-194.html'
        salida=ROOT/'data/practicas-pe'
        page.screenshot(path=str(salida/'panel-bbva.png'),full_page=True)
        page.set_viewport_size({'width':390,'height':844})
        assert page.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
        assert not errores,errores
        print(json.dumps({'fuente':fuente,'coincidencias_panel':relevantes,'errores_js':errores},ensure_ascii=False))
        browser.close()


if __name__=='__main__':main()
