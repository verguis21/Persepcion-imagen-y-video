"""Paso 5 / integrante C: entrenar SVM con etiquetas MANUALES y split por video.

Ejemplo:
  python -m scripts.imagen_entrenar_postura --etiquetas datos_propios/etiquetas.csv

No usa YOLO en el entrenamiento; solo las cajas ya registradas en el CSV.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import cv2
import joblib
import numpy as np

from app.modulo_imagen.clasificador_postura import CLASES, entrenar
from app.modulo_imagen.descriptores import recorte_persona, vector_hog_lbp
from scripts.imagen_preparar_etiquetado import leer_etiquetas


def separar_videos(filas: list[dict], archivo: Path, *, escalera_prueba: str | None = None,
                   semilla: int = 42) -> tuple[set[str], set[str]]:
    """La unidad de división es video_origen, nunca clips ni fotogramas."""
    videos = sorted({f['video_origen'] for f in filas if f.get('video_origen')})
    if len(videos) < 2:
        raise ValueError('Se necesitan al menos dos videos originales para separar train/test')
    archivo = Path(archivo)
    if archivo.exists():
        prueba = {s.strip() for s in archivo.read_text(encoding='utf-8-sig').splitlines()
                  if s.strip() and not s.lstrip().startswith('#')}
        desconocidos = prueba.difference(videos)
        if desconocidos:
            raise ValueError(f'clips_prueba.txt contiene videos no presentes en etiquetas: {sorted(desconocidos)}')
    elif escalera_prueba:
        prueba = {s for s in videos if s.startswith(escalera_prueba + '_') or s == escalera_prueba}
        if not prueba:
            raise ValueError(f'No hay videos de escalera: {escalera_prueba}')
    else:
        rng = np.random.default_rng(semilla)
        # ceil(20%) evita quedarnos con un número demasiado pequeño de prueba.
        n = max(1, math.ceil(len(videos) * 0.20))
        prueba = set(rng.choice(videos, size=n, replace=False).tolist())
    entrenamiento = set(videos) - prueba
    if not prueba or not entrenamiento:
        raise ValueError('La división debe tener videos independientes en train y test')
    if not archivo.exists():
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text('\n'.join(sorted(prueba)) + '\n', encoding='utf-8')
    return entrenamiento, prueba


def _variante_frame(frame: np.ndarray, variante: str) -> np.ndarray:
    if variante == 'original':
        return frame
    if variante != 'restaurada':
        raise ValueError(f'Variante desconocida: {variante}')
    # Importar dentro para que --help no cargue modelos u otros módulos.
    from app.modulo_imagen.preprocesamiento import mejorar_imagen
    from app.modulo_imagen.nitidez import bloque_calidad
    from app.modulo_imagen.restauracion import restaurar
    mejorada, _ = mejorar_imagen(frame)
    resultado, _ = restaurar(mejorada, bloque_calidad(frame))
    return resultado


def construir_muestras(filas, fotogramas: Path, *, variante: str, clips_prueba: set[str]):
    """Genera X,y,grupos SOLO de train. Augmentaciones heredan el grupo original."""
    X, y, grupos = [], [], []
    conteo = Counter()
    cache_imagenes = {}
    for fila in filas:
        if fila.get('tipo_fila') != 'persona':
            continue
        if '[FALSO_POSITIVO]' in (fila.get('notas') or ''):
            conteo['falsos_positivos_excluidos'] += 1
            continue
        clase = (fila.get('postura') or '').strip()
        if clase == 'no_se_ve':
            conteo['no_se_ve_excluida'] += 1
            continue
        if clase not in CLASES:
            conteo['sin_etiqueta_valida'] += 1
            continue
        origen = fila['video_origen']
        if origen in clips_prueba:
            conteo['filas_prueba_reservadas'] += 1
            continue
        ruta = Path(fotogramas) / fila['clip_id'] / fila['fotograma']
        if ruta not in cache_imagenes:
            img = cv2.imread(str(ruta))
            if img is None:
                raise FileNotFoundError(f'Falta el fotograma para entrenar: {ruta}')
            cache_imagenes[ruta] = _variante_frame(img, variante)
        recorte = recorte_persona(cache_imagenes[ruta], fila['bbox'])
        if recorte is None:
            conteo['bbox_no_evaluable'] += 1
            continue
        # Las tres transformaciones afectan SOLO entrenamiento, sin multiplicar
        # la cantidad de grupos (siguen siendo copias del mismo video original).
        versiones = [
            recorte,
            cv2.flip(recorte, 1),
            cv2.convertScaleAbs(recorte, alpha=1.15, beta=0),
            cv2.convertScaleAbs(recorte, alpha=0.85, beta=0),
        ]
        for imagen in versiones:
            X.append(vector_hog_lbp(imagen))
            y.append(clase)
            grupos.append(origen)
        conteo['filas_originales_train'] += 1
    if not X:
        raise ValueError('No hay recortes entrenables. Etiqueta primero las posturas de las filas persona.')
    return (np.asarray(X, dtype=np.float32), np.asarray(y),
            np.asarray(grupos), dict(conteo))


def ejecutar_entrenamiento(*, etiquetas: Path, fotogramas: Path, clips_prueba: Path,
                           escalera_prueba: str | None, variante: str, salida: Path,
                           semilla: int = 42) -> dict:
    filas = leer_etiquetas(etiquetas)
    if not filas:
        raise ValueError('etiquetas.csv está vacío; necesita datos reales')
    sin_postura = sum(1 for f in filas if f['tipo_fila'] == 'persona' and not f['postura'].strip())
    if sin_postura:
        raise ValueError(f'Faltan {sin_postura} etiquetas de postura. Completa el CSV antes de entrenar.')
    train, prueba = separar_videos(filas, clips_prueba, escalera_prueba=escalera_prueba, semilla=semilla)
    X, y, grupos, conteos = construir_muestras(filas, fotogramas, variante=variante,
                                               clips_prueba=prueba)
    modelo, registro = entrenar(X, y, grupos)
    salida = Path(salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, salida)
    detalle = {
        'variante': variante, 'semilla': semilla,
        'modelo': str(salida),
        'videos_entrenamiento': sorted(train),
        'videos_prueba_reservados': sorted(prueba),
        'clips_prueba': str(clips_prueba),
        'etiquetas_origen': str(etiquetas),
        'fotogramas_origen': str(fotogramas),
        'filas_etiquetadas_total': sum(f['tipo_fila'] == 'persona' for f in filas),
        'filas_no_se_ve_excluidas': conteos.get('no_se_ve_excluida', 0),
        'filas_sin_clase_valida_excluidas': conteos.get('sin_etiqueta_valida', 0),
        'filas_originales_entrenamiento': conteos.get('filas_originales_train', 0),
        'filas_prueba_apartadas': conteos.get('filas_prueba_reservadas', 0),
        'aumento_veces': 4,
        'registro_entrenamiento': registro,
    }
    salida.with_suffix('.json').write_text(json.dumps(detalle, ensure_ascii=False, indent=2),
                                          encoding='utf-8')
    return detalle


def main(argv=None):
    parser = argparse.ArgumentParser(description='Entrenar SVM de posturas agrupando por video original.')
    parser.add_argument('--etiquetas', type=Path, default=Path('datos_propios/etiquetas.csv'))
    parser.add_argument('--fotogramas', type=Path, default=Path('datos_propios/fotogramas'))
    parser.add_argument('--clips-prueba', type=Path, default=Path('datos_propios/clips_prueba.txt'))
    parser.add_argument('--escalera-prueba', type=str, default=None)
    parser.add_argument('--variante', choices=('original', 'restaurada'), default='original')
    parser.add_argument('--salida', type=Path, default=Path('runs/imagen/postura_svm.joblib'))
    parser.add_argument('--semilla', type=int, default=42)
    args = parser.parse_args(argv)
    try:
        resultado = ejecutar_entrenamiento(etiquetas=args.etiquetas, fotogramas=args.fotogramas,
              clips_prueba=args.clips_prueba, escalera_prueba=args.escalera_prueba,
              variante=args.variante, salida=args.salida, semilla=args.semilla)
    except (FileNotFoundError, ValueError, OSError) as error:
        parser.exit(2, f'Error: {error}\n')
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
