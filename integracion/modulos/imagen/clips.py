"""Revisión de clips en el panel v5. Un análisis de Imagen por vez."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
from uuid import uuid4

import cv2
from flask import current_app, jsonify, request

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
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise ValueError("No se pudo leer el clip. Prueba con MP4 o WebM.") from exc


def intervalo_revision(valor):
    intervalos = {"1": 1.0, "0.2": 0.2}
    if valor not in intervalos:
        raise ValueError("El intervalo de revisión debe ser 1 s o 0,2 s.")
    return intervalos[valor]


def fotograma_para_alerta(fotogramas):
    """Propone un indicio si la posición horizontal se repite en la misma región."""
    from .modulo_imagen.evidencia import _iou

    anterior = []
    for indice, cuadro in enumerate(fotogramas):
        horizontales = [p['bbox'] for p in cuadro['personas'] if p.get('bbox')
                        and p.get('postura_reglas_pose') == 'postura_horizontal_posible']
        if any(_iou(a, b) >= .30 for a in anterior for b in horizontales):
            return indice
        anterior = horizontales
    return None


def encolar_alerta_clip(archivo, evidencia, muestras):
    cola = os.environ.get("ALERTAS_COLA_LOCAL")
    if not cola:
        return None
    fotogramas = evidencia["fotogramas"]
    indice = fotograma_para_alerta(fotogramas)
    if indice is None:
        return {"estado": "sin_indicio"}

    from puente_alertas import encolar, id_evento
    import numpy as np

    jpg = base64.b64decode(muestras[indice]["anotado"].split(",", 1)[1])
    imagen = cv2.imdecode(np.frombuffer(jpg, dtype=np.uint8), cv2.IMREAD_COLOR)
    if imagen is None:
        raise ValueError("No se pudo recuperar la evidencia del clip")
    alto, ancho = imagen.shape[:2]
    mini = cv2.resize(imagen, (max(1, ancho // 7), max(1, alto // 7)), interpolation=cv2.INTER_AREA)
    imagen = cv2.resize(mini, (ancho, alto), interpolation=cv2.INTER_NEAREST)
    ok, jpg = cv2.imencode(".jpg", imagen, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        raise ValueError("No se pudo preparar el fotograma para la bandeja")
    archivo.stream.seek(0)
    huella = hashlib.sha256()
    for bloque in iter(lambda: archivo.stream.read(1024 * 1024), b""):
        huella.update(bloque)
    camara = os.environ.get("ALERTAS_CAMARA", "Cámara 1")
    identificador = id_evento(camara, "clip", huella.hexdigest())
    segundo = fotogramas[indice]["segundo_s"]
    encolar(cola, {"id": identificador, "camara": camara,
                   "ubicacion": os.environ.get("ALERTAS_UBICACION", "Escalera 1"),
                   "motivo": f"Indicio en clip · {segundo:.2f} s", "severidad": "media",
                   "ocurrio": datetime.now(timezone.utc).isoformat(), "origen": "video"}, jpg.tobytes())
    return {"estado": "encolada", "id": identificador, "segundo_s": segundo}


def analizar_muestra(archivo, camara, zona=None, *, intervalo_s=1.0):
    from .modulo_imagen.analizador_clip import analizar_clip
    from .modulo_imagen.carteles import caja_de_cartel, cargar_referencia_cartel, localizar_cartel
    from .modulo_imagen.detector import detectar_imagen
    from .modulo_imagen.preprocesamiento import mejorar_imagen, vistas_calidad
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
    if zona and zona.has_stairs:
        segmentos = [[*a, *b] for linea in zona.pasamanos for a, b in zip(linea, linea[1:])]
        cal = {"ancho_ref": 1, "alto_ref": 1, "zona_escalones": zona.escalera, "pasamanos": segmentos}
    with tempfile.TemporaryDirectory() as tmp:
        carpeta = Path(tmp)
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

        def vista(frame):
            alto, ancho = frame.shape[:2]
            escala = min(1, 640 / max(ancho, alto))
            mini = cv2.resize(frame, (max(1, round(ancho*escala)), max(1, round(alto*escala))))
            ok, jpg = cv2.imencode(".jpg", mini, [cv2.IMWRITE_JPEG_QUALITY, 78])
            if not ok:
                raise ValueError("No se pudo preparar la vista del fotograma")
            return "data:image/jpeg;base64," + base64.b64encode(jpg).decode("ascii")

        def comparar(original, dato):
            enriquecer(original, dato)
            zona_cartel = localizar_cartel(original, referencia)
            vistas = {"variantes": {}, "falsos_positivos": dato.get("falsos_positivos", [])}
            detecciones_originales = []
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
                vistas["variantes"][modo] = {"imagen": vista(imagen), "medidas": meta["despues"],
                                             "operaciones": meta["operaciones"], "detecciones": detecciones}
            mejora, contornos, calidad = vistas_calidad(original)
            vistas["calidad_adaptada"] = {"imagen": vista(mejora), "contornos": vista(contornos),
                                         "operaciones": calidad["operaciones"], "medidas": calidad["despues"]}
            muestras.append(vistas)

        resultado, anotadas = analizar_clip(ruta, intervalo_s=intervalo_s, enriquecer=comparar,
                                           referencia_cartel=referencia)
        evidencia = construir_evidencia(resultado, clip_id=clip_id, camara_id=camara)
        if not evidencia["fotogramas"]:
            raise ValueError("No se pudo extraer ningún fotograma")
        if modelo is None:
            evidencia["limitaciones"].append("SVM sin pesos cargados. Se muestra la regla de pose.")
        if cal is None:
            evidencia["limitaciones"].append("Vista sin calibración aplicada. Pasamanos y zona no evaluables.")
        evidencia["limitaciones"].append("El archivo de análisis está normalizado a 10 fps. Los segundos se cuentan desde el inicio del clip.")
        validar_evidencia(evidencia)
        for muestra, anotada in zip(muestras, anotadas):
            muestra["anotado"] = vista(anotada)
        return evidencia, muestras


@bp.post("/api/imagen/v1/revision")
def revision():
    archivo = request.files.get("clip")
    motivo = request.form.get("motivo", "archivo")
    if archivo is None or motivo not in ("manual", "senal_alta", "archivo"):
        return jsonify(error="Falta el clip o el origen es inválido"), 400
    if request.content_length and request.content_length > 18 * 1024 * 1024:
        return jsonify(error="El clip supera 18 MB"), 413
    if not _ANALISIS.acquire(blocking=False):
        return jsonify(error="Imagen está procesando otra muestra. Reintenta con este clip."), 409
    try:
        intervalo = intervalo_revision(request.form.get("intervalo_s", "1"))
        disparo = None
        zona = None
        if motivo != "archivo":
            datos = request.form.get("disparo", "")
            if len(datos) > 65536:
                raise ValueError("Metadatos demasiado grandes")
            disparo = contexto_disparo(json.loads(datos))
            # La zona del panel corresponde exclusivamente a su cámara en vivo.
            zona = current_app.extensions["escaleras"].inferencer.engine.zone
        evidencia, muestras = analizar_muestra(archivo, "archivo_local" if disparo is None else "camara_panel",
                                              zona, intervalo_s=intervalo)
        aviso = None
        if motivo == "archivo":
            try:
                aviso = encolar_alerta_clip(archivo, evidencia, muestras)
            except Exception:
                current_app.logger.exception("No se pudo encolar la evidencia del clip")
                aviso = {"estado": "error"}
        return jsonify(evidencia=evidencia, muestras=muestras, enlace_video={
            "motivo": motivo, "disparo": disparo, "intervalo_s": intervalo,
            "clip_id": evidencia["clip"]["clip_id"], "alerta_web": aviso})
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        current_app.logger.exception("Error al analizar el clip")
        return jsonify(error="No se pudo completar el análisis. Revisa los modelos y el registro del servidor."), 500
    finally:
        _ANALISIS.release()

