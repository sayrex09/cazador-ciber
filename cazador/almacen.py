"""Historial en SQLite: sabe qué ofertas ya viste y cuáles son nuevas."""
import json
import sqlite3
from pathlib import Path

ESQUEMA = """
CREATE TABLE IF NOT EXISTS ofertas (
    uid TEXT PRIMARY KEY, fuente TEXT, sector TEXT, titulo TEXT, empresa TEXT,
    url TEXT, ubicacion TEXT, modalidad TEXT, publicado TEXT, cierre TEXT, salario TEXT,
    nivel TEXT, puntaje INTEGER, motivos TEXT,
    primera_vez TEXT, ultima_vez TEXT
)"""

CAMPOS = ["uid", "fuente", "sector", "titulo", "empresa", "url", "ubicacion", "modalidad",
          "publicado", "cierre", "salario", "nivel", "puntaje", "motivos", "texto", "consultas"]


class Almacen:
    def __init__(self, ruta: Path):
        ruta = Path(ruta)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(ruta, timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute(ESQUEMA)
        columnas = {f[1] for f in self.db.execute("PRAGMA table_info(ofertas)")}
        for campo, defecto in (("texto", "''"), ("consultas", "'[]'")):
            if campo not in columnas:
                self.db.execute(f"ALTER TABLE ofertas ADD COLUMN {campo} TEXT DEFAULT {defecto}")
        self.db.execute("""CREATE TABLE IF NOT EXISTS busquedas (
            generado TEXT PRIMARY KEY, total INTEGER NOT NULL, fuentes TEXT NOT NULL
        )""")
        self.db.execute("""CREATE TABLE IF NOT EXISTS observaciones (
            generado TEXT NOT NULL, uid TEXT NOT NULL, datos TEXT NOT NULL,
            PRIMARY KEY (generado, uid)
        )""")
        self.db.commit()

    def guardar(self, filas: list[dict], ahora: str, fuentes: list[dict] | None = None) -> None:
        with self.db:
            self.db.execute(
                "INSERT INTO busquedas (generado,total,fuentes) VALUES (?,?,?) "
                "ON CONFLICT(generado) DO UPDATE SET total=excluded.total, fuentes=excluded.fuentes",
                (ahora, len({f["uid"] for f in filas}), json.dumps(fuentes or [], ensure_ascii=False)),
            )
            for fila in filas:
                valores = []
                for campo in CAMPOS:
                    valor = fila.get(campo, 0 if campo == "puntaje" else "")
                    if isinstance(valor, (list, tuple, set)):
                        valor = json.dumps(sorted(valor) if isinstance(valor, set) else valor,
                                           ensure_ascii=False)
                    valores.append(valor)
                self.db.execute(
                    f"INSERT INTO ofertas ({','.join(CAMPOS)}, primera_vez, ultima_vez) "
                    f"VALUES ({','.join('?' * len(CAMPOS))}, ?, ?) "
                    "ON CONFLICT(uid) DO UPDATE SET "
                    + ", ".join(f"{c}=excluded.{c}" for c in CAMPOS[1:])
                    + ", ultima_vez=excluded.ultima_vez",
                    valores + [ahora, ahora],
                )
                instantanea = dict(zip(CAMPOS, valores))
                self.db.execute(
                    "INSERT OR REPLACE INTO observaciones (generado,uid,datos) VALUES (?,?,?)",
                    (ahora, fila["uid"], json.dumps(instantanea, ensure_ascii=False)),
                )

    def listar(self, ahora: str | None = None) -> list[dict]:
        if ahora is None:
            ahora = self.db.execute("SELECT MAX(generado) FROM busquedas").fetchone()[0]
            if ahora is None:
                ahora = self.db.execute("SELECT MAX(ultima_vez) FROM ofertas").fetchone()[0]
        resultado = []
        for fila in self.db.execute(
            "SELECT * FROM ofertas ORDER BY puntaje DESC, publicado DESC, uid"
        ):
            dato = dict(fila)
            dato["actual"] = dato["ultima_vez"] == ahora
            dato["nueva"] = bool(dato["actual"] and dato["primera_vez"] == ahora)
            try:
                dato["consultas"] = json.loads(dato["consultas"] or "[]")
            except (ValueError, TypeError):
                dato["consultas"] = []
            resultado.append(dato)
        return sorted(resultado, key=lambda f: (not f["nueva"], not f["actual"]))

    def de_la_corrida(self, ahora: str) -> list[dict]:
        return [fila for fila in self.listar(ahora) if fila["actual"]]

    def historial(self) -> list[dict]:
        return [dict(generado=f["generado"], total=f["total"], fuentes=json.loads(f["fuentes"]))
                for f in self.db.execute("SELECT * FROM busquedas ORDER BY generado DESC")]
