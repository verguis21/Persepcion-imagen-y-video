"""Paso 5: pruebas de recorte y HOG/LBP, sin YOLO."""
import numpy as np
from app.modulo_imagen.descriptores import recorte_persona, vector_hog_lbp


def test_recorte_gris_y_tamano():
    frame = np.zeros((200, 100, 3), dtype=np.uint8)
    recorte = recorte_persona(frame, [10, 10, 90, 190])
    assert recorte.shape == (128, 64)
    assert recorte.dtype == np.uint8


def test_vector_3790_float_finito():
    recorte = np.zeros((128, 64), dtype=np.uint8)
    recorte[10:100, 15:40] = 255
    vector = vector_hog_lbp(recorte)
    assert vector.shape == (3790,)
    assert vector.dtype == np.float32
    assert np.isfinite(vector).all()


def test_caja_degenerada_y_fuera():
    frame = np.zeros((200, 100, 3), dtype=np.uint8)
    assert recorte_persona(frame, [20, 20, 20, 140]) is None
    assert recorte_persona(frame, [120, 20, 140, 140]) is None
    assert recorte_persona(frame, [-100, -100, -50, -50]) is None


def test_caja_parcial_se_recorta():
    frame = np.zeros((200, 100, 3), dtype=np.uint8)
    assert recorte_persona(frame, [-10, 0, 40, 100]).shape == (128, 64)
