"""Paso 8: métricas de evaluación probadas sin cargar YOLO ni videos reales."""
import csv
from pathlib import Path

import joblib

from scripts.imagen_evaluar import ejecutar_evaluacion, resumir_evidencias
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
    assert int(res['svm']['matriz'].sum()) == 1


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
