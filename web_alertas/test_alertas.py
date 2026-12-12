import base64
from io import BytesIO
import subprocess

import imageio_ffmpeg
import pytest

from web_alertas.app import crear_app
from web_alertas.enviar import muestra


TOKEN = "token-camara-para-pruebas-000"
CLAVE = "clave-revision-para-pruebas-000"
INGESTA = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def cliente(tmp_path):
    app = crear_app({"TESTING": True, "SQLITE_PATH": tmp_path / "datos.sqlite3", "DATABASE_URL": None,
                     "SECRET_KEY": "clave-sesion-para-pruebas-000", "CLAVE_REVISION": CLAVE, "TOKEN_CAMARA": TOKEN})
    return app.test_client()


def evento():
    return {"id": "prueba-1", "camara": "Cámara 1", "ubicacion": "Escalera 1", "motivo": "Posible caída",
            "ocurrio": "2026-12-11T13:20:00-05:00", "origen": "prueba", "severidad": "alta",
            "imagen_jpeg": base64.b64encode(muestra()).decode()}


def ingresar(cliente):
    assert cliente.post("/", data={"clave": CLAVE}).status_code == 303
    with cliente.session_transaction() as sesion:
        return {"X-CSRF-Token": sesion["csrf"]}


def test_recibir_reintentar_y_ver_mismo_fotograma(cliente):
    assert cliente.get("/salud").status_code == 200
    assert cliente.get("/api/v1/alertas").status_code == 401
    assert cliente.get("/api/v1/alertas/prueba-1/imagen").status_code == 401
    dato = evento()
    assert cliente.post("/api/v1/alertas", json=dato).status_code == 401
    assert cliente.post("/api/v1/alertas", json=dato, headers=INGESTA).status_code == 201
    assert cliente.post("/api/v1/alertas", json=dato, headers=INGESTA).json["creado"] is False
    ingresar(cliente)
    alertas = cliente.get("/api/v1/alertas").json["alertas"]
    assert len(alertas) == 1 and alertas[0]["ocurrio"] == "2026-12-11T18:20:00.000+00:00"
    imagen = cliente.get("/api/v1/alertas/prueba-1/imagen")
    assert imagen.mimetype == "image/jpeg"
    assert imagen.data == base64.b64decode(dato["imagen_jpeg"])


def test_revision_autenticada_y_sin_reemplazar_una_decision(cliente):
    cliente.post("/api/v1/alertas", json=evento(), headers=INGESTA)
    headers = ingresar(cliente)
    revision = "/api/v1/alertas/prueba-1/revision"
    assert cliente.post(revision, json={"estado": "confirmada"}).status_code == 403
    assert cliente.post(revision, json={"estado": "confirmada"}, headers=headers).status_code == 200
    assert cliente.post(revision, json={"estado": "confirmada"}, headers=headers).status_code == 200
    assert cliente.post(revision, json={"estado": "descartada"}, headers=headers).status_code == 409
    assert cliente.get("/api/v1/alertas").json["alertas"][0]["estado"] == "confirmada"


def test_rechaza_evidencia_invalida_y_fecha_sin_zona(cliente):
    assert cliente.post("/api/v1/alertas", json={**evento(), "imagen_jpeg": "aGVsbG8="}, headers=INGESTA).status_code == 400
    assert cliente.post("/api/v1/alertas", json={**evento(), "ocurrio": "2026-12-11T13:20:00"}, headers=INGESTA).status_code == 400
    ingresar(cliente)
    assert cliente.get("/api/v1/alertas").json == {"alertas": []}


def test_indicio_del_navegador_requiere_sesion_y_es_idempotente(cliente):
    ruta = "/api/v1/alertas/clip"
    dato = {"huella": "a" * 64, "segundo": 2.25, "ubicacion": "Escalera 2",
            "imagen_jpeg": evento()["imagen_jpeg"]}
    assert cliente.post(ruta, json=dato).status_code == 401
    headers = ingresar(cliente)
    assert cliente.post(ruta, json=dato).status_code == 403
    primero = cliente.post(ruta, json=dato, headers=headers)
    repetido = cliente.post(ruta, json=dato, headers=headers)
    assert primero.status_code == 201 and repetido.status_code == 200
    assert primero.json["id"] == repetido.json["id"]
    [fila] = cliente.get("/api/v1/alertas").json["alertas"]
    assert fila["origen"] == "clip" and "2.25 s" in fila["motivo"]


def test_revision_completa_y_su_caso_requieren_sesion(cliente):
    archivo = "/modulos/imagen/static/caso-pasamano.json"
    assert cliente.get("/revision").status_code == 302
    assert cliente.get(archivo).status_code == 401
    ingresar(cliente)
    revision = cliente.get("/revision")
    assert revision.status_code == 200
    for etapa in (b"optica", b"mejora", b"deteccion", b"entorno", b"postura"):
        assert b'data-rev-stage="' + etapa + b'"' in revision.data
    caso = cliente.get(archivo).json
    assert len(caso["evidencia"]["fotogramas"]) == len(caso["muestras"]) == 4
    assert cliente.get("/modulos/imagen/static/otro.json").status_code == 404


def test_convierte_mp4v_a_mp4_h264_con_sesion(cliente, tmp_path):
    ruta = "/api/v1/clips/compatible"
    assert cliente.post(ruta).status_code == 401
    headers = ingresar(cliente)
    assert cliente.post(ruta).status_code == 403
    clip = tmp_path / "prueba.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-f", "lavfi", "-i",
                    "color=c=blue:s=64x64:r=8:d=1", "-c:v", "mpeg4", str(clip)], check=True, timeout=20)
    assert b"mp4v" in clip.read_bytes()
    r = cliente.post(ruta, data={"clip": (BytesIO(clip.read_bytes()), "prueba.mp4")}, headers=headers)
    assert r.status_code == 200 and r.mimetype == "video/mp4"
    assert b"avc1" in r.data and r.headers["Cache-Control"] == "no-store"
    invalido = cliente.post(ruta, data={"clip": (BytesIO(b"sin video"), "malo.mp4")}, headers=headers)
    assert invalido.status_code == 422
