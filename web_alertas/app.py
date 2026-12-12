"""Bandeja web para recibir y revisar alertas del equipo de cámara."""

import base64
import binascii
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from hashlib import sha256
from hmac import compare_digest
from io import BytesIO
import os
from pathlib import Path
import re
import secrets
import sqlite3
from subprocess import CalledProcessError, TimeoutExpired
from threading import BoundedSemaphore

from flask import Flask, Response, abort, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from jinja2 import ChoiceLoader, FileSystemLoader, PrefixLoader
from PIL import Image, UnidentifiedImageError

from .compatibilidad import FORMATOS, LIMITE_CLIP, normalizar_clip


ESTADOS = {"pendiente", "confirmada", "descartada"}
METADATOS = "id, camara, ubicacion, motivo, severidad, ocurrio, recibido, origen, estado, revisado"
LIMITE_IMAGEN = 1_000_000
MODULO_IMAGEN = Path(__file__).resolve().parents[1] / "integracion/modulos/imagen"
CONVERSIONES = BoundedSemaphore(1)


def ahora():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def coincide(valor, esperado):
    return compare_digest(valor.encode(), esperado.encode())


def crear_app(config=None):
    app = Flask(__name__)
    app.jinja_loader = ChoiceLoader([app.jinja_loader, PrefixLoader({
        "revision_integrada": FileSystemLoader(MODULO_IMAGEN / "templates")
    })])
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("ALERTAS_SESSION_KEY"),
        CLAVE_REVISION=os.environ.get("ALERTAS_CLAVE_REVISION"),
        TOKEN_CAMARA=os.environ.get("ALERTAS_TOKEN_CAMARA"),
        DATABASE_URL=os.environ.get("DATABASE_URL"),
        SQLITE_PATH=os.environ.get("ALERTAS_SQLITE_PATH", ".alertas-local/eventos.sqlite3"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true",
        MAX_CONTENT_LENGTH=1_400_000,
    )
    app.config.update(config or {})
    for clave in ("SECRET_KEY", "CLAVE_REVISION", "TOKEN_CAMARA"):
        if len(app.config.get(clave) or "") < 24:
            raise RuntimeError(f"Configura {clave} con un secreto de al menos 24 caracteres")

    postgres = app.config["DATABASE_URL"]
    if postgres:
        import psycopg
        from psycopg.rows import dict_row
    else:
        Path(app.config["SQLITE_PATH"]).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def base():
        if postgres:
            with psycopg.connect(postgres, row_factory=dict_row, connect_timeout=5) as db:
                yield db
        else:
            with closing(sqlite3.connect(app.config["SQLITE_PATH"])) as db, db:
                db.row_factory = sqlite3.Row
                yield db

    def consultar(db, sql, valores=()):
        return db.execute(sql.replace("?", "%s") if postgres else sql, valores)

    with base() as db:
        db.execute(f"""CREATE TABLE IF NOT EXISTS alertas (
            id TEXT PRIMARY KEY, camara TEXT NOT NULL, ubicacion TEXT NOT NULL,
            motivo TEXT NOT NULL, severidad TEXT NOT NULL, ocurrio TEXT NOT NULL,
            recibido TEXT NOT NULL, origen TEXT NOT NULL, estado TEXT NOT NULL,
            revisado TEXT, imagen {'BYTEA' if postgres else 'BLOB'} NOT NULL
        )""")
        db.execute("CREATE INDEX IF NOT EXISTS alertas_recibido ON alertas (recibido DESC)")

    @app.after_request
    def proteccion(respuesta):
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["X-Frame-Options"] = "DENY"
        respuesta.headers["Referrer-Policy"] = "no-referrer"
        respuesta.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'; media-src 'self' blob:; "
            "img-src 'self' data:; script-src 'self' https://cdn.jsdelivr.net 'wasm-unsafe-eval'; "
            "worker-src 'self' blob:; connect-src 'self' https://cdn.jsdelivr.net https://storage.googleapis.com"
        )
        respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    @app.get("/salud")
    def salud():
        with base() as db:
            db.execute("SELECT 1 FROM alertas LIMIT 1").fetchone()
        return {"estado": "disponible"}

    @app.route("/", methods=["GET", "POST"])
    def inicio():
        error = None
        if request.method == "POST":
            if coincide(request.form.get("clave", ""), app.config["CLAVE_REVISION"]):
                session.clear()
                session["csrf"] = secrets.token_urlsafe(32)
                return redirect(url_for("inicio"), code=303)
            error = "La clave de revisión es incorrecta."
        return render_template("inicio.html", csrf=session.get("csrf"), error=error), 401 if error else 200

    def exigir_revision():
        if "csrf" not in session:
            abort(401)

    @app.get("/revision")
    def revision_integrada():
        return (render_template("revision_web.html", solo_muestra=True, solo_clips_web=True)
                if "csrf" in session else redirect(url_for("inicio")))

    @app.get("/modulos/imagen/static/<nombre>")
    def archivo_revision(nombre):
        exigir_revision()
        if nombre not in {"revision.css", "revision.js", "caso-pasamano.json"}:
            abort(404)
        return send_from_directory(MODULO_IMAGEN / "static", nombre)

    @app.post("/api/v1/clips/compatible")
    def clip_compatible():
        exigir_revision()
        if not coincide(request.headers.get("X-CSRF-Token", ""), session["csrf"]):
            abort(403)
        request.max_content_length = LIMITE_CLIP + 65536
        request.max_form_parts = 2
        archivo = request.files.get("clip")
        formato = FORMATOS.get(Path(archivo.filename or "").suffix.lower()) if archivo else None
        if not formato:
            return {"error": "Selecciona un MP4, MOV o WebM."}, 400
        if not CONVERSIONES.acquire(blocking=False):
            return {"error": "Hay otro clip en conversión. Reintenta en unos segundos."}, 503
        try:
            datos = archivo.read(LIMITE_CLIP + 1)
            if not 0 < len(datos) <= LIMITE_CLIP:
                return {"error": "El video debe pesar como máximo 18 MB."}, 413
            return Response(normalizar_clip(datos, formato), mimetype="video/mp4")
        except (CalledProcessError, ValueError):
            return {"error": "No se pudo convertir el video. Comprueba que el archivo se reproduzca fuera del panel."}, 422
        except (OSError, TimeoutExpired):
            return {"error": "La conversión tardó demasiado o no está disponible. Reinténtalo."}, 503
        finally:
            CONVERSIONES.release()

    @app.post("/salir")
    def salir():
        exigir_revision()
        if not coincide(request.form.get("csrf", ""), session["csrf"]):
            abort(403)
        session.clear()
        return redirect(url_for("inicio"), code=303)

    @app.get("/api/v1/alertas")
    def listar():
        exigir_revision()
        with base() as db:
            filas = db.execute(f"SELECT {METADATOS} FROM alertas ORDER BY recibido DESC, id DESC LIMIT 100").fetchall()
        return jsonify(alertas=[dict(fila) for fila in filas])

    @app.get("/api/v1/alertas/<evento>/imagen")
    def imagen(evento):
        exigir_revision()
        with base() as db:
            fila = consultar(db, "SELECT imagen FROM alertas WHERE id = ?", (evento,)).fetchone()
        if fila is None:
            abort(404)
        return Response(bytes(fila["imagen"]), mimetype="image/jpeg")

    @app.post("/api/v1/alertas/<evento>/revision")
    def revisar(evento):
        exigir_revision()
        if not coincide(request.headers.get("X-CSRF-Token", ""), session["csrf"]):
            abort(403)
        cuerpo = request.get_json(silent=True)
        estado = cuerpo.get("estado") if isinstance(cuerpo, dict) else None
        if not isinstance(estado, str) or estado not in ESTADOS - {"pendiente"}:
            return {"error": "Selecciona confirmar o descartar"}, 400
        with base() as db:
            cambio = consultar(db, "UPDATE alertas SET estado = ?, revisado = ? WHERE id = ? AND estado = 'pendiente'",
                               (estado, ahora(), evento))
            if not cambio.rowcount:
                fila = consultar(db, "SELECT estado FROM alertas WHERE id = ?", (evento,)).fetchone()
                if fila is None:
                    abort(404)
                if fila["estado"] != estado:
                    return {"error": "El evento ya fue revisado"}, 409
        return {"estado": estado}

    @app.post("/api/v1/alertas")
    def recibir():
        if not coincide(request.headers.get("Authorization", ""), "Bearer " + app.config["TOKEN_CAMARA"]):
            abort(401)
        return guardar_evento(request.get_json(silent=True))

    @app.post("/api/v1/alertas/clip")
    def recibir_clip():
        exigir_revision()
        if not coincide(request.headers.get("X-CSRF-Token", ""), session["csrf"]):
            abort(403)
        dato = request.get_json(silent=True)
        if not isinstance(dato, dict):
            return {"error": "Envía los datos del clip"}, 400
        huella, segundo, ubicacion = (dato.get(k) for k in ("huella", "segundo", "ubicacion"))
        if not isinstance(huella, str) or not re.fullmatch(r"[0-9a-f]{64}", huella):
            return {"error": "Identificador de clip inválido"}, 400
        if type(segundo) not in (int, float) or not 0 <= segundo <= 10.5 or not isinstance(ubicacion, str):
            return {"error": "Segundo o ubicación del clip inválidos"}, 400
        id_clip = sha256(f"{huella}/{ubicacion.strip()}".encode()).hexdigest()
        return guardar_evento({"id": "clip-web-" + id_clip, "camara": "Archivo analizado en navegador",
                               "ubicacion": ubicacion, "motivo": f"Indicio de postura horizontal · {segundo:.2f} s",
                               "severidad": "media", "ocurrio": ahora(), "origen": "clip",
                               "imagen_jpeg": dato.get("imagen_jpeg")})

    def guardar_evento(cuerpo):
        try:
            evento, evidencia = validar_evento(cuerpo)
        except ValueError as error:
            return {"error": str(error)}, 400
        columnas = "id, camara, ubicacion, motivo, severidad, ocurrio, origen, recibido, estado, imagen"
        with base() as db:
            insercion = consultar(db, f"INSERT INTO alertas ({columnas}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
                                      "ON CONFLICT (id) DO NOTHING", (*evento, ahora(), "pendiente", evidencia))
            creado = bool(insercion.rowcount)
        return {"id": evento[0], "creado": creado}, 201 if creado else 200

    return app


def validar_evento(cuerpo):
    campos = {"id": 100, "camara": 100, "ubicacion": 160, "motivo": 160,
              "severidad": 10, "ocurrio": 40, "origen": 10}
    if not isinstance(cuerpo, dict):
        raise ValueError("Envía un objeto JSON")
    valores = {}
    for clave, limite in campos.items():
        valor = cuerpo.get(clave)
        if not isinstance(valor, str) or not 0 < len(valor.strip()) <= limite or "\x00" in valor:
            raise ValueError(f"Campo inválido: {clave}")
        valores[clave] = valor.strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", valores["id"]):
        raise ValueError("Identificador inválido")
    if valores["origen"] not in {"video", "prueba", "clip"} or valores["severidad"] not in {"alta", "media"}:
        raise ValueError("Origen o severidad inválidos")
    try:
        fecha = datetime.fromisoformat(valores["ocurrio"])
        if fecha.tzinfo is None:
            raise ValueError
        valores["ocurrio"] = fecha.astimezone(timezone.utc).isoformat(timespec="milliseconds")
    except (ValueError, OverflowError) as error:
        raise ValueError("La fecha debe incluir la zona horaria") from error
    try:
        evidencia = base64.b64decode(cuerpo.get("imagen_jpeg", ""), validate=True)
        if not evidencia or len(evidencia) > LIMITE_IMAGEN:
            raise ValueError
        with Image.open(BytesIO(evidencia), formats=["JPEG"]) as imagen:
            if imagen.width * imagen.height > 4_000_000:
                raise ValueError
            imagen.load()
    except (ValueError, TypeError, binascii.Error, UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("Se requiere una imagen JPEG de hasta 1 MB y 4 megapíxeles") from error
    return tuple(valores.values()), evidencia
