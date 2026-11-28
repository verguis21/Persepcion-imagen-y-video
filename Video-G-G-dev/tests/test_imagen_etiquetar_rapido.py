"""El muestreo nunca genera etiquetas humanas ni altera las filas restantes."""
import csv
from pathlib import Path

from scripts.imagen_preparar_etiquetado import COLUMNAS
from scripts.imagen_etiquetar_web import persistir, leer_csv_crudo
from scripts.imagen_etiquetar_rapido import seleccionar_muestra, siguiente_pendiente, Sesion, pagina


def hacer_filas():
    filas=[]
    for video in ('a','b','c'):
        for frame in range(20):
            filas.append(dict.fromkeys(COLUMNAS,'') | dict(tipo_fila='fotograma',video_origen=video,fotograma=f'frame_{frame:03d}.jpg'))
            filas.append(dict.fromkeys(COLUMNAS,'') | dict(tipo_fila='persona',video_origen=video,fotograma=f'frame_{frame:03d}.jpg',bbox='[1,2,3,4]'))
    return filas


def test_muestra_por_video_omite_filas_fotograma():
    filas=hacer_filas()
    indices=seleccionar_muestra(filas,4)
    assert len(indices)==12
    assert all(filas[i]['tipo_fila']=='persona' for i in indices)
    assert len({filas[i]['video_origen'] for i in indices})==3
    assert indices==seleccionar_muestra(filas,4)
    assert len(seleccionar_muestra(filas,50))==60


def test_avanzar_sin_modificar_registros_no_seleccionados(tmp_path):
    csvfile=tmp_path/'etiquetas.csv'
    filas=hacer_filas()
    with csvfile.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=COLUMNAS);w.writeheader();w.writerows(filas)
    sesion=Sesion(csvfile,tmp_path,4)
    i=sesion.indices[0]
    copia=[dict(f) for f in sesion.filas]
    copia[i]['postura']='erguida'
    persistir(csvfile,copia)
    assert (tmp_path/'etiquetas_antes_etiquetado.csv').exists()
    nueva=leer_csv_crudo(csvfile)
    assert nueva[i]['postura']=='erguida'
    assert nueva[i]['bbox']==filas[i]['bbox']
    assert sum(bool(f['postura']) for f in nueva)==1
    assert siguiente_pendiente(sesion.indices,nueva,0)==1
    sesion.filas=nueva
    assert b'erguida' in pagina(sesion,0)
