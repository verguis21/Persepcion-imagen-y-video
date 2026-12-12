"""Conserva y entrega alertas de Video e Imagen desde la PC de la cámara."""

import argparse
import base64
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from uuid import NAMESPACE_URL, uuid5


class SinRedireccion(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def pedir(url, headers=None, cuerpo=None, *, timeout=8):
    data = json.dumps(cuerpo).encode() if cuerpo is not None else None
    with build_opener(SinRedireccion()).open(Request(url, data=data, headers=headers or {}), timeout=timeout) as r:
        contenido = r.read(1_400_001)
    if len(contenido) > 1_400_000:
        raise ValueError("Respuesta demasiado grande")
    return contenido


def fecha_utc(valor):
    return datetime.fromisoformat(valor).astimezone(timezone.utc)


def id_evento(camara, tipo, referencia):
    return f"{tipo}-{uuid5(NAMESPACE_URL, f'{camara}/{tipo}/{referencia}').hex}"


@contextmanager
def base(ruta):
    with closing(sqlite3.connect(ruta, timeout=10)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS cola (
            id TEXT PRIMARY KEY, cuerpo TEXT NOT NULL, foto BLOB, intentos INTEGER NOT NULL DEFAULT 0,
            siguiente REAL NOT NULL DEFAULT 0, enviado INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
        yield db


def encolar(ruta, evento, foto):
    if len(foto) > 1_000_000:
        raise ValueError("La evidencia supera 1 MB")
    with base(ruta) as db:
        db.execute("INSERT OR IGNORE INTO cola (id, cuerpo, foto) VALUES (?, ?, ?)",
                   (evento["id"], json.dumps(evento), foto))


def alta_video(ruta, panel, token_panel, camara, ubicacion):
    with base(ruta) as db:
        ahora = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        db.execute("INSERT OR IGNORE INTO config VALUES ('inicio_video', ?)", (ahora,))
        desde = fecha_utc(db.execute("SELECT valor FROM config WHERE clave = 'inicio_video'").fetchone()[0])
        registrados = {fila[0] for fila in db.execute("SELECT id FROM cola")}
    headers = {"X-Panel-Token": token_panel} if token_panel else {}
    alertas = json.loads(pedir(panel + "/api/alerts", headers))["alertas"]
    for alerta in reversed(alertas):
        imagen = alerta.get("imagen") or ""
        if alerta.get("source", "video") != "video" or alerta.get("severity") != "ALTO" or not imagen.startswith("/api/alerta-imagen/"):
            continue
        fecha = fecha_utc(alerta["timestamp"])
        identificador = id_evento(camara, "video", f"{alerta['alert_id']}/{fecha.isoformat()}")
        if fecha < desde or identificador in registrados:
            continue
        foto = pedir(panel + imagen, headers)
        encolar(ruta, {"id": identificador, "camara": camara, "ubicacion": ubicacion,
                       "motivo": alerta["risk_type"].replace("_", " ").capitalize(), "severidad": "alta",
                       "ocurrio": fecha.isoformat(), "origen": "video"}, foto)


def entregar(ruta, destino, token):
    ahora = time.time()
    with base(ruta) as db:
        pendientes = db.execute("SELECT id, cuerpo, foto, intentos FROM cola WHERE enviado = 0 AND siguiente <= ? "
                                "ORDER BY siguiente, rowid LIMIT 8", (ahora,)).fetchall()
    for identificador, cuerpo, foto, intentos in pendientes:
        url = destino + "/api/v1/alertas"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        try:
            recibido = json.loads(pedir(url, headers, {**json.loads(cuerpo),
                                  "imagen_jpeg": base64.b64encode(foto).decode()}, timeout=25))
            if recibido.get("id") != identificador:
                raise ValueError("El servidor respondió con otro identificador")
        except (URLError, OSError, ValueError) as error:
            espera = min(300, 5 * 2 ** min(intentos, 6))
            with base(ruta) as db:
                db.execute("UPDATE cola SET intentos = intentos + 1, siguiente = ? WHERE id = ? AND enviado = 0",
                           (time.time() + espera, identificador))
            detalle = f"HTTP {error.code}" if isinstance(error, HTTPError) else type(error).__name__
            print(f"{identificador}: {detalle}. Reintento en {espera} s.", flush=True)
            continue
        with base(ruta) as db:
            db.execute("UPDATE cola SET enviado = 1, foto = NULL WHERE id = ?", (identificador,))
        print(f"{identificador}: entregada.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", default="http://127.0.0.1:5087")
    parser.add_argument("--destino", default="https://escaleras-alertas-piloto.onrender.com")
    parser.add_argument("--cola", required=True, type=Path)
    parser.add_argument("--credenciales", required=True, type=Path)
    parser.add_argument("--camara", default="Cámara 1")
    parser.add_argument("--ubicacion", default="Escalera 1")
    args = parser.parse_args()
    panel, destino = urlsplit(args.panel), urlsplit(args.destino)
    if panel.hostname not in {"127.0.0.1", "localhost", "::1"} or panel.scheme != "http" or destino.scheme != "https":
        parser.error("Usa HTTP de bucle local para el panel y HTTPS para la bandeja")
    token = json.loads(args.credenciales.read_text(encoding="utf-8"))["ALERTAS_TOKEN_CAMARA"]
    args.cola.parent.mkdir(parents=True, exist_ok=True)
    print("Puente iniciado. Esperando alertas nuevas del panel local.", flush=True)
    while True:
        try:
            alta_video(args.cola, args.panel.rstrip("/"), os.environ.get("PANEL_TOKEN"), args.camara, args.ubicacion)
        except (OSError, URLError, ValueError) as error:
            print(f"Panel local temporalmente inaccesible: {type(error).__name__}", flush=True)
        entregar(args.cola, args.destino.rstrip("/"), token)
        time.sleep(3)


if __name__ == "__main__":
    main()
