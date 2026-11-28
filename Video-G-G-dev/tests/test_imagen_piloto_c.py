"""Validación de la selección de etiquetas y split por videos para un piloto."""
import pytest
from scripts.imagen_entrenar_postura import seleccionar_etiquetas_validas, separar_videos_para_piloto
from app.modulo_imagen.clasificador_postura import CLASES


def test_piloto_solo_toma_personas_humanas_con_clase_valida():
    filas = [
        {'tipo_fila': 'persona', 'postura': 'erguida', 'notas': '', 'video_origen': 'a'},
        {'tipo_fila': 'persona', 'postura': 'horizontal', 'notas': '[FALSO_POSITIVO]', 'video_origen': 'a'},
        {'tipo_fila': 'persona', 'postura': '', 'notas': '', 'video_origen': 'a'},
        {'tipo_fila': 'persona', 'postura': 'no_se_ve', 'notas': '', 'video_origen': 'a'},
        {'tipo_fila': 'fotograma', 'postura': 'erguida', 'notas': '', 'video_origen': 'a'},
    ]
    assert seleccionar_etiquetas_validas(filas) == filas[:1]


def test_piloto_split_agrupado_y_cuatro_posturas(tmp_path):
    filas = [{'tipo_fila':'persona', 'video_origen': f'v{i}', 'postura': c, 'notas':''}
             for i in range(10) for c in CLASES if c != 'horizontal' or i in (2, 7)]
    ruta = tmp_path / 'clips_prueba.txt'
    train, test = separar_videos_para_piloto(filas, ruta, semilla=42)
    assert train.isdisjoint(test)
    assert len(test) == 2
    assert ruta.is_file()
    assert {f['postura'] for f in filas if f['video_origen'] in train} == set(CLASES)
    assert {f['postura'] for f in filas if f['video_origen'] in test} == set(CLASES)
    assert separar_videos_para_piloto(filas, ruta, semilla=14) == (train, test)


def test_piloto_no_finge_dos_videos_para_clase_rara(tmp_path):
    filas = [{'tipo_fila':'persona', 'video_origen': f'v{i}', 'postura': c, 'notas':''}
             for i in range(5) for c in CLASES if c != 'horizontal' or i == 1]
    with pytest.raises(ValueError, match='dos videos'):
        separar_videos_para_piloto(filas, tmp_path/'split.txt')
