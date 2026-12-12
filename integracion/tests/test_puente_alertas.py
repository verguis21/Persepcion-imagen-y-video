import base64
from io import BytesIO
import json
from datetime import datetime, timezone
from urllib.error import URLError

import puente_alertas as puente
import cv2
from flask import Flask
import numpy as np

from modulos.imagen import clips
from modulos.imagen.clips import fotograma_para_alerta


def test_reintento_conserva_el_evento_y_limpia_la_foto_tras_acuse(tmp_path, monkeypatch):
    ruta = tmp_path / 'cola.db'
    evento = {'id': 'prueba-1', 'origen': 'prueba'}
    puente.encolar(ruta, evento, b'jpeg de prueba')
    puente.encolar(ruta, evento, b'duplicado')
    peticiones = []

    def pedir(url, headers, cuerpo, **kwargs):
        peticiones.append(cuerpo)
        if len(peticiones) == 1:
            raise URLError('sin conexión')
        return b'{"id":"prueba-1","creado":false}'

    monkeypatch.setattr(puente, 'pedir', pedir)
    puente.entregar(ruta, 'https://ejemplo.invalid', 'token')
    with puente.base(ruta) as db:
        assert db.execute('SELECT foto, intentos, enviado FROM cola').fetchall() == [(b'jpeg de prueba', 1, 0)]
        db.execute('UPDATE cola SET siguiente=0')
    puente.entregar(ruta, 'https://ejemplo.invalid', 'token')
    assert peticiones[0] == peticiones[1]
    with puente.base(ruta) as db:
        assert db.execute('SELECT foto, enviado FROM cola').fetchall() == [(None, 1)]


def test_recoge_solo_alerta_alta_nueva_de_video(tmp_path, monkeypatch):
    ahora = datetime.now(timezone.utc).isoformat()
    base = {'alert_id': 'ALT-1', 'timestamp': ahora, 'risk_type': 'caida',
            'severity': 'ALTO', 'imagen': '/api/alerta-imagen/dia/foto.jpg'}
    listado = [base, {**base, 'alert_id': 'ALT-2', 'source': 'audio'},
               {**base, 'alert_id': 'ALT-3', 'severity': 'MEDIO'},
               {**base, 'alert_id': 'ALT-4', 'timestamp': '2020-01-01T00:00:00Z'}]
    monkeypatch.setattr(puente, 'pedir', lambda url, *args: json.dumps({'alertas': listado}).encode()
                        if url.endswith('/api/alerts') else b'foto asociada')
    ruta = tmp_path / 'cola.db'
    for _ in range(2):
        puente.alta_video(ruta, 'http://127.0.0.1:5087', None, 'Cámara 1', 'Escalera 1')
    with puente.base(ruta) as db:
        [(cuerpo, foto)] = db.execute('SELECT cuerpo, foto FROM cola').fetchall()
        assert json.loads(cuerpo)['motivo'] == 'Caida'
        assert foto == b'foto asociada'


def test_clip_requiere_indicio_horizontal_consecutivo_en_la_misma_region():
    def cuadro(caja, postura='postura_horizontal_posible'):
        return {'personas': [{'bbox': caja, 'postura_reglas_pose': postura}]}

    primero = cuadro([5, 10, 40, 30])
    cerca = cuadro([7, 10, 41, 30])
    assert fotograma_para_alerta([primero, cerca]) == 1
    assert fotograma_para_alerta([primero, {'personas': []}, cerca]) is None
    assert fotograma_para_alerta([primero, cuadro([60, 10, 90, 30])]) is None
    assert fotograma_para_alerta([primero, cuadro([7, 10, 41, 30], 'inclinacion_para_revision')]) is None


def test_subir_clip_encola_el_fotograma_indicado_una_sola_vez(tmp_path, monkeypatch):
    app = Flask(__name__)
    app.register_blueprint(clips.bp)
    ruta = tmp_path / 'cola.db'
    monkeypatch.setenv('ALERTAS_COLA_LOCAL', str(ruta))
    _, jpeg = cv2.imencode('.jpg', np.zeros((56, 70, 3), dtype=np.uint8))
    vista = 'data:image/jpeg;base64,' + base64.b64encode(jpeg).decode()
    persona = {'bbox': [5, 10, 40, 30], 'postura_reglas_pose': 'postura_horizontal_posible'}
    evidencia = {'clip': {'clip_id': 'prueba'}, 'fotogramas': [
        {'segundo_s': segundo, 'personas': [persona]} for segundo in (0.0, 0.2)
    ]}
    monkeypatch.setattr(clips, 'analizar_muestra', lambda *args, **kwargs: (evidencia, [{'anotado': vista}] * 2))
    with app.test_client() as cliente:
        for _ in range(2):
            r = cliente.post('/api/imagen/v1/revision', data={'clip': (BytesIO(b'clip de prueba'), 'prueba.mp4')})
            assert r.status_code == 200
            aviso = r.json['enlace_video']['alerta_web']
            assert aviso['estado'] == 'encolada' and aviso['segundo_s'] == .2
    with puente.base(ruta) as db:
        [(cuerpo, foto)] = db.execute('SELECT cuerpo, foto FROM cola').fetchall()
        assert json.loads(cuerpo)['id'] == aviso['id']
        assert foto.startswith(b'\xff\xd8')
