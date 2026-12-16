"""Verifica en Edge el panel con el último resultado real, sin tocar el servidor del usuario."""
import json
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from cazador.web import crear_servidor

ROOT = Path(__file__).resolve().parents[1]


def main():
    servidor = crear_servidor(ROOT, 0)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    base = f'http://127.0.0.1:{servidor.server_port}'
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel='msedge', headless=True)
            page = browser.new_page(viewport={'width': 1366, 'height': 900})
            errores = []
            page.on('pageerror', lambda e: errores.append(str(e)))
            page.goto(base + '/', wait_until='networkidle')
            datos = page.request.get(base + '/api/datos').json()
            assert 'Practicas.pe (SUNAT)' in page.locator('#fuente option').all_text_contents()
            sunat = next(f for f in datos['fuentes'] if f['id'] == 'practicas_sunat')
            page.select_option('#fuente', 'Practicas.pe (SUNAT)')
            filas = sum(o['fuente'] == 'Practicas.pe (SUNAT)' for o in datos['ofertas'])
            assert page.locator('.job').count() == min(20, filas)
            texto_fuentes = page.locator('#fuentes').inner_text()
            assert 'Practicas.pe (SUNAT)' in texto_fuentes
            enlace = page.get_by_role('link', name='Únete SUNAT (oficial)', exact=True)
            assert enlace.get_attribute('href') == 'https://unete.sunat.gob.pe/es/unete/form_proceso_convocatoria_nueva/search'
            page.screenshot(path=str(ROOT / 'data/sunat/panel-sunat.png'), full_page=True)
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth')
            assert not errores, errores
            print(json.dumps({'fuente': sunat, 'filas_sunat': filas, 'estado_en_panel': texto_fuentes.splitlines()[:3], 'errores_js': errores}, ensure_ascii=False))
            browser.close()
    finally:
        servidor.shutdown()
        servidor.server_close()


if __name__ == '__main__':
    main()
