"""Regresiones del filtro sin red ni dependencia del config del usuario."""
from cazador.filtro import Filtro, nivel, normalizar


def test_listas_de_palabras_vacias_no_rompen_puntaje():
    filtro = Filtro({"palabras_fuertes": [], "palabras_medias": [], "palabras_excluidas": []})
    assert filtro.puntuar("Analista", "Sin descripción") == (0, [])


def test_normalizar_acentos_espacios_y_mayusculas():
    assert normalizar("  Seguridad  de la INFORMACIÓN\n") == "seguridad de la informacion"


def test_soc_no_coincide_con_social_y_si_con_sigla():
    filtro = Filtro({"palabras_fuertes": ["SOC"], "palabras_medias": [], "palabras_excluidas": []})
    assert filtro.puntuar("Trabajador social")[0] == 0
    assert filtro.puntuar("Analista SOC")[0] == 10
