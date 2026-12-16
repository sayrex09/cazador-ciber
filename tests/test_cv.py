"""Análisis del CV frente a la demanda real de las ofertas guardadas."""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIX = Path(__file__).with_name('fixtures')

TAX = json.loads((ROOT / 'cazador' / 'taxonomia_cv.json').read_text(encoding='utf-8'))['habilidades']

TEX = r'''% comentario que no debe aparecer
\documentclass{article}
\newcommand{\secreto}{NO}
\begin{document}
\section*{Perfil}
Estudiante de \textbf{Ingenier\'ia}  de Sistemas \& redes, 100\% autodidacta. % otro comentario
\begin{itemize}
\item Soporte t\'ecnico con Linux y \href{https://github.com/usuario}{GitHub}
\item Python (Intermedio)
\end{itemize}
\end{document}
'''


def oferta(titulo, texto, nivel='Sin indicar', fuente='Bumeran', **extra):
    return dict(titulo=titulo, texto=texto, nivel=nivel, fuente=fuente, url='https://example.test/' + titulo, **extra)


def largo(*frases):
    # Las descripciones reales superan 200 caracteres; el relleno no contiene palabras de la taxonomía.
    return ' '.join(frases) + ' ' + 'Responsabilidades generales del puesto y beneficios de la empresa. ' * 4


def test_leer_tex_quita_comandos_y_comentarios_pero_conserva_contenido(tmp_path):
    from cazador.cv import leer_cv
    ruta = tmp_path / 'main.tex'
    ruta.write_text(TEX, encoding='utf-8')
    texto = leer_cv([ruta])['texto']
    assert 'comentario' not in texto and 'secreto' not in texto.lower() and '\\' not in texto
    assert 'Sistemas & redes' in texto and '100% autodidacta' in texto
    assert 'github.com/usuario' in texto and 'Python (Intermedio)' in texto


def test_leer_pdf_y_limite_de_paginas():
    from cazador.cv import leer_cv
    r = leer_cv([FIX / 'mef_bases_1033907_p1.pdf'], paginas=1)
    assert 'INGENIERÍA DE SISTEMAS' in r['texto']
    assert r['fuente'].endswith('mef_bases_1033907_p1.pdf')


def test_prueba_rutas_en_orden_y_registra_la_inaccesible(tmp_path):
    from cazador.cv import leer_cv
    pdf = FIX / 'mef_bases_1033907_p1.pdf'
    r = leer_cv([tmp_path / 'no_existe.tex', pdf], paginas=1)
    assert r['fuente'].endswith('p1.pdf')
    assert r['omitidas'][0]['ruta'].endswith('no_existe.tex') and r['omitidas'][0]['motivo']


def test_sin_cv_legible_falla_con_mensaje_claro(tmp_path):
    from cazador.cv import leer_cv, CVNoDisponible
    with pytest.raises(CVNoDisponible, match='main.tex'):
        leer_cv([tmp_path / 'main.tex'])


def test_habilidades_usa_palabras_completas_y_no_distingue_tildes():
    from cazador.cv import habilidades_en
    assert 'soc' not in habilidades_en('Relaciones sociales y social media', TAX)
    assert 'soc' in habilidades_en('Analista SOC junior', TAX)
    assert 'auditoria_ti' in habilidades_en('Auditoría de Sistemas', TAX)
    assert 'cert_security_plus' in habilidades_en('Se valora Security+ o CEH', TAX)
    assert {'cert_ceh'} <= habilidades_en('Se valora Security+ o CEH', TAX)
    assert 'redes' not in habilidades_en('Experiencia en cisco y plan de trabajo', TAX)


def test_demanda_cuenta_ofertas_no_menciones_y_excluye_las_sin_descripcion():
    from cazador.cv import analizar
    ofertas = [
        oferta('A', largo('Se requiere SIEM, SIEM y Splunk; Python deseable')),
        oferta('B', largo('Experiencia con SIEM y Linux')),
        oferta('C', largo('Conocimiento de ISO 27001')),
        oferta('D', 'Computrabajo sin descripción', fuente='Computrabajo'),
    ]
    a = analizar('Linux Python', ofertas, TAX)
    assert a['mercado']['ofertas_total'] == 4 and a['mercado']['con_descripcion'] == 3
    por_id = {h['id']: h for h in a['habilidades']}
    assert por_id['siem']['demanda_n'] == 2 and por_id['siem']['demanda_pct'] == pytest.approx(66.7, abs=0.1)
    assert por_id['iso27001']['demanda_n'] == 1
    assert por_id['linux']['en_cv'] and not por_id['siem']['en_cv']
    assert a['habilidades'][0]['id'] == 'siem'  # ordenadas por demanda


def test_brechas_son_lo_demandado_que_falta_y_fortalezas_lo_que_ya_tiene():
    from cazador.cv import analizar
    ofertas = [oferta(str(i), largo('Piden SIEM y Python')) for i in range(3)] + [oferta('x', largo('Piden Python'))]
    a = analizar('Python y Linux', ofertas, TAX)
    assert [b['id'] for b in a['brechas']] == ['siem']
    assert 'python' in [f['id'] for f in a['fortalezas']]
    assert 'linux' not in [b['id'] for b in a['brechas']]


def test_segmento_de_entrada_se_calcula_aparte_y_avisa_si_es_pequeno():
    from cazador.cv import analizar
    ofertas = [oferta('j', largo('SIEM'), nivel='Junior'), oferta('s', largo('Pentesting'), nivel='Senior')]
    a = analizar('', ofertas, TAX)
    assert a['mercado']['entrada_con_descripcion'] == 1
    siem = next(h for h in a['habilidades'] if h['id'] == 'siem')
    assert siem['entrada_n'] == 1
    assert any('pocas ofertas' in x.lower() for x in a['avisos'])


def test_anios_de_experiencia_pedidos():
    from cazador.cv import analizar
    ofertas = [oferta('1', largo('Mínimo 3 años de experiencia')), oferta('2', largo('1 año de experiencia en soporte')),
               oferta('3', largo('Sin experiencia previa, practicante')), oferta('4', largo('Buen trato'))]
    exp = analizar('', ofertas, TAX)['mercado']['experiencia']
    assert exp == {'con_dato': 3, 'hasta_1': 2, 'dos': 0, 'tres_o_mas': 1}


CV_PDF = '''Estudiante del VIII ciclo de Ingeniería de Sistemas
Educación
Universidad Tecnológica del Perú (UTP) VII Ciclo
Experiencia
–Mantenimiento preventivo y correctivo de equipos
–Instalación y configuración de sistemas operativos
–Soporte de incidencias
Conocimientos Técnicos
Ciberseguridad: Análisis de vulnerabilidades
Idiomas: Español (Nativo), Inglés (Básico)
Habilidades
•Trabajo en equipo
•Comunicación efectiva
•Liderazgo
•Atención al detalle
•Gestión del tiempo
•Pensamiento crítico
•Resolución de problemas
Certificaciones
•Lead Cybersecurity Professional Certification: CertiProf
'''


def test_observaciones_del_cv_son_verificables_y_citan_dato_del_mercado():
    from cazador.cv import analizar
    ofertas = [oferta(str(i), largo('Inglés intermedio y Nessus')) for i in range(2)] + [oferta('z', largo('Linux'))]
    obs = {o['id']: o for o in analizar(CV_PDF, ofertas, TAX)['observaciones']}
    assert 'ciclo_inconsistente' in obs and 'VII' in obs['ciclo_inconsistente']['texto']
    assert obs['ingles_basico']['nivel'] == 'alta' and '66' in obs['ingles_basico']['texto']
    assert 'sin_proyectos' in obs
    assert 'sin_cifras' in obs
    assert 'habilidades_blandas' in obs
    assert 'herramientas_no_nombradas' in obs
    assert 'sin_certificacion_reconocida' not in obs  # solo si el mercado menciona certificaciones


def test_cv_con_proyectos_cifras_y_herramientas_no_genera_esas_observaciones():
    from cazador.cv import analizar
    cv = ('Estudiante de ingeniería\nIdiomas: Inglés (Intermedio B1)\nProyectos: github.com/usuario/proyecto\n'
          'Experiencia\n–Redujo incidencias un 30% en 6 meses\n–Soporte a 40 usuarios\n–Escaneo con Nessus y Nmap\n'
          'Ciberseguridad: Análisis de vulnerabilidades\n')
    ids = {o['id'] for o in analizar(cv, [], TAX)['observaciones']}
    assert not ids & {'ingles_basico', 'sin_proyectos', 'sin_cifras', 'herramientas_no_nombradas', 'ciclo_inconsistente'}


RECURSOS = {'recursos': [
    {'id': 'a', 'nombre': 'Curso pago', 'proveedor': 'X', 'tipo': 'curso', 'costo': 'pago', 'url': 'https://a.test', 'habilidades': ['siem'], 'nivel': 'inicial'},
    {'id': 'b', 'nombre': 'Curso gratis', 'proveedor': 'Y', 'tipo': 'curso', 'costo': 'gratis', 'url': 'https://b.test', 'habilidades': ['siem'], 'nivel': 'intermedio'},
    {'id': 'c', 'nombre': 'Lab gratis inicial', 'proveedor': 'Z', 'tipo': 'laboratorio', 'costo': 'gratis', 'url': 'https://c.test', 'habilidades': ['siem'], 'nivel': 'inicial'},
]}


def test_recomendaciones_ponen_primero_lo_gratis_y_lo_inicial_y_marcan_lo_sin_recurso():
    from cazador.cv import analizar
    ofertas = [oferta(str(i), largo('SIEM y Pentesting')) for i in range(3)]
    a = analizar('', ofertas, TAX, RECURSOS)
    rec = {r['habilidad']: r for r in a['recomendaciones']}
    assert [x['id'] for x in rec['siem']['recursos']] == ['c', 'b', 'a']
    assert rec['pentesting']['recursos'] == [] and rec['pentesting']['sin_recurso_verificado']


def test_markdown_y_guardado_atomico(tmp_path):
    from cazador.cv import analizar, a_markdown, guardar
    a = analizar(CV_PDF, [oferta('1', largo('SIEM'))], TAX, RECURSOS)
    md = a_markdown(a)
    assert md.startswith('# ') and 'SIEM' in md and 'Observaciones' in md and 'Cómo leer' in md
    rutas = guardar(tmp_path, a)
    assert json.loads(Path(rutas['json']).read_text(encoding='utf-8'))['mercado']['ofertas_total'] == 1
    assert Path(rutas['md']).read_text(encoding='utf-8') == md
    assert not list((tmp_path / 'data').glob('*.tmp'))


def test_ejecutar_lee_config_resultado_y_cv(tmp_path):
    from cazador.cv import ejecutar
    (tmp_path / 'data' / 'cv').mkdir(parents=True)
    (tmp_path / 'data' / 'cv' / 'main.tex').write_text(TEX, encoding='utf-8')
    (tmp_path / 'config.json').write_text(json.dumps({'cv': {'rutas': ['data/cv/main.tex'], 'paginas': 2}}), encoding='utf-8')
    (tmp_path / 'data' / 'resultado.json').write_text(
        json.dumps({'generado': '2026-12-15T00:00:00+00:00', 'ofertas': [oferta('1', largo('Linux y SIEM'))]}), encoding='utf-8')
    a = ejecutar(tmp_path)
    assert a['cv']['fuente'].endswith('main.tex')
    assert a['mercado']['fecha_datos'].startswith('2026-12-15')
    assert (tmp_path / 'data' / 'cv_analisis.json').is_file() and (tmp_path / 'data' / 'cv_analisis.md').is_file()


def test_ejecutar_sin_busqueda_previa_pide_buscar_primero(tmp_path):
    from cazador.cv import ejecutar, CVNoDisponible
    (tmp_path / 'config.json').write_text('{}', encoding='utf-8')
    with pytest.raises(CVNoDisponible, match='buscar'):
        ejecutar(tmp_path)


def test_tex_expande_macros_y_descarta_el_anexo_de_pdfs(tmp_path):
    from cazador.cv import leer_cv
    ruta = tmp_path / 'main.tex'
    ruta.write_text(r'''\newcommand{\course}{Ingeniería de Sistemas}
\newcommand{\resumeItem}[2]{\item #1}
\begin{document}
\fontfamily{cmr}\selectfont
Estudiante de \course con soporte técnico y Linux en entorno de producción.
\vspace{-5.5mm}
\section*{Certificados}
\includegraphics[width=\linewidth]{Anexo_Secreto.pdf}
\end{document}''', encoding='utf-8')
    t = leer_cv([ruta])['texto']
    assert 'Estudiante de Ingeniería de Sistemas con soporte' in t
    assert '5.5mm' not in t and 'Anexo_Secreto' not in t and 'cmr' not in t
