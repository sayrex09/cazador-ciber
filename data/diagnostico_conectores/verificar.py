"""Verificación manual real, separada de pytest. No consulta LinkedIn."""
from __future__ import annotations

import json
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from bs4 import BeautifulSoup
from cazador import fuentes
from cazador.filtro import Filtro

OUT = ROOT / "data" / "diagnostico_conectores"


class Registro:
    def __init__(self, nombre):
        self.nombre = nombre
        self.s = fuentes.sesion()
        self.llamadas = []

    def request(self, metodo, url, **kwargs):
        r = self.s.request(metodo, url, **kwargs)
        destino = OUT / f"{self.nombre}_verificado_{len(self.llamadas) + 1}.txt"
        destino.write_text(r.text, encoding="utf-8")
        self.llamadas.append({"metodo": metodo, "url": r.url, "http": r.status_code,
                              "respuesta": str(destino.relative_to(ROOT))})
        return r

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self.request("POST", url, **kwargs)


def serializar(oferta):
    d = asdict(oferta)
    d["consultas"] = sorted(d["consultas"])
    d["uid"] = oferta.uid
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    filtro = Filtro(json.loads((ROOT / "config.json").read_text(encoding="utf-8-sig")))
    reporte = {"verificado_utc": datetime.now(timezone.utc).isoformat(),
               "paginas_solicitadas": 1, "pausa_segundos": 2,
               "fuentes": {}, "sondeo_servir": {}}
    for nombre, consulta in [("servir", "ciberseguridad"), ("computrabajo", "ciberseguridad"),
                             ("bumeran", "ciberseguridad"), ("getonbrd", "security")]:
        registro = Registro(nombre)
        inicio = time.monotonic()
        resultado = {"consulta": consulta, "estado": "error", "obtenidas": None}
        try:
            ofertas = fuentes.FUENTES[nombre](registro, [consulta], 1, 2)
            resultado.update(estado="ok" if ofertas else "sin_resultados", obtenidas=len(ofertas),
                             relevantes=sum(filtro.es_relevante(filtro.puntuar(o.titulo, o.texto)[0]) for o in ofertas),
                             ejemplos=[{"uid": o.uid, "titulo": o.titulo, "empresa": o.empresa,
                                        "ubicacion": o.ubicacion, "modalidad": o.modalidad, "url": o.url}
                                       for o in ofertas[:3]])
            (OUT / f"{nombre}_ofertas.json").write_text(
                json.dumps([serializar(o) for o in ofertas], ensure_ascii=False, indent=2), encoding="utf-8")
            if nombre == "servir":
                resultado["advertencia"] = "La tarjeta no expone el perfil completo: la consulta NO se usa como evidencia de relevancia."
        except Exception as exc:
            resultado.update(error=type(exc).__name__, mensaje=str(exc))
            if registro.llamadas and registro.llamadas[-1]["http"] in (403, 429):
                resultado["estado"] = "bloqueado" if registro.llamadas[-1]["http"] == 403 else "limitado"
        resultado.update(segundos=round(time.monotonic() - inicio, 2), solicitudes=registro.llamadas)
        reporte["fuentes"][nombre] = resultado
        print(nombre, json.dumps({k: resultado[k] for k in ("estado", "obtenidas", "relevantes") if k in resultado}))
    reporte["fuentes"]["linkedin"] = {"estado": "desactivado", "obtenidas": None, "solicitudes": [],
        "mensaje": "No se ejecutó: condiciones de LinkedIn; usar enlace manual o API autorizada."}

    # Dos perfiles consecutivos en LA MISMA sesión y ViewState. Solo primera página.
    registro = Registro("servir_sondeo")
    try:
        inicial = registro.get(fuentes.SERVIR_URL, timeout=45)
        inicial.raise_for_status()
        botones = fuentes._servir_botones(inicial.text)
        vs = BeautifulSoup(inicial.text, "html.parser").find("input", {"name": "javax.faces.ViewState"})["value"]
        primeras = {}
        for q in ["ciberseguridad", "enfermeria"]:
            time.sleep(2)
            _, vs = fuentes._servir_post(registro, vs, "frmLstOfertsLabo:txtPerfil", q, evento="keyup")
            time.sleep(2)
            html, vs = fuentes._servir_post(registro, vs, botones["Buscar"], q)
            filas = list(fuentes._servir_parse(html))
            primeras[q] = {"primera_pagina": len(filas), "titulos": [f[0] for f in filas]}
        diferentes = primeras["ciberseguridad"]["titulos"] != primeras["enfermeria"]["titulos"]
        reporte["sondeo_servir"] = {"estado": "ok" if diferentes else "no_verificado",
                                     "resultados_varian": diferentes, "consultas": primeras,
                                     "solicitudes": registro.llamadas}
        print("servir_sondeo", json.dumps({"resultados_varian": diferentes,
              "conteos": {q: v["primera_pagina"] for q, v in primeras.items()}}))
    except Exception as exc:
        reporte["sondeo_servir"] = {"estado": "error", "mensaje": str(exc), "solicitudes": registro.llamadas}
        print("servir_sondeo ERROR", type(exc).__name__, str(exc))
    destino = ROOT / "data" / "conectores_verificados.json"
    destino.write_text(json.dumps(reporte, ensure_ascii=False, indent=2), encoding="utf-8")
    guardado = json.loads(destino.read_text(encoding="utf-8"))
    assert set(guardado["fuentes"]) == set(fuentes.FUENTES)
    print("Guardado y validado:", destino)


if __name__ == "__main__":
    main()
