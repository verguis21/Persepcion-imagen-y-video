"""Revisión de clips en el panel v5. Un análisis de Imagen por vez."""
from io import BytesIO
import base64
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
from uuid import uuid4

import cv2
import numpy as np
from flask import current_app, jsonify, request, send_file

from .rutas import bp, _ANALISIS
from .modulo_imagen.evidencia import construir_evidencia, crear_enriquecedor, validar_evidencia


def contexto_disparo(datos):
    """Las cajas de /api/frame?overlay=0 describen solo el fotograma disparador."""
    if not isinstance(datos, dict):
        raise ValueError("Metadatos de Video inválidos")
    size = datos.get("size")
    if not isinstance(size, list) or len(size) != 2 or not all(
        type(v) is int and 0 < v <= 8192 for v in size
    ):
        raise ValueError("Dimensiones del disparador inválidas")
    fid = datos.get("frame_id")
    if not isinstance(fid, (str, int)) or not str(fid).isdigit() or len(str(fid)) > 20:
        raise ValueError("Identificador del disparador inválido")
    width, height = size
    boxes = []
    detections = datos.get("detections")
    if not isinstance(detections, list) or len(detections) > 200:
        raise ValueError("Lista de detecciones inválida")
    for detection in detections:
        if not isinstance(detection, dict):
            continue
        box = detection.get("bbox")
        if not isinstance(box, list) or len(box) != 4 or not all(
            type(v) in (float, int) and math.isfinite(v) and 0 <= v <= 1 for v in box
        ) or box[0] >= box[2] or box[1] >= box[3]:
            continue
        boxes.append({"clase": str(detection.get("class_name", ""))[:60],
                      "bbox_xyxy_px": [round(v * dim, 2) for v, dim in zip(box, size * 2)],
                      "track_id": detection.get("track_id")})
    return {"frame_id": str(fid), "ancho": width, "alto": height, "cajas": boxes}


def preparar_video(origen, destino, formato):
    """Normaliza el reloj del contenedor, incluso WebM de MediaRecorder sin índice."""
    import imageio_ffmpeg
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error",
           "-protocol_whitelist", "file,pipe", "-f", formato, "-i", str(origen),
           "-map", "0:v:0", "-an", "-t", "11", "-vf",
           "fps=10,scale=w='min(960,iw)':h='min(960,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
           "-c:v", "mjpeg", "-q:v", "3", str(destino)]
    try:
        subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE, timeout=35, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError("FFmpeg no está disponible en esta instancia.") from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError("El decodificador no terminó a tiempo. Prueba con un tramo más corto.") from exc
    except subprocess.CalledProcessError as exc:
        detalle = (exc.stderr or b"").decode("utf-8", errors="replace").lower()
        if "moov atom not found" in detalle:
            raise ValueError("El MP4 está incompleto o le falta el índice de video. Exporta una copia completa.") from exc
        if "matches no streams" in detalle or "does not contain any stream" in detalle:
            raise ValueError("El archivo no contiene una pista de video que se pueda analizar.") from exc
        raise ValueError("FFmpeg no pudo decodificar la pista. Prueba exportando el clip como MP4 con video H.264.") from exc


def intervalo_revision(valor):
    intervalos = {"1": 1.0, "0.2": 0.2}
    if valor not in intervalos:
        raise ValueError("El intervalo de revisión debe ser 1 s o 0,2 s.")
    return intervalos[valor]


def leer_fotogramas(archivos, duracion, intervalo):
    from .modulo_imagen.analizador_clip import tiempos_muestreo

    try:
        duracion = float(duracion)
    except (TypeError, ValueError) as exc:
        raise ValueError("La duración del video no es válida.") from exc
    if not math.isfinite(duracion) or not 0 < duracion <= 10.5:
        raise ValueError("Imagen admite clips de hasta 10,5 segundos.")
    tiempos = tiempos_muestreo(duracion, intervalo)
    if len(archivos) != len(tiempos):
        raise ValueError("Faltan fotogramas de este clip. Vuelve a enviarlo desde Video.")
    fotogramas = []
    for archivo in archivos:
        contenido = archivo.read(384 * 1024 + 1)
        if len(contenido) > 384 * 1024 or not contenido.startswith(b"\xff\xd8"):
            raise ValueError("El fotograma recibido no es un JPEG válido o pesa demasiado.")
        frame = cv2.imdecode(np.frombuffer(contenido, np.uint8), cv2.IMREAD_COLOR)
        if frame is None or max(frame.shape[:2]) > 960:
            raise ValueError("No se pudo leer el fotograma enviado por Video.")
        fotogramas.append(frame)
    return duracion, tiempos, fotogramas


def analizar_muestra(archivo, camara, zona=None, *, intervalo_s=1.0, muestra=None, nombre=None):
    from .modulo_imagen.analizador_clip import analizar_clip, analizar_fotogramas
    from .modulo_imagen.carteles import caja_de_cartel, cargar_referencia_cartel, localizar_cartel
    from .modulo_imagen.detector import detectar_imagen
    from .modulo_imagen.preprocesamiento import mapa_bordes, mejorar_imagen, vistas_calidad
    carpeta_referencias = os.environ.get("IMAGEN_CARPETA_CALIBRACIONES")
    referencia = (cargar_referencia_cartel(camara, carpeta_referencias)
                  if carpeta_referencias else None)
    if referencia is None and carpeta_referencias and camara == "archivo_local":
        referencia = cargar_referencia_cartel("laboratorio", carpeta_referencias)
    ruta_modelo = os.environ.get("IMAGEN_MODELO_POSTURA")
    modelo = None
    if ruta_modelo:
        from .modulo_imagen.clasificador_postura import cargar_modelo
        modelo = cargar_modelo(Path(ruta_modelo))
    clip_id = "clip-" + uuid4().hex[:12]
    cal = None
    if zona and (zona.has_stairs or zona.has_rails):
        segmentos = [[*a, *b] for linea in zona.pasamanos for a, b in zip(linea, linea[1:])]
        cal = {"ancho_ref": 1, "alto_ref": 1, "zona_escalones": zona.escalera, "pasamanos": segmentos}
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
        if muestra is None:
            origen = carpeta / "entrada"
            archivo.save(origen)
            extension = Path(archivo.filename or "").suffix.lower()
            formato = {".webm": "matroska", ".mp4": "mov", ".mov": "mov"}.get(extension)
            if not formato:
                raise ValueError("Selecciona un archivo MP4, MOV o WebM")
            ruta = carpeta / "analisis.avi"
            preparar_video(origen, ruta, formato)
        enriquecer = crear_enriquecedor(modelo_postura=modelo, calibracion=cal,
                                       referencia_cartel=referencia)
        muestras = []

        def vista(frame, *, bordes=False):
            alto, ancho = frame.shape[:2]
            escala = min(1, 640 / max(ancho, alto))
            mini = cv2.resize(frame, (max(1, round(ancho*escala)), max(1, round(alto*escala))))
            formato = ".png" if bordes else ".jpg"
            parametros = [] if bordes else [cv2.IMWRITE_JPEG_QUALITY, 78]
            ok, codificada = cv2.imencode(formato, mini, parametros)
            if not ok:
                raise ValueError("No se pudo preparar la vista del fotograma")
            mime = "png" if bordes else "jpeg"
            return f"data:image/{mime};base64," + base64.b64encode(codificada).decode("ascii")

        def comparar(original, dato):
            enriquecer(original, dato)
            zona_cartel = localizar_cartel(original, referencia)
            vistas = {"variantes": {}, "falsos_positivos": dato.get("falsos_positivos", [])}
            detecciones_originales = []
            umbral_canny = None
            for modo in ("original", "adaptativo", "gamma", "clahe"):
                imagen, meta = mejorar_imagen(original, modo=modo)
                if modo == "original" or meta["operaciones"]:
                    _, detecciones = detectar_imagen(imagen)
                else:
                    detecciones = detecciones_originales
                detecciones = [d for d in detecciones
                               if d["clase"] != "person" or not caja_de_cartel(d["bbox"], zona_cartel)]
                if modo == "original":
                    detecciones_originales = detecciones
                bordes, umbral_canny = mapa_bordes(imagen, umbral_alto=umbral_canny)
                vistas["variantes"][modo] = {"imagen": vista(imagen), "contornos": vista(bordes, bordes=True),
                                             "medidas": meta["despues"],
                                             "operaciones": meta["operaciones"], "detecciones": detecciones}
            mejora, contornos, calidad = vistas_calidad(original)
            vistas["calidad_adaptada"] = {"imagen": vista(mejora), "contornos": vista(contornos),
                                         "operaciones": calidad["operaciones"], "medidas": calidad["despues"]}
            muestras.append(vistas)

        if muestra is None:
            resultado, anotadas = analizar_clip(ruta, intervalo_s=intervalo_s, enriquecer=comparar,
                                               referencia_cartel=referencia)
        else:
            resultado, anotadas = analizar_fotogramas(
                nombre or "Video local", *muestra, enriquecer=comparar, referencia_cartel=referencia,
            )
        evidencia = construir_evidencia(resultado, clip_id=clip_id, camara_id=camara)
        if not evidencia["fotogramas"]:
            raise ValueError("No se pudo extraer ningún fotograma")
        if modelo is None:
            evidencia["limitaciones"].append("SVM sin pesos cargados. Se muestra la regla de pose.")
        if cal is None:
            evidencia["limitaciones"].append("Vista sin calibración aplicada. Pasamanos y zona no evaluables.")
        if muestra is None:
            evidencia["limitaciones"].append("El archivo de análisis está normalizado a 10 fps.")
        evidencia["limitaciones"].append("Los segundos se cuentan desde el inicio del clip.")
        validar_evidencia(evidencia)
        for foto, muestra, anotada in zip(evidencia["fotogramas"], muestras, anotadas, strict=True):
            pasamanos = (foto["escena"] or {}).get("pasamanos") or {}
            for x1, y1, x2, y2 in pasamanos.get("segmentos", []):
                cv2.line(anotada, (x1, y1), (x2, y2), (255, 230, 0), 2, cv2.LINE_AA)
            muestra["anotado"] = vista(anotada)
        return evidencia, muestras


@bp.post("/api/imagen/v1/revision")
def revision():
    archivo = request.files.get("clip")
    fotogramas = request.files.getlist("fotograma")
    motivo = request.form.get("motivo", "archivo")
    fuente = request.form.get("fuente", "archivo_local" if motivo == "archivo" else "camara_panel")
    if (archivo is None and not fotogramas) or (archivo is not None and fotogramas) or motivo not in ("manual", "senal_alta", "periodica", "archivo"):
        return jsonify(error="Falta el clip o el origen es inválido"), 400
    if fuente not in (("archivo_local",) if motivo == "archivo" else ("camara_panel", "video_local")):
        return jsonify(error="Origen del clip inválido"), 400
    if request.content_length and request.content_length > 18 * 1024 * 1024:
        return jsonify(error="El clip supera 18 MB"), 413
    if not _ANALISIS.acquire(blocking=False):
        return jsonify(error="Imagen está procesando otra muestra. Reintenta con este clip."), 409
    try:
        intervalo = intervalo_revision(request.form.get("intervalo_s", "1"))
        muestra = leer_fotogramas(fotogramas, request.form.get("duracion_s"), intervalo) if fotogramas else None
        modelo_celular = request.form.get("modelo_celular", "actual")
        pesos = {"actual": Path("models/imagen/celular_fpi.pt"),
                 "candidato": Path("models/imagen/celular_candidato.pt")}
        if modelo_celular not in pesos:
            raise ValueError("Peso de celular desconocido.")
        if modelo_celular == "candidato" and not pesos[modelo_celular].is_file():
            raise ValueError("El peso candidato no está instalado en este panel.")
        disparo = None
        zona = None
        if motivo != "archivo":
            datos = request.form.get("disparo", "")
            if motivo == "senal_alta" and not datos:
                raise ValueError("Falta el fotograma que disparó la señal alta.")
            if len(datos) > 65536:
                raise ValueError("Metadatos demasiado grandes")
            if datos:
                disparo = contexto_disparo(json.loads(datos))
            # La zona del panel corresponde exclusivamente a su cámara en vivo.
            if fuente == "camara_panel":
                zona = current_app.extensions["escaleras"].inferencer.engine.zone
        from .modulo_imagen.detector import _PESO_CELULAR
        token = _PESO_CELULAR.set(pesos[modelo_celular])
        try:
            evidencia, muestras = analizar_muestra(archivo, "archivo_local" if fuente == "video_local" else fuente,
                                                  zona, intervalo_s=intervalo, muestra=muestra,
                                                  nombre=(request.form.get("nombre") or "")[:240])
        finally:
            _PESO_CELULAR.reset(token)
        evidencia["clip"]["modelo_celular"] = modelo_celular if pesos[modelo_celular].is_file() else "general"
        return jsonify(evidencia=evidencia, muestras=muestras, enlace_video={
            "motivo": motivo, "disparo": disparo, "intervalo_s": intervalo, "fuente": fuente,
            "clip_id": evidencia["clip"]["clip_id"], "entrada": "fotogramas" if muestra else "archivo"})
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        current_app.logger.exception("Error al analizar el clip")
        return jsonify(error="No se pudo completar el análisis. Revisa los modelos y el registro del servidor."), 500
    finally:
        _ANALISIS.release()


@bp.post("/api/imagen/v1/reproduccion")
def preparar_reproduccion():
    """Devuelve una copia compatible con el navegador para la vista de Video."""
    archivo = request.files.get("clip")
    if archivo is None:
        return jsonify(error="Selecciona un video."), 400
    if request.content_length and request.content_length > 18 * 1024 * 1024:
        return jsonify(error="La conversión local admite archivos de hasta 18 MB."), 413
    formato = {".mp4": "mov", ".mov": "mov", ".webm": "matroska", ".mkv": "matroska"}.get(
        Path(archivo.filename or "").suffix.lower()
    )
    if formato is None:
        return jsonify(error="Formato de video no compatible."), 400

    import imageio_ffmpeg
    with tempfile.TemporaryDirectory() as tmp:
        entrada = Path(tmp) / "entrada"
        salida = Path(tmp) / "reproduccion.mp4"
        archivo.save(entrada)
        cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error",
               "-protocol_whitelist", "file,pipe", "-f", formato, "-i", str(entrada),
               "-map", "0:v:0", "-an", "-t", "60", "-vf",
               "scale=w='min(960,iw)':h='min(960,ih)':force_original_aspect_ratio=decrease:force_divisible_by=2",
               "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
               "-maxrate", "1500k", "-bufsize", "3000k", "-movflags", "+faststart", str(salida)]
        try:
            subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.PIPE, timeout=35, check=True)
        except (OSError, subprocess.SubprocessError):
            return jsonify(error="No se pudo preparar una copia reproducible."), 422
        return send_file(BytesIO(salida.read_bytes()), mimetype="video/mp4", max_age=0)
