"""Clasificador clásico de postura: HOG+LBP -> Scaler -> PCA -> SVM.

La validación cruzada agrupa por VIDEO ORIGINAL, no por fotograma o clip.
Nunca se predice un accidente ni un riesgo desde una imagen.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from sklearn.decomposition import PCA
from sklearn.metrics import f1_score

from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .descriptores import recorte_persona, vector_hog_lbp

CLASES = ('erguida', 'inclinada', 'agachada_o_sentada', 'horizontal')
ESQUEMAS_POSTURA = {'detalle': CLASES, 'agrupadas': ('de_pie', 'agachada_o_sentada')}


def agrupar_postura(postura, esquema):
    if esquema == 'agrupadas' and postura in ('erguida', 'inclinada'):
        return 'de_pie'
    return postura


def crear_pipeline(C: float = 1.0, gamma: str | float = 'scale') -> Pipeline:
    return Pipeline([
        ('scaler', StandardScaler()),
        ('pca', PCA(n_components=0.95)),
        ('svc', SVC(kernel='rbf', class_weight='balanced', C=C, gamma=gamma)),
    ])


def entrenar(X: np.ndarray, y: np.ndarray, grupos: np.ndarray, *,
             paso_validacion: int = 1, clases=CLASES) -> tuple[Pipeline, dict]:
    """Entrena sin mezclar videos originales en validación cruzada.

    Sin dos videos distintos se ajusta, pero se indica que NO hubo validación.
    Si una partición no tiene dos clases, el ajuste de SVC no es válido:
    se informa al usuario para recoger más ejemplos, sin inventar métricas.
    """
    X = np.asarray(X, dtype=np.float32)
    y = np.asarray(y).astype(str)
    grupos = np.asarray(grupos).astype(str)
    if X.ndim != 2 or X.shape[1] != 3790:
        raise ValueError('X debe tener forma (n_muestras, 3790)')
    if X.shape[0] != len(y) or len(y) != len(grupos) or not len(y):
        raise ValueError('X, y y grupos deben contener las mismas muestras no vacías')
    if not np.isfinite(X).all():
        raise ValueError('X contiene valores NaN o infinitos')
    if len(set(y)) < 2:
        raise ValueError('Se requieren al menos dos clases de postura para entrenar')
    if any(clase not in clases for clase in y):
        raise ValueError('Hay clases de postura fuera del esquema elegido')

    n_grupos = len(set(grupos))
    registro = {
        'n_filas': int(len(y)), 'n_grupos': n_grupos,
        'clases': {c: int((y == c).sum()) for c in clases},
        'mejores_parametros': None,
        'f1_macro_cv': None,
        'validacion_cruzada_agrupada': False,
        'nota': '',
    }
    if n_grupos < 2:
        pipeline = crear_pipeline().fit(X, y)
        registro['mejores_parametros'] = {'svc__C': 1.0, 'svc__gamma': 'scale'}
        registro['nota'] = 'Un solo video original; sin validación cruzada independiente.'
        return pipeline, registro

    cv = GroupKFold(n_splits=min(5, n_grupos))
    # El constructor coloca el recorte original antes de sus aumentos.
    divisiones = [(train, val[val % paso_validacion == 0])
                  for train, val in cv.split(X, y, groups=grupos)]
    if any(len(set(y[indices])) < 2 for indices, _ in divisiones):
        # Evitamos resultados de CV falsamente buenos o crasheos de SVC.
        raise ValueError('Alguna partición de entrenamiento tiene una sola postura. '
                         'Graba más videos originales de cada clase o reorganiza la cobertura.')
    clases = sorted(set(y))

    def puntuar(modelo, muestras, etiquetas):
        return f1_score(etiquetas, modelo.predict(muestras), average='macro',
                        labels=clases, zero_division=0)

    grid = GridSearchCV(
        crear_pipeline(),
        param_grid={'svc__C': [0.5, 2.0], 'svc__gamma': ['scale', 0.01]},
        scoring=puntuar,
        cv=divisiones, n_jobs=1, refit=True, error_score='raise',
    )
    grid.fit(X, y)
    registro.update({
        'mejores_parametros': {k: (float(v) if isinstance(v, (float, int)) else v)
                               for k, v in grid.best_params_.items()},
        'f1_macro_cv': float(grid.best_score_),
        'validacion_cruzada_agrupada': True,
        'n_particiones_cv': len(divisiones),
        'filas_validacion_cv': int(sum(len(val) for _, val in divisiones)),
        'nota': 'Validación por video original, sin fuga entre particiones.',
    })
    return grid.best_estimator_, registro


def cargar_modelo(ruta: Path = Path('runs/imagen/postura_svm.joblib')) -> Pipeline | None:
    ruta = Path(ruta)
    return joblib.load(ruta) if ruta.is_file() else None


def predecir_postura(frame: np.ndarray, bbox, modelo: Pipeline | None) -> str:
    if modelo is None:
        return 'no_disponible'
    recorte = recorte_persona(frame, bbox)
    if recorte is None:
        return 'no_evaluable'
    return str(modelo.predict(vector_hog_lbp(recorte).reshape(1, -1))[0])
