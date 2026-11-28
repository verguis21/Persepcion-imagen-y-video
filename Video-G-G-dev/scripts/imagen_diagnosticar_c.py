"""Auditoría reproducible para el integrante C: videos, CSV y cobertura.

No entrena, no crea etiquetas automáticas y no necesita Ultralytics.

Uso desde Video-G-G-dev:
  python -m scripts.imagen_diagnosticar_c
  python -m scripts.imagen_diagnosticar_c --etiquetas datos_propios/etiquetas.csv
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import cv2

from app.modulo_imagen.clasificador_postura import CLASES
from scripts.imagen_preparar_etiquetado import EXTENSIONES_VIDEO, leer_etiquetas

MARCADOR_FALSO_POSITIVO = '[FALSO_POSITIVO]'

CAMPOS_PERSONA = ('postura', 'objeto_en_mano', 'toca_pasamanos', 'calidad_visual')
VALORES = {
    'postura': set(CLASES) | {'no_se_ve'},
    'objeto_en_mano': {'ninguno', 'celular', 'otro'},
    'toca_pasamanos': {'si', 'no', 'no_se_ve'},
    'calidad_visual': {'nitida', 'borrosa', 'oscura'},
}


def inventariar_videos(directorio: Path) -> list[dict]:
    """Solo lee metadatos; no decodifica todos los cuadros ni modifica videos."""
    directorio = Path(directorio)
    if not directorio.is_dir():
        raise FileNotFoundError(f'No existe la carpeta de grabaciones: {directorio}')
    archivos = sorted(p for p in directorio.iterdir()
                      if p.is_file() and p.suffix.lower() in EXTENSIONES_VIDEO)
    inventario = []
    for ruta in archivos:
        cap = cv2.VideoCapture(str(ruta))
        fps = float(cap.get(cv2.CAP_PROP_FPS)) if cap.isOpened() else 0
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if cap.isOpened() else 0
        cap.release()
        if fps <= 0 or not math.isfinite(fps) or frames <= 0:
            inventario.append({'archivo': ruta.name, 'error': 'no se puede leer el video'})
        else:
            inventario.append({'archivo': ruta.name, 'duracion_s': round(frames/fps, 2),
                               'fps': round(fps, 2), 'frames': frames})
    return inventario


def auditar_etiquetas(filas: list[dict], fotogramas: Path) -> dict:
    """Verifica etiquetas y separación sin asumir que el detector haya acertado."""
    errores = []
    personas = [f for f in filas if f.get('tipo_fila') == 'persona']
    cuadros = [f for f in filas if f.get('tipo_fila') == 'fotograma']
    falsos_positivos = [f for f in personas if MARCADOR_FALSO_POSITIVO in (f.get('notas') or '')]
    validas = [f for f in personas if MARCADOR_FALSO_POSITIVO not in (f.get('notas') or '')]
    contador = Counter((f.get('postura') or '').strip() for f in validas)
    grupos_por_clase = defaultdict(set)
    vistas = set()
    archivos_faltantes = set()
    for pos, fila in enumerate(filas, start=2):
        clave = (fila.get('clip_id'), fila.get('fotograma'),
                 fila.get('tipo_fila'), fila.get('detection_id'),
                 str(fila.get('bbox')))
        if clave in vistas:
            errores.append(f'Fila {pos}: posible duplicado: {fila.get("clip_id")} / {fila.get("fotograma")}')
        vistas.add(clave)
        ruta = fotogramas / str(fila.get('clip_id', '')) / str(fila.get('fotograma', ''))
        if not ruta.is_file():
            archivos_faltantes.add(str(ruta))
        if fila.get('tipo_fila') == 'persona':
            if MARCADOR_FALSO_POSITIVO in (fila.get('notas') or ''):
                if str(fila.get('postura') or '').strip():
                    errores.append(f'Fila {pos}: falso positivo con postura; debe quedar sin postura')
                continue
            for campo in CAMPOS_PERSONA:
                valor = str(fila.get(campo) or '').strip()
                if valor and valor not in VALORES[campo]:
                    errores.append(f'Fila {pos}: {campo}={valor!r} no es válido')
            postura = str(fila.get('postura') or '').strip()
            if postura in CLASES:
                grupos_por_clase[postura].add(str(fila.get('video_origen')))
            if not fila.get('bbox'):
                errores.append(f'Fila {pos}: persona sin bbox; requiere corrección')
        elif fila.get('tipo_fila') == 'fotograma':
            for campo in ('personas_reales', 'celulares_reales'):
                valor = fila.get(campo)
                if valor is not None and (not isinstance(valor, int) or valor < 0):
                    errores.append(f'Fila {pos}: {campo} debe ser entero >= 0')
        else:
            errores.append(f'Fila {pos}: tipo_fila inválido')
    sin_completar_persona = sum(any(not str(f.get(c) or '').strip() for c in CAMPOS_PERSONA)
                              for f in validas)
    sin_completar_conteos = sum(f.get('personas_reales') is None or
                                f.get('celulares_reales') is None for f in cuadros)
    videos = {str(f.get('video_origen')) for f in filas if f.get('video_origen')}
    suficientes_clases = all(len(grupos_por_clase.get(c, set())) >= 2 for c in CLASES)
    listo = (bool(personas) and not sin_completar_persona and not sin_completar_conteos
             and not archivos_faltantes and not errores and len(videos) >= 2
             and len({c for c in CLASES if contador.get(c, 0)}) >= 2)
    return {
        'filas_totales': len(filas), 'fotogramas': len(cuadros), 'filas_persona': len(personas),
        'falsos_positivos': len(falsos_positivos),
        'videos_originales_en_csv': len(videos),
        'posturas': {c: int(contador.get(c, 0)) for c in (*CLASES, 'no_se_ve')},
        'sin_etiqueta_postura': int(contador.get('', 0)),
        'personas_con_campos_pendientes': sin_completar_persona,
        'fotogramas_con_conteos_pendientes': sin_completar_conteos,
        'videos_por_postura': {c: len(grupos_por_clase.get(c, set())) for c in CLASES},
        'todas_posturas_en_dos_videos': suficientes_clases,
        'archivos_fotograma_faltantes': sorted(archivos_faltantes),
        'errores': errores, 'apto_para_entrenar': listo,
    }


def informe(inventario: list[dict], auditoria: dict | None) -> str:
    duracion = sum(v.get('duracion_s', 0) for v in inventario)
    lineas = ['# Diagnóstico de datos — integrante C', '',
              'Este reporte NO es una medición de precisión; no contiene etiquetas predichas.', '',
              f'- Videos encontrados: **{len(inventario)}**.',
              f'- Duración acumulada: **{duracion:.1f} segundos**.',
              f'- Videos sin lectura: **{sum(bool(v.get("error")) for v in inventario)}**.', '',
              '## Inventario', '', '| Video original | Duración (s) | Estado |',
              '|---|---:|---|']
    for video in inventario:
        lineas.append(f'| {video["archivo"].replace("|", "_")} | '
                      f'{video.get("duracion_s", "—")} | {video.get("error", "legible")} |')
    lineas += ['', '## Etiquetado']
    if auditoria is None:
        lineas += ['', '**Pendiente:** todavía no existe `datos_propios/etiquetas.csv`. '
                   'Generarlo usando YOLO y revisar manualmente cada foto.']
    else:
        lineas += ['', f'- Fotogramas en CSV: **{auditoria["fotogramas"]}**.',
                   f'- Filas de personas: **{auditoria["filas_persona"]}**.',
                   f'- Detecciones marcadas como falso positivo (excluidas de postura): **{auditoria["falsos_positivos"]}**.',
                   f'- Personas con campos pendientes: **{auditoria["personas_con_campos_pendientes"]}**.',
                   f'- Fotogramas sin conteos humanos: **{auditoria["fotogramas_con_conteos_pendientes"]}**.',
                   f'- Videos originales del CSV: **{auditoria["videos_originales_en_csv"]}**.', '',
                   '| Postura | Personas etiquetadas | Videos de origen distintos |',
                   '|---|---:|---:|']
        for clase in CLASES:
            lineas.append(f'| {clase} | {auditoria["posturas"][clase]} | {auditoria["videos_por_postura"][clase]} |')
        lineas += [f'| no_se_ve (excluida del SVM) | {auditoria["posturas"]["no_se_ve"]} | — |',
                   '', f'- Fotogramas faltantes: **{len(auditoria["archivos_fotograma_faltantes"])}**.',
                   f'- Problemas de validación: **{len(auditoria["errores"])}**.',
                   f'- Cumple requisitos mínimos para entrenar: **{"SÍ" if auditoria["apto_para_entrenar"] else "NO"}**.',
                   f'- Cobertura recomendable (cada postura en dos videos): **{"SÍ" if auditoria["todas_posturas_en_dos_videos"] else "NO"}**.']
        if auditoria['errores']:
            lineas += ['', '### Errores de validación', ''] + [f'- {s}' for s in auditoria['errores'][:30]]
    lineas += ['', '## Próximos pasos', '',
               '1. Si falta `etiquetas.csv`: ejecutar `imagen_preparar_etiquetado` sobre las 14 grabaciones.',
               '2. Completar etiquetas reales, cajas y conteos: NO inventar categorías.',
               '3. Obtener variedad por postura/video. Solo entonces entrenar con separación por video.',
               '4. Evaluar únicamente videos reservados, reportando métricas y errores.', '']
    return '\n'.join(lineas)


def main(argv=None):
    ap = argparse.ArgumentParser(description='Diagnóstico de datos para la parte C, sin YOLO.')
    ap.add_argument('--videos', type=Path, default=Path('datasets/escaleras/raw/videos'))
    ap.add_argument('--etiquetas', type=Path, default=Path('datos_propios/etiquetas.csv'))
    ap.add_argument('--fotogramas', type=Path, default=Path('datos_propios/fotogramas'))
    ap.add_argument('--informe', type=Path, default=Path('informes/parte_c_diagnostico.md'))
    args = ap.parse_args(argv)
    inventario = inventariar_videos(args.videos)
    if not inventario:
        ap.exit(2, f'Error: no hay videos compatibles en {args.videos}\n')
    try:
        auditoria = auditar_etiquetas(leer_etiquetas(args.etiquetas), args.fotogramas) if args.etiquetas.exists() else None
    except (ValueError, OSError) as e:
        ap.exit(2, f'Error: {e}\n')
    args.informe.parent.mkdir(parents=True, exist_ok=True)
    args.informe.write_text(informe(inventario, auditoria), encoding='utf-8')
    print(json.dumps({'videos': len(inventario), 'duracion_s': round(sum(v.get('duracion_s', 0) for v in inventario), 1),
                      'etiquetas_encontradas': auditoria is not None,
                      'apto_para_entrenar': (auditoria or {}).get('apto_para_entrenar'),
                      'informe': str(args.informe)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
