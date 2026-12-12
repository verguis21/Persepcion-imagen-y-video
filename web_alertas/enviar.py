"""Envía una alerta del panel local o una muestra simulada a la bandeja web."""

import argparse
import base64
from datetime import datetime, timezone
from io import BytesIO
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

from PIL import Image, ImageDraw


def muestra():
    imagen = Image.new("RGB", (700, 390), "#233f46")
    dibujo = ImageDraw.Draw(imagen)
    for nivel in range(6):
        x, y = 130 + nivel * 64, 316 - nivel * 37
        dibujo.line((x, y, x + 65, y, x + 65, y - 37), fill="#a9c4c4", width=4)
    dibujo.rectangle((260, 166, 386, 266), outline="#f9bc51", width=4)
    dibujo.line((292, 230, 337, 202, 362, 238), fill="#f9bc51", width=6)
    dibujo.ellipse((274, 221, 294, 241), fill="#f9bc51")
    dibujo.text((28, 28), "FOTOGRAMA SIMULADO / ESCALERA 1", fill="white")
    salida = BytesIO()
    imagen.save(salida, "JPEG", quality=85)
    return salida.getvalue()


def descargar(url, token):
    cabecera = {"X-Panel-Token": token} if token else {}
    with urlopen(Request(url, headers=cabecera), timeout=20) as respuesta:
        contenido = respuesta.read(1_400_001)
    if len(contenido) > 1_400_000:
        raise ValueError("La respuesta del panel supera el tamaño permitido")
    return contenido


def desde_panel(panel, evento, camara, ubicacion, solo_local_token):
    listado = json.loads(descargar(panel + "/api/alerts", solo_local_token))
    alerta = next((a for a in listado["alertas"] if a.get("alert_id") == evento and a.get("source", "video") == "video"), None)
    if alerta is None:
        raise ValueError("El evento solicitado no está en las alertas de video del panel")
    ruta = alerta.get("imagen") or ""
    if not ruta.startswith("/api/alerta-imagen/"):
        raise ValueError("El evento todavía no tiene un fotograma de evidencia")
    fecha = datetime.fromisoformat(alerta["timestamp"]).astimezone(timezone.utc)
    return {
        "id": alerta["alert_id"], "camara": camara, "ubicacion": ubicacion,
        "motivo": alerta["risk_type"].replace("_", " ").capitalize(),
        "severidad": "alta" if alerta["severity"] == "ALTO" else "media",
        "origen": "video", "ocurrio": fecha.isoformat(),
    }, descargar(panel + ruta, solo_local_token)


def enviar(destino, token, datos, evidencia):
    cuerpo = json.dumps({**datos, "imagen_jpeg": base64.b64encode(evidencia).decode()}).encode()
    solicitud = Request(destino.rstrip("/") + "/api/v1/alertas", data=cuerpo,
                        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urlopen(solicitud, timeout=90) as respuesta:
        return json.load(respuesta)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", help="URL de la bandeja web")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--demo", action="store_true", help="Usa un fotograma sintético")
    grupo.add_argument("--evento", help="ID de una alerta local de video con evidencia autorizada")
    parser.add_argument("--panel", default="http://127.0.0.1:5087")
    parser.add_argument("--camara", default="Cámara 1")
    parser.add_argument("--ubicacion", default="Escalera 1")
    args = parser.parse_args()
    token = os.environ.get("ALERTAS_TOKEN_CAMARA")
    if not token:
        parser.error("Configura ALERTAS_TOKEN_CAMARA")
    destino = urlsplit(args.destino)
    if destino.scheme != "https" and (destino.scheme != "http" or destino.hostname not in {"127.0.0.1", "localhost", "::1"}):
        parser.error("Usa HTTPS para un destino remoto")
    panel = urlsplit(args.panel)
    if panel.scheme != "http" or panel.hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("La evidencia debe salir del panel local de la cámara")
    try:
        if args.demo:
            datos = {"id": f"demo-{uuid4().hex}", "camara": args.camara, "ubicacion": args.ubicacion,
                     "motivo": "Posible caída", "severidad": "alta", "origen": "prueba",
                     "ocurrio": datetime.now(timezone.utc).isoformat()}
            evidencia = muestra()
        else:
            datos, evidencia = desde_panel(args.panel.rstrip("/"), args.evento, args.camara,
                                          args.ubicacion, os.environ.get("PANEL_TOKEN"))
        print(json.dumps(enviar(args.destino, token, datos, evidencia), ensure_ascii=False))
    except (HTTPError, URLError, ValueError) as exc:
        parser.exit(1, f"No se pudo enviar la alerta: {exc}\n")


if __name__ == "__main__":
    main()
