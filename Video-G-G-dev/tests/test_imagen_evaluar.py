"""Paso 8: métricas de evaluación probadas sin cargar YOLO ni videos reales."""
import csv
import json
from pathlib import Path

import joblib
import pytest

from scripts.imagen_evaluar import crear_informe, ejecutar_evaluacion, resumir_evidencias
from scripts.imagen_preparar_etiquetado import COLUMNAS


class ModeloDePrueba:
    """Solamente para la prueba, NUNCA un modelo entrenado real."""


def _filas():
    return [
        {'clip_id': 'g1_prueba', 'video_origen': 'g1_prueba',
         'fotograma': 'frame_001.jpg', 'segundo_s': 0.0, 'tipo_fila': 'fotograma',
         'calidad_visual': 'nitida', 'personas_reales': 1, 'celulares_reales': 1},
        {'clip_id': 'g1_prueba', 'video_origen': 'g1_prueba',
         'fotograma': 'frame_001.jpg', 'segundo_s': 0.0, 'tipo_fila': 'persona',
         'bbox': [10, 10, 40, 70], 'postura': 'erguida', 'objeto_en_mano': 'celular',
         'toca_pasamanos': 'no'},
    ]


def _evidencia():
    return {'fotogramas': [{'segundo_s': 0.0, 'calidad': {'nitidez_laplaciana': 110.0},
                            'deteccion_restaurada': None,
                            'personas': [{'bbox': [10, 10, 40, 70],
                                          'postura_clasificador': 'erguida',
                                          'postura_reglas_pose': 'sin_indicio_suficiente',
                                          'contacto_pasamanos': 'no',
                                          'objetos_en_mano': [{'clase': 'cell phone'}]}]}]}


def test_metricas_contadas_sobre_ground_truth():
    res = resumir_evidencias(_filas(), {'g1_prueba': _evidencia()}, {'g1_prueba': 100.0})
    assert res['svm']['n'] == 1
    assert res['svm']['aciertos'] == 1
    assert int(res['svm']['matriz'].sum()) == 1
    assert res['telefono']['vp'] == 1
    assert res['pasamanos']['aciertos_no'] == 1
    assert res['nitidez']['nitida'] == [110.0]


def test_no_detectada_se_considera_error():
    e = _evidencia()
    e['fotogramas'][0]['personas'] = []
    res = resumir_evidencias(_filas(), {'g1_prueba': e}, {'g1_prueba': 100.0})
    assert res['svm']['aciertos'] == 0
    assert res['conteo']['personas_sin_emparejar'] == 1
    assert res['pasamanos']['no_detectada'] == 1
    assert int(res['svm']['matriz'].sum()) == 1


def test_posturas_agrupadas_separan_horizontal_y_conservan_objetos():
    foto, de_pie = _filas()
    de_pie['postura'] = 'inclinada'
    horizontal = dict(de_pie, postura='horizontal', bbox=[40, 30, 95, 60])
    evidencia = _evidencia()
    personas = evidencia['fotogramas'][0]['personas']
    personas[0]['postura_clasificador'] = 'de_pie'
    personas.append({'bbox': horizontal['bbox'], 'postura_clasificador': 'agachada_o_sentada',
                     'postura_reglas_pose': 'postura_horizontal_posible'})
    res = resumir_evidencias([foto, de_pie, horizontal], {'g1_prueba': evidencia},
                              {'g1_prueba': 100.0}, esquema_postura='agrupadas')
    assert res['svm']['aciertos'] == res['svm']['n'] == 1
    assert res['svm']['matriz'].shape == (2, 5)
    assert res['conteo']['horizontales_revision'] == res['conteo']['horizontales_marcadas'] == 1
    assert res['telefono']['total'] == 2


def test_aparicion_de_cartel_se_mide_aparte_de_persona_real():
    foto, persona = _filas()
    cartel = dict(persona, bbox=[70, 5, 110, 55], notas='[FALSO_POSITIVO]', postura='')
    evidencia = _evidencia()
    evidencia['fotogramas'][0]['personas'].append({'bbox': cartel['bbox']})
    res = resumir_evidencias([foto, persona, cartel], {'g1_prueba': evidencia}, {'g1_prueba': 100.0})
    assert res['conteo']['falsos_positivos_hoja'] == 1
    assert res['conteo']['falsos_positivos_detectados'] == 1
    assert res['svm']['n'] == 1


def test_cobertura_distingue_conteo_cero_de_referencia_faltante(tmp_path):
    foto, persona = _filas()
    foto.update(personas_reales=None, celulares_reales=0, calidad_visual='oscura')
    persona.update(calidad_visual='nitida', toca_pasamanos='no_se_ve')
    evidencia = _evidencia()
    evidencia['fotogramas'][0]['personas'][0]['postura_clasificador'] = 'inclinada'
    res = resumir_evidencias([foto, persona], {'g1_prueba': evidencia}, {'g1_prueba': 100.0})
    texto = crear_informe(res, tmp_path, {'g1_prueba'}, doble=False).read_text(encoding='utf-8')

    assert 'según conteos manuales):** no evaluable.' in texto
    assert '| Conteo de personas | 0 de 1 fotogramas |' in texto
    assert '| Conteo de celulares | 1 de 1 fotogramas |' in texto
    assert '| erguida | 0 de 0 (no evaluable) | 0 de 1 (0.0 %) | 0.000 |' in texto
    assert '| inclinada | 0 de 1 (0.0 %) | 0 de 0 (no evaluable) | 0.000 |' in texto
    assert 'Verdaderos positivos: 1. Falsos positivos: 0. Falsos negativos: 0.' in texto
    assert '| Calidad visual | 1 de 1 fotogramas |' in texto
    assert res['nitidez']['nitida'] == []
    assert res['pasamanos']['referencia_no_se_ve'] == 1
    assert '`g1_prueba/frame_001.jpg`' in texto
    assert 'datos_propios/fotogramas' not in texto


def test_informe_prueba_separada_y_figuras(tmp_path):
    etiquetas = tmp_path / 'etiquetas.csv'
    with etiquetas.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        writer.writeheader()
        for r in _filas():
            writer.writerow({k: (str(v) if k == 'bbox' else v) for k, v in r.items()})
    # Convertir lista Python en JSON correcto (son iguales en este ejemplo).
    clips = tmp_path / 'clips'
    clips.mkdir()
    (clips / 'g1_prueba.mp4').touch()
    prueba = tmp_path / 'clips_prueba.txt'
    prueba.write_text('g1_prueba\n', encoding='utf-8')
    modelo = tmp_path / 'postura_svm.joblib'
    joblib.dump(ModeloDePrueba(), modelo)

    def falso(ruta, **kwargs):
        assert Path(ruta).stem == 'g1_prueba'
        assert kwargs['intervalo_s'] == 0.5
        return _evidencia()

    informe = ejecutar_evaluacion(etiquetas=etiquetas, clips=clips, clips_prueba=prueba,
         camara=None, modelo=modelo, intervalo=0.5, salida=tmp_path / 'evaluacion',
         copiar_informe=False, analizar_clip=falso)
    texto = informe.read_text(encoding='utf-8')
    assert 'g1_prueba' in texto and '1 de 1' in texto
    assert (informe.parent / 'matriz_svm.png').exists()
    assert (informe.parent / 'matriz_regla.png').exists()
    assert (informe.parent / 'histograma_nitidez.png').exists()

    mapa = tmp_path / 'mapa.json'
    mapa.write_text(json.dumps({'g1_prueba': 'escalera'}), encoding='utf-8')
    argumentos = dict(etiquetas=etiquetas, clips=clips, clips_prueba=prueba, camara=None,
                      modelo=modelo, intervalo=0.5, salida=tmp_path / 'evaluacion',
                      copiar_informe=False, mapa_camaras=mapa, carpeta_calibraciones=tmp_path)
    with pytest.raises(ValueError, match='Falta calibración'):
        ejecutar_evaluacion(**argumentos, analizar_clip=falso)
    calibracion = {'camara_id': 'escalera', 'ancho_ref': 100, 'alto_ref': 100,
                   'zona_escalones': [[0, 0], [5, 10], [20, 20]], 'pasamanos': [[0, 0, 5, 10]]}
    (tmp_path / 'escalera.json').write_text(json.dumps(calibracion), encoding='utf-8')

    def falso_calibrado(ruta, **kwargs):
        assert kwargs['camara_id'] == 'escalera'
        assert kwargs['calibracion'] == calibracion
        return falso(ruta, **kwargs)

    informe = ejecutar_evaluacion(**argumentos, analizar_clip=falso_calibrado)
    assert 'Exactitud en clips calibrados: 1 de 1 (100.0 %).' in informe.read_text(encoding='utf-8')
