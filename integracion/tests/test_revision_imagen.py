"""Regresiones del puente v5 (sin descargar pesos)."""
import json
from pathlib import Path
import pytest

from modulos.imagen.clips import contexto_disparo, intervalo_revision
from modulos.imagen.modulo_imagen.analizador_clip import tiempos_muestreo
from modulos.imagen.modulo_imagen.evidencia import concordancia_posturas, validar_evidencia


def test_caja_en_pixeles_del_mismo_fotograma():
    ref = contexto_disparo({"frame_id": "41", "size": [640, 360],
        "detections": [{"class_name": "persona", "bbox": [.25,.25,.75,.75], "track_id": 9},
                       {"class_name": "sin_caja"}]})
    assert ref["frame_id"] == "41"
    assert ref["cajas"] == [{"clase": "persona", "bbox_xyxy_px": [160,90,480,270], "track_id": 9}]


def test_sin_identificador_no_se_puede_enlazar():
    with pytest.raises(ValueError):
        contexto_disparo({"frame_id": None, "size": [640,360], "detections": []})


def test_revision_detallada_muestrea_cada_dos_decimas():
    intervalo = intervalo_revision('0.2')
    assert tiempos_muestreo(1.01, intervalo) == [0, 0.2, 0.4, 0.6, 0.8, 1.0]
    assert intervalo_revision('1') == 1
    with pytest.raises(ValueError, match='intervalo'):
        intervalo_revision('0.01')


def test_caso_compartido_conserva_instantes_y_contrato():
    root = Path(__file__).resolve().parents[1]
    caso = json.loads((root / "modulos/imagen/static/caso-pasamano.json").read_text(encoding="utf8"))
    evidencia = caso["evidencia"]
    validar_evidencia(evidencia)
    assert evidencia["clip"]["clip_id"] == caso["enlace_video"]["clip_id"]
    assert [f["segundo_s"] for f in evidencia["fotogramas"]] == [0,1,2,3]
    assert len(caso["muestras"]) == len(evidencia["fotogramas"])
    assert all(set(m["variantes"]) == {"original","gamma","clahe","adaptativo"} for m in caso["muestras"])



@pytest.mark.parametrize('indicio,clase,esperado', [
    ('postura_horizontal_posible', 'agachada_o_sentada', False),
    ('inclinacion_para_revision', 'horizontal', False),
    ('postura_horizontal_posible', 'horizontal', True),
    ('sin_indicio_suficiente', 'erguida', None),
    ('no_evaluable', 'horizontal', None),
    ('postura_horizontal_posible', 'no_disponible', None),
])
def test_concordancia_requiere_dos_posturas_evaluables(indicio, clase, esperado):
    assert concordancia_posturas(indicio, clase) is esperado


def test_caja_ancha_no_sustituye_los_puntos_del_torso():
    from modulos.imagen.modulo_imagen.analisis_tiempo_real import _evaluar_postura

    caja = [0, 0, 100, 50]
    assert _evaluar_postura({'bbox': caja}) == 'no_evaluable'
    assert _evaluar_postura({'bbox': caja, 'inclinacion_torso': 40}) == 'inclinacion_para_revision'
    assert _evaluar_postura({'bbox': caja, 'inclinacion_torso': 55}) == 'postura_horizontal_posible'


@pytest.mark.parametrize('xy,segmentos,esperado', [
    ([25, 39, .9], [[10, 40, 60, 40]], 'si'),
    ([25, 55, .9], [[10, 40, 60, 40]], 'no'),
    ([25, 39, .49], [[10, 40, 60, 40]], 'no_evaluable'),
    ([25, 39, .9], [], 'no_evaluable'),
    ([25, 39, .9], [[25, 39, 25, 39]], 'no_evaluable'),
])
def test_pasamanos_mide_proximidad_con_referencia_y_muneca(xy, segmentos, esperado):
    from modulos.imagen.modulo_imagen.relaciones import contacto_pasamanos

    puntos = [[0, 0, 0] for _ in range(17)]
    puntos[9] = xy
    persona = {'bbox': [10, 20, 65, 85], 'pose': {'puntos_corporales': puntos}}
    assert contacto_pasamanos(persona, segmentos) == esperado


def test_pasamanos_escala_recorta_y_descarta_referencias_fuera_del_fotograma():
    import numpy as np
    from modulos.imagen.modulo_imagen.escena import bloque_escena

    frame = np.zeros((100, 200, 3), dtype=np.uint8)
    cal = {'ancho_ref': 400, 'alto_ref': 200,
           'pasamanos': [[-20, 20, 400, 20], [20, 220, 370, 220], [30, 61, 30, 61]]}
    escena = bloque_escena(frame, cal)
    assert escena['pasamanos'] == {
        'visible': True, 'segmento': [0, 10, 199, 10], 'segmentos': [[0, 10, 199, 10]],
    }
    assert escena['lineas_escalon_detectadas'] is None
    cal['pasamanos'] = [[20, 220, 370, 220]]
    assert not bloque_escena(frame, cal)['pasamanos']['visible']


def test_mochila_sobre_torso_no_se_atribuye_a_la_muneca():
    from modulos.imagen.modulo_imagen.evidencia import construir_fotograma

    puntos = [[0, 0, 0] for _ in range(17)]
    for indice, punto in {5: [35, 30], 6: [65, 30], 11: [40, 65], 12: [60, 65],
                          9: [35, 45], 10: [80, 85]}.items():
        puntos[indice] = [*punto, .9]
    datos = {'personas': [{'detection_id': 0, 'bbox': [20, 10, 85, 110],
                           'pose': {'puntos_corporales': puntos},
                           'estado_postural': 'sin_indicio_suficiente'}],
             'otros_objetos': [{'clase': 'backpack', 'bbox': [27, 33, 60, 64]},
                               {'clase': 'backpack', 'bbox': [74, 79, 90, 97]},
                               {'clase': 'bottle', 'bbox': [170, 140, 180, 155]}]}
    foto = construir_fotograma(datos)
    assert [o['relacion_persona'] for o in foto['objetos']] == [
        'junto_al_torso', 'cerca_de_muneca', 'no_evaluable',
    ]
    assert foto['objetos'][0]['id_persona_asociada'] is None
    assert foto['objetos'][1]['id_persona_asociada'] == 1
    assert [x['id_objeto'] for x in foto['personas'][0]['objetos_en_mano']] == [2]
