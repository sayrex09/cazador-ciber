import json
from pathlib import Path
from cazador.motor import buscar


def test_perfil_de_transicion_se_conserva_sin_inventar_experiencia(tmp_path):
    config=json.loads((Path(__file__).resolve().parents[1]/'config.json').read_text(encoding='utf-8'))
    perfil={'profesion':'Ingeniero de Sistemas e Informática','experiencia_sistemas_anos':1,'experiencia_ciberseguridad_anos':0,'prioridad':'Junior'}
    config['perfil']=perfil
    (tmp_path/'config.json').write_text(json.dumps(config),encoding='utf-8')
    resultado=buscar(tmp_path,fuentes=[])
    assert resultado.get('perfil')==perfil
    assert json.loads((tmp_path/'data'/'resultado.json').read_text(encoding='utf-8'))['perfil']==perfil
