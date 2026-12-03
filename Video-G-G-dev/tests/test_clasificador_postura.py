"""Paso 5: prueba de clasificación y prevención de fuga de videos."""
from pathlib import Path
import cv2
import numpy as np
import pytest
from app.modulo_imagen.descriptores import vector_hog_lbp
from app.modulo_imagen.clasificador_postura import entrenar, cargar_modelo, predecir_postura
from scripts.imagen_entrenar_postura import separar_videos


def _sinteticos():
    rng = np.random.default_rng(21)
    X, y, grupos = [], [], []
    # 40 imágenes, ocho videos, con ambas clases en cada video.
    for group in range(8):
        for j in range(5):
            clase = 'erguida' if j % 2 == 0 else 'horizontal'
            img = np.zeros((128, 64), dtype=np.uint8)
            if clase == 'erguida':
                cv2.rectangle(img, (24, 16), (39, 111), 230, -1)
            else:
                cv2.rectangle(img, (5, 50), (59, 72), 230, -1)
            ruido = rng.integers(0, 6, size=img.shape, dtype=np.uint8)
            X.append(vector_hog_lbp(cv2.add(img, ruido)))
            y.append(clase)
            grupos.append(f'video_{group}')
    return np.array(X), np.array(y), np.array(grupos)


def test_modelo_svm_con_grupos():
    X, y, grupos = _sinteticos()
    modelo, registro = entrenar(X, y, grupos)
    assert (modelo.predict(X) == y).mean() > 0.9
    assert registro['n_grupos'] == 8
    assert registro['validacion_cruzada_agrupada'] is True
    assert registro['n_particiones_cv'] == 5
    assert registro['f1_macro_cv'] is not None


def test_sin_modelo_y_caja_invalida(tmp_path):
    assert cargar_modelo(tmp_path / 'no_existe.joblib') is None
    frame = np.zeros((200, 100, 3), dtype=np.uint8)
    assert predecir_postura(frame, [0, 0, 50, 100], None) == 'no_disponible'
    class ModeloFalso:
        def predict(self, X):
            return ['erguida']
    assert predecir_postura(frame, [0, 0, 0, 0], ModeloFalso()) == 'no_evaluable'
    assert predecir_postura(frame, [0, 0, 50, 100], ModeloFalso()) == 'erguida'


def test_separacion_inmutable_y_sin_fuga(tmp_path):
    filas = []
    for v in range(10):
        for clip in range(2):
            filas.append({'video_origen': f'g1_video_{v}', 'clip_id': f'clip_{v}_{clip}'})
    ruta = tmp_path / 'clips_prueba.txt'
    train, test = separar_videos(filas, ruta, semilla=42)
    assert not train.intersection(test)
    assert len(train) == 8 and len(test) == 2
    otra_train, otro_test = separar_videos(filas, ruta, semilla=999)
    assert train == otra_train and test == otro_test


def test_menos_de_dos_videos_falla(tmp_path):
    with pytest.raises(ValueError, match='dos videos'):
        separar_videos([{'video_origen': 'video_unico'}], tmp_path / 'prueba.txt')


def test_entrenamiento_end_to_end_con_archivos_sinteticos(tmp_path):
    """Comprueba guardar modelo+JSON sin usar videos personales ni YOLO."""
    import csv
    from scripts.imagen_preparar_etiquetado import COLUMNAS
    from scripts.imagen_entrenar_postura import ejecutar_entrenamiento

    carpeta_fotos = tmp_path / 'fotogramas'
    csv_ruta = tmp_path / 'etiquetas.csv'
    with csv_ruta.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNAS)
        writer.writeheader()
        for video_i in range(3):
            video = f'g1_video_{video_i}'
            (carpeta_fotos / video).mkdir(parents=True)
            for j in range(6):
                clase = 'erguida' if j % 2 == 0 else 'horizontal'
                img = np.zeros((128, 64, 3), dtype=np.uint8)
                if clase == 'erguida':
                    cv2.rectangle(img, (23, 14), (39, 113), (240, 240, 240), -1)
                else:
                    cv2.rectangle(img, (3, 52), (60, 75), (240, 240, 240), -1)
                nombre = f'frame_{j+1:03}.jpg'
                cv2.imwrite(str(carpeta_fotos / video / nombre), img)
                writer.writerow({'clip_id': video, 'video_origen': video,
                                 'fotograma': nombre, 'segundo_s': j*.5,
                                 'tipo_fila': 'persona', 'postura': clase,
                                 'bbox': '[0,0,64,128]'})

    modelo_path = tmp_path / 'runs' / 'postura_svm.joblib'
    test_path = tmp_path / 'clips_prueba.txt'
    salida = ejecutar_entrenamiento(etiquetas=csv_ruta, fotogramas=carpeta_fotos,
          clips_prueba=test_path, escalera_prueba=None, variante='original',
          salida=modelo_path, semilla=42)
    assert modelo_path.exists() and modelo_path.with_suffix('.json').exists()
    assert len(salida['videos_prueba_reservados']) == 1
    assert len(salida['videos_entrenamiento']) == 2
    assert not (set(salida['videos_prueba_reservados']) & set(salida['videos_entrenamiento']))
    assert salida['filas_originales_entrenamiento'] == 12
    assert salida['registro_entrenamiento']['filas_validacion_cv'] == 12
    assert cargar_modelo(modelo_path) is not None
