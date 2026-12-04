"""Arma una copia local del panel de Video y aplica la integración de Imagen."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile


BASE = "cc7cffaabd4995a09e7fd3ea2109375eca9e366d"
ORIGEN = "https://github.com/AndyHHR1/Video-G-G.git"
RAIZ = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", type=Path, default=RAIZ / ".demo_local" / "Video-G-G-modelo-v5")
    args = parser.parse_args()
    destino = args.destino.resolve()
    if destino.exists():
        parser.error("La carpeta de destino ya existe. Usa esa instalación o elige otra con --destino.")
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destino.parent) as tmp:
        panel = Path(tmp) / "panel"
        subprocess.run(["git", "init", "-q", str(panel)], check=True)
        subprocess.run(["git", "-C", str(panel), "fetch", "--depth=1", ORIGEN, BASE], check=True)
        subprocess.run(["git", "-C", str(panel), "checkout", "--detach", "-q", BASE], check=True)
        shutil.copytree(RAIZ / "integracion", panel, dirs_exist_ok=True)
        panel.rename(destino)
    print(f"Panel preparado en {destino}")


if __name__ == "__main__":
    main()
