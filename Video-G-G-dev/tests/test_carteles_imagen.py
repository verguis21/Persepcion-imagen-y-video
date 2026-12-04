import cv2
import numpy as np

from app.modulo_imagen.carteles import caja_de_cartel, localizar_cartel
from app.modulo_imagen.preprocesamiento import vistas_calidad


def test_cartel_visible_se_distingue_de_una_occlusion():
    textura = np.random.default_rng(17).integers(0, 255, (90, 37), dtype=np.uint8)
    escena = np.full((478, 848), 110, dtype=np.uint8)
    escena[143:233, 16:53] = textura
    zona = localizar_cartel(cv2.cvtColor(escena, cv2.COLOR_GRAY2BGR), textura)
    assert caja_de_cartel([0, 148, 58, 231], zona)
    assert caja_de_cartel([3, 145, 75, 354], zona)
    assert not caja_de_cartel([3, 226, 74, 368], zona)
    assert not caja_de_cartel([41, 122, 115, 336], zona)
    assert not caja_de_cartel([420, 40, 455, 130], zona)

    escena[151:228, 16:53] = 50
    assert localizar_cartel(cv2.cvtColor(escena, cv2.COLOR_GRAY2BGR), textura) is None


def test_vista_de_calidad_mantiene_original_y_ofrece_bordes():
    original = np.full((100, 180, 3), 35, dtype=np.uint8)
    original[25:75, 40:150] = 65
    copia = original.copy()
    mejorada, contornos, datos = vistas_calidad(original, modo='adaptativo')
    assert any(op.startswith('gamma') for op in datos['operaciones'])
    assert datos['despues']['luminosidad'] > datos['antes']['luminosidad']
    assert mejorada.shape == original.shape
    assert contornos.shape == original.shape[:2] and np.any(contornos)
    assert np.array_equal(original, copia)
