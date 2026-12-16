"""Panel local sin cuentas, sin CDN y sin exponer archivos del proyecto."""
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit


def analizar_certificados(root):
    from .certificados import ejecutar
    return ejecutar(root)


def analizar_cv(root):
    from .cv import ejecutar
    return ejecutar(root)


def ejecutar_busqueda(root, progreso=None):
    from .motor import buscar
    return buscar(root, progreso=progreso)


def crear_servidor(root: Path, puerto: int = 8766):
    root = Path(root)
    token = secrets.token_urlsafe(32)
    lock = threading.Lock()
    estado = {'ejecutando': False, 'mensaje': 'Listo para buscar.', 'error': '', 'inicio': 0.0}

    def correr():
        def progreso(mensaje):
            with lock:
                estado['mensaje'] = str(mensaje)
        try:
            ejecutar_busqueda(root, progreso=progreso)
            progreso('Búsqueda terminada. Revisa los resultados y el estado de cada fuente.')
            try:
                analizar_certificados(root)
            except Exception:  # complemento opcional
                pass
            try:
                analizar_cv(root)
            except Exception as exc:  # el CV es opcional; no afecta a la búsqueda
                progreso(f'Búsqueda terminada. CV no analizado: {exc}')
        except Exception as exc:
            with lock:
                estado['error'] = str(exc)
                estado['mensaje'] = 'No se completó la búsqueda. Tus resultados anteriores se conservan.'
        finally:
            with lock:
                estado['ejecutando'] = False

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def permitido(self):
            host = self.headers.get('Host', '')
            return host in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}')

        def enviar(self, estado_http, cuerpo, tipo='application/json; charset=utf-8', extra=None):
            if isinstance(cuerpo, dict):
                cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode('utf-8')
            elif isinstance(cuerpo, str):
                cuerpo = cuerpo.encode('utf-8')
            self.send_response(estado_http)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(cuerpo)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(cuerpo)

        def do_GET(self):
            if not self.permitido():
                return self.enviar(403, {'error': 'Este panel solo admite acceso local.'})
            path = urlsplit(self.path).path
            if path == '/':
                html = Path(__file__).with_name('panel.html').read_text(encoding='utf-8')
                return self.enviar(200, html.replace('__TOKEN__', token), 'text/html; charset=utf-8')
            if path == '/api/estado':
                with lock:
                    copia = dict(estado)
                return self.enviar(200, copia)
            if path == '/api/datos':
                archivo = root/'data'/'resultado.json'
                try:
                    datos = json.loads(archivo.read_text(encoding='utf-8')) if archivo.exists() else {
                        'generado': '', 'ofertas': [], 'fuentes': [],
                        'resumen': {'total': 0, 'nuevas': 0, 'publicas': 0, 'privadas': 0}}
                except (OSError, ValueError):
                    return self.enviar(500, {'error': 'No se pudo leer el resultado guardado. Ejecuta otra búsqueda.'})
                return self.enviar(200, datos)
            if path == '/api/certificados':
                archivo = root/'data'/'certificados.json'
                if not archivo.exists():
                    return self.enviar(200, {'disponible': False})
                try:
                    datos = json.loads(archivo.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    return self.enviar(500, {'error': 'No se pudo leer el análisis de certificados.'})
                return self.enviar(200, {'disponible': True, **datos})
            if path == '/api/cv':
                archivo = root/'data'/'cv_analisis.json'
                if not archivo.exists():
                    return self.enviar(200, {'disponible': False})
                try:
                    datos = json.loads(archivo.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    return self.enviar(500, {'error': 'No se pudo leer el análisis del CV. Ejecútalo de nuevo.'})
                datos.pop('archivos', None)
                datos.get('cv', {}).pop('fuente', None)
                return self.enviar(200, {'disponible': True, **datos})
            if path == '/api/exportar':
                archivo = root/'data'/'ofertas.csv'
                if archivo.exists():
                    return self.enviar(200, archivo.read_bytes(), 'text/csv; charset=utf-8', {
                        'Content-Disposition': 'attachment; filename="ofertas-ciberseguridad.csv"'})
            return self.enviar(404, {'error': 'No encontrado.'})

        def do_POST(self):
            if not self.permitido() or not secrets.compare_digest(self.headers.get('X-Cazador-Token', ''), token):
                return self.enviar(403, {'error': 'Actualiza el panel para volver a intentarlo.'})
            origin = self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'):
                return self.enviar(403, {'error': 'Origen no permitido.'})
            if self.path != '/api/buscar':
                return self.enviar(404, {'error': 'No encontrado.'})
            try:
                length = int(self.headers.get('Content-Length', 0))
            except ValueError:
                return self.enviar(400, {'error': 'Solicitud inválida.'})
            if not 0 <= length <= 1024:
                return self.enviar(413, {'error': 'Solicitud demasiado grande.'})
            self.rfile.read(length)
            with lock:
                if estado['ejecutando']:
                    return self.enviar(409, {'error': 'Ya hay una búsqueda en curso.'})
                if time.monotonic() - estado['inicio'] < 60:
                    return self.enviar(429, {'error': 'Espera un minuto entre búsquedas para no saturar los portales.'})
                estado.update(ejecutando=True, error='', mensaje='Consultando los portales…', inicio=time.monotonic())
            threading.Thread(target=correr, daemon=True).start()
            return self.enviar(202, {'iniciada': True})

    return ThreadingHTTPServer(('127.0.0.1', puerto), Handler)


def iniciar(root, puerto=8766, abrir=True):
    import webbrowser
    try:
        server = crear_servidor(root, puerto)
    except OSError as exc:
        raise SystemExit(f'No se pudo abrir el puerto {puerto}: {exc}. Usa --puerto con otro número.') from exc
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'Cazador Ciber: {url}\nMantén esta ventana abierta. Ctrl+C para salir.', flush=True)
    if abrir:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
