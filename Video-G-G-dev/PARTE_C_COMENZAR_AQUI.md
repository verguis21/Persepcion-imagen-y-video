# Parte C — comenzar aquí (ZIP recibido «Persepcion imagen y video(2).zip»)

**Base:** `plans/2026-11-14_modulo-imagen-evidencia.md`, sección 3 y etapas 1, 6 y 7 (pasos C de preparación de datos, clasificador y evaluación). No seguimos las fechas del cronograma.

## Estado real revisado

- Hay **14 videos de escaleras**, en `datasets/escaleras/raw/videos/` (todos se pueden abrir), con una duración total de **134,3 segundos**.
- El repositorio tiene `yolo11n.pt` y `yolo11n-pose.pt`, así como los módulos de HOG, LBP, SVM, evaluación y sus pruebas.
- Hay una carpeta con **141 fotogramas a aproximadamente 1 fps** (`datasets/escaleras/frames/`), de un flujo anterior. **No son** el CSV para entrenar el clasificador C, ni tienen etiquetas reales de postura.
- Aún **no existe** `datos_propios/etiquetas.csv`. Por ello **no existe** todavía un SVM entrenado con etiquetas reales ni un informe de precisión verificable.
- Según el plan, la etiqueta `horizontal` se debe grabar de manera segura en un descanso plano. **Revisar manualmente** que hay ejemplos de las cuatro posturas en más de un video original antes de entrenar.

**No mover los videos del ZIP:** se puede llamar directamente a la carpeta que ya existe. Ejecutar siempre los siguientes comandos en la terminal de VS Code **desde `Video-G-G-dev`**, con `(.venv)` activado.

## A. Verificación (sin YOLO)

```cmd
python -m scripts.imagen_diagnosticar_c
python -m pytest tests/test_imagen_preparar_etiquetado.py tests/test_descriptores.py tests/test_clasificador_postura.py tests/test_imagen_evaluar.py tests/test_imagen_diagnosticar_c.py tests/test_imagen_etiquetar_web.py -q
```

El diagnóstico se guarda en `informes/parte_c_diagnostico.md`. Contiene inventario, duración, estado del etiquetado y cobertura por clase.

## B. Extraer, detectar personas y generar CSV (paso 2)

**Este es el comando exacto para el ZIP recibido**:

```cmd
python -m scripts.imagen_preparar_etiquetado "datasets/escaleras/raw/videos" --fps 2
```

Usa los modelos YOLO del proyecto para localizar personas, copia o segmenta videos de máximo 10 s y deja:

- `datos_propios/clips/`: clips, sin mezclar su origen.
- `datos_propios/fotogramas/`: imágenes organizadas por clip.
- `datos_propios/etiquetas.csv`: 1 fila por fotograma y 1 fila por persona detectada, sin etiquetas humanas.

**No usar `--sobrescribir`** al repetir el paso: borra las etiquetas manuales de ese CSV. Al finalizar, comprueba que `filas_persona` sea mayor que cero; de lo contrario no hay cajas de personas para entrenar y hay que revisar la detección YOLO.

## C. Etiquetar manualmente con una página local (nuevo, para facilitar el trabajo)

En la misma terminal:

```cmd
python -m scripts.imagen_etiquetar_web
```

Abre **http://127.0.0.1:8765** en Chrome o Edge. Es un servidor **solo local**: no envía archivos a internet. Muestra el fotograma y, en filas de persona, dibuja su caja roja para saber a quién etiquetar.

- En una **fila `fotograma`**, escribe cuántas personas y celulares se ven **realmente** y elige calidad visual.
- En una **fila `persona`**, selecciona `postura` (erguida / inclinada / agachada_o_sentada / horizontal / no_se_ve), `objeto_en_mano` (ninguno / celular / otro), `toca_pasamanos` (si / no / no_se_ve) y `calidad_visual` (nitida / borrosa / oscura).
- Al presionar **Guardar y siguiente pendiente**, se actualiza `datos_propios/etiquetas.csv` y la primera vez se crea `etiquetas_antes_etiquetado.csv` como copia de seguridad. No edita cajas, IDs ni nombres.
- Si aparece una caja falsa, elige `no_se_ve` como postura y anota lo sucedido. Esa fila se excluye del SVM. Si el detector omitió a alguien, registra el número correcto de personas en la fila del fotograma; informa de la omisión.
- Elige las etiquetas basándote en lo que ves. **Nunca** copies una postura predicha por YOLO como verdad de referencia.

Puedes detener el etiquetador con `Ctrl+C`: las etiquetas ya guardadas no se pierden.

## D. Comprobar calidad de los datos

```cmd
python -m scripts.imagen_diagnosticar_c
```

Revisa `informes/parte_c_diagnostico.md`. El sistema contará posturas etiquetadas, videos por postura, filas incompletas, imágenes faltantes y problemas de consistencia. El plan sugiere **300–400 filas de persona**, pero podrían ser menos con 14 videos, especialmente si solo aparece una persona por fotograma. Es una meta de muestreo, **no un número garantizado**. Si falta una postura, agrega **nuevos videos originales** y vuelve a organizar la extracción sin sobrescribir etiquetas ya trabajadas.

Pide a otra persona que revise a ciegas al menos 40 anotaciones de postura, como requiere el plan; registra porcentaje de acuerdo real antes de entrenar.

## E. Entrenar el SVM (paso 5)

**Solo con el CSV correctamente etiquetado:**

```cmd
python -m scripts.imagen_entrenar_postura --etiquetas datos_propios/etiquetas.csv
```

El script extrae descriptores HOG (3780) y LBP (10), aumenta *solo* muestras de entrenamiento, reserva 20 % de **videos originales** en `datos_propios/clips_prueba.txt`, y entrena `StandardScaler → PCA 95 % → SVM RBF` con grupos por video original. Genera `runs/imagen/postura_svm.joblib` y su JSON de trazabilidad. Si algún grupo no tiene variedad suficiente, **se detiene** y no reporta métricas inventadas.

**Nunca remezclar** `clips_prueba.txt` después de entrenar.

## F. Evaluación con videos que no vio el entrenamiento (paso 8)

```cmd
python -m scripts.imagen_evaluar --etiquetas datos_propios/etiquetas.csv --copiar-informe
```

Esta invocación **sin `--camara`** es válida para empezar: sin calibración, el pasamanos puede ser `no_evaluable`. Para medir contacto con pasamanos, A/B deben proporcionar una calibración real en `configs/escena/<camara_id>.json` y entonces se agrega `--camara <camara_id>`.

Genera matrices de confusión, F1 macro, recall por clase y controles de calidad en `runs/imagen/evaluacion/`. Con `--copiar-informe` copia `informes/imagen_evaluacion.md` y gráficos. **No informar precisión ni exactitud hasta ver este resultado real.**

## ¿Qué archivos nuevos trae esta actualización?

- `scripts/imagen_diagnosticar_c.py` — inventario de los videos, validación de etiquetas y cobertura del entrenamiento.
- `scripts/imagen_etiquetar_web.py` — formulario visual local para etiquetar sin abrir Excel y sin cambiar cajas.
- `tests/test_imagen_diagnosticar_c.py` y `tests/test_imagen_etiquetar_web.py` — pruebas automáticas adicionales.
- `informes/parte_c_diagnostico.md` — inventario producido con los 14 videos recibidos. **No contiene resultados de entrenamiento.**

El resto de los scripts de C (extracción, descriptores, clasificador y evaluación) ya estaban en el ZIP recibido y se conservan. No se cambió el código de los integrantes A ni B.
