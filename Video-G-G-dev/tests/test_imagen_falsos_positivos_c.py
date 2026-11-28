"""Pruebas de corrección humana de detecciones, sin ejecutar YOLO."""
import csv

from scripts.imagen_preparar_etiquetado import COLUMNAS
from scripts.imagen_etiquetar_web import leer_csv_crudo, persistir
from scripts.imagen_etiquetar_rapido import (
    cambiar_marca, es_falso_positivo, esta_revisada, siguiente_pendiente,
    seleccionar_muestra, Sesion, pagina,
)
from scripts.imagen_diagnosticar_c import auditar_etiquetas


def ejemplo(**cambios):
    fila = {k: '' for k in COLUMNAS}
    fila.update({'clip_id': 'clip', 'video_origen': 'video_a',
                 'fotograma': 'frame_001.jpg', 'tipo_fila': 'persona',
                 'detection_id': '2', 'bbox': '[1,2,3,4]', 'postura': 'erguida',
                 'notas': 'revisado manualmente'})
    fila.update(cambios)
    return fila


def test_falso_positivo_no_tiene_postura_y_conserva_datos():
    inicial = ejemplo()
    marcada = cambiar_marca(inicial, 'falso_positivo')
    assert marcada['postura'] == ''
    assert es_falso_positivo(marcada)
    assert esta_revisada(marcada)
    assert marcada['notas'] == 'revisado manualmente\n[FALSO_POSITIVO]'
    assert (marcada['detection_id'], marcada['bbox'], marcada['clip_id']) == ('2', '[1,2,3,4]', 'clip')
    assert inicial['postura'] == 'erguida'  # no muta la fila original
    assert not es_falso_positivo(inicial)


def test_se_puede_corregir_falso_positivo_o_dejar_pendiente():
    marcada = cambiar_marca(ejemplo(), 'falso_positivo')
    corregida = cambiar_marca(marcada, 'inclinada')
    assert corregida['postura'] == 'inclinada'
    assert corregida['notas'] == 'revisado manualmente'
    assert not es_falso_positivo(corregida)
    pendiente = cambiar_marca(corregida, 'pendiente')
    assert pendiente['postura'] == ''
    assert not esta_revisada(pendiente)


def test_seleccion_y_csv_no_tocan_otras_personas(tmp_path):
    ruta = tmp_path / 'etiquetas.csv'
    originales = [ejemplo(fotograma=f'frame_{n:03d}.jpg', detection_id=str(n)) for n in range(3)]
    with ruta.open('w', encoding='utf-8-sig', newline='') as archivo:
        w=csv.DictWriter(archivo, fieldnames=COLUMNAS)
        w.writeheader(); w.writerows(originales)
    sesion = Sesion(ruta, tmp_path, 3)
    assert len(seleccionar_muestra(sesion.filas, 3)) == 3
    nuevas = [dict(f) for f in sesion.filas]
    nuevas[1] = cambiar_marca(nuevas[1], 'falso_positivo')
    persistir(ruta, nuevas)
    leidas = leer_csv_crudo(ruta)
    assert leidas[0] == originales[0]
    assert leidas[2] == originales[2]
    assert es_falso_positivo(leidas[1])
    assert b'falso_positivo' in pagina(sesion, 0)
    assert all(esta_revisada(f) for f in leidas)
    assert (tmp_path / 'etiquetas_antes_etiquetado.csv').exists()


def test_diagnostico_excluye_cartel_pero_lo_cuenta(tmp_path):
    raiz = tmp_path / 'fotogramas' / 'clip'; raiz.mkdir(parents=True)
    (raiz / 'frame_001.jpg').write_bytes(b'jpeg de prueba')
    falsa = cambiar_marca(ejemplo(), 'falso_positivo')
    real = ejemplo(detection_id='3')
    resultado = auditar_etiquetas([falsa, real], tmp_path / 'fotogramas')
    assert resultado['falsos_positivos'] == 1
    assert resultado['posturas']['erguida'] == 1
    assert resultado['personas_con_campos_pendientes'] == 1  # real sin campos extras
    assert resultado['sin_etiqueta_postura'] == 0  # falso positivo NO es pendiente
    assert resultado['apto_para_entrenar'] is False


def test_evaluacion_no_considera_falso_positivo_como_persona_real():
    from scripts.imagen_evaluar import resumir_evidencias
    falso = {'tipo_fila': 'persona', 'clip_id': 'clip', 'fotograma': 'frame_001.jpg',
             'bbox': [10, 10, 50, 80], 'postura': '', 'notas': '[FALSO_POSITIVO]',
             'objeto_en_mano': '', 'toca_pasamanos': ''}
    cuadro = {'tipo_fila': 'fotograma', 'clip_id': 'clip', 'fotograma': 'frame_001.jpg',
              'segundo_s': 0.0, 'personas_reales': 0, 'celulares_reales': 0}
    evidencia = {'fotogramas': [{'segundo_s': 0.0, 'personas': [
        {'bbox': [10, 10, 50, 80], 'postura_clasificador': 'erguida'}]}]}
    r = resumir_evidencias([cuadro, falso], {'clip': evidencia}, {'clip': 10.0})
    assert r['svm']['n'] == 0
    assert r['conteo']['falsos_positivos_hoja'] == 1
    assert r['conteo']['personas_reales_filas'] == 0
