"""Descriptores clásicos para clasificar la postura en el módulo Imagen.

Entrada: BGR y bbox XYXY. Salida: recorte gris (128,64) y vector
HOG(3780)+LBP_uniforme(10) = 3790 características float32.
"""
from __future__ import annotations

import math

import cv2
import numpy as np
from skimage.feature import hog, local_binary_pattern


def recorte_persona(frame: np.ndarray, bbox, tam=(64, 128)) -> np.ndarray | None:
    """Recorta [x1,y1,x2,y2] dentro de la imagen, escala a (ancho,alto).

    Retorna None para cajas degeneradas o que no intersectan el fotograma.
    """
    if frame is None or frame.size == 0 or bbox is None or len(bbox) != 4:
        return None
    if len(frame.shape) not in (2, 3):
        return None
    try:
        valores = [float(v) for v in bbox]
    except (ValueError, TypeError):
        return None
    if not all(math.isfinite(x) for x in valores):
        return None
    alto, ancho = frame.shape[:2]
    x1, y1, x2, y2 = valores
    x1 = int(max(0, min(ancho, math.floor(x1))))
    y1 = int(max(0, min(alto, math.floor(y1))))
    x2 = int(max(0, min(ancho, math.ceil(x2))))
    y2 = int(max(0, min(alto, math.ceil(y2))))
    if x2 - x1 <= 1 or y2 - y1 <= 1:
        return None
    recorte = frame[y1:y2, x1:x2]
    if recorte.ndim == 3:
        gris = cv2.cvtColor(recorte, cv2.COLOR_BGR2GRAY)
    else:
        gris = recorte
    return cv2.resize(gris, tuple(tam), interpolation=cv2.INTER_AREA).astype(np.uint8)


def vector_hog_lbp(recorte: np.ndarray) -> np.ndarray:
    """Devuelve 3790 características. HOG captura bordes; LBP, textura."""
    if recorte is None or recorte.ndim != 2 or recorte.shape != (128, 64):
        raise ValueError('Se requiere un recorte gris de forma (128, 64)')
    gris = np.asarray(recorte, dtype=np.uint8)
    vector_hog = hog(gris, orientations=9, pixels_per_cell=(8, 8),
                     cells_per_block=(2, 2), block_norm='L2-Hys',
                     feature_vector=True)
    # LBP uniforme con P=8 produce códigos 0..9; solo 10 bins.
    mapa_lbp = local_binary_pattern(gris, P=8, R=1, method='uniform')
    hist, _ = np.histogram(mapa_lbp, bins=np.arange(11))
    hist = hist.astype(np.float32)
    hist /= max(float(hist.sum()), 1.0)
    resultado = np.concatenate([vector_hog, hist]).astype(np.float32)
    if resultado.shape != (3790,) or not np.isfinite(resultado).all():
        raise ValueError(f'No se pudo generar un vector válido: {resultado.shape}')
    return resultado
