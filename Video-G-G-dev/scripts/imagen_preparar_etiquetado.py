"""Paso 2 / integrante C: videos propios -> clips, fotogramas y CSV de etiquetado.

Ejemplo desde la raíz Video-G-G-dev:
    python -m scripts.imagen_preparar_etiquetado datos_propios/videos --fps 2

El detector NO asigna etiquetas verdaderas: una persona debe revisar las imágenes.
Ningún modelo YOLO se importa al ejecutar --help ni al usar los auxiliares.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
from pathlib import Path
from typing import Callable

import cv2

COLUMNAS = [
    'clip_id', 'video_origen', 'fotograma', 'segundo_s', 'tipo_fila',
    'detection_id', 'origen', 'bbox', 'personas_reales', 'celulares_reales',
    'postura', 'objeto_en_mano', 'toca_pasamanos', 'calidad_visual', 'notas',
]
EXTENSIONES_VIDEO = {'.mp4', '.avi', '.mov', '.mkv', '.webm', '.m4v'}


def iou(a, b) -> float:
    """Intersección sobre unión de dos cajas XYXY; 0 si no hay área válida."""
    if a is None or b is None or len(a) != 4 or len(b) != 4:
        return 0.0
    try:
        ax1, ay1, ax2, ay2 = map(float, a)
        bx1, by1, bx2, by2 = map(float, b)
    except (TypeError, ValueError):
        return 0.0
    if not all(map(math.isfinite, (ax1, ay1, ax2, ay2, bx1, by1, bx2, by2))):
        return 0.0
    if ax2 <= ax1 or ay2 <= ay1 or bx2 <= bx1 or by2 <= by1:
        return 0.0
    izquierda, arriba = max(ax1, bx1), max(ay1, by1)
    derecha, abajo = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, derecha - izquierda) * max(0.0, abajo - arriba)
    union = (ax2-ax1)*(ay2-ay1) + (bx2-bx1)*(by2-by1) - inter
    return float(inter / union) if union > 0 else 0.0


def leer_etiquetas(ruta: str | Path) -> list[dict]:
    """Lee el CSV con tipos correctos; celdas numéricas vacías -> None.

    Los demás campos se conservan como texto para poder etiquetar en Excel.
    """
    with Path(ruta).open('r', newline='', encoding='utf-8-sig') as archivo:
        lector = csv.DictReader(archivo)
        faltantes = [c for c in COLUMNAS if c not in (lector.fieldnames or [])]
        if faltantes:
            raise ValueError(f'Columnas faltantes en etiquetas.csv: {faltantes}')
        resultado = []
        for numero, fila in enumerate(lector, start=2):
            for columna in ('detection_id', 'personas_reales', 'celulares_reales'):
                valor = (fila.get(columna) or '').strip()
                try:
                    fila[columna] = int(valor) if valor else None
                except ValueError as exc:
                    raise ValueError(f'Fila {numero}: {columna} debe ser entero') from exc
            valor_tiempo = (fila.get('segundo_s') or '').strip()
            try:
                fila['segundo_s'] = float(valor_tiempo) if valor_tiempo else None
                if fila['segundo_s'] is not None and not math.isfinite(fila['segundo_s']):
                    raise ValueError()
            except ValueError as exc:
                raise ValueError(f'Fila {numero}: segundo_s no es un número válido') from exc
            texto_bbox = (fila.get('bbox') or '').strip()
            try:
                bbox = json.loads(texto_bbox) if texto_bbox else None
                if bbox is not None:
                    if not isinstance(bbox, list) or len(bbox) != 4:
                        raise ValueError('la caja debe tener cuatro coordenadas')
                    bbox = [float(n) for n in bbox]
                    if not all(math.isfinite(n) for n in bbox):
                        raise ValueError('coordenadas no finitas')
                fila['bbox'] = bbox
            except (ValueError, TypeError) as exc:
                raise ValueError(f'Fila {numero}: bbox debe ser JSON [x1,y1,x2,y2]') from exc
            resultado.append(fila)
    return resultado


def emparejar_por_iou(bbox, filas: list[dict], umbral: float = 0.5) -> dict | None:
    """Mejor coincidencia con una fila persona, independientemente del ID YOLO."""
    mejor_fila, mejor_valor = None, float(umbral)
    for fila in filas:
        if fila.get('tipo_fila') != 'persona':
            continue
        otra = fila.get('bbox')
        if isinstance(otra, str):
            try:
                otra = json.loads(otra)
            except ValueError:
                continue
        valor = iou(bbox, otra)
        if valor >= mejor_valor and (mejor_fila is None or valor > mejor_valor):
            mejor_fila, mejor_valor = fila, valor
    return mejor_fila


def _metadatos_video(ruta: Path):
    cap = cv2.VideoCapture(str(ruta))
    if not cap.isOpened():
        raise ValueError(f'No se puede abrir el video: {ruta}')
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alto = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not (fps > 0 and math.isfinite(fps) and total > 0 and ancho > 0 and alto > 0):
        cap.release()
        raise ValueError(f'FPS, duración o dimensiones inválidos: {ruta}')
    return cap, fps, total, (ancho, alto)


def _segmentar_video(ruta: Path, destino: Path, segmento_s: float) -> list[tuple[Path, str]]:
    """Devuelve (ruta_clip, nombre_video_original), sin separar grupos de origen."""
    cap, fps, total, tam = _metadatos_video(ruta)
    origen = ruta.stem
    try:
        if total / fps <= segmento_s + 1e-6:
            salida = destino / f'{origen}.mp4'
            if ruta.resolve() != salida.resolve():
                # Los clips en origen ajeno pueden contener códecs distintos; copiar
                # permite preservar el video sin recompresión para la extracción.
                salida = destino / f'{origen}{ruta.suffix.lower()}'
                shutil.copy2(ruta, salida)
            return [(salida, origen)]

        tam_clip = max(1, int(math.floor(segmento_s * fps + 1e-6)))
        cortes = []
        for inicio in range(0, total, tam_clip):
            fin = min(inicio + tam_clip, total)
            if (fin - inicio) / fps < 2.0:
                continue
            cortes.append((inicio, fin))
        clips = []
        for i, (inicio, fin) in enumerate(cortes, start=1):
            salida = destino / f'{origen}_s{i:02d}.mp4'
            writer = cv2.VideoWriter(str(salida), cv2.VideoWriter_fourcc(*'mp4v'), fps, tam)
            if not writer.isOpened():
                raise OSError(f'No se puede escribir el clip: {salida}')
            try:
                cap.set(cv2.CAP_PROP_POS_FRAMES, inicio)
                escritos = 0
                for _ in range(inicio, fin):
                    ok, frame = cap.read()
                    if not ok:
                        raise OSError(f'Video cortado inesperadamente en {ruta.name}')
                    writer.write(frame)
                    escritos += 1
            finally:
                writer.release()
            if escritos == 0:
                raise ValueError(f'Clip vacío: {salida}')
            clips.append((salida, origen))
        return clips
    finally:
        cap.release()


def _fotogramas(clip: Path, carpeta: Path, fps_muestreo: float):
    """Extrae instantes únicos con el tiempo real de la trama (no tiempo ideal)."""
    cap, fps_real, total, _ = _metadatos_video(clip)
    carpeta.mkdir(parents=True, exist_ok=True)
    try:
        posiciones = sorted({min(total - 1, int(round(i * fps_real / fps_muestreo)))
                             for i in range(int(math.ceil((total / fps_real) * fps_muestreo - 1e-8)))})
        for indice, posicion in enumerate(posiciones, start=1):
            cap.set(cv2.CAP_PROP_POS_FRAMES, posicion)
            ok, frame = cap.read()
            if not ok or frame is None:
                raise ValueError(f'No se pudo decodificar {clip.name}, frame {posicion}')
            nombre = f'frame_{indice:03d}.jpg'
            if not cv2.imwrite(str(carpeta / nombre), frame, [cv2.IMWRITE_JPEG_QUALITY, 95]):
                raise OSError(f'No se pudo guardar {carpeta / nombre}')
            # Analizar exactamente la imagen guardada para que bbox/etiqueta
            # coincidan con los píxeles que verá quien etiqueta y entrena.
            frame_guardado = cv2.imread(str(carpeta / nombre))
            if frame_guardado is None:
                raise OSError(f'No se pudo releer {carpeta / nombre}')
            yield nombre, round(posicion / fps_real, 3), frame_guardado
    finally:
        cap.release()


def preparar_etiquetado(
    carpeta_videos: Path, salida: Path, *, fps: float = 2.0,
    segmento_s: float = 10.0, modo: str = 'adaptativo', sobrescribir: bool = False,
    analizar: Callable | None = None,
) -> dict:
    """Ejecuta la preparación. `analizar` permite pruebas sin modelos YOLO.

    No se eliminan videos propios. Sobrescribir solo habilita reemplazar el
    CSV; no usarlo cuando ya se haya etiquetado manualmente.
    """
    carpeta_videos, salida = Path(carpeta_videos), Path(salida)
    if fps <= 0 or not math.isfinite(fps) or segmento_s < 2 or not math.isfinite(segmento_s):
        raise ValueError('Se requiere --fps > 0 y --segmento-s >= 2')
    csv_destino = salida / 'etiquetas.csv'
    if csv_destino.exists() and not sobrescribir:
        raise FileExistsError(f'Ya existe {csv_destino}. Para proteger etiquetas, no se sobrescribe; usa --sobrescribir solo si realmente quieres empezar de nuevo.')

    clips_dir = salida / 'clips'
    lista_originales = (sorted(p for p in carpeta_videos.iterdir()
                              if p.is_file() and p.suffix.lower() in EXTENSIONES_VIDEO)
                       if carpeta_videos.is_dir() else [])
    if not lista_originales and not clips_dir.is_dir():
        raise FileNotFoundError(f'No hay videos en {carpeta_videos}, ni clips en {clips_dir}')

    clips = []
    if lista_originales:
        # Evita que dos videos con el mismo stem se sobrescriban silenciosamente.
        nombres = [p.stem for p in lista_originales]
        if len(nombres) != len(set(nombres)):
            raise ValueError('Hay videos originales con igual nombre sin extensión')
        clips_dir.mkdir(parents=True, exist_ok=True)
        for ruta in lista_originales:
            clips.extend(_segmentar_video(ruta, clips_dir, segmento_s))
    else:
        # Sin la carpeta original no puede saberse si *_s01, *_s02 vienen
        # del mismo video. Se avisa al usuario: debe preservar video_origen.
        print('AVISO: solo hay clips; se tratará cada clip como video_origen independiente.')
        clips = [(p, p.stem) for p in sorted(clips_dir.iterdir())
                 if p.is_file() and p.suffix.lower() in EXTENSIONES_VIDEO]
    if not clips:
        raise FileNotFoundError('No se encontraron clips válidos para analizar')

    if analizar is None:
        # Se difiere esta importación porque carga modelos YOLO reales.
        from app.modulo_imagen.analisis_tiempo_real import analizar_frame
        analizar = analizar_frame

    filas = []
    cantidad_frames, cantidad_personas = 0, 0
    for ruta_clip, video_origen in clips:
        clip_id = ruta_clip.stem
        destino_frames = salida / 'fotogramas' / clip_id
        for nombre, segundo, frame in _fotogramas(ruta_clip, destino_frames, fps):
            dato, _ = analizar(frame, modo=modo)
            base = dict.fromkeys(COLUMNAS, '')
            base.update(clip_id=clip_id, video_origen=video_origen,
                        fotograma=nombre, segundo_s=segundo,
                        tipo_fila='fotograma')
            filas.append(base)
            cantidad_frames += 1
            personas = [(p, 'yolo') for p in (dato.get('personas') or [])]
            personas += [(p, 'solo_pose') for p in (dato.get('poses_sin_asociar') or [])]
            for persona, origen in personas:
                bbox = persona.get('bbox')
                if bbox is None or len(bbox) != 4:
                    continue
                fila = dict.fromkeys(COLUMNAS, '')
                fila.update(clip_id=clip_id, video_origen=video_origen,
                            fotograma=nombre, segundo_s=segundo,
                            tipo_fila='persona', origen=origen,
                            detection_id=(persona.get('detection_id', '') if origen == 'yolo' else ''),
                            bbox=json.dumps([float(x) for x in bbox]))
                filas.append(fila)
                cantidad_personas += 1

    # Escribe temporal y reemplaza solo cuando todos los fotogramas salieron bien.
    salida.mkdir(parents=True, exist_ok=True)
    temporal = csv_destino.with_suffix('.csv.tmp')
    try:
        with temporal.open('w', newline='', encoding='utf-8-sig') as archivo:
            writer = csv.DictWriter(archivo, fieldnames=COLUMNAS)
            writer.writeheader()
            writer.writerows(filas)
        temporal.replace(csv_destino)
    finally:
        temporal.unlink(missing_ok=True)
    resumen = dict(videos_originales=len({nombre for _, nombre in clips}),
                   clips=len(clips), fotogramas=cantidad_frames,
                   filas_persona=cantidad_personas, csv=str(csv_destino))
    return resumen


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description='Parte C: preparar clips, fotos y CSV de etiquetas sin inventar respuestas.')
    ap.add_argument('videos', type=Path, nargs='?', default=Path('datos_propios/videos'),
                    help='Carpeta con los videos originales')
    ap.add_argument('--segmento-s', type=float, default=10.0,
                    help='Duración máxima por clip, segundos (por defecto 10)')
    ap.add_argument('--fps', type=float, default=2.0,
                    help='Fotogramas por segundo para etiquetar (por defecto 2)')
    ap.add_argument('--salida', type=Path, default=Path('datos_propios'))
    ap.add_argument('--modo', default='adaptativo')
    ap.add_argument('--sobrescribir', action='store_true',
                    help='ATENCIÓN: reemplaza el CSV de etiquetas ya existente')
    args = ap.parse_args(argv)
    try:
        resumen = preparar_etiquetado(args.videos, args.salida, fps=args.fps,
                                      segmento_s=args.segmento_s, modo=args.modo,
                                      sobrescribir=args.sobrescribir)
    except (FileExistsError, FileNotFoundError, ValueError, OSError) as exc:
        ap.exit(2, f'Error: {exc}\n')
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    if resumen['videos_originales'] < 8:
        print('AVISO: menos de 8 videos originales; conviene aumentar la variedad.')
    print('Pendiente: etiquetar MANUALMENTE postura, objetos, pasamanos, calidad y conteos.')


if __name__ == '__main__':
    main()
