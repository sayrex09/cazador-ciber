"""Orquesta búsquedas, historial local y exportaciones sin credenciales."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

from .almacen import Almacen, CAMPOS
from .filtro import Filtro, nivel, normalizar
from .fuentes import FUENTES, sesion

NOMBRES = {"practicas_publico": "Practicas.pe (Público)", "convocatorias": "Convocatorias de Trabajo", "practicas_sunat": "Practicas.pe (SUNAT)", "practicas_bbva": "Practicas.pe (BBVA)", "practicas_bcp": "Practicas.pe (BCP)", "mef_practicas": "MEF Prácticas", "servir": "SERVIR", "computrabajo": "Computrabajo", "bumeran": "Bumeran",
           "getonbrd": "Get on Board", "linkedin": "LinkedIn"}


def _cerrada(cierre: str, hoy: date | None = None) -> bool:
    if not cierre:
        return False
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            fecha = datetime.strptime(cierre.strip()[:10], formato).date()
            return fecha < (hoy or date.today())
        except ValueError:
            continue
    return False  # Una fecha desconocida no demuestra que la oferta haya cerrado.


def _unicas(ofertas: list) -> list:
    unicas = {}
    for oferta in ofertas:
        if oferta.uid not in unicas:
            unicas[oferta.uid] = replace(oferta, consultas=set(oferta.consultas))
            continue
        previa = unicas[oferta.uid]
        previa.consultas.update(oferta.consultas)
        for campo in ("titulo", "empresa", "url", "ubicacion", "modalidad", "publicado", "cierre", "salario"):
            if not getattr(previa, campo):
                setattr(previa, campo, getattr(oferta, campo))
        if oferta.texto and oferta.texto not in previa.texto:
            previa.texto = "\n".join(t for t in (previa.texto, oferta.texto) if t)
    return list(unicas.values())


def _sin_duplicadas(filas: list[dict]) -> list[dict]:
    """Una misma convocatoria pública (N° 012-2026 de la misma entidad) listada en dos agregadores cuenta una vez."""
    vistas, salida = {}, []
    for fila in sorted(filas, key=lambda f: not f.get("cierre")):  # conserva el aviso que trae fecha de cierre
        m = re.search(r"n[°º]\s*(\d+\s*-\s*\d{4})", normalizar(fila.get("titulo", "")))
        if not m or fila.get("sector") != "Público":
            salida.append(fila)
            continue
        clave = (re.sub(r"[^a-z0-9]", "", normalizar(fila.get("empresa", ""))), re.sub(r"\s", "", m.group(1)))
        if clave not in vistas:
            vistas[clave] = fila
            salida.append(fila)
    orden = {f["uid"]: i for i, f in enumerate(filas)}
    return sorted(salida, key=lambda f: orden[f["uid"]])


def _consultar(fuente: str, config: dict, filtro: Filtro) -> tuple[dict, list[dict]]:
    estado = dict(id=fuente, nombre=NOMBRES.get(fuente, fuente), estado="error",
                  total=0, aceptadas=0, error="")
    try:
        with closing(sesion()) as ses:
            ofertas = list(FUENTES[fuente](ses, config.get("consultas", {}).get(fuente, []),
                                          config.get("paginas_por_consulta", 2),
                                          config.get("pausa_segundos", 1.5)))
        estado["total"] = len(ofertas)
        aceptadas = []
        for oferta in _unicas(ofertas):
            puntaje, motivos = filtro.puntuar(oferta.titulo, oferta.texto)
            if not filtro.es_relevante(puntaje) and fuente in config.get("fuentes_perfil_ti", []):
                carreras = filtro.perfil_ti(oferta.titulo, oferta.texto)
                if carreras:
                    puntaje, motivos = filtro.minimo, ["perfil Sistemas/Informática: " + ", ".join(carreras)]
            if not filtro.es_relevante(puntaje):
                continue
            fila = {campo: getattr(oferta, campo) for campo in
                    ("fuente", "sector", "titulo", "empresa", "url", "ubicacion", "modalidad",
                     "publicado", "cierre", "salario", "texto")}
            fila.update(uid=oferta.uid, nivel=nivel(oferta.titulo), puntaje=puntaje,
                        motivos=", ".join(motivos), consultas=sorted(oferta.consultas))
            aceptadas.append(fila)
        estado.update(estado="ok" if ofertas else "vacia",
                      aceptadas=sum(not _cerrada(f["cierre"]) for f in aceptadas))
        return estado, aceptadas
    except Exception as exc:
        estado["error"] = f"{type(exc).__name__}: {exc}"
        return estado, []


def _celda_csv(valor):
    if isinstance(valor, (list, tuple, dict)):
        valor = json.dumps(valor, ensure_ascii=False)
    if isinstance(valor, str):
        inicio = valor.lstrip(" \t\r\n\v\f\ufeff")
        if inicio.startswith(("=", "+", "-", "@")) or valor.startswith(("\t", "\r", "\n")):
            return "'" + valor
    return valor


def _atomico(ruta: Path, contenido: bytes) -> None:
    """Reemplaza cada exportación completa, nunca un archivo parcialmente escrito."""
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(dir=ruta.parent, prefix=f".{ruta.name}.",
                                         suffix=".tmp", delete=False) as archivo:
            temporal = Path(archivo.name)
            archivo.write(contenido)
            archivo.flush()
            os.fsync(archivo.fileno())
        os.replace(temporal, ruta)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def buscar(root: Path, fuentes: list[str] | None = None,
           progreso: Callable[[str], None] | None = None) -> dict:
    """Busca y exporta con historial persistente.

    Sin selección explícita usa config.fuentes (o fuentes_habilitadas); si no
    existe, consulta todas salvo LinkedIn. Una lista vacía no consulta la red.
    ``progreso`` se ejecuta en el hilo llamante y recibe mensajes de texto.
    Las ofertas anteriores no verificadas conservan ultima_vez y actual=False.
    Las cerradas se conservan en SQLite y en resultado.cerradas, no en el CSV.
    """
    root = Path(root).resolve()
    config = json.loads((root / "config.json").read_text(encoding="utf-8-sig"))
    filtro = Filtro(config)
    ahora = datetime.now(timezone.utc).isoformat(timespec="microseconds")
    predeterminadas = config.get("fuentes", config.get("fuentes_habilitadas"))
    if predeterminadas is None:
        predeterminadas = [f for f in FUENTES if f != "linkedin"]
    elegidas = list(dict.fromkeys(predeterminadas if fuentes is None else fuentes))
    estados_por_id, filas = {}, []
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="fuentes") as pool:
        pendientes = {}
        for fuente in elegidas:
            if progreso:
                progreso(f"Consultando {NOMBRES.get(fuente, fuente)}…")
            pendientes[pool.submit(_consultar, fuente, config, filtro)] = fuente
        for futuro in as_completed(pendientes):
            fuente = pendientes[futuro]
            estado, aceptadas = futuro.result()
            estados_por_id[fuente] = estado
            filas.extend(aceptadas)
            if progreso:
                progreso(f"{estado['nombre']}: {estado['estado']} ({estado['aceptadas']} aceptadas)")
    estados = [estados_por_id[f] for f in elegidas]
    data = root / "data"
    almacen = Almacen(data / "ofertas.db")
    try:
        almacen.guardar(filas, ahora, fuentes=estados)
        historial = _sin_duplicadas(almacen.listar(ahora))
    finally:
        almacen.db.close()
    for fila in historial:
        fila["cerrada"] = _cerrada(fila["cierre"])
    todas = [f for f in historial if not f["cerrada"]]
    cerradas = [f for f in historial if f["cerrada"]]
    archivos = {"json": str(data / "resultado.json"), "csv": str(data / "ofertas.csv"),
                "sqlite": str(data / "ofertas.db")}
    resultado = dict(generado=ahora, ofertas=todas, cerradas=cerradas, fuentes=estados,
                     perfil=config.get("perfil", {}),
                     resumen=dict(total=len(todas), nuevas=sum(f["nueva"] for f in todas),
                                  publicas=sum(normalizar(f["sector"]) == "publico" for f in todas),
                                  privadas=sum(normalizar(f["sector"]) == "privado" for f in todas)),
                     archivos=archivos)

    salida = io.StringIO(newline="")
    campos = CAMPOS + ["primera_vez", "ultima_vez", "actual", "nueva", "cerrada"]
    escritor = csv.DictWriter(salida, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows({k: _celda_csv(v) for k, v in fila.items()} for fila in todas)
    _atomico(data / "ofertas.csv", salida.getvalue().encode("utf-8-sig"))
    _atomico(data / "resultado.json", json.dumps(resultado, ensure_ascii=False, indent=2).encode("utf-8"))
    return resultado
