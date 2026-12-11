"""Validación de la selección de etiquetas y split por videos para un piloto."""
import pytest
from scripts.imagen_entrenar_postura import (
    agrupar_grabaciones, seleccionar_etiquetas_validas, separar_videos_para_piloto,
)
from app.modulo_imagen.clasificador_postura import CLASES, ESQUEMAS_POSTURA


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


def test_reserva_binaria_protege_video_sin_postura_entrenable(tmp_path):
    clases = ESQUEMAS_POSTURA['agrupadas']
    filas = [{'video_origen': video, 'postura': clase}
             for video in ('entrenamiento', 'prueba') for clase in clases]
    todas = filas + [{'video_origen': 'solo_horizontal', 'postura': 'horizontal'}]
    ruta = tmp_path / 'reserva.txt'
    ruta.write_text('prueba\nsolo_horizontal\n', encoding='utf-8')

    train, test = separar_videos_para_piloto(filas, ruta, clases=clases, filas_reserva=todas)
    assert train == {'entrenamiento'}
    assert test == {'prueba', 'solo_horizontal'}

    grupos = {'entrenamiento': 'copia', 'solo_horizontal': 'copia', 'prueba': 'prueba'}
    with pytest.raises(ValueError, match='reparte copias'):
        separar_videos_para_piloto(filas, ruta, clases=clases, filas_reserva=todas, grupos_origen=grupos)


def test_copias_exactas_comparten_particion_y_rechazan_reserva_anterior(tmp_path):
    nombres = ('a', 'copia_de_a', 'b', 'c')
    filas = [{'video_origen': nombre, 'postura': clase} for nombre in nombres for clase in CLASES]
    for nombre in nombres:
        contenido = b'a' if nombre == 'copia_de_a' else nombre.encode()
        (tmp_path / f'{nombre}.mp4').write_bytes(contenido)
    grupos = agrupar_grabaciones(filas, tmp_path)
    assert grupos['a'] == grupos['copia_de_a']

    reserva = tmp_path / 'reserva.txt'
    train, prueba = separar_videos_para_piloto(filas, reserva, grupos_origen=grupos)
    assert {grupos[v] for v in train}.isdisjoint({grupos[v] for v in prueba})

    reserva.write_text('copia_de_a\n', encoding='utf-8')
    with pytest.raises(ValueError, match='reparte copias'):
        separar_videos_para_piloto(filas, reserva, grupos_origen=grupos)
