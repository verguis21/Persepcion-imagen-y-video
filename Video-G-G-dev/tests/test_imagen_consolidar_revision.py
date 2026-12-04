"""Pruebas del cruce de la revisión con las filas originales."""
import pytest

from scripts.imagen_consolidar_revision import acuerdo_postura, consolidar, resolver_posturas
from scripts.imagen_preparar_etiquetado import COLUMNAS


def _persona(n):
    return dict.fromkeys(COLUMNAS, '') | {
        'tipo_fila': 'persona', 'video_origen': 'g1', 'clip_id': 'clip',
        'fotograma': f'{n}.jpg', 'segundo_s': str(n), 'bbox': '[0,0,10,20]',
        'postura': 'erguida', 'objeto_en_mano': 'ninguno',
    }


def test_consolidacion_conserva_postura_y_celdas_pendientes():
    base = _persona(1)
    rev = dict(base, postura='horizontal', objeto_en_mano='', toca_pasamanos='no')
    assert consolidar([base], [rev]) == [dict(base, toca_pasamanos='no')]
    assert base['toca_pasamanos'] == ''
    with pytest.raises(ValueError, match='metadatos editados'):
        consolidar([base], [dict(rev, bbox='[0,0,12,20]')])


def test_consenso_conserva_base_y_rechaza_decisiones_pendientes_o_de_prueba():
    base = _persona(1)
    revision = dict(base, notas='[FALSO_POSITIVO]', postura='', objeto_en_mano='celular')
    esperado = dict(base, notas='[FALSO_POSITIVO]', postura='')
    assert resolver_posturas([base], [revision], {'prueba'}) == [esperado]
    assert base['postura'] == 'erguida'
    with pytest.raises(ValueError, match='entrenamiento'):
        resolver_posturas([base], [revision], {'g1'})
    with pytest.raises(ValueError, match='decisión válida'):
        resolver_posturas([base], [dict(revision, notas='')], {'prueba'})


def test_auditoria_exige_respuestas_independientes_y_suficientes():
    base = [_persona(i) for i in range(40)]
    vacia = [dict(r, postura='') for r in base]
    assert acuerdo_postura(base, vacia)['acuerdo'] is None
    respuestas = base[:32] + [dict(r, postura='no_se_ve') for r in base[32:]]
    assert acuerdo_postura(base, respuestas)['cumple_plan']
    respuestas[-1]['postura'] = ''
    assert not acuerdo_postura(base, respuestas)['cumple_plan']
    respuestas[-1]['notas'] = '[FALSO_POSITIVO]'
    resultado = acuerdo_postura(base, respuestas)
    assert resultado['respondidas'] == 40
    assert resultado['coincidencias'] == 32
    assert resultado['cumple_plan']
