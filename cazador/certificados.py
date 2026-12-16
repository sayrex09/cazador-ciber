"""Qué certificados o cursos piden las ofertas por tipo de puesto y dónde conseguirlos.

Lee la formación que el aviso declara (texto literal), la agrupa por tema con alias de
formacion.json y la enlaza con recursos.json (gratis primero). Sin IA ni red.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from .cv import MIN_DESCRIPCION, habilidades_en, _json
from .filtro import normalizar

PAQUETE = Path(__file__).resolve().parent
COSTO = {"gratis": 0, "mixto": 1, "verificar": 2, "pago": 3}
# (id, nombre, patrón sobre el título normalizado); el primero que coincide gana.
ROLES = [
    ("practicas", "Prácticas / practicantes", r"practicant|practicas|pasant|trainee"),
    ("seguridad", "Seguridad de la información y ciberseguridad", r"seguridad de la informacion|seguridad informatica|ciberseg|\bsoc\b|pentest|vulnerab|riesgos? (?:de )?ti|ciso|seguridad digital|monitoreo"),
    ("infraestructura", "Infraestructura, redes y soporte", r"infraestructura|redes|soporte|administrador|telecom|servidor|apoyo informatico|asistente de informatica|help desk|mesa de ayuda"),
    ("desarrollo", "Desarrollo de software", r"program|desarroll|software|developer|full stack|web|devops|analista de sistemas|sistemas"),
    ("datos", "Datos y análisis", r"datos|base de datos|bases de datos|\bbi\b|inteligencia de negocios|estadistic"),
    ("gestion_ti", "Gestión de TI, procesos y proyectos", r"proyectos|gobierno|transformacion|plataforma|informatic|informacion|procesos|calidad|digital"),
]
FIN = r"(?=Conocimientos|Competencias|Habilidades|Requisitos|Experiencia|Formaci[oó]n|Actividades|Funciones|Condiciones|Vacantes|Modalidad|$)"
PUBLICO = re.compile(r"Cursos?\s+y/o\s+programas?\s+de\s+especializaci[oó]n\s*:\s*(.{5,700}?)" + FIN, re.S | re.I)
PRIVADO = re.compile(r"[^.\n;•]{0,80}(?:certificaci[oó]n|certificaciones|certified|diplomado|especializaci[oó]n en)[^.\n;•]{0,140}", re.I)


def rol_de(oferta: dict) -> str:
    if oferta.get("nivel") == "Prácticas":
        return "practicas"
    t = normalizar(oferta.get("titulo", ""))
    for rid, _, patron in ROLES[1:]:
        if re.search(patron, t):
            return rid
    return "otros_ti"


def requisito(oferta: dict) -> str:
    texto = oferta.get("texto") or ""
    m = PUBLICO.search(texto)
    if m:
        return " ".join(m.group(1).split())[:500]
    frases = [" ".join(x.split()) for x in PRIVADO.findall(texto)]
    return " | ".join(dict.fromkeys(frases))[:500]


def temas_en(texto: str, temas: dict) -> set[str]:
    t = normalizar(texto)
    return {k for k, v in temas.items() if any(re.search(r"(?<![a-z0-9])" + re.escape(normalizar(a)) + r"(?![a-z0-9])", t) for a in v["alias"])}


def recursos_para(clave_tema: str | None, habilidades: set[str], recursos: dict | None, limite: int = 3) -> list[dict]:
    pts = []
    for r in (recursos or {}).get("recursos", []):
        directo = clave_tema in r.get("temas", [])
        indirecto = bool(habilidades & set(r.get("habilidades", [])))
        if directo or indirecto:
            pts.append((COSTO.get(r.get("costo"), 2), 0 if directo else 1, r))
    pts.sort(key=lambda x: (x[0], x[1], x[2]["nombre"]))
    return [x[2] for x in pts[:limite]]


CLAUSULA = re.compile(r"\s+(?=(?:Cursos?|Programas?|Diplomados?|Deseable|Curso\\b)\b)|\s+(?=\d\.-)")
HORAS = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:\(\w+\)\s*)?horas")


def clausulas(req: str, temas: dict, mis: list[dict]) -> list[dict]:
    """Divide el requisito en cláusulas y compara las horas pedidas con tus constancias por tema."""
    salida = []
    for texto in CLAUSULA.split(req):
        tm = temas_en(texto, temas)
        if not tm:
            continue
        m = HORAS.search(normalizar(texto))
        minimo = float(m.group(1).replace(",", ".")) if m else None
        mias = [x for x in mis if set(x.get("temas", [])) & tm]
        horas = sum(x["horas"] for x in mias if x.get("horas"))
        sin_horas = any(not x.get("horas") for x in mias)
        if not mias:
            estado = "falta"
        elif minimo is None:
            estado = "tienes"
        elif horas >= minimo:
            estado = "cumples"
        elif horas > 0 or sin_horas:
            estado = "parcial" if horas > 0 else "sin_horas"
        else:
            estado = "falta"
        cubiertos = sorted(t for t in tm if _estado_tema(minimo, [x for x in mis if t in x.get("temas", [])])[0] == "ok"
                           and any(t in x.get("temas", []) for x in mis))
        salida.append(dict(texto=" ".join(texto.split())[:200], temas=sorted(tm), horas_min=minimo,
                           cubiertos=cubiertos, sin_cubrir=sorted(tm - set(cubiertos)),
                           tus_horas=horas, estado=estado, constancias=[x["nombre"] for x in mias]))
    return salida


def _estado_tema(minimo: float | None, mias: list[dict]) -> tuple[str, float]:
    horas = sum(x["horas"] for x in mias if x.get("horas"))
    if not mias:
        return "falta", 0.0
    if minimo is None:
        return "ok", horas
    if horas >= minimo:
        return "ok", horas
    if horas > 0:
        return "parcial", horas
    return "sin_horas", horas


def cobertura(puestos: dict, publicos: set, temas: dict, recursos: dict | None, mis: list[dict]) -> list[dict]:
    """Por tema: cuántos avisos públicos lo piden, el máximo de horas y cómo estás (horas sumadas de tus constancias)."""
    acum: dict[str, dict] = {}
    for uid, pz in puestos.items():
        if uid not in publicos:
            continue
        for cl in pz.get("clausulas", []):
            for t in cl["temas"]:
                a = acum.setdefault(t, dict(ofertas=set(), horas_max=0.0))
                a["ofertas"].add(uid)
                a["horas_max"] = max(a["horas_max"], cl["horas_min"] or 0)
    filas = []
    for t, a in acum.items():
        mias = [x for x in mis if t in x.get("temas", [])]
        estado, horas = _estado_tema(a["horas_max"] or None, mias)
        filas.append(dict(clave=t, nombre=temas[t]["nombre"], ofertas=len(a["ofertas"]), horas_max=a["horas_max"],
                          tus_horas=horas, estado=estado, constancias=[x["nombre"] for x in mias],
                          recursos=recursos_para(t, set(temas[t]["habilidades"]), recursos) if estado != "ok" else []))
    orden = {"falta": 0, "parcial": 1, "sin_horas": 2, "ok": 3}
    return sorted(filas, key=lambda f: (orden[f["estado"]], -f["ofertas"]))


def analizar(ofertas: list[dict], taxonomia: dict, temas: dict, recursos: dict | None, fecha_datos: str | None = None,
             constancias: list[dict] | None = None) -> dict:
    ti = [o for o in ofertas if len((o.get("texto") or "").strip()) >= MIN_DESCRIPCION]
    nombres = {r[0]: r[1] for r in ROLES}
    nombres["otros_ti"] = "Otros puestos de TI"
    grupos: dict[str, list] = {}
    puestos = {}
    for o in ti:
        req = requisito(o)
        base = f"{o.get('titulo', '')} {req}" if req else ""
        tm = temas_en(req, temas) if req else set()
        hab = habilidades_en(req, taxonomia) if req else set()
        rol = rol_de(o)
        puestos[o.get("uid") or o.get("url")] = dict(rol=rol, requisito=req, temas=sorted(tm), habilidades=sorted(hab),
                                                      clausulas=clausulas(req, temas, constancias) if (constancias is not None and o.get("sector") == "Público" and req) else [])
        grupos.setdefault(rol, []).append((o, req, tm, hab))
    roles = []
    for rid in [r[0] for r in ROLES] + ["otros_ti"]:
        g = grupos.get(rid, [])
        if not g:
            continue
        con_req = [x for x in g if x[1]]
        contador = Counter(t for _, _, tm, _ in con_req for t in tm)
        habs = Counter(h for _, _, _, hs in con_req for h in hs)
        items = []
        for t, n in contador.most_common(8):
            items.append(dict(clave=t, nombre=temas[t]["nombre"], ofertas=n, tipo="tema",
                              recursos=recursos_para(t, set(temas[t]["habilidades"]), recursos)))
        for h, n in habs.most_common(8):
            if (h.startswith("cert_") and h != "cert_itil") or h in {"iso27001", "siem", "soc", "pentesting"}:
                if not any(i["clave"] == h for i in items):
                    items.append(dict(clave=h, nombre=taxonomia[h]["nombre"], ofertas=n, tipo="habilidad",
                                      recursos=recursos_para(None, {h}, recursos)))
        items.sort(key=lambda i: -i["ofertas"])
        publicas = [x for x in g if x[0].get("sector") == "Público"]
        con_horas = sum(bool(re.search(r"\d+\s*horas|horas\s+(?:acad|lectiv|acumul)", normalizar(x[1]))) for x in publicas if x[1])
        roles.append(dict(id=rid, nombre=nombres[rid], ofertas=len(g), con_requisito=len(con_req),
                          publicas=len(publicas), publicas_con_horas=con_horas,
                          ejemplos=[dict(empresa=o.get("empresa", ""), titulo=o.get("titulo", "")[:90], requisito=req[:260])
                                    for o, req, _, _ in con_req[:3]],
                          formacion=items[:8]))
    avisos = []
    if not ti:
        avisos.append("No hay ofertas con descripción: ejecuta primero una búsqueda.")
    sin = len(ti) - sum(1 for p in puestos.values() if p["requisito"])
    if ti and sin:
        avisos.append(f"{sin} de {len(ti)} ofertas no declaran cursos ni certificados; no aparecen en las listas.")
    avisos.append("«90 horas» en un aviso suele ser acumulado entre varios temas listados, no por tema: la tabla de cobertura es la vista más exigente.")
    avisos.append("Los avisos públicos suelen pedir cursos o diplomados con horas mínimas, no certificaciones de marca: un certificado de curso gratuito con horas y entidad sirve de constancia, pero confirma en las bases qué aceptan.")
    publicos = {o.get("uid") or o.get("url") for o in ti if o.get("sector") == "Público"}
    cob = cobertura(puestos, publicos, temas, recursos, constancias or []) if constancias is not None else []
    if constancias is None:
        avisos.append("No hay data/cv/constancias.json: no se compara tu formación con las horas que piden los avisos.")
    return dict(generado=datetime.now(timezone.utc).isoformat(timespec="seconds"), fecha_datos=fecha_datos,
                ofertas_analizadas=len(ti), roles=roles, puestos=puestos, cobertura=cob, avisos=avisos,
                constancias=[dict(nombre=x["nombre"], horas=x.get("horas")) for x in (constancias or [])])


def a_markdown(a: dict) -> str:
    L = ["# Certificados y cursos que piden los puestos", "",
         f"Base: {a['ofertas_analizadas']} ofertas vigentes con descripción (datos del {str(a.get('fecha_datos') or '?')[:10]}).", ""]
    L += [f"> ⚠ {x}" for x in a["avisos"]] + [""]
    if a.get("cobertura"):
        L += ["## Tu formación frente a lo que piden los avisos públicos", "",
              "| Tema | Avisos | Horas máx. pedidas | Tus horas | Estado |", "|---|---:|---:|---:|---|"]
        ET = {"falta": "te falta", "parcial": "parcial (faltan horas)", "sin_horas": "constancia sin horas visibles", "ok": "cubierto"}
        L += [f"| {c['nombre']} | {c['ofertas']} | {c['horas_max']:g} | {c['tus_horas']:g} | {ET[c['estado']]} |" for c in a["cobertura"]]
        L.append("")
        for c in a["cobertura"]:
            if c["recursos"]:
                L.append(f"**{c['nombre']}** — dónde conseguirlo:")
                L += [f"- [{x['nombre']}]({x['url']}) · {x.get('costo', 'verificar')}" for x in c["recursos"]]
                L.append("")
    for r in a["roles"]:
        L += [f"## {r['nombre']} ({r['ofertas']} ofertas, {r['con_requisito']} declaran formación)", ""]
        for e in r["ejemplos"]:
            L.append(f"- **{e['empresa']}** · {e['titulo']}: «{e['requisito']}»")
        L.append("")
        for i in r["formacion"]:
            L.append(f"### {i['nombre']} — {i['ofertas']} {'oferta' if i['ofertas'] == 1 else 'ofertas'}")
            L += [f"- [{x['nombre']}]({x['url']}) · {x.get('proveedor', '')} · {x.get('costo', 'verificar')}" + (f" — {x['costo_nota']}" if x.get("costo_nota") else "") for x in i["recursos"]] or ["- Sin recurso verificado en el catálogo."]
            L.append("")
    return "\n".join(L).rstrip() + "\n"


def ejecutar(root: Path) -> dict:
    from .cv import CVNoDisponible
    from .motor import _atomico
    root = Path(root)
    res = _json(root / "data" / "resultado.json")
    if not res or not res.get("ofertas"):
        raise CVNoDisponible("No hay ofertas guardadas. Ejecuta primero una búsqueda (buscar).")
    taxonomia = json.loads((PAQUETE / "taxonomia_cv.json").read_text(encoding="utf-8"))["habilidades"]
    temas = json.loads((PAQUETE / "formacion.json").read_text(encoding="utf-8"))["temas"]
    mis = _json(root / "data" / "cv" / "constancias.json")
    a = analizar(res["ofertas"], taxonomia, temas, _json(PAQUETE / "recursos.json"), res.get("generado"),
                 mis.get("constancias") if mis else None)
    data = root / "data"
    _atomico(data / "certificados.json", json.dumps(a, ensure_ascii=False, indent=2).encode("utf-8"))
    _atomico(data / "certificados.md", a_markdown(a).encode("utf-8"))
    return a
