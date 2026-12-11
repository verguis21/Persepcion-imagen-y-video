"""Regresiones del puente v5 (sin descargar pesos)."""
import json
from pathlib import Path
import pytest

from modulos.imagen.clips import contexto_disparo, intervalo_revision
from modulos.imagen.modulo_imagen.analizador_clip import tiempos_muestreo
from modulos.imagen.modulo_imagen.evidencia import validar_evidencia


def test_caja_en_pixeles_del_mismo_fotograma():
    ref = contexto_disparo({"frame_id": "41", "size": [640, 360],
        "detections": [{"class_name": "persona", "bbox": [.25,.25,.75,.75], "track_id": 9},
                       {"class_name": "sin_caja"}]})
    assert ref["frame_id"] == "41"
    assert ref["cajas"] == [{"clase": "persona", "bbox_xyxy_px": [160,90,480,270], "track_id": 9}]


def test_sin_identificador_no_se_puede_enlazar():
    with pytest.raises(ValueError):
        contexto_disparo({"frame_id": None, "size": [640,360], "detections": []})


def test_revision_detallada_muestrea_cada_dos_decimas():
    intervalo = intervalo_revision('0.2')
    assert tiempos_muestreo(1.01, intervalo) == [0, 0.2, 0.4, 0.6, 0.8, 1.0]
    assert intervalo_revision('1') == 1
    with pytest.raises(ValueError, match='intervalo'):
        intervalo_revision('0.01')


def test_caso_compartido_conserva_instantes_y_contrato():
    root = Path(__file__).resolve().parents[1]
    caso = json.loads((root / "modulos/imagen/static/caso-pasamano.json").read_text(encoding="utf8"))
    evidencia = caso["evidencia"]
    validar_evidencia(evidencia)
    assert evidencia["clip"]["clip_id"] == caso["enlace_video"]["clip_id"]
    assert [f["segundo_s"] for f in evidencia["fotogramas"]] == [0,1,2,3]
    assert len(caso["muestras"]) == len(evidencia["fotogramas"])
    assert all(set(m["variantes"]) == {"original","gamma","clahe","adaptativo"} for m in caso["muestras"])

