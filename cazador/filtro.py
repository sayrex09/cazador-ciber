"""Puntaje de relevancia en ciberseguridad y nivel del puesto."""
import re
import unicodedata


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texto.lower()).strip()


def _patron(palabras):
    """Regex con límites de palabra, para que 'soc' no coincida con 'social'."""
    partes = sorted({re.escape(normalizar(p)) for p in palabras}, key=len, reverse=True)
    return re.compile(r"(?<![a-z0-9])(" + "|".join(partes) + r")(?![a-z0-9])") if partes else None


class Filtro:
    def __init__(self, config: dict):
        self.fuertes = _patron(config["palabras_fuertes"])
        self.medias = _patron(config["palabras_medias"])
        self.excluidas = _patron(config["palabras_excluidas"])
        self.perfil = _patron(config.get("palabras_perfil_ti", []))
        self.minimo = config.get("puntaje_minimo", 4)

    def puntuar(self, titulo: str, texto: str = "") -> tuple[int, list[str]]:
        t, d = normalizar(titulo), normalizar(texto)
        fuertes_t = set(self.fuertes.findall(t)) if self.fuertes else set()
        if self.excluidas and self.excluidas.search(t) and not fuertes_t:
            return 0, []
        fuertes_d = (set(self.fuertes.findall(d)) - fuertes_t) if self.fuertes else set()
        medias_t = set(self.medias.findall(t)) if self.medias else set()
        medias_d = (set(self.medias.findall(d)) - medias_t) if self.medias else set()
        puntaje = (
            10 * min(len(fuertes_t), 2)
            + 4 * min(len(fuertes_d), 3)
            + 3 * min(len(medias_t), 2)
            + 1 * min(len(medias_d), 3)
        )
        motivos = sorted(fuertes_t | fuertes_d) + sorted(medias_t | medias_d)
        return puntaje, motivos

    def perfil_ti(self, titulo: str, texto: str = "") -> list[str]:
        """Carreras de Sistemas/Informática pedidas por el aviso (no implica ciberseguridad).

        Un título excluido (p. ej. vigilante) nunca se rescata por el perfil.
        """
        if not self.perfil:
            return []
        t = normalizar(titulo)
        if self.excluidas and self.excluidas.search(t):
            return []
        return sorted(set(self.perfil.findall(normalizar(f"{titulo} {texto}"))))

    def es_relevante(self, puntaje: int) -> bool:
        return puntaje >= self.minimo


_NIVELES = [
    ("Prácticas", r"practicant|practicas|pasant|trainee|intern\b|internship|becari"),
    ("Junior", r"junior|\bjr\b|asistente|auxiliar|entry"),
    ("Senior", r"senior|\bsr\b|jefe|lead|lider|gerente|head|director|manager|arquitect|coordinador|ciso|principal"),
]


def nivel(titulo: str) -> str:
    t = normalizar(titulo)
    for etiqueta, patron in _NIVELES:
        if re.search(patron, t):
            return etiqueta
    return "Sin indicar"
