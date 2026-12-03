"""Ruta POST /api/imagen/v1/evidencia con el cliente de Flask, sin YOLO."""
import io
import json
import sys
import types
from pathlib import Path

import pytest

pytest.importorskip('flask')
from app.servidor_imagen_integrado import app

FIXTURE = json.loads((Path(__file__).parent / 'fixtures' / 'evidencia_ejemplo.json').read_text(encoding='utf-8'))


@pytest.fixture
def web():
    app.config['TESTING'] = True
    return app.test_client()


@pytest.fixture
def evidencia_falsa(monkeypatch):
    vistos = []
    real = sys.modules.get('app.modulo_imagen.evidencia')
    falso = types.ModuleType('app.modulo_imagen.evidencia')
    def evidencia_de_clip(ruta, **kwargs):
        ruta = Path(ruta)
        assert ruta.exists()
        vistos.append((ruta, kwargs))
        salida = json.loads(json.dumps(FIXTURE))
        salida['clip']['clip_id'] = kwargs['clip_id']
        return salida
    falso.evidencia_de_clip = evidencia_de_clip
    monkeypatch.setitem(sys.modules, falso.__name__, falso)
    yield vistos
    if real is not None:
        sys.modules['app.modulo_imagen.evidencia'] = real


def _peticion(nombre='incidente.avi', **extra):
    datos = {'clip': (io.BytesIO(b'contenido_ficticio'), nombre),
             'metadatos': json.dumps({'clip_id': 'g2_1117_a1_celular_02', 'camara_id': 'escalera_g'})}
    datos.update(extra)
    return datos


def test_evidencia_responde_el_contrato_y_borra_el_temporal(web, evidencia_falsa):
    resp = web.post('/api/imagen/v1/evidencia', data=_peticion(), content_type='multipart/form-data')
    assert resp.status_code == 200
    assert resp.json['schema_version'] == 'imagen-evidencia-1.0'
    assert resp.json['clip']['clip_id'] == 'g2_1117_a1_celular_02'
    ruta, kwargs = evidencia_falsa[0]
    assert not ruta.exists()
    assert kwargs['camara_id'] == 'escalera_g' and kwargs['calibracion'] is None


def test_evidencia_rechaza_extension_e_intervalo(web, evidencia_falsa):
    assert web.post('/api/imagen/v1/evidencia', data=_peticion(nombre='nota.txt'),
                    content_type='multipart/form-data').status_code == 400
    assert web.post('/api/imagen/v1/evidencia', data=_peticion(intervalo_s='9'),
                    content_type='multipart/form-data').status_code == 400
    assert evidencia_falsa == []


def test_evidencia_utiliza_modelo_y_calibracion_configurados(web, evidencia_falsa, monkeypatch, tmp_path):
    from app.modulo_imagen import clasificador_postura

    ruta = tmp_path / 'piloto.joblib'
    modelo = object()
    def cargar(ruta_modelo):
        assert ruta_modelo == ruta
        return modelo

    calibracion = {'camara_id': 'escalera_g'}
    (tmp_path / 'escalera_g.json').write_text(json.dumps(calibracion), encoding='utf-8')
    monkeypatch.setattr(clasificador_postura, 'cargar_modelo', cargar)
    monkeypatch.setitem(app.config, 'IMAGEN_MODELO_POSTURA', str(ruta))
    monkeypatch.setitem(app.config, 'IMAGEN_CARPETA_CALIBRACIONES', tmp_path)
    resp = web.post('/api/imagen/v1/evidencia', data=_peticion(), content_type='multipart/form-data')

    assert resp.status_code == 200
    _, kwargs = evidencia_falsa[0]
    assert kwargs['modelo_postura'] is modelo
    assert kwargs['calibracion'] == calibracion
    assert kwargs['registro_modelo'] == ruta.with_suffix('.json')


def test_evidencia_rechaza_identificador_de_camara_con_separadores(web, evidencia_falsa):
    datos = _peticion(metadatos=json.dumps({'clip_id': 'demo', 'camara_id': 'grupo/escalera'}))
    resp = web.post('/api/imagen/v1/evidencia', data=datos, content_type='multipart/form-data')
    assert resp.status_code == 400
    assert evidencia_falsa == []
