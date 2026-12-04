"""Paso 8 / integrante C: evaluación en videos nunca usados en entrenamiento.

Produce informe y matrices en runs/imagen/evaluacion/; con --copiar-informe
copia SOLO resultados estadísticos/figuras (nunca imágenes de personas) a informes/.

No carga YOLO al importar el módulo ni al invocar --help.
"""
from __future__ import annotations

import argparse
import json
import shutil
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score

from app.modulo_imagen.clasificador_postura import ESQUEMAS_POSTURA, agrupar_postura, cargar_modelo
from app.modulo_imagen.evidencia import CORRESPONDENCIA_REGLA_CLASIFICADOR, DETECCION_DOBLE
from scripts.imagen_preparar_etiquetado import emparejar_por_iou, iou, leer_etiquetas

PREDICCIONES_EXTRA = ('no_evaluable', 'no_disponible', 'no_detectada')


def _entero_ratio(a: int, b: int) -> str:
    return f'{a} de {b} ({100*a/b:.1f} %)' if b else '0 de 0 (no evaluable)'


def _mediana_rango(valores: list[float]) -> str:
    if not valores:
        return 'Sin datos'
    return (f'mediana {statistics.median(valores):.2f}; '
            f'rango {min(valores):.2f}–{max(valores):.2f} (n={len(valores)})')


def _matriz(y_true: list[str], y_pred: list[str], clases) -> np.ndarray:
    """Las columnas extra conservan fallos de detección y evaluación."""
    predicciones = clases + PREDICCIONES_EXTRA
    matriz = np.zeros((len(clases), len(predicciones)), dtype=int)
    for real, pred in zip(y_true, y_pred):
        prediccion = pred if pred in predicciones else 'no_evaluable'
        matriz[clases.index(real), predicciones.index(prediccion)] += 1
    return matriz


def _figura_matriz(matriz, titulo, destino, clases):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.imshow(matriz, cmap='Blues', aspect='auto')
    ax.set_title(titulo)
    ax.set_xlabel('Predicción')
    ax.set_ylabel('Etiqueta humana')
    predicciones = clases + PREDICCIONES_EXTRA
    ax.set_xticks(range(len(predicciones)), predicciones, rotation=35, ha='right')
    ax.set_yticks(range(len(clases)), clases)
    for i in range(len(clases)):
        for j in range(len(predicciones)):
            ax.text(j, i, str(matriz[i, j]), ha='center', va='center', fontsize=9)
    fig.tight_layout()
    fig.savefig(destino, dpi=140)
    plt.close(fig)


def _figura_nitidez(nitidez: dict[str, list[float]], destino):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4))
    for clase in ('nitida', 'borrosa'):
        if nitidez[clase]:
            ax.hist(nitidez[clase], alpha=0.6, bins=min(15, max(1, len(nitidez[clase]))),
                    label=f'{clase} (n={len(nitidez[clase])})')
    ax.set_xlabel('Varianza del Laplaciano')
    ax.set_ylabel('Fotogramas')
    ax.set_title('Nitidez manual vs. medida automática')
    if any(nitidez[c] for c in ('nitida', 'borrosa')):
        ax.legend()
    fig.tight_layout()
    fig.savefig(destino, dpi=140)
    plt.close(fig)


def _alinear(filas_personas: list[dict], pred_personas: list[dict]):
    """Correspondencia uno a uno por mayor IoU: una predicción no cubre 2 GT."""
    parejas = []
    for i, fila in enumerate(filas_personas):
        for j, pred in enumerate(pred_personas):
            valor = iou(fila.get('bbox'), pred.get('bbox'))
            if valor >= 0.5:
                parejas.append((valor, i, j))
    parejas.sort(reverse=True)
    usados_gt, usados_pred, resultado = set(), set(), {}
    for _, i, j in parejas:
        if i not in usados_gt and j not in usados_pred:
            usados_gt.add(i)
            usados_pred.add(j)
            resultado[i] = pred_personas[j]
    return resultado


def _resumen_clasificador(real, pred, clases):
    m = _matriz(real, pred, clases)
    recall = {c: {'correctos': int(m[i, i]), 'total': int(m[i].sum())}
              for i, c in enumerate(clases)}
    precision = {c: {'correctos': int(m[i, i]), 'total': int(m[:, i].sum())}
                 for i, c in enumerate(clases)}
    f1 = float(f1_score(real, pred, labels=list(clases), average='macro',
                        zero_division=0)) if real else None
    return {'matriz': m, 'precision': precision, 'recall': recall, 'f1_macro': f1,
            'aciertos': sum(1 for a, b in zip(real, pred) if a == b),
            'n': len(real)}


def resumir_evidencias(etiquetas: list[dict], evidencias: dict[str, dict],
                       tiempos_clip_ms: dict[str, float], *,
                       clips_calibrados: frozenset[str] = frozenset(), esquema_postura='detalle') -> dict:
    """Calcula métricas únicamente a partir del etiquetado humano y JSON real."""
    clases = ESQUEMAS_POSTURA[esquema_postura]
    predicciones = clases + PREDICCIONES_EXTRA
    grupos_hoja = defaultdict(list)
    for f in etiquetas:
        if f.get('clip_id') in evidencias:
            grupos_hoja[f['clip_id']].append(f)

    reales, pred_svm, pred_regla = [], [], []
    errores, nitidez = [], {'nitida': [], 'borrosa': []}
    telefono = Counter()
    pasamanos = Counter()
    conteo = Counter()
    n_frames = 0
    tiempos = []
    fps_doble, novedades_doble = 0, 0
    for clip_id, filas_clip in grupos_hoja.items():
        resultado = evidencias[clip_id]
        fotogramas = resultado.get('fotogramas', [])
        ms = tiempos_clip_ms[clip_id]
        tiempos.append(ms)
        n_frames += len(fotogramas)
        para_fotograma = defaultdict(list)
        for fila in filas_clip:
            para_fotograma[fila['fotograma']].append(fila)
        filas_de_fotograma = [f for f in filas_clip if f['tipo_fila'] == 'fotograma']
        for fila_foto in filas_de_fotograma:
            conteo['fotogramas_csv'] += 1
            filas_persona = [f for f in para_fotograma[fila_foto['fotograma']]
                             if f['tipo_fila'] == 'persona']
            gt_personas = [f for f in filas_persona
                           if '[FALSO_POSITIVO]' not in (f.get('notas') or '')]
            carteles = [f for f in filas_persona if '[FALSO_POSITIVO]' in (f.get('notas') or '')]
            conteo['falsos_positivos_hoja'] += len(carteles)
            # También contamos calidad cuando no hay una predicción alineada.
            clases_calidad = ('nitida', 'borrosa', 'oscura')
            etiqueta_calidad = (fila_foto.get('calidad_visual') or '').strip()
            if etiqueta_calidad not in clases_calidad:
                etiqueta_calidad = next((q for r in gt_personas
                                         if (q := (r.get('calidad_visual') or '').strip()) in clases_calidad), '')
            if etiqueta_calidad in clases_calidad:
                conteo['fotogramas_con_calidad'] += 1
            segundo = fila_foto.get('segundo_s')
            posibles = [p for p in fotogramas if p.get('segundo_s') is not None
                        and segundo is not None
                        and abs(float(p['segundo_s']) - segundo) <= 0.05]
            pred_foto = min(posibles, key=lambda p: abs(float(p['segundo_s']) - segundo)) if posibles else None
            if pred_foto is None:
                conteo['fotogramas_sin_coincidencia_tiempo'] += 1
            else:
                doble = pred_foto.get('deteccion_restaurada')
                if isinstance(doble, dict):
                    nuevas = doble.get('solo_tras_restaurar') or []
                    if nuevas:
                        fps_doble += 1
                        novedades_doble += len(nuevas)
                calidad = pred_foto.get('calidad') or {}
                n = calidad.get('nitidez_laplaciana')
                if etiqueta_calidad in nitidez and isinstance(n, (int, float)):
                    nitidez[etiqueta_calidad].append(float(n))
            pred_personas = (pred_foto.get('personas') or []) if pred_foto else []
            pares = _alinear(gt_personas, pred_personas)
            if carteles:
                usadas = {id(persona) for persona in pares.values()}
                libres = [p for p in pred_personas if id(p) not in usadas]
                conteo['falsos_positivos_detectados'] += len(_alinear(carteles, libres))
            conteo['personas_reales_filas'] += len(gt_personas)
            conteo['personas_sin_emparejar'] += len(gt_personas) - len(pares)
            if fila_foto.get('personas_reales') is not None:
                conteo['fotogramas_con_conteo_personas'] += 1
                conteo['personas_reales_declaradas'] += fila_foto['personas_reales']
                # Contamos, además de las filas etiquetadas, las que el detector
                # original NO encontró y jamás pudo generar como fila persona.
                conteo['personas_sin_fila_detector'] += max(0, fila_foto['personas_reales'] - len(gt_personas))
            if fila_foto.get('celulares_reales') is not None:
                conteo['fotogramas_con_conteo_celulares'] += 1
                conteo['celulares_reales_declarados'] += fila_foto['celulares_reales']
            for i, gt in enumerate(gt_personas):
                observado = pares.get(i)
                clase = agrupar_postura((gt.get('postura') or '').strip(), esquema_postura)
                if clase == 'no_se_ve':
                    conteo['no_se_ve_excluida'] += 1
                elif clase == 'horizontal' and esquema_postura == 'agrupadas':
                    conteo['horizontales_revision'] += 1
                    if observado and observado.get('postura_reglas_pose') == 'postura_horizontal_posible':
                        conteo['horizontales_marcadas'] += 1
                elif clase in clases:
                    svm = (observado.get('postura_clasificador') if observado else 'no_detectada') or 'no_evaluable'
                    regla_raw = observado.get('postura_reglas_pose') if observado else None
                    regla = (CORRESPONDENCIA_REGLA_CLASIFICADOR.get(regla_raw, 'no_evaluable')
                             if observado else 'no_detectada')
                    svm = agrupar_postura(svm, esquema_postura)
                    regla = agrupar_postura(regla, esquema_postura)
                    reales.append(clase)
                    pred_svm.append(svm if svm in predicciones else 'no_evaluable')
                    pred_regla.append(regla if regla in predicciones else 'no_evaluable')
                    if svm != clase:
                        errores.append((clip_id, gt['fotograma'], clase, svm))
                # Objetos en mano: evalúa exclusivamente filas humanas etiquetadas.
                objeto_humano = (gt.get('objeto_en_mano') or '').strip()
                if objeto_humano in ('ninguno', 'celular', 'otro'):
                    verdadero = objeto_humano == 'celular'
                    objetos = (observado.get('objetos_en_mano') or []) if observado else []
                    detectado = any(o.get('clase') == 'cell phone' for o in objetos)
                    telefono['total'] += 1
                    if verdadero:
                        telefono['positivos'] += 1
                    if detectado:
                        telefono['predichos'] += 1
                    if verdadero and detectado:
                        telefono['vp'] += 1
                    elif detectado and not verdadero:
                        telefono['fp'] += 1
                    elif verdadero and not detectado:
                        telefono['fn'] += 1
                tacto = (gt.get('toca_pasamanos') or '').strip()
                if tacto == 'no_se_ve':
                    pasamanos['referencia_no_se_ve'] += 1
                if tacto in ('si', 'no'):
                    pasamanos['total'] += 1
                    detectado_tacto = (observado.get('contacto_pasamanos') if observado else 'no_detectada')
                    if clip_id in clips_calibrados:
                        pasamanos['total_calibradas'] += 1
                        pasamanos['aciertos_calibradas'] += tacto == detectado_tacto
                    if detectado_tacto == 'no_evaluable':
                        pasamanos['no_evaluable'] += 1
                    if observado is None:
                        pasamanos['no_detectada'] += 1
                    if tacto == 'no':
                        pasamanos['reales_no'] += 1
                        if detectado_tacto == 'no':
                            pasamanos['aciertos_no'] += 1
                    if tacto == detectado_tacto:
                        pasamanos['aciertos'] += 1

    svm_metricas = _resumen_clasificador(reales, pred_svm, clases)
    regla_metricas = _resumen_clasificador(reales, pred_regla, clases)
    referencia = agrupar_postura('erguida', esquema_postura)
    regla_siempre_erguida = sum(t == referencia for t in reales)
    return {
        'svm': svm_metricas, 'regla': regla_metricas, 'esquema_postura': esquema_postura,
        'baseline_erguida': (regla_siempre_erguida, len(reales)),
        'telefono': dict(telefono), 'pasamanos': dict(pasamanos),
        'nitidez': nitidez, 'conteo': dict(conteo),
        'tiempo_clip_ms': tiempos, 'fotogramas_analizados': n_frames,
        'novedades_doble': novedades_doble, 'fotogramas_doble': fps_doble,
        'errores': errores,
        'clips_con_calibracion': len(clips_calibrados),
    }


def _tabla_matriz(matriz, clases) -> str:
    predicciones = clases + PREDICCIONES_EXTRA
    lineas = ['| Etiqueta real | ' + ' | '.join(predicciones) + ' |',
              '|---|' + '---:|' * len(predicciones)]
    for i, clase in enumerate(clases):
        lineas.append('| ' + clase + ' | ' + ' | '.join(map(str, matriz[i])) + ' |')
    return '\n'.join(lineas)


def crear_informe(metricas: dict, salida: Path, videos_prueba: set[str], *, doble: bool):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    esquema = metricas.get('esquema_postura', 'detalle')
    clases = ESQUEMAS_POSTURA[esquema]
    _figura_matriz(metricas['svm']['matriz'], 'Clasificador HOG + LBP + SVM', salida / 'matriz_svm.png', clases)
    _figura_matriz(metricas['regla']['matriz'], 'Regla basada en la pose', salida / 'matriz_regla.png', clases)
    _figura_nitidez(metricas['nitidez'], salida / 'histograma_nitidez.png')
    texto = ['# Evaluación del módulo Imagen — integrante C', '',
             '**Datos:** solo videos originales separados para prueba (sin reutilizar entrenamiento).',
             f'**Videos de prueba:** {", ".join(sorted(videos_prueba))}',
             f'**Detección doble habilitada:** {"sí" if doble else "no"}',
             '', '## 1. Posturas: SVM frente a regla actual', '']
    for nombre, clave, figura in [('SVM (HOG + LBP)', 'svm', 'matriz_svm.png'),
                                  ('Regla de pose', 'regla', 'matriz_regla.png')]:
        m = metricas[clave]
        texto += [f'### {nombre}', f'Aciertos: {_entero_ratio(m["aciertos"], m["n"])}.',
                  f'F1 macro: {m["f1_macro"]:.3f}.' if m['f1_macro'] is not None else 'F1 macro: no evaluable.',
                  '', _tabla_matriz(m['matriz'], clases), '',
                  '| Clase | Precisión | Recall | F1 |', '|---|---|---|---|']
        for clase, recall in m['recall'].items():
            aciertos, reales = recall['correctos'], recall['total']
            predichos = m['precision'][clase]['total']
            f1_clase = f'{2 * aciertos / (reales + predichos):.3f}' if reales + predichos else 'no evaluable'
            texto.append(f'| {clase} | {_entero_ratio(aciertos, predichos)} | '
                         f'{_entero_ratio(aciertos, reales)} | {f1_clase} |')
        texto += ['', f'![Matriz de confusión]({figura})', '']
    bas = metricas['baseline_erguida']
    t = metricas['telefono']; p = metricas['pasamanos']; c = metricas['conteo']
    vp, predichos, positivos = (t.get(clave, 0) for clave in ('vp', 'predichos', 'positivos'))
    f1_celular = f'{2 * vp / (predichos + positivos):.3f}' if predichos + positivos else 'no evaluable'
    filas_foto = c.get('fotogramas_csv', 0)
    filas_persona = c.get('personas_reales_filas', 0)
    fotos_con_conteo = c.get('fotogramas_con_conteo_personas', 0)
    faltantes = str(c.get('personas_sin_fila_detector', 0)) if fotos_con_conteo else 'no evaluable'
    if esquema == 'agrupadas':
        texto += [f'**Horizontal para revisión (regla de pose):** '
                  f'{_entero_ratio(c.get("horizontales_marcadas", 0), c.get("horizontales_revision", 0))}. '
                  'Estas referencias quedan fuera de las métricas del SVM de dos clases.', '']
    texto += [f'**Referencia trivial (siempre {agrupar_postura("erguida", esquema)}):** {_entero_ratio(*bas)}.',
              '**Limitación de la regla:** no predice `agachada_o_sentada`.',
              'Las columnas `no_detectada`, `no_evaluable` y `no_disponible` conservan errores en lugar de ocultarlos.',
              f'**Etiquetas no_se_ve excluidas:** {c.get("no_se_ve_excluida", 0)}.',
              f'**Falsos positivos (afiches/fotos) excluidos:** {c.get("falsos_positivos_hoja", 0)}.',
              f'**Falsos positivos anotados que el sistema aún reportó como persona:** '
              f'{_entero_ratio(c.get("falsos_positivos_detectados", 0), c.get("falsos_positivos_hoja", 0))}.',
              f'**Filas de persona sin correspondencia IoU ≥ 0,5:** {c.get("personas_sin_emparejar", 0)}.',
              f'**Personas sin fila de detector (según conteos manuales):** {faltantes}.',
              '', '### Cobertura de las etiquetas de referencia', '',
              '| Campo | Referencias utilizables |', '|---|---:|',
              f'| Postura | {bas[1]} de {filas_persona} filas de persona |',
              f'| Celular en mano | {t.get("total", 0)} de {filas_persona} filas de persona |',
              f'| Contacto con pasamanos | {p.get("total", 0)} de {filas_persona} filas de persona |',
              f'| Calidad visual | {c.get("fotogramas_con_calidad", 0)} de {filas_foto} fotogramas |',
              f'| Conteo de personas | {fotos_con_conteo} de {filas_foto} fotogramas |',
              f'| Conteo de celulares | {c.get("fotogramas_con_conteo_celulares", 0)} de {filas_foto} fotogramas |',
              '', f'Fotogramas del CSV sin correspondencia temporal: {c.get("fotogramas_sin_coincidencia_tiempo", 0)}.',
              '', '## 2. Celular en mano', '',
              f'Precisión: {_entero_ratio(vp, predichos)}.',
              f'Recall: {_entero_ratio(vp, positivos)}.',
              f'F1: {f1_celular}.',
              f'Verdaderos positivos: {vp}. Falsos positivos: {predichos - vp}. Falsos negativos: {positivos - vp}.',
              f'Filas con etiqueta de objeto: {t.get("total", 0)}.',
              '', '## 3. Contacto con pasamanos', '',
              f'Exactitud: {_entero_ratio(p.get("aciertos", 0), p.get("total", 0))}.',
              f'Clips con calibración: {metricas.get("clips_con_calibracion", 0)} de {len(metricas["tiempo_clip_ms"])}.',
              f'Exactitud en clips calibrados: {_entero_ratio(p.get("aciertos_calibradas", 0), p.get("total_calibradas", 0))}.',
              f'Recall de ausencia de contacto (`no`): {_entero_ratio(p.get("aciertos_no", 0), p.get("reales_no", 0))}.',
              f'Predicciones `no_evaluable`: {p.get("no_evaluable", 0)}.',
              f'Personas de referencia sin detección emparejada: {p.get("no_detectada", 0)}.',
              f'Etiquetas `no_se_ve` excluidas: {p.get("referencia_no_se_ve", 0)}.',
              '', '## 4. Calidad visual', '',
              f'**Nítidas:** {_mediana_rango(metricas["nitidez"]["nitida"])}.',
              f'**Borrosas:** {_mediana_rango(metricas["nitidez"]["borrosa"])}.',
              '![Histograma de nitidez](histograma_nitidez.png)',
              '', '## 5. Tiempos y detección doble', '',
              f'Clips analizados: {len(metricas["tiempo_clip_ms"])}.',
              f'Fotogramas analizados: {metricas["fotogramas_analizados"]}.',
              f'Tiempo medio por clip: {np.mean(metricas["tiempo_clip_ms"]):.1f} ms.' if metricas['tiempo_clip_ms'] else 'Sin tiempos.',
              (f'Tiempo medio estimado por fotograma: '
               f'{sum(metricas["tiempo_clip_ms"])/metricas["fotogramas_analizados"]:.1f} ms'
               ' (tiempo total de análisis / fotogramas; incluye sobrecarga por clip).')
               if metricas['fotogramas_analizados'] else 'Sin fotogramas.',
              f'Detecciones solo tras restauración: {metricas["novedades_doble"]} en {metricas["fotogramas_doble"]} fotogramas.',
              '', '## 6. Casos a revisar (sin incluir imágenes de personas)', '',
              '| Clip y fotograma | Etiqueta real | Predicción SVM |', '|---|---|---|']
    for clip_id, foto, real, pred in metricas['errores']:
        # No insertar fotos, rutas solamente (privacidad).
        texto.append(f'| `{clip_id}/{foto}` | {real} | {pred} |')
    if not metricas['errores']:
        texto.append('| Sin errores de postura registrados | — | — |')
    texto += ['', '## 7. Limitaciones', '',
              '- Las etiquetas de referencia se ingresaron manualmente; verificar concordancia entre dos evaluadores.',
              '- Las cajas automáticas pueden no incluir personas que el detector nunca vio. Los conteos manuales indican esos faltantes.',
              '- La postura se infiere de una proyección 2D; no se confirma caída ni accidente.',
              '- Los resultados valen para los videos de prueba aquí enumerados y no demuestran generalización a cualquier escalera.',
              '- Las etiquetas sin pose visible y las predicciones no evaluables se cuentan explícitamente.',
              '']
    informe = salida / 'informe.md'
    informe.write_text('\n'.join(texto), encoding='utf-8')
    return informe


def ejecutar_evaluacion(*, etiquetas: Path, clips: Path, clips_prueba: Path,
                        camara: str | None, modelo: Path, intervalo: float,
                        salida: Path, copiar_informe: bool,
                        analizar_clip=None, mapa_camaras: Path | None = None,
                        carpeta_calibraciones: Path = Path('configs/escena'),
                        esquema_postura: str | None = None) -> Path:
    if intervalo <= 0:
        raise ValueError('--intervalo debe ser positivo')
    test_file = Path(clips_prueba)
    if not test_file.is_file():
        raise FileNotFoundError('No existe clips_prueba.txt. Primero entrena y fija videos de prueba.')
    test_videos = {linea.strip() for linea in test_file.read_text(encoding='utf-8-sig').splitlines()
                   if linea.strip() and not linea.startswith('#')}
    if not test_videos:
        raise ValueError('clips_prueba.txt está vacío')
    datos = leer_etiquetas(etiquetas)
    filas = [r for r in datos if r.get('video_origen') in test_videos]
    if not filas:
        raise ValueError('Ninguna fila de etiquetas pertenece a los videos de prueba')
    modelo_path = Path(modelo)
    modelo_cargado = cargar_modelo(modelo_path)
    if modelo_cargado is None:
        raise FileNotFoundError(f'Falta el modelo entrenado: {modelo_path}')
    registro = modelo_path.with_suffix('.json')
    esquema_modelo = 'detalle'
    if registro.exists():
        config = json.loads(registro.read_text(encoding='utf-8'))
        esquema_modelo = config.get('esquema_postura', 'detalle')
        if config.get('variante', 'original') != 'original':
            raise ValueError('El modelo fue entrenado con variante restaurada; '
                             'la integración actual de evidencia_de_clip usa variante original. '
                             'Coordina con A antes de evaluar para evitar resultados incompatibles.')
        usados = set(config.get('videos_entrenamiento', []))
        if usados & test_videos:
            raise ValueError('Fuga de datos: un video de prueba figura en el registro de entrenamiento')
        grupos = config.get('grupo_por_video', {})
        if {grupos.get(v, v) for v in usados} & {grupos.get(v, v) for v in test_videos}:
            raise ValueError('Fuga de datos: una copia de la misma grabación aparece en entrenamiento y prueba')
    esquema = esquema_postura or esquema_modelo
    if esquema not in ESQUEMAS_POSTURA or (esquema_modelo == 'agrupadas' and esquema != esquema_modelo):
        raise ValueError('El esquema de evaluación es incompatible con el modelo')
    if analizar_clip is None:
        # No importar en cabecera: al ejecutarse carga YOLO real.
        from app.modulo_imagen.evidencia import evidencia_de_clip
        analizar_clip = evidencia_de_clip
    clips_ids = sorted({f['clip_id'] for f in filas})
    asignaciones = dict.fromkeys(clips_ids, camara) if camara else {}
    if mapa_camaras is not None:
        if camara:
            raise ValueError('Indica una cámara común o un mapa por clip')
        asignaciones = json.loads(mapa_camaras.read_text(encoding='utf-8-sig'))
        if (not isinstance(asignaciones, dict) or any(
                not isinstance(nombre, str) or not nombre or nombre in ('.', '..')
                or Path(nombre).name != nombre for nombre in asignaciones.values())):
            raise ValueError('El mapa debe ser un objeto JSON de clip_id a camara_id')
        desconocidos = set(asignaciones) - set(clips_ids)
        if desconocidos:
            raise ValueError(f'El mapa contiene clips fuera de la evaluación: {sorted(desconocidos)}')
    calibraciones = {}
    referencias_carteles = {}
    if asignaciones:
        from app.modulo_imagen.carteles import cargar_referencia_cartel
        from app.modulo_imagen.escena import cargar_calibracion
        for nombre in set(asignaciones.values()):
            calibraciones[nombre] = cargar_calibracion(nombre, carpeta_calibraciones)
            referencia = cargar_referencia_cartel(nombre, carpeta_calibraciones)
            if referencia is not None:
                referencias_carteles[nombre] = referencia
            if calibraciones[nombre] is None and referencia is None and mapa_camaras is not None:
                raise ValueError(f'Falta calibración para la cámara {nombre!r}')
    evidencia, tiempos, doble = {}, {}, False
    for clip_id in clips_ids:
        candidatos = [ruta for ruta in Path(clips).glob(f'{clip_id}.*')
                      if ruta.suffix.lower() in ('.mp4', '.avi', '.mov', '.mkv', '.webm', '.m4v')]
        if not candidatos:
            raise FileNotFoundError(f'Falta el clip de prueba: {Path(clips) / clip_id}')
        camara_clip = asignaciones.get(clip_id)
        filtro = ({'referencia_cartel': referencias_carteles[camara_clip]}
                  if camara_clip in referencias_carteles else {})
        inicio = time.perf_counter()
        resultado = analizar_clip(candidatos[0], clip_id=clip_id, camara_id=camara_clip or 'camara_local',
                                 modelo_postura=modelo_cargado, calibracion=calibraciones.get(camara_clip),
                                 intervalo_s=intervalo, **filtro)
        tiempos[clip_id] = (time.perf_counter() - inicio) * 1000
        evidencia[clip_id] = resultado
        doble = doble or any(f.get('deteccion_restaurada') is not None
                             for f in resultado.get('fotogramas', []))
    clips_calibrados = frozenset(c for c in clips_ids if calibraciones.get(asignaciones.get(c)) is not None)
    metricas = resumir_evidencias(filas, evidencia, tiempos, clips_calibrados=clips_calibrados,
                                  esquema_postura=esquema)
    if sum(map(int, metricas['svm']['matriz'].flat)) != metricas['svm']['n']:
        raise AssertionError('La matriz SVM no coincide con el número de muestras')
    informe = crear_informe(metricas, salida, test_videos, doble=doble)
    if copiar_informe:
        destino = Path('informes')
        destino.mkdir(exist_ok=True)
        texto = informe.read_text(encoding='utf-8')
        for origen in ('matriz_svm.png', 'matriz_regla.png', 'histograma_nitidez.png'):
            nuevo = f'imagen_evaluacion_{origen}'
            shutil.copy2(Path(salida) / origen, destino / nuevo)
            texto = texto.replace(f']({origen})', f']({nuevo})')
        (destino / 'imagen_evaluacion.md').write_text(texto, encoding='utf-8')
    return informe


def main(argv=None):
    parser = argparse.ArgumentParser(description='Evaluación sin fuga de datos: solo videos de prueba.')
    parser.add_argument('--etiquetas', type=Path, default=Path('datos_propios/etiquetas.csv'))
    parser.add_argument('--clips', type=Path, default=Path('datos_propios/clips'))
    parser.add_argument('--clips-prueba', type=Path, default=Path('datos_propios/clips_prueba.txt'))
    camaras = parser.add_mutually_exclusive_group()
    camaras.add_argument('--camara', type=str, default=None)
    camaras.add_argument('--mapa-camaras', type=Path, help='JSON de clip_id a camara_id')
    parser.add_argument('--carpeta-calibraciones', type=Path, default=Path('configs/escena'))
    parser.add_argument('--modelo', type=Path, default=Path('runs/imagen/postura_svm.joblib'))
    parser.add_argument('--esquema-postura', choices=ESQUEMAS_POSTURA)
    parser.add_argument('--intervalo', type=float, default=0.5)
    parser.add_argument('--salida', type=Path, default=Path('runs/imagen/evaluacion'))
    parser.add_argument('--copiar-informe', action='store_true')
    args = parser.parse_args(argv)
    try:
        salida = ejecutar_evaluacion(etiquetas=args.etiquetas, clips=args.clips,
                                    clips_prueba=args.clips_prueba, camara=args.camara,
                                    modelo=args.modelo, intervalo=args.intervalo,
                                    salida=args.salida, copiar_informe=args.copiar_informe,
                                    mapa_camaras=args.mapa_camaras,
                                    carpeta_calibraciones=args.carpeta_calibraciones,
                                    esquema_postura=args.esquema_postura)
    except (FileNotFoundError, ValueError, OSError) as exc:
        parser.exit(2, f'Error: {exc}\n')
    print(f'Informe generado: {salida}')


if __name__ == '__main__':
    main()
