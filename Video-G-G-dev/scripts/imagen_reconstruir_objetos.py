"""Reconstruye las muestras YOLO del lote de objetos a partir de sus MP4 locales."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import cv2


REFERENCIAS = Path(__file__).resolve().parents[1] / "informes/entrenamiento_objetos_2026-12-10/etiquetas"
CLASES_MANOS = {"botella": 0, "celular": 1}


def leer_json(ruta):
    return json.loads(ruta.read_text(encoding="utf-8"))


def etiqueta_yolo(clase, caja, ancho, alto):
    x1, y1, x2, y2 = caja
    if not (0 <= x1 < x2 <= ancho and 0 <= y1 < y2 <= alto):
        raise ValueError(f"Caja fuera de la imagen de {ancho} × {alto}: {caja}")
    return f"{clase} {(x1 + x2) / (2 * ancho):.8f} {(y1 + y2) / (2 * alto):.8f} {(x2 - x1) / ancho:.8f} {(y2 - y1) / alto:.8f}"


def guardar(destino, particion, nombre, imagen, clase, cajas):
    imagenes = destino / "images" / particion
    etiquetas = destino / "labels" / particion
    imagenes.mkdir(parents=True, exist_ok=True)
    etiquetas.mkdir(parents=True, exist_ok=True)
    alto, ancho = imagen.shape[:2]
    contenido = "\n".join(etiqueta_yolo(clase, caja, ancho, alto) for caja in cajas)
    if not cv2.imwrite(str(imagenes / f"{nombre}.jpg"), imagen):
        raise OSError(f"No se pudo guardar la muestra {nombre}")
    (etiquetas / f"{nombre}.txt").write_text(contenido, encoding="utf-8")


def leer_fotograma(video, posicion):
    captura = cv2.VideoCapture(str(video))
    try:
        captura.set(cv2.CAP_PROP_POS_FRAMES, posicion)
        ok, imagen = captura.read()
        if not ok:
            raise ValueError(f"No se pudo leer el cuadro {posicion} de {video}")
        # El ajuste original leyó los fotogramas tras guardarlos como JPEG.
        ok, jpeg = cv2.imencode(".jpg", imagen)
        if not ok:
            raise ValueError(f"No se pudo codificar el cuadro {posicion} de {video}")
        return cv2.imdecode(jpeg, cv2.IMREAD_COLOR)
    finally:
        captura.release()


def recortar(imagen, centro, margen, cajas):
    x, y = centro
    x0, y0 = max(0, x - margen), max(0, y - margen)
    recorte = imagen[y0:y + margen, x0:x + margen]
    alto, ancho = recorte.shape[:2]
    trasladadas = [[max(0, x1 - x0), max(0, y1 - y0), min(ancho, x2 - x0), min(alto, y2 - y0)]
                   for x1, y1, x2, y2 in cajas]
    return recorte, trasladadas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("videos", type=Path, help="Carpeta local que contiene los MP4")
    parser.add_argument("salida", type=Path, help="Carpeta nueva para los conjuntos YOLO")
    parser.add_argument("--particion", choices=("train", "val", "test", "todas"), default="test")
    args = parser.parse_args()
    if not args.videos.is_dir() or args.salida.exists():
        parser.error("Indica una carpeta de videos existente y una carpeta de salida nueva")

    indice = leer_json(REFERENCIAS / "indice.json")
    mochila = leer_json(REFERENCIAS / "referencias_mochila.json")
    with (REFERENCIAS / "referencias_manos.csv").open(newline="", encoding="utf-8") as archivo:
        manos = list(csv.DictReader(archivo))
    particiones = {"train", "val", "test"} if args.particion == "todas" else {args.particion}
    mochila = {nombre: datos for nombre, datos in mochila.items() if datos["particion"] in particiones}
    manos = [fila for fila in manos if fila["particion"] in particiones]
    cuadros = set(mochila) | {fila["fotograma"] for fila in manos}
    videos = {ruta for ruta in args.videos.iterdir() if ruta.is_file() and ruta.suffix.lower() == ".mp4"}
    por_hash = {hashlib.sha256(ruta.read_bytes()).hexdigest(): ruta for ruta in sorted(videos)}
    ids = {nombre.split("_")[0] for nombre in cuadros}
    faltantes = sorted(tag for tag in ids if indice["videos"][tag]["sha256"] not in por_hash)
    if faltantes:
        parser.error(f"Faltan los MP4 con el SHA-256 registrado de: {', '.join(faltantes)}")

    imagenes = {}
    for nombre in sorted(cuadros):
        video = indice["videos"][nombre.split("_")[0]]
        imagenes[nombre] = leer_fotograma(por_hash[video["sha256"]], video["fotogramas"][nombre]["indice"])
    for nombre, datos in mochila.items():
        imagen, cajas, split = imagenes[nombre], datos["cajas"], datos["particion"]
        destino = args.salida / "dataset_mochila"
        guardar(destino, split, nombre, imagen, 0, cajas)
        if split == "train" and cajas:
            x1, y1, x2, y2 = cajas[0]
            for margen in (85, 150):
                x0, y0 = max(0, x1 - margen), max(0, y1 - margen)
                recorte = imagen[y0:y2 + margen, x0:x2 + margen]
                guardar(destino, split, f"{nombre}_recorte{margen}", recorte, 0,
                        [[x1 - x0, y1 - y0, x2 - x0, y2 - y0]])

    for fila in manos:
        nombre, lado, split = fila["fotograma"], fila["mano"], fila["particion"]
        cajas = [[int(fila[eje]) for eje in ("x1", "y1", "x2", "y2")]] if fila["clase"] else []
        centro = indice["centros_mano"][nombre][lado]
        for margen in ((48, 64, 80) if split == "train" and cajas else (48,)):
            recorte, cajas_locales = recortar(imagenes[nombre], centro, margen, cajas)
            guardar(args.salida / "dataset_manos", split, f"{nombre}_{lado}_{margen}", recorte,
                    CLASES_MANOS.get(fila["clase"]), cajas_locales)

    print(f"Reconstruidos {len(mochila)} cuadros de mochila y {len(manos)} recortes de mano en {args.salida}")


if __name__ == "__main__":
    main()
