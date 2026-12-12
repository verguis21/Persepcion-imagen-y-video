"""Entrada de servidor para analizar clips subidos desde cualquier navegador."""

import atexit
import os
from pathlib import Path
from threading import Event, Thread
from urllib.parse import urlsplit

from flask import abort, request

from backend.api.auth import PUBLIC_PATHS
from backend.app import create_app
from backend.config import DEFAULT_CONFIG, load_settings
from backend.services.lifecycle import Lifecycle
from puente_alertas import entregar


def crear_app():
    clave = os.environ.get("PANEL_TOKEN", "")
    token = os.environ.get("ALERTAS_TOKEN_CAMARA", "")
    destino = os.environ.get("ALERTAS_DESTINO", "").rstrip("/")
    if min(len(clave), len(token)) < 24 or urlsplit(destino).scheme != "https":
        raise RuntimeError("Configura PANEL_TOKEN, ALERTAS_TOKEN_CAMARA y ALERTAS_DESTINO con HTTPS.")
    cola = Path(os.environ.get("ALERTAS_COLA_LOCAL", "/datos/cola.sqlite3")).resolve()
    cola.parent.mkdir(parents=True, exist_ok=True)
    os.environ["ALERTAS_COLA_LOCAL"] = str(cola)
    ciclo = Lifecycle()
    PUBLIC_PATHS.add("/salud")
    app = create_app(load_settings(str(DEFAULT_CONFIG), [
        "device=cpu", "modules.audio.enabled=false", "enhancement.enabled=false",
    ]), ciclo)
    app.jinja_env.globals["solo_clips_web"] = True

    @app.before_request
    def habilitar_solo_clips():
        escritura = request.method not in {"GET", "HEAD", "OPTIONS"}
        if escritura and request.path not in {"/login", "/api/imagen/v1/revision"}:
            abort(404)
        if request.path in {"/api/stream", "/api/cameras"}:
            abort(404)
        if request.path == "/api/imagen/v1/revision" and request.form.get("motivo", "archivo") != "archivo":
            abort(400)

    @app.after_request
    def proteger_acceso(respuesta):
        if os.environ.get("ANALISIS_COOKIE_SEGURA", "1") == "1":
            cookies = respuesta.headers.getlist("Set-Cookie")
            if cookies:
                respuesta.headers.setlist("Set-Cookie", [c + "; Secure" if c.startswith("panel=") and "; Secure" not in c else c for c in cookies])
        respuesta.headers["Cache-Control"] = "no-store"
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["X-Frame-Options"] = "DENY"
        return respuesta

    @app.get("/salud")
    def salud():
        ok = bool(app.extensions["escaleras"].modules.get("imagen", {}).get("ok")) and not ciclo.stopping
        return {"imagen": "disponible" if ok else "no_disponible"}, 200 if ok else 503

    parar = Event()

    def despachar():
        while not parar.is_set():
            try:
                entregar(cola, destino, token)
            except Exception:
                app.logger.exception("No se pudo procesar la cola de alertas")
            parar.wait(3)

    hilo = Thread(target=despachar, name="envio-alertas", daemon=True)
    ciclo.on_shutdown("envío de alertas", parar.set)
    atexit.register(ciclo.shutdown, "servidor web detenido")
    hilo.start()
    return app
