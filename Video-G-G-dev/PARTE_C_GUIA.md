# Módulo Imagen — guía de implementación del integrante C

> Fuente: `plans/2026-11-14_modulo-imagen-evidencia.md`, sección 3 y pasos 2, 5 y 8. **No seguir fechas**: trabajar en el orden de dependencias, con pruebas. Código de esta entrega sin videos reales ni etiquetas inventadas.

## Qué corresponde a C

1. **Paso 2 / Datos:** cortar videos, extraer imágenes, generar `etiquetas.csv` y etiquetar manualmente.
2. **Paso 5 / Postura:** recortar personas; HOG 3780 + LBP 10; entrenar `StandardScaler → PCA 95% → SVM RBF` con prueba separada por video original.
3. **Paso 8 / Evaluación:** pasar los clips **de prueba** por el módulo Imagen completo; comparar el SVM y la regla, evaluar objetos en mano y pasamanos, medir nitidez y tiempos; generar informe con figuras.

> El **paso 6 (integración)** es responsabilidad de A y está ya parcialmente preparado en `evidencia.py`. No cambiar `analizar_frame` ni mezclar tracking de Video.

## 0. Preparar el entorno

Desde la raíz **`Video-G-G-dev`**, usar Python 3.11 e instalar las dependencias del proyecto: en Windows se proporciona `instalar_imagen.ps1`, o ejecutar `python -m pip install -r requirements-imagen.txt` en su entorno virtual. Las pruebas unitarias no descargan ni cargan pesos YOLO; los **procesamientos reales de videos sí** usan `analizar_frame` con YOLO.

## 1. Paso 2: reunir, extraer y etiquetar

Guardar sus grabaciones originales en `datos_propios/videos/`. Nombres sin datos personales: `g2_1117_a1_celular_02.mp4`. Es importante **no** renombrar los archivos tras etiquetarlos y **conservar los originales**. Como referencia del plan, se buscan al menos 8–10 videos originales con cada postura en más de uno. Una situación `horizontal` se graba solo en un **descanso plano**, no representando caídas en escalones.

```powershell
python -m scripts.imagen_preparar_etiquetado datos_propios/videos --fps 2
```

Genera los siguientes archivos:

```text
datos_propios/
  videos/                # originales, NO se suben a git
  clips/                 # clips de <=10 segundos
  fotogramas/<clip_id>/frame_001.jpg
  etiquetas.csv          # plantilla manual, se permite versionar
```

El CSV tiene **dos tipos de filas**, distinguidos por `tipo_fila`:

- `fotograma`: una por foto, **completar manualmente** `personas_reales` y `celulares_reales`. Permite identificar personas que YOLO omitió; se puede completar `calidad_visual` aquí.
- `persona`: una por caja detectada por YOLO o pose (`origen`), **completar manualmente** `postura`, `objeto_en_mano`, `toca_pasamanos`, `calidad_visual` y `notas`. `bbox` es JSON y ya viene generada. `detection_id` puede estar vacío en `solo_pose`.

Valores para etiquetar:

| Campo | Valores permitidos |
|---|---|
| `postura` | `erguida`, `inclinada`, `agachada_o_sentada`, `horizontal`, `no_se_ve` |
| `objeto_en_mano` | `ninguno`, `celular`, `otro` |
| `toca_pasamanos` | `si`, `no`, `no_se_ve` |
| `calidad_visual` | `nitida`, `borrosa`, `oscura` |
| `notas` | Texto libre con observaciones; sin nombres reales |

**Importante:** el CSV no viene rellenado con etiquetas reales: el programa **no debe adivinar el ground truth**. El plan propone unas 300–400 filas persona y una segunda persona debe revisar a ciegas 40 filas; si coinciden en menos del 80 % en postura, revisar las definiciones.

**Protección de trabajo:** ejecutar el comando por segunda vez se negará si ya existe `etiquetas.csv`. `--sobrescribir` **borra las etiquetas anteriores**, así que úsalo solo si guardaste copia y quieres regenerar todo.

**Formato de Excel:** abrir CSV en UTF-8; nunca editar `video_origen`, `clip_id`, `fotograma`, `segundo_s` o `bbox`. Al exportar, conservar CSV UTF-8 con encabezados sin cambiar.

## 2. Paso 5: entrenar postura (solo después del etiquetado)

```powershell
python -m scripts.imagen_entrenar_postura --etiquetas datos_propios/etiquetas.csv
```

El script comprueba que la columna `postura` esté etiquetada, aparta **20 % de videos originales completos** en `datos_propios/clips_prueba.txt` y solo entrena sobre los restantes. Las copias de aumento (espejo, brillo ±15 %) conservan el grupo original. La búsqueda de hiperparámetros usa `GroupKFold`, F1 macro y clases equilibradas. Si una partición no contiene dos posturas, el script informa que hacen falta videos variados; **no fabrica una puntuación**.

Se crean:

```text
datos_propios/clips_prueba.txt      # lista fija de videos originales de examen
runs/imagen/postura_svm.joblib      # modelo entrenado, NO versionado
runs/imagen/postura_svm.json        # registro de grupos, clases y parámetros
```

`video_origen` es **el nombre del video antes de cortar**: varios clips del mismo original no son muestras independientes. No alteres `clips_prueba.txt` después de entrenar. Si se pierde la carpeta `videos/`, el extractor puede procesar clips, pero dejará de conocer qué segmentos provienen del mismo video: **revisa manualmente esa separación antes de entrenar**.

Para probar los archivos sin ningún video real:

```powershell
python -m pytest tests/test_imagen_preparar_etiquetado.py tests/test_descriptores.py tests/test_clasificador_postura.py -q
```

### Explicación de componentes (para defensa)

- **ROI o recorte:** de `bbox=[x1,y1,x2,y2]` se obtiene una imagen de la persona. Se convierte a gris y a 64 píxeles de ancho × 128 de alto. Si la caja cae fuera o no tiene área, no se clasifica.
- **HOG (3780 características):** divide el recorte en celdas 8×8 y cuenta en 9 orientaciones la dirección de los bordes; usa bloques 2×2 para normalizar. Describe la **forma y orientación** de la silueta.
- **LBP (10 características):** compara cada píxel con ocho vecinos y resume patrones locales uniformes, una descripción simple de **textura**.
- **StandardScaler:** centra y escala las 3790 características, evitando que las magnitudes dominen la SVM.
- **PCA 95 %:** reduce la dimensión preservando aproximadamente el 95 % de la variabilidad observada en entrenamiento.
- **SVC RBF:** aprende fronteras no lineales entre `erguida`, `inclinada`, `agachada_o_sentada` y `horizontal`. `balanced` compensa diferencias en el número de fotos por clase.
- **GroupKFold:** hace validación cruzada dejando videos completos fuera, para que el algoritmo no memorice fotogramas casi iguales.

**Nota de integración:** usar la variante `original` (predeterminada) mientras el módulo de A prediga posturas sobre imagen original. Si se cambia `--variante restaurada`, A también debe seleccionar esa variante para las predicciones antes de evaluar.

## 3. Paso 8: evaluar sin fuga

Es indispensable tener videos reales etiquetados, el modelo `joblib` y la integración con A:

```powershell
python -m scripts.imagen_evaluar --etiquetas datos_propios/etiquetas.csv --camara escalera_g --copiar-informe
```

Usa **solo** clips cuyo video original esté en `datos_propios/clips_prueba.txt`; comprueba que el registro del modelo no los incluya en entrenamiento. Compara personas por IoU ≥ 0,5 en fotogramas cuyos segundos difieren ≤0,05 s. Las personas no encontradas cuentan como `no_detectada` y **no se esconden** en la matriz.

Salidas:

```text
runs/imagen/evaluacion/informe.md
runs/imagen/evaluacion/matriz_svm.png
runs/imagen/evaluacion/matriz_regla.png
runs/imagen/evaluacion/histograma_nitidez.png
informes/imagen_evaluacion.md      # solo con --copiar-informe
informes/imagen_evaluacion_*.png   # gráficas, sin fotos de personas
```

Los porcentajes se acompañan de conteos `x de y`; si el denominador es cero, se informa `no evaluable`. El informe separa la regla y el SVM, e incluye celular en mano, pasamanos, nitidez, tiempo y limitaciones. La **regla no tiene clase agachada_o_sentada**: esto es una limitación declarada, no un error de evaluación. Sin datos reales **no hay métricas auténticas ni informe que representar como resultado de la investigación**.

## 4. Verificación y archivos que C creó

```powershell
python -m scripts.imagen_preparar_etiquetado --help
python -m scripts.imagen_entrenar_postura --help
python -m scripts.imagen_evaluar --help
python -m pytest tests/test_imagen_preparar_etiquetado.py tests/test_descriptores.py tests/test_clasificador_postura.py tests/test_imagen_evaluar.py -q
python -m pytest tests -q
```

| Archivo | Función |
|---|---|
| `scripts/imagen_preparar_etiquetado.py` | Cortar videos, extraer frames, CSV, leer etiquetas y emparejar por IoU |
| `app/modulo_imagen/descriptores.py` | Recortar ROI; vector HOG+LBP de 3790 valores |
| `app/modulo_imagen/clasificador_postura.py` | Pipeline, validación por video, cargar y predecir |
| `scripts/imagen_entrenar_postura.py` | Reservar videos de examen, aumentar solo train, entrenar y guardar |
| `scripts/imagen_evaluar.py` | Métricas y gráficos sobre videos de examen |
| `tests/test_imagen_preparar_etiquetado.py` | IoU, CSV, segmentación y protección de etiquetas |
| `tests/test_descriptores.py` | HOG, LBP, cajas degeneradas |
| `tests/test_clasificador_postura.py` | SVM sintético, división sin fuga, entrenamiento sintético integral |
| `tests/test_imagen_evaluar.py` | Informe y métricas con evidencias simuladas |

**Nota:** las pruebas sintéticas son para validar que el **código** funciona, no muestran que el sistema reconozca posturas reales con precisión. Para ejecutar toda la suite existente se deben instalar todas las dependencias del proyecto, incluida Ultralytics; algunas pruebas previas importan YOLO directamente.
