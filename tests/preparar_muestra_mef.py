from pathlib import Path
from bs4 import BeautifulSoup

root=Path(__file__).resolve().parents[1]
for estado in ('vigentes','concluidas'):
    origen=root/'data'/'mef'/f'practicas_{estado}_2026.html'
    soup=BeautifulSoup(origen.read_text(encoding='utf-8'),'html.parser')
    tabla=next(t for t in soup.select('table.tabla') if t.find('thead'))
    if estado=='concluidas':
        for fila in tabla.select('tbody > tr')[2:]:
            fila.decompose()
    destino=root/'tests'/'fixtures'/f'mef_{estado}.html'
    destino.parent.mkdir(parents=True,exist_ok=True)
    destino.write_text('<html><head><meta charset="utf-8"></head><body><strong>Concursos Públicos de Prácticas '+estado.upper()+'</strong>'+str(tabla)+'</body></html>',encoding='utf-8')
    print(destino)
