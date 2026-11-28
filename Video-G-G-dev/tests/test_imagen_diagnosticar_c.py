"""Pruebas sin YOLO de inventario y chequeo de etiquetas humanas."""
import cv2
import numpy as np

from scripts.imagen_diagnosticar_c import inventariar_videos, auditar_etiquetas, informe


def test_inventario_video_y_diagnostico_sin_etiquetas(tmp_path):
    videos = tmp_path / 'videos'; videos.mkdir()
    w = cv2.VideoWriter(str(videos / 'prueba.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), 5, (32,32))
    assert w.isOpened()
    for _ in range(10): w.write(np.zeros((32,32,3), np.uint8))
    w.release()
    inventario = inventariar_videos(videos)
    assert len(inventario) == 1
    assert abs(inventario[0]['duracion_s'] - 2.0) < 0.05
    assert 'todavía no existe' in informe(inventario, None)


def test_diagnostico_cuenta_clases_y_pendientes(tmp_path):
    dirfoto = tmp_path / 'fotogramas' / 'clip'; dirfoto.mkdir(parents=True)
    (dirfoto / 'frame_001.jpg').write_bytes(b'archivo de prueba')
    filas = [{'tipo_fila':'fotograma','video_origen':'v1','clip_id':'clip',
              'fotograma':'frame_001.jpg','personas_reales':None,'celulares_reales':None},
             {'tipo_fila':'persona','video_origen':'v1','clip_id':'clip',
              'fotograma':'frame_001.jpg','bbox':[1,1,5,5],
              'postura':'erguida','objeto_en_mano':'ninguno',
              'toca_pasamanos':'no','calidad_visual':'nitida'}]
    res = auditar_etiquetas(filas, tmp_path / 'fotogramas')
    assert res['filas_persona'] == 1
    assert res['posturas']['erguida'] == 1
    assert res['fotogramas_con_conteos_pendientes'] == 1
    assert res['apto_para_entrenar'] is False
