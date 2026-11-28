"""Pruebas del paso 2, independientes de modelos y de internet."""
import csv
from pathlib import Path

import cv2
import numpy as np
import pytest

from scripts.imagen_preparar_etiquetado import (
    COLUMNAS, emparejar_por_iou, iou, leer_etiquetas, preparar_etiquetado,
)


def _video(ruta: Path, *, frames=55, fps=5):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(ruta), cv2.VideoWriter_fourcc(*'mp4v'), fps, (64, 80))
    assert writer.isOpened()
    for i in range(frames):
        imagen = np.zeros((80, 64, 3), np.uint8)
        cv2.rectangle(imagen, (10, 10), (32, 65), (100 + i % 100,) * 3, -1)
        writer.write(imagen)
    writer.release()


def _analizar_falso(frame, *, modo='adaptativo'):
    return {
        'personas': [{'detection_id': 0, 'bbox': [10, 10, 34, 66]}],
        'poses_sin_asociar': [{'bbox': [35, 10, 55, 70]}],
    }, frame


def test_iou_y_emparejamiento():
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0
    assert iou([0, 0, 0, 10], [0, 0, 10, 10]) == 0
    filas = [{'tipo_fila': 'fotograma', 'bbox': [0, 0, 10, 10]},
             {'tipo_fila': 'persona', 'bbox': [0, 0, 10, 10], 'postura': 'erguida'}]
    assert emparejar_por_iou([0, 0, 10, 10], filas)['postura'] == 'erguida'
    assert emparejar_por_iou([20, 20, 30, 30], filas) is None


def test_lectura_numericos_vacios(tmp_path):
    ruta = tmp_path / 'etiquetas.csv'
    with ruta.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        writer.writeheader()
        writer.writerow(dict(clip_id='clip', video_origen='video', fotograma='frame_001.jpg',
                             segundo_s='0.5', tipo_fila='persona', bbox='[1,2,3,4]'))
    fila = leer_etiquetas(ruta)[0]
    assert fila['segundo_s'] == 0.5
    assert fila['bbox'] == [1.0, 2.0, 3.0, 4.0]
    assert fila['detection_id'] is None
    assert fila['personas_reales'] is None
    assert fila['celulares_reales'] is None


def test_corte_plantilla_y_proteccion_etiquetas(tmp_path):
    videos = tmp_path / 'videos'
    salida = tmp_path / 'datos_propios'
    _video(videos / 'g2_1117_a1_celular_01.mp4', frames=55, fps=5)  # 11 s -> 10 s + 1 s descartado
    resumen = preparar_etiquetado(videos, salida, fps=2, analizar=_analizar_falso)
    assert resumen['videos_originales'] == 1
    assert resumen['clips'] == 1
    assert resumen['fotogramas'] == 20
    assert resumen['filas_persona'] == 40
    assert (salida / 'clips' / 'g2_1117_a1_celular_01_s01.mp4').exists()
    filas = leer_etiquetas(salida / 'etiquetas.csv')
    assert len(filas) == 60
    assert set(f['video_origen'] for f in filas) == {'g2_1117_a1_celular_01'}
    for f in filas:
        assert f['postura'] == ''
        assert f['objeto_en_mano'] == ''
    foto = filas[0]
    assert foto['tipo_fila'] == 'fotograma'
    assert foto['detection_id'] is None
    assert filas[1]['tipo_fila'] == 'persona' and filas[1]['detection_id'] == 0
    assert filas[2]['tipo_fila'] == 'persona' and filas[2]['origen'] == 'solo_pose'
    with pytest.raises(FileExistsError):
        preparar_etiquetado(videos, salida, fps=2, analizar=_analizar_falso)
    assert len(leer_etiquetas(salida / 'etiquetas.csv')) == 60


def test_video_corto_no_se_segmenta(tmp_path):
    videos, destino = tmp_path / 'videos', tmp_path / 'datos'
    _video(videos / 'g1_1117_a1_normal_01.mp4', frames=20)
    info = preparar_etiquetado(videos, destino, fps=2, analizar=lambda img, **kw: ({}, img))
    assert info['clips'] == 1
    assert (destino / 'clips' / 'g1_1117_a1_normal_01.mp4').exists()
    assert info['filas_persona'] == 0
    assert len(leer_etiquetas(destino / 'etiquetas.csv')) == 8
