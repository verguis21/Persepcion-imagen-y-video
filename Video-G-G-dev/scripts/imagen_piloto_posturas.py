"""Compara dos SVM de postura usando la reserva por grabación del lote 08."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import cv2
import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from threadpoolctl import threadpool_limits

from app.modulo_imagen.clasificador_postura import CLASES, crear_pipeline
from scripts.imagen_entrenar_postura import construir_muestras, seleccionar_etiquetas_validas
from scripts.imagen_preparar_etiquetado import leer_etiquetas
from app.modulo_imagen.descriptores import recorte_persona, vector_hog_lbp


def grupos_inventario(*lotes):
    grupos = {}
    for lote in lotes:
        with (lote / 'particion.csv').open(encoding='utf-8-sig', newline='') as archivo:
            for fila in csv.DictReader(archivo):
                grupos[Path(fila['archivo']).stem] = fila['sha256']
    return grupos


def muestras_entrenamiento(archivos, grupos, reservados):
    bloques = []
    conteo = Counter()
    for archivo, fotogramas in archivos:
        filas = seleccionar_etiquetas_validas(leer_etiquetas(archivo))
        disponibles = [
            fila for fila in filas
            if grupos.get(fila['video_origen'], fila['video_origen']) not in reservados
        ]
        seleccionadas = []
        rng = np.random.default_rng(42)
        for clase in CLASES:
            candidatas = [f for f in disponibles if f['postura'] == clase]
            orden = rng.permutation(len(candidatas))[:110]
            seleccionadas.extend(candidatas[i] for i in orden)
        X, y, videos, _ = construir_muestras(
            seleccionadas, fotogramas, variante='original', clips_prueba=set()
        )
        conteo.update(y[::4])
        bloques.append((X, y, videos))
    return np.concatenate([b[0] for b in bloques]), np.concatenate([b[1] for b in bloques]), dict(conteo)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--datos', required=True, type=Path)
    parser.add_argument('--salida', required=True, type=Path)
    args = parser.parse_args()
    raiz = args.datos
    lote04, lote08 = raiz / 'lote_2026-12-04', raiz / 'lote_2026-12-08'
    grupos = grupos_inventario(lote04, lote08)
    prueba = seleccionar_etiquetas_validas(leer_etiquetas(lote08 / 'etiquetas_prueba.csv'))
    reserva = {grupos[f['video_origen']] for f in prueba}
    X_prueba, y_prueba = [], []
    for fila in prueba:
        ruta = lote08 / 'fotogramas' / fila['clip_id'] / fila['fotograma']
        imagen = cv2.imread(str(ruta))
        recorte = recorte_persona(imagen, fila['bbox'])
        if recorte is None:
            raise ValueError(f'Recorte inválido en la prueba: {ruta}')
        X_prueba.append(vector_hog_lbp(recorte))
        y_prueba.append(fila['postura'])

    datos_previos = (raiz / 'etiquetas_revision_ampliada.csv', raiz / 'fotogramas')
    desarrollo = [
        (lote04 / 'etiquetas_entrenamiento.csv', lote04 / 'fotogramas'),
        (lote08 / 'etiquetas_desarrollo_reducidas.csv', lote08 / 'fotogramas'),
    ]
    args.salida.mkdir(parents=True, exist_ok=True)
    resultados = {'videos_prueba': len(reserva), 'clases': CLASES, 'modelos': {}}
    with threadpool_limits(limits=3):
        for nombre, archivos in [('base', [datos_previos]), ('ampliado', [datos_previos, *desarrollo])]:
            X, y, conteos = muestras_entrenamiento(archivos, grupos, reserva)
            modelo = crear_pipeline().fit(X, y)
            predicciones = modelo.predict(np.asarray(X_prueba))
            resultados['modelos'][nombre] = {
                'entrenamiento_original': conteos,
                'exactitud': accuracy_score(y_prueba, predicciones),
                'metricas': classification_report(y_prueba, predicciones, labels=CLASES,
                                                  output_dict=True, zero_division=0),
                'matriz': confusion_matrix(y_prueba, predicciones, labels=CLASES).tolist(),
            }
            joblib.dump(modelo, args.salida / f'postura_{nombre}.joblib', compress=3)
            print(nombre, resultados['modelos'][nombre], flush=True)
    resultados['nota'] = ('Evaluación por recorte anotado, no mide si YOLO encontró a la persona. '
                           'La reserva no intervino en el ajuste. El lote 08 incluye escenas afines.')
    (args.salida / 'metricas.json').write_text(
        json.dumps(resultados, ensure_ascii=False, indent=2), encoding='utf-8'
    )


if __name__ == '__main__':
    main()
