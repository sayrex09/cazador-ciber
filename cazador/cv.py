"""Compara tu CV con lo que piden las ofertas ya buscadas y propone qué aprender.

Todo es local y determinista: no envía el CV a ningún servicio y no inventa
habilidades. La demanda sale de las ofertas guardadas en data/resultado.json.
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from .filtro import normalizar

PAQUETE = Path(__file__).resolve().parent
RUTAS_CV = ["data/cv/main.tex", "data/cv/cv.pdf"]
MIN_DESCRIPCION = 200      # caracteres para contar una oferta como «con descripción»
MIN_OFERTAS_BRECHA = 3     # una habilidad cuenta como brecha si la piden al menos tantas ofertas
SEGMENTO_ENTRADA = ("Prácticas", "Junior")
CERTS = ("cert_security_plus", "cert_ceh", "cert_cissp", "cert_pentest", "cert_iso_lead", "cert_microsoft")
HERRAMIENTAS_VULN = ("nessus", "openvas", "qualys", "nmap", "burp", "tenable", "metasploit", "nikto", "wireshark", "kali")


class CVNoDisponible(RuntimeError):
    """No hay CV legible o faltan los datos necesarios para analizarlo."""


# ----------------------------------------------------------------------------- lectura
_ACENTOS = {"'": "\u0301", "`": "\u0300", "^": "\u0302", '"': "\u0308", "~": "\u0303"}


def _tex_a_texto(tex: str) -> str:
    sin_comentarios = "\n".join(re.sub(r"(?<!\\)%.*", "", linea) for linea in tex.splitlines())
    # \newcommand{\x}{texto} sin argumentos: se expande (nombre, carrera, teléfono, correo…) antes de limpiar.
    macros = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", sin_comentarios))
    if "\\begin{document}" in sin_comentarios:
        sin_comentarios = sin_comentarios.split("\\begin{document}", 1)[1]
    t = sin_comentarios.split("\\end{document}")[0]
    t = re.split(r"\\section\*\{\s*Certificados\s*\}", t)[0]  # anexo de PDFs incrustados: solo nombres de archivo
    for _ in range(2):
        for nombre, valor in macros.items():
            t = re.sub(r"\\" + nombre + r"(?![A-Za-z])", lambda m, v=valor: v, t)
    t = re.sub(r"\\[vh]space\*?\{[^}]*\}|\\fontfamily\{[^}]*\}|\\hypersetup\{[^{}]*\}", " ", t)
    t = re.sub(r"\\begin\{(?:tabularx|tabular\*?|multicols|itemize|justify)\}(?:\[[^\]]*\])?(?:\{[^{}]*\})*", "\n", t)
    t = re.sub(r"\\([&%_$#])", lambda m: {"&": "\x01", "%": "\x02", "_": "\x03", "$": "\x04", "#": "\x05"}[m.group(1)], t)
    t = re.sub(r"\\(['`^\"~])\s*\{?([A-Za-z])\}?",
               lambda m: unicodedata.normalize("NFC", m.group(2) + _ACENTOS[m.group(1)]), t)
    t = t.replace("\\\\", "\n").replace("\\item", "\n- ")
    t = re.sub(r"\\(?:begin|end)\{[^}]*\}", "\n", t)
    t = re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?", " ", t)
    t = t.replace("}{", " ").replace("{", "").replace("}", "")
    for marca, real in (("\x01", "&"), ("\x02", "%"), ("\x03", "_"), ("\x04", "$"), ("\x05", "#")):
        t = t.replace(marca, real)
    lineas = [re.sub(r"[ \t]+", " ", l).strip() for l in t.splitlines()]
    return "\n".join(l for l in lineas if l)


def _leer_uno(ruta: Path, paginas: int | None) -> str:
    if ruta.suffix.lower() == ".tex":
        return _tex_a_texto(ruta.read_text(encoding="utf-8", errors="replace"))
    if ruta.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        lector = PdfReader(str(ruta))
        if lector.is_encrypted:
            raise CVNoDisponible("el PDF está cifrado")
        hojas = lector.pages if paginas is None else lector.pages[:paginas]
        return "\n".join((h.extract_text() or "") for h in hojas)
    raise CVNoDisponible("formato no admitido (usa .tex o .pdf)")


def leer_cv(rutas, paginas: int | None = None) -> dict:
    """Devuelve el texto del primer CV legible. Registra los que no pudo leer."""
    omitidas = []
    for r in rutas:
        ruta = Path(r)
        try:
            texto = _leer_uno(ruta, paginas)
        except (OSError, CVNoDisponible, ValueError) as exc:
            motivo = "no existe" if not ruta.exists() else f"no se pudo leer ({type(exc).__name__}: {exc})"
            omitidas.append({"ruta": str(ruta), "motivo": motivo})
            continue
        if len(texto.strip()) < 50:
            omitidas.append({"ruta": str(ruta), "motivo": "casi no contiene texto"})
            continue
        return {"texto": texto, "fuente": str(ruta), "omitidas": omitidas}
    detalle = "; ".join(f"{Path(o['ruta']).name}: {o['motivo']}" for o in omitidas) or "sin rutas configuradas"
    raise CVNoDisponible(f"No hay un CV legible. Copia tu CV (p. ej. main.tex o un PDF) a data/cv/. Intentos: {detalle}")


# ----------------------------------------------------------------------------- habilidades
def _patron(alias: list[str]) -> re.Pattern:
    partes = sorted({re.escape(normalizar(a)) for a in alias}, key=len, reverse=True)
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(partes) + r")(?![a-z0-9])")


def habilidades_en(texto: str, taxonomia: dict) -> set[str]:
    t = normalizar(texto)
    return {k for k, v in taxonomia.items() if _patron(v["alias"]).search(t)}


def _anios_pedidos(texto: str) -> int | None:
    t = normalizar(texto)
    if "sin experiencia" in t:
        return 0
    valores = [int(m.group(1)) for m in re.finditer(r"(\d+)\s*(?:a|-|y)\s*\d+\s*anos?\s+de\s+experiencia", t)]
    valores += [int(m.group(1)) for m in re.finditer(r"(\d+)\s*\+?\s*anos?\s+de\s+experiencia", t)]
    return min(valores) if valores else None


# ----------------------------------------------------------------------------- observaciones del CV
def _bullets(texto: str) -> list[str]:
    return [l.strip() for l in texto.splitlines() if l.strip().startswith(("–", "- ", "-"))]


def _observaciones(cv: str, hab: dict, taxonomia: dict, m: int) -> list[dict]:
    obs = []
    n = normalizar(cv)
    pct = lambda i: hab[i]["demanda_pct"] if i in hab else 0.0  # noqa: E731

    ciclos = sorted({x.upper() for x in re.findall(r"\b(viii|vii|ix|vi|iv|x)\s+ciclo", n)})
    if len(ciclos) > 1:
        obs.append(dict(id="ciclo_inconsistente", nivel="media", texto=f"El CV menciona ciclos distintos ({', '.join(ciclos)}). Unifícalos con tu ciclo real: una contradicción visible resta credibilidad."))

    nivel_ing = re.search(r"ingles\s*\(?\s*(basico|intermedio|avanzado|nativo|a1|a2|b1|b2|c1|c2)", n)
    p = pct("ingles")
    if nivel_ing and nivel_ing.group(1) in ("basico", "a1", "a2"):
        obs.append(dict(id="ingles_basico", nivel="alta" if p >= 10 else "media",
                        texto=f"Tu inglés figura como «básico». {p:.1f}% de las ofertas con descripción menciona inglés. Sube el nivel y acredítalo con un examen o certificado.",
                        dato={"demanda_pct": p}))
    elif not nivel_ing:
        obs.append(dict(id="ingles_sin_nivel", nivel="media", texto=f"No se lee el nivel de inglés. {p:.1f}% de las ofertas lo menciona: indícalo (A2/B1/B2) en Idiomas."))

    if not re.search(r"github|gitlab|portafolio|portfolio|\bproyectos\b", n):
        obs.append(dict(id="sin_proyectos", nivel="media", texto="El CV no enlaza código ni proyectos (GitHub, portafolio). Es la forma más directa de demostrar lo que declaras; incluye solo trabajo propio real."))

    viñetas = _bullets(cv)
    if len(viñetas) >= 3 and not any(re.search(r"\d", v) for v in viñetas):
        obs.append(dict(id="sin_cifras", nivel="media", texto="Ninguna viñeta de experiencia incluye una cifra (usuarios, equipos, tiempo, porcentaje). Añade solo las cifras que puedas respaldar."))

    lineas = [l.strip() for l in cv.splitlines()]
    for i, l in enumerate(lineas):
        if normalizar(l) == "habilidades":
            k, blandas = i + 1, 0
            while k < len(lineas) and lineas[k].startswith(("•", "-", "–")) and len(lineas[k]) <= 60:
                blandas += 1
                k += 1
            if blandas >= 7:
                obs.append(dict(id="habilidades_blandas", nivel="baja", texto=f"Lista {blandas} habilidades blandas genéricas. Reduce a 3–4 y respáldalas con un logro concreto; libera espacio para herramientas y proyectos."))
            break

    if "vulnerabilidades" in n and not any(re.search(rf"(?<![a-z0-9]){h}(?![a-z0-9])", n) for h in HERRAMIENTAS_VULN):
        obs.append(dict(id="herramientas_no_nombradas", nivel="media", texto="Declaras análisis de vulnerabilidades sin nombrar herramientas (p. ej. Nessus, OpenVAS, Nmap, Burp). Nombra las que realmente hayas usado."))

    mencionan = {i: hab[i]["demanda_n"] for i in CERTS if i in hab and hab[i]["demanda_n"]}
    if mencionan and not any(hab[i]["en_cv"] for i in CERTS if i in hab):
        top = ", ".join(f"{taxonomia[i]['nombre']} ({n_})" for i, n_ in sorted(mencionan.items(), key=lambda x: -x[1])[:4])
        obs.append(dict(id="sin_certificacion_reconocida", nivel="media", texto=f"Ninguna certificación del CV coincide con las que mencionan las ofertas: {top}.", dato=mencionan))
    return obs


# ----------------------------------------------------------------------------- análisis
_COSTO = {"gratis": 0, "mixto": 1, "verificar": 2, "pago": 3}
_NIVEL = {"inicial": 0, "intermedio": 1}


def _recursos_para(clave: str, recursos: dict | None) -> list[dict]:
    todos = [r for r in (recursos or {}).get("recursos", []) if clave in r.get("habilidades", [])]
    todos.sort(key=lambda r: (_COSTO.get(r.get("costo"), 2), _NIVEL.get(r.get("nivel"), 1)))
    return todos[:3]


def analizar(texto_cv: str, ofertas: list[dict], taxonomia: dict, recursos: dict | None = None,
             fecha_datos: str | None = None, minimo: int = MIN_OFERTAS_BRECHA, ahora: str | None = None) -> dict:
    descritas = [o for o in ofertas if len((o.get("texto") or "").strip()) >= MIN_DESCRIPCION]
    entrada = [o for o in descritas if o.get("nivel") in SEGMENTO_ENTRADA]
    m, me = len(descritas), len(entrada)
    en_cv = habilidades_en(texto_cv, taxonomia)
    por_oferta = [habilidades_en(f"{o.get('titulo', '')} {o.get('texto', '')}", taxonomia) for o in descritas]
    por_entrada = [habilidades_en(f"{o.get('titulo', '')} {o.get('texto', '')}", taxonomia) for o in entrada]
    filas = []
    for k, v in taxonomia.items():
        dn = sum(k in s for s in por_oferta)
        en = sum(k in s for s in por_entrada)
        if dn or k in en_cv:
            filas.append(dict(id=k, nombre=v["nombre"], grupo=v["grupo"], demanda_n=dn,
                              demanda_pct=round(100 * dn / m, 1) if m else 0.0, entrada_n=en,
                              entrada_pct=round(100 * en / me, 1) if me else 0.0, en_cv=k in en_cv))
    filas.sort(key=lambda h: (-h["demanda_n"], h["nombre"]))
    hab = {h["id"]: h for h in filas}
    brechas = [h for h in filas if not h["en_cv"] and h["demanda_n"] >= minimo]
    fortalezas = [h for h in filas if h["en_cv"] and h["demanda_n"] > 0]
    observaciones = _observaciones(texto_cv, hab, taxonomia, m)

    anios = [a for a in (_anios_pedidos(f"{o.get('titulo', '')} {o.get('texto', '')}") for o in descritas) if a is not None]
    experiencia = dict(con_dato=len(anios), hasta_1=sum(a <= 1 for a in anios),
                       dos=sum(a == 2 for a in anios), tres_o_mas=sum(a >= 3 for a in anios))

    por_fuente = {}
    for o in ofertas:
        f = por_fuente.setdefault(o.get("fuente", "?"), dict(total=0, con_descripcion=0))
        f["total"] += 1
        f["con_descripcion"] += o in descritas

    claves = [b["id"] for b in brechas[:12]]
    if any(o["id"] == "ingles_basico" for o in observaciones) and "ingles" not in claves:
        claves.append("ingles")
    recomendaciones = []
    for k in claves:
        r = _recursos_para(k, recursos)
        h = hab.get(k, {})
        recomendaciones.append(dict(habilidad=k, nombre=taxonomia[k]["nombre"], demanda_n=h.get("demanda_n", 0),
                                    demanda_pct=h.get("demanda_pct", 0.0), recursos=r, sin_recurso_verificado=not r))

    avisos = []
    if not m:
        avisos.append("Ninguna oferta guardada tiene descripción: no se puede medir la demanda. Ejecuta una búsqueda primero.")
    elif m < 30:
        avisos.append(f"Solo {m} ofertas tienen descripción: las cifras son muy orientativas.")
    if m and me < 20:
        avisos.append(f"El segmento de entrada (prácticas/junior) tiene pocas ofertas con descripción ({me}); no saques conclusiones fuertes de él.")
    for fuente, f in por_fuente.items():
        if f["total"] and not f["con_descripcion"]:
            avisos.append(f"{fuente}: {f['total']} ofertas sin descripción; no cuentan para la demanda.")
    if recursos is None:
        avisos.append("No hay catálogo de recursos (cazador/recursos.json): se muestran brechas sin cursos.")

    return dict(
        generado=ahora or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        mercado=dict(ofertas_total=len(ofertas), con_descripcion=m, entrada_con_descripcion=me,
                     por_fuente=por_fuente, fecha_datos=fecha_datos, experiencia=experiencia),
        habilidades=filas, brechas=brechas, fortalezas=fortalezas, observaciones=observaciones,
        recomendaciones=recomendaciones, avisos=avisos)


# ----------------------------------------------------------------------------- informe
def a_markdown(a: dict) -> str:
    mer = a["mercado"]
    L = ["# Tu CV frente al mercado de ciberseguridad (Perú)", "",
         "## Cómo leer este informe", "",
         f"- Base: **{mer['con_descripcion']}** ofertas con descripción (de {mer['ofertas_total']} guardadas; datos del {str(mer.get('fecha_datos') or 'fecha desconocida')[:10]}).",
         "- «Demanda» = % de esas ofertas que mencionan la habilidad. Es búsqueda por palabras: no mide tu nivel ni la calidad de tu CV.",
         "- Las ofertas son de portales públicos, no una muestra representativa del mercado. Úsalo como guía, no como verdad.",
         "- Añade al CV solo lo que de verdad sabes hacer; si no lo sabes, aprende primero y luego inclúyelo.", ""]
    for av in a["avisos"]:
        L.append(f"> ⚠ {av}")
    if a["avisos"]:
        L.append("")
    e = mer["experiencia"]
    if e["con_dato"]:
        L += [f"**Experiencia pedida** (ofertas que la indican: {e['con_dato']}): hasta 1 año {e['hasta_1']} · 2 años {e['dos']} · 3 o más {e['tres_o_mas']}.", ""]
    L += ["## Observaciones sobre el CV", ""]
    L += [f"- **[{o['nivel']}]** {o['texto']}" for o in a["observaciones"]] or ["- Sin observaciones automáticas."]
    L += ["", "## Lo que más piden y no aparece en tu CV", "", "| Habilidad | Grupo | Ofertas | Demanda | Entrada |", "|---|---|---:|---:|---:|"]
    L += [f"| {b['nombre']} | {b['grupo']} | {b['demanda_n']} | {b['demanda_pct']}% | {b['entrada_n']} |" for b in a["brechas"][:20]] or ["| (ninguna) | | | | |"]
    if mer["entrada_con_descripcion"]:
        entrada = sorted((h for h in a["habilidades"] if h["entrada_n"]), key=lambda h: (-h["entrada_n"], h["nombre"]))[:12]
        L += ["", f"## Lo que piden las ofertas de prácticas/junior ({mer['entrada_con_descripcion']} con descripción)", "",
              "| Habilidad | Ofertas | % | En tu CV |", "|---|---:|---:|:---:|"]
        L += [f"| {h['nombre']} | {h['entrada_n']} | {h['entrada_pct']}% | {'sí' if h['en_cv'] else 'no'} |" for h in entrada]
    L += ["", "## Lo que ya tienes y el mercado pide", "", "| Habilidad | Ofertas | Demanda |", "|---|---:|---:|"]
    L += [f"| {f['nombre']} | {f['demanda_n']} | {f['demanda_pct']}% |" for f in a["fortalezas"][:15]] or ["| (ninguna detectada) | | |"]
    L += ["", "## Qué aprender y dónde", ""]
    for r in a["recomendaciones"]:
        L.append(f"### {r['nombre']} — lo piden {r['demanda_n']} ofertas ({r['demanda_pct']}%)")
        if r["sin_recurso_verificado"]:
            L.append("- Sin recurso verificado en el catálogo: búscalo y verifica costo y vigencia antes de pagar.")
        for x in r["recursos"]:
            nota = f" — {x['costo_nota']}" if x.get("costo_nota") else ""
            L.append(f"- [{x['nombre']}]({x['url']}) · {x.get('proveedor', '')} · {x.get('costo', 'verificar')}{nota} ({x.get('nivel', '')})")
        L.append("")
    L += ["## Demanda completa (todas las habilidades detectadas)", "", "| Habilidad | Ofertas | Demanda | En tu CV |", "|---|---:|---:|:---:|"]
    L += [f"| {h['nombre']} | {h['demanda_n']} | {h['demanda_pct']}% | {'sí' if h['en_cv'] else 'no'} |" for h in a["habilidades"][:40]]
    return "\n".join(L).rstrip() + "\n"


def guardar(root: Path, a: dict) -> dict:
    from .motor import _atomico
    data = Path(root) / "data"
    data.mkdir(parents=True, exist_ok=True)
    rutas = {"json": data / "cv_analisis.json", "md": data / "cv_analisis.md"}
    _atomico(rutas["json"], json.dumps(a, ensure_ascii=False, indent=2).encode("utf-8"))
    _atomico(rutas["md"], a_markdown(a).encode("utf-8"))
    return {k: str(v) for k, v in rutas.items()}


def _json(ruta: Path) -> dict | None:
    return json.loads(ruta.read_text(encoding="utf-8-sig")) if ruta.is_file() else None


def ejecutar(root: Path) -> dict:
    root = Path(root)
    config = _json(root / "config.json") or {}
    resultado = _json(root / "data" / "resultado.json")
    if not resultado or not resultado.get("ofertas"):
        raise CVNoDisponible("No hay ofertas guardadas. Ejecuta primero una búsqueda (buscar) para medir la demanda.")
    cfg = config.get("cv", {})
    rutas = [root / r for r in cfg.get("rutas", RUTAS_CV)]
    cv = leer_cv(rutas, cfg.get("paginas"))
    taxonomia = json.loads((PAQUETE / "taxonomia_cv.json").read_text(encoding="utf-8"))["habilidades"]
    recursos = _json(PAQUETE / "recursos.json")
    a = analizar(cv["texto"], resultado["ofertas"], taxonomia, recursos, fecha_datos=resultado.get("generado"))
    a["cv"] = dict(fuente=cv["fuente"], caracteres=len(cv["texto"]), omitidas=cv["omitidas"])
    a["archivos"] = guardar(root, a)
    return a
