import json
from pathlib import Path

import pytest

from cazador import certificados as c

RAIZ = Path(__file__).resolve().parents[1] / 'cazador'
TAX = json.loads((RAIZ / 'taxonomia_cv.json').read_text(encoding='utf-8'))['habilidades']
TEMAS = json.loads((RAIZ / 'formacion.json').read_text(encoding='utf-8'))['temas']
REC = json.loads((RAIZ / 'recursos.json').read_text(encoding='utf-8'))
RELLENO = ' Funciones generales del puesto y condiciones de la entidad.' * 6


def of(titulo, texto, sector='Público', nivel='Sin indicar', uid=None):
    return dict(titulo=titulo, texto=texto + RELLENO, sector=sector, nivel=nivel, empresa='ENTIDAD', uid=uid or titulo, url='https://x.test/' + titulo)


def test_requisito_publico_corta_en_la_siguiente_seccion():
    t = 'Formación: Título. Cursos y/o programas de especialización: Curso en ISO/IEC 27001 y/o Ciberseguridad (90 horas) Conocimientos: Office'
    assert c.requisito(of('x', t)) .startswith('Curso en ISO/IEC 27001 y/o Ciberseguridad (90 horas)')
    assert 'Office' not in c.requisito(of('x', t))


def test_requisito_privado_toma_frases_de_certificacion():
    r = c.requisito(of('x', 'Se valora certificación CompTIA Security+ o CEH. Trabajo en equipo.', sector='Privado'))
    assert 'Security+' in r and 'equipo' not in r


def test_rol_por_titulo_y_nivel():
    assert c.rol_de({'titulo': 'Practicante TI', 'nivel': 'Prácticas'}) == 'practicas'
    assert c.rol_de({'titulo': 'Especialista de Seguridad de la Información'}) == 'seguridad'
    assert c.rol_de({'titulo': 'PROGRAMADOR JAVA'}) == 'desarrollo'
    assert c.rol_de({'titulo': 'Operador de bases de datos'}) == 'datos'
    assert c.rol_de({'titulo': 'Chofer'}) == 'otros_ti'


def test_temas_usan_palabras_completas_y_sin_tildes():
    assert 'ciberseguridad' in c.temas_en('Curso en Seguridad de la información', TEMAS)
    assert 'java' not in c.temas_en('JavaScript', TEMAS)
    assert 'desarrollo_web' in c.temas_en('JavaScript y Angular', TEMAS)


def test_recursos_gratis_primero_y_directo_antes_que_indirecto():
    r = c.recursos_para('ciberseguridad', {'grc'}, REC)
    assert r and r[0]['costo'] == 'gratis'
    assert [x['costo'] for x in r] == sorted((x['costo'] for x in r), key=c.COSTO.get)


def test_analisis_agrupa_por_puesto_y_enlaza_recursos():
    ofertas = [of('ESPECIALISTA DE SEGURIDAD DE LA INFORMACION', 'Cursos y/o programas de especialización: Curso en ISO/IEC 27001 y/o Ciberseguridad (90 horas) Conocimientos: Office'),
               of('PROGRAMADOR JAVA', 'Cursos y/o programas de especialización: Cursos en Java, bases de datos y SQL (24 horas) Conocimientos: x'),
               of('ASISTENTE', 'sin formación declarada')]
    a = c.analizar(ofertas, TAX, TEMAS, REC)
    roles = {r['id']: r for r in a['roles']}
    seg = roles['seguridad']
    assert seg['publicas_con_horas'] == 1 and seg['formacion'][0]['clave'] == 'ciberseguridad'
    assert seg['formacion'][0]['recursos'][0]['url'].startswith('https://')
    assert {f['clave'] for f in roles['desarrollo']['formacion']} >= {'java', 'bases_datos'}
    assert any('no declaran' in x for x in a['avisos'])
    assert a['puestos']['PROGRAMADOR JAVA']['requisito'].startswith('Cursos en Java')


def test_catalogo_y_temas_son_consistentes():
    ids = [r['id'] for r in REC['recursos']]
    assert len(ids) == len(set(ids))
    for r in REC['recursos']:
        assert r['url'].startswith('https://')
        assert set(r.get('temas', [])) <= set(TEMAS), r['id']
        assert set(r['habilidades']) <= set(TAX), r['id']


def test_ejecutar_sin_busqueda_falla_claro(tmp_path):
    from cazador.cv import CVNoDisponible
    with pytest.raises(CVNoDisponible, match='buscar'):
        c.ejecutar(tmp_path)


MIS = [dict(nombre='IDAT Ciberseguridad', horas=192, temas=['ciberseguridad']),
       dict(nombre='Python 2', horas=None, temas=['python']),
       dict(nombre='PMI', horas=11, temas=['gestion_proyectos'])]


def test_clausulas_comparan_horas_con_tus_constancias():
    req = ('Curso en ISO/IEC 27001 y/o Ciberseguridad (mínimo 90 horas) Curso en SQL (24 horas) '
           'Curso de Python Cursos en gestión de proyectos (mínimo 40 horas)')
    cl = {tuple(x['temas']): x for x in c.clausulas(req, TEMAS, MIS)}
    assert cl[('ciberseguridad',)]['estado'] == 'cumples' and cl[('ciberseguridad',)]['tus_horas'] == 192
    assert cl[('bases_datos',)]['estado'] == 'falta'
    assert cl[('python',)]['estado'] == 'tienes' and cl[('python',)]['horas_min'] is None
    assert cl[('gestion_proyectos',)]['estado'] == 'parcial'


def test_cobertura_suma_horas_por_tema_y_marca_constancia_sin_horas():
    ofertas = [of('A', 'Cursos y/o programas de especialización: Curso en Python (40 horas) Conocimientos: x'),
               of('B', 'Cursos y/o programas de especialización: Curso en Gestión de proyectos (mínimo 90 horas) Conocimientos: x')]
    a = c.analizar(ofertas, TAX, TEMAS, REC, constancias=MIS)
    cob = {x['clave']: x for x in a['cobertura']}
    assert cob['python']['estado'] == 'sin_horas'
    assert cob['gestion_proyectos']['estado'] == 'parcial' and cob['gestion_proyectos']['tus_horas'] == 11
    assert cob['gestion_proyectos']['recursos']
