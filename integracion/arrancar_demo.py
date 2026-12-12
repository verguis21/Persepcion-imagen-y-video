"""Arranca la demostración en la interfaz local y sin conexiones salientes."""
from argparse import ArgumentParser
from pathlib import Path
import os
import sys


RAIZ = Path(__file__).resolve().parent
MODELOS = (
    "models/detector/escalera_v5.pt",
    "models/detector/postura_v5.pt",
    "models/coco/yolov8s.pt",
    "models/pose/yolov8n-pose.pt",
    "models/imagen/yolo11n.pt",
    "models/imagen/yolo11n-pose.pt",
    "models/imagen/celular_fpi.pt",
    "models/imagen/postura_ampliado.joblib",
)


def solo_servidor_local(evento, datos):
    if evento in {"socket.connect", "socket.sendto", "socket.gethostbyname",
                  "socket.gethostbyname_ex"}:
        raise PermissionError("La demostración local no inicia conexiones salientes.")
    if evento == "socket.getaddrinfo" and datos[0] not in (None, "127.0.0.1", b"127.0.0.1"):
        raise PermissionError("La demostración local no consulta DNS.")
    if evento == "socket.bind" and isinstance(datos[1], tuple) and datos[1][0] != "127.0.0.1":
        raise PermissionError("La demostración solo escucha en 127.0.0.1.")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5087)
    parser.add_argument("--preparar-pesos", action="store_true",
                        help="Descarga y verifica los pesos públicos de esta demostración.")
    args = parser.parse_args()
    os.chdir(RAIZ)
    if args.preparar_pesos:
        from tools.download_models import MODELS, ensure

        resultados = [ensure(modelo, False) for modelo in MODELS if modelo["path"] in MODELOS]
        return 0 if all(resultados) else 1
    faltantes = [nombre for nombre in MODELOS if not (RAIZ / nombre).is_file()]
    if faltantes:
        parser.error("Faltan pesos:\n" + "\n".join(faltantes) +
                     "\nEjecuta arrancar_demo.py --preparar-pesos desde la carpeta del panel.")
    for nombre, valor in {
        "IMAGEIO_NO_INTERNET": "1", "YOLO_OFFLINE": "true", "YOLO_AUTOINSTALL": "false",
        "WANDB_MODE": "disabled", "YOLO_CONFIG_DIR": str(RAIZ / "outputs"),
        "IMAGEN_MODELO_POSTURA": str(RAIZ / MODELOS[-1]),
    }.items():
        os.environ[nombre] = valor
    (RAIZ / "outputs").mkdir(exist_ok=True)
    sys.addaudithook(solo_servidor_local)
    from backend.__main__ import main as iniciar_panel

    iniciar_panel(["--host", "127.0.0.1", "--port", str(args.port),
                   "--device", "cpu", "--no-audio", "--no-sr"])


if __name__ == "__main__":
    sys.exit(main())
