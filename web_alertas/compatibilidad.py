"""Prepara una copia temporal de clips que el navegador no puede decodificar."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import imageio_ffmpeg


LIMITE_CLIP = 18 * 1024 * 1024
FORMATOS = {".mp4": "mov", ".mov": "mov", ".webm": "matroska"}


def normalizar_clip(datos, formato):
    with TemporaryDirectory() as carpeta:
        origen = Path(carpeta) / "entrada"
        destino = Path(carpeta) / "compatible.mp4"
        origen.write_bytes(datos)
        comando = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error",
                   "-protocol_whitelist", "file,pipe", "-threads", "1", "-max_pixels", "8388608",
                   "-f", formato, "-i", str(origen), "-map", "0:v:0", "-map_metadata", "-1",
                   "-an", "-sn", "-dn", "-t", "10.5", "-filter_threads", "1", "-vf",
                   "fps=8,scale=w='min(640,iw)':h='min(640,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
                   "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast", "-crf", "25",
                   "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destino)]
        subprocess.run(comando, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=25, check=True)
        if not 0 < destino.stat().st_size <= 4 * 1024 * 1024:
            raise ValueError("La copia compatible está vacía o supera 4 MB")
        return destino.read_bytes()
