"""Validación del etiquetador local, sin navegador y sin YOLO."""
import csv
from pathlib import Path

import cv2
import numpy as np
import pytest

from scripts.imagen_preparar_etiquetado import COLUMNAS
from scripts.imagen_etiquetar_web import (leer_csv_crudo, aplicar_etiquetas, persistir,
                                          siguiente_pendiente, cargar_imagen)


def _filas():
    return [dict.fromkeys(COLUMNAS, '') | dict(tipo_fila='fotograma', clip_id='p1',
              video_origen='v1', fotograma='frame_001.jpg', segundo_s='0.0'),
            dict.fromkeys(COLUMNAS, '') | dict(tipo_fila='persona', clip_id='p1',
              video_origen='v1', fotograma='frame_001.jpg', segundo_s='0.0',
              bbox='[1,1,20,20]', detection_id='0')]


def test_guardado_humano_preserva_bbox_y_hace_respaldo(tmp_path):
    archivo = tmp_path / 'etiquetas.csv'
    with archivo.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS)
        w.writeheader();w.writerows(_filas())
    filas = leer_csv_crudo(archivo)
    filas[0] = aplicar_etiquetas(filas[0], {'personas_reales':'1','celulares_reales':'0',
                                              'calidad_visual':'nitida'})
    filas[1] = aplicar_etiquetas(filas[1], {'postura':'inclinada','objeto_en_mano':'celular',
                                             'toca_pasamanos':'no','calidad_visual':'borrosa',
                                             'bbox':'[500,500,600,600]'})
    assert filas[1]['bbox'] == '[1,1,20,20]'
    persistir(archivo, filas)
    assert (tmp_path / 'etiquetas_antes_etiquetado.csv').exists()
    assert leer_csv_crudo(archivo)[1]['postura'] == 'inclinada'
    assert siguiente_pendiente(leer_csv_crudo(archivo), 0) == 1


def test_valores_prohibidos_y_rutas_no_seguras(tmp_path):
    filas = _filas()
    with pytest.raises(ValueError):
        aplicar_etiquetas(filas[1], {'postura':'caida_confirmada'})
    with pytest.raises(ValueError):
        aplicar_etiquetas(filas[0], {'personas_reales':'-1'})
    assert cargar_imagen(filas[0] | {'clip_id':'../etc'}, tmp_path) is None
    foto = tmp_path / 'p1' / 'frame_001.jpg'
    foto.parent.mkdir()
    assert cv2.imwrite(str(foto), np.zeros((40,40,3), np.uint8))
    assert cargar_imagen(filas[1], tmp_path).startswith(b'\xff\xd8')
