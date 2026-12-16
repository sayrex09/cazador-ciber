"""Verifica en Edge la sección «Mi CV» con el análisis real guardado (servidor propio, puerto libre)."""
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
            datos = page.request.get(base + '/api/cv').json()
            assert datos['disponible'], 'Falta data/cv_analisis.json: ejecuta «cazador cv»'
            page.locator('#cv-seccion summary').click()
            page.wait_for_selector('#cv-cuerpo .cv-tabla')
            filas = page.locator('#cv-cuerpo .cv-tabla tbody tr').count()
            obs = page.locator('#cv-cuerpo .cv-list li').count()
            enlaces = page.locator('#cv-cuerpo .cv-rec a')
            hrefs = [enlaces.nth(i).get_attribute('href') for i in range(enlaces.count())]
            assert filas == min(12, len(datos['brechas'])) and obs == len(datos['observaciones'])
            assert hrefs and all(h.startswith('https://') for h in hrefs)
            assert 'C:\\' not in page.locator('#cv-cuerpo').inner_text()
            page.locator('#cv-seccion').scroll_into_view_if_needed()
            page.locator('#cv-seccion').screenshot(path=str(ROOT / 'data/cv/panel-cv.png'))
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.locator('body').evaluate('(e)=>e.scrollWidth<=innerWidth'), 'desborde horizontal en móvil'
            assert not errores, errores
            print(json.dumps({'brechas_filas': filas, 'observaciones': obs, 'enlaces_https': len(hrefs), 'errores_js': errores}, ensure_ascii=False))
            browser.close()
    finally:
        servidor.shutdown()
        servidor.server_close()


if __name__ == '__main__':
    main()
