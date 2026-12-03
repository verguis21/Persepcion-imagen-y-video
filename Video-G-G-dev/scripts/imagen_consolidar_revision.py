"""Incorpora anotaciones de evaluación y calcula el acuerdo de la auditoría ciega."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from scripts.imagen_etiquetar_rapido import es_falso_positivo
from scripts.imagen_etiquetar_web import POSTURAS, aplicar_etiquetas, leer_csv_crudo
from scripts.imagen_preparar_etiquetado import COLUMNAS


IDENTIDAD = ('tipo_fila', 'video_origen', 'clip_id', 'fotograma', 'segundo_s',
             'detection_id', 'origen', 'bbox')
CAMPOS = {
    'fotograma': ('personas_reales', 'celulares_reales', 'calidad_visual'),
    'persona': ('objeto_en_mano', 'toca_pasamanos', 'calidad_visual', 'notas'),
}


def _indexar(filas):
    indice = {}
    for fila in filas:
        clave = tuple(fila[campo] for campo in IDENTIDAD)
        if clave in indice:
            raise ValueError(f'Fila ambigua en el CSV: {fila["clip_id"]}/{fila["fotograma"]}')
        indice[clave] = fila
    return indice


def _emparejar(base, revision):
    indice = _indexar(base)
    for clave, fila in _indexar(revision).items():
        if clave not in indice:
            raise ValueError(f'Fila desconocida o con metadatos editados: {fila["clip_id"]}/{fila["fotograma"]}')
        yield indice[clave], fila


def consolidar(base, revision):
    """Combina solo celdas revisadas de evaluación. Conserva posturas y cajas."""
    resultado = [dict(fila) for fila in base]
    for original, propuesta in _emparejar(resultado, revision):
        campos = CAMPOS.get(original['tipo_fila'])
        if campos is None:
            raise ValueError('La revisión contiene un tipo de fila desconocido')
        nuevas = {campo: propuesta[campo].strip() for campo in campos if propuesta[campo].strip()}
        validadas = aplicar_etiquetas(original, {**original, **nuevas})
        original.update({campo: validadas[campo] for campo in nuevas})
    return resultado


def acuerdo_postura(base, revision):
    total = comparables = coincidencias = 0
    for original, respuesta in _emparejar(base, revision):
        if original['tipo_fila'] != 'persona' or original['postura'] not in POSTURAS:
            raise ValueError('La auditoría requiere filas de persona con postura de referencia')
        postura = respuesta['postura'].strip()
        if postura and postura not in POSTURAS:
            raise ValueError(f'Postura inválida en la auditoría: {postura!r}')
        total += 1
        if es_falso_positivo(respuesta):
            comparables += 1
        elif postura:
            comparables += 1
            coincidencias += postura == original['postura']
    acuerdo = coincidencias / comparables if comparables else None
    return {'filas': total, 'respondidas': comparables, 'coincidencias': coincidencias,
            'acuerdo': acuerdo, 'cumple_plan': total >= 40 and comparables == total and acuerdo >= .8}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='accion', required=True)
    fusion = sub.add_parser('fusionar', help='Genera un CSV nuevo con las anotaciones revisadas')
    auditoria = sub.add_parser('auditar', help='Compara las respuestas de la segunda persona')
    for comando in (fusion, auditoria):
        comando.add_argument('--base', type=Path, required=True)
        comando.add_argument('--revision', type=Path, required=True)
    fusion.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        base, revision = map(leer_csv_crudo, (args.base, args.revision))
        if args.accion == 'auditar':
            print(json.dumps(acuerdo_postura(base, revision), ensure_ascii=False, indent=2))
        else:
            resultado = consolidar(base, revision)
            with args.salida.open('x', encoding='utf-8', newline='') as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
                escritor.writeheader()
                escritor.writerows(resultado)
            print(f'CSV generado: {args.salida}')
    except (ValueError, OSError) as exc:
        parser.exit(2, f'Error: {exc}\n')


if __name__ == '__main__':
    main()
