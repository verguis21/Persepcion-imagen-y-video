"""Evalúa cajas de un detector sobre imágenes y etiquetas YOLO revisadas."""

import argparse
import json
from pathlib import Path

import cv2
import torch
from ultralytics import YOLO

from imagen_preparar_etiquetado import iou


def leer_referencias(ruta, ancho, alto, clases):
    referencias = {clase: [] for clase in clases}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        clase, x, y, w, h = linea.split()
        clase = int(clase)
        x, y, w, h = map(float, (x, y, w, h))
        if clase not in referencias or not (0 <= x <= 1 and 0 <= y <= 1 and 0 < w <= 1 and 0 < h <= 1):
            raise ValueError(f"Etiqueta YOLO inválida en {ruta}: {linea}")
        referencias[clase].append([(x - w / 2) * ancho, (y - h / 2) * alto,
                                   (x + w / 2) * ancho, (y + h / 2) * alto])
    return referencias


def contar_cajas(predicciones, referencias, umbral_iou):
    pendientes = list(referencias)
    aciertos = falsos_positivos = 0
    for _, caja in sorted(predicciones, key=lambda pred: pred[0], reverse=True):
        mejor = max(pendientes, key=lambda ref: iou(ref, caja), default=None)
        if mejor is not None and iou(mejor, caja) >= umbral_iou:
            aciertos += 1
            pendientes.remove(mejor)
        else:
            falsos_positivos += 1
    return aciertos, falsos_positivos, len(pendientes)


def resumir(tp, fp, fn):
    return {
        "TP": tp, "FP": fp, "FN": fn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None,
        "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modelo", type=Path)
    parser.add_argument("imagenes", type=Path)
    parser.add_argument("etiquetas", type=Path)
    parser.add_argument("--clases", type=int, nargs="+", required=True,
                        help="IDs en el modelo para las clases YOLO 0, 1, etc. de las etiquetas")
    parser.add_argument("--conf", type=float, nargs="+", default=[0.35])
    parser.add_argument("--iou", type=float, default=0.50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    if not all(0 < val <= 1 for val in [args.iou, *args.conf]):
        parser.error("Los umbrales deben ser mayores que 0 y menores o iguales a 1")
    if len(set(args.clases)) != len(args.clases):
        parser.error("Cada clase de referencia requiere un ID de modelo distinto")
    if not args.modelo.is_file():
        parser.error(f"No se encontraron los pesos en {args.modelo}")
    imagenes = sorted(p for p in args.imagenes.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not imagenes:
        parser.error("La carpeta no contiene imágenes para evaluar")

    torch.set_num_threads(min(torch.get_num_threads(), 4))
    modelo = YOLO(str(args.modelo))
    mapa_clases = {clase: indice for indice, clase in enumerate(args.clases)}
    if any(clase not in modelo.names for clase in mapa_clases):
        parser.error("Al menos un ID de clase no existe en el modelo")

    detalle = []
    for ruta in imagenes:
        frame = cv2.imread(str(ruta))
        if frame is None:
            raise ValueError(f"No se puede leer {ruta}")
        alto, ancho = frame.shape[:2]
        referencias = leer_referencias(args.etiquetas / f"{ruta.stem}.txt", ancho, alto, range(len(mapa_clases)))
        respuesta = modelo.predict(source=frame, imgsz=args.imgsz, conf=min(args.conf),
                                   classes=args.clases, device="cpu", verbose=False)[0]
        predicciones = {clase: [] for clase in referencias}
        for caja in respuesta.boxes:
            indice = mapa_clases[int(caja.cls.item())]
            predicciones[indice].append((caja.conf.item(), caja.xyxy[0].tolist()))
        detalle.append({"imagen": ruta.name, "referencias": referencias, "predicciones": predicciones})

    resumen = {}
    for umbral in args.conf:
        por_clase = {}
        for clase, indice in mapa_clases.items():
            conteos = [contar_cajas([pred for pred in fila["predicciones"][indice] if pred[0] >= umbral],
                                   fila["referencias"][indice], args.iou) for fila in detalle]
            por_clase[modelo.names[clase]] = resumir(*(sum(valores) for valores in zip(*conteos)))
        resumen[str(umbral)] = por_clase
    informe = {"imagenes": len(imagenes), "iou": args.iou, "resumen": resumen}
    if args.salida:
        args.salida.write_text(json.dumps({**informe, "detalle": detalle}, indent=2), encoding="utf-8")
    print(json.dumps(informe, indent=2))


if __name__ == "__main__":
    main()
