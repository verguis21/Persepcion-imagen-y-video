"""Etiquetador local, SIN subir videos a internet, para la parte C.

Desde Video-G-G-dev, tras generar etiquetas.csv con YOLO:
    python -m scripts.imagen_etiquetar_web
    # Abrir http://127.0.0.1:8765 en un navegador.

No modifica bbox, IDs ni videos; guarda únicamente columnas de etiquetas
manualmente elegidas y conserva una copia de seguridad del primer CSV.
"""
from __future__ import annotations

import argparse
import csv
import html
import io
import json
import os
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2

from scripts.imagen_preparar_etiquetado import COLUMNAS

POSTURAS = ('erguida', 'inclinada', 'agachada_o_sentada', 'horizontal', 'no_se_ve')
OBJETOS = ('ninguno', 'celular', 'otro')
PASAMANOS = ('si', 'no', 'no_se_ve')
CALIDAD = ('nitida', 'borrosa', 'oscura')


def leer_csv_crudo(ruta: Path) -> list[dict[str, str]]:
    with ruta.open('r', newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        faltan = set(COLUMNAS) - set(reader.fieldnames or [])
        if faltan:
            raise ValueError(f'El CSV no tiene estas columnas: {sorted(faltan)}')
        return list(reader)


def persistir(ruta: Path, filas: list[dict[str, str]]) -> None:
    import shutil
    # Se crea exactamente una copia del original ANTES de la primera escritura.
    respaldo = ruta.with_name(ruta.stem + '_antes_etiquetado.csv')
    if not respaldo.exists():
        shutil.copy2(ruta, respaldo)
    temporal = ruta.with_suffix('.csv.tmp')
    try:
        with temporal.open('w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS)
            w.writeheader()
            w.writerows({k: r.get(k, '') for k in COLUMNAS} for r in filas)
        os.replace(temporal, ruta)
    finally:
        temporal.unlink(missing_ok=True)


def aplicar_etiquetas(fila: dict[str, str], datos: dict[str, str]) -> dict[str, str]:
    """Nunca permite alterar identificadores o caja, solo etiquetas humanas."""
    copia = dict(fila)
    tipo = copia.get('tipo_fila')
    if tipo == 'persona':
        reglas = {'postura': POSTURAS, 'objeto_en_mano': OBJETOS,
                  'toca_pasamanos': PASAMANOS, 'calidad_visual': CALIDAD}
        for columna, permitidos in reglas.items():
            valor = datos.get(columna, '').strip()
            if valor not in ('', *permitidos):
                raise ValueError(f'{columna}: valor no admitido: {valor!r}')
            copia[columna] = valor
        notas = datos.get('notas', '').strip()
        if len(notas) > 500:
            raise ValueError('Las notas deben tener máximo 500 caracteres.')
        copia['notas'] = notas
    elif tipo == 'fotograma':
        for campo in ('personas_reales', 'celulares_reales'):
            valor = datos.get(campo, '').strip()
            if valor and (not valor.isdecimal() or int(valor) > 100):
                raise ValueError(f'{campo} debe ser un entero entre 0 y 100 o quedar vacío.')
            copia[campo] = valor
        valor = datos.get('calidad_visual', '').strip()
        if valor not in ('', *CALIDAD):
            raise ValueError('calidad_visual inválida')
        copia['calidad_visual'] = valor
    else:
        raise ValueError('tipo_fila desconocido')
    return copia


def terminada(f: dict[str, str]) -> bool:
    if f.get('tipo_fila') == 'persona':
        return all(f.get(k, '').strip() for k in ('postura','objeto_en_mano','toca_pasamanos','calidad_visual'))
    return all(f.get(k, '').strip() for k in ('personas_reales','celulares_reales','calidad_visual'))


def siguiente_pendiente(filas: list[dict[str, str]], desde: int = 0) -> int:
    if not filas:
        return 0
    for desplazamiento in range(1, len(filas) + 1):
        idx = (desde + desplazamiento) % len(filas)
        if not terminada(filas[idx]):
            return idx
    return min(desde + 1, len(filas) - 1)


def cargar_imagen(fila: dict[str, str], raiz: Path) -> bytes | None:
    """Imagen JPEG con bbox solo para previsualización de la persona."""
    clip = fila.get('clip_id', '')
    foto = fila.get('fotograma', '')
    if not clip or not foto or Path(clip).name != clip or Path(foto).name != foto:
        return None
    ruta = raiz / clip / foto
    if not ruta.is_file():
        return None
    imagen = cv2.imread(str(ruta))
    if imagen is None:
        return None
    bbox = fila.get('bbox', '').strip()
    if bbox and fila.get('tipo_fila') == 'persona':
        try:
            coords = json.loads(bbox)
            if isinstance(coords, list) and len(coords) == 4:
                x1,y1,x2,y2 = map(int, map(float, coords))
                cv2.rectangle(imagen, (x1,y1), (x2,y2), (40, 60, 240), 3)
                cv2.putText(imagen, 'Persona a etiquetar', (max(0,x1), max(20,y1-10)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (40,60,240), 2)
        except (ValueError, TypeError, OverflowError):
            pass
    ok, codificada = cv2.imencode('.jpg', imagen)
    return codificada.tobytes() if ok else None


def selector(nombre: str, opciones: tuple[str,...], seleccionado: str) -> str:
    nombre_esc = html.escape(nombre)
    choices = [f'<option value="">— Selecciona —</option>']
    for o in opciones:
        choices.append(f'<option value="{html.escape(o)}"'
                       + (' selected' if o == seleccionado else '')
                       + f'>{html.escape(o.replace("_", " "))}</option>')
    return f'<label>{nombre_esc}<select name="{nombre_esc}">{"".join(choices)}</select></label>'


def formulario(filas: list[dict[str,str]], idx: int, token: str, error: str = '') -> str:
    fila = filas[idx]
    tipo = fila.get('tipo_fila', '?')
    progreso = sum(terminada(f) for f in filas)
    if tipo == 'persona':
        campos = ''.join([
            selector('postura', POSTURAS, fila.get('postura','')),
            selector('objeto_en_mano', OBJETOS, fila.get('objeto_en_mano','')),
            selector('toca_pasamanos', PASAMANOS, fila.get('toca_pasamanos','')),
            selector('calidad_visual', CALIDAD, fila.get('calidad_visual','')),
            f'<label>notas<textarea name="notas" rows="2" maxlength="500">{html.escape(fila.get("notas", ""))}</textarea></label>',
        ])
    else:
        campos = ''.join(f'<label>{c}<input type="number" name="{c}" min="0" max="100" step="1" '
                         f'value="{html.escape(fila.get(c, ""))}"></label>'
                         for c in ('personas_reales', 'celulares_reales'))
        campos += selector('calidad_visual', CALIDAD, fila.get('calidad_visual', ''))
    prev = max(0, idx - 1)
    sig = min(len(filas)-1, idx+1)
    pending = siguiente_pendiente(filas, idx)
    def e(s: str) -> str: return html.escape(str(s))
    return f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>Parte C — etiquetado manual</title>
    <style>body{{background:#f6f8fb;color:#142336;font-family:system-ui,Segoe UI,sans-serif;margin:0}}
    header{{background:#12243c;color:white;padding:18px 4vw}}main{{max-width:1120px;margin:20px auto;padding:0 16px}}
    .grid{{display:grid;grid-template-columns:minmax(260px,1.5fr) minmax(260px,1fr);gap:22px}}.panel{{background:white;padding:20px;border-radius:12px;box-shadow:0 4px 20px #10203912}}
    img{{width:100%;max-height:65vh;object-fit:contain;background:#25324b;border-radius:8px}}
    label{{display:block;font-weight:600;margin:12px 0;font-size:14px}}select,input,textarea{{box-sizing:border-box;display:block;width:100%;padding:10px;margin-top:5px;border:1px solid #ccd2df;border-radius:7px;font:inherit}}
    .btn,button{{display:inline-block;background:#174f90;color:white;border:0;border-radius:8px;padding:10px 16px;text-decoration:none;cursor:pointer;margin:5px 5px 5px 0;font-size:14px}}
    .light{{background:#e8eef7;color:#142336}}.notice{{padding:10px;border-radius:8px;background:#fff4df}}
    .meta{{font-size:13px;color:#526077;overflow-wrap:anywhere}}@media(max-width:750px){{.grid{{grid-template-columns:1fr}}}}</style></head><body>
    <header><strong>Parte C · Etiquetado humano</strong> — {progreso} de {len(filas)} filas completadas</header>
    <main><p>Fila <strong>{idx+1}/{len(filas)}</strong> · tipo <strong>{e(tipo)}</strong> · video: <b>{e(fila.get('video_origen',''))}</b></p>
    <p><a class="btn light" href="/?i={prev}">← Anterior</a><a class="btn light" href="/?i={sig}">Siguiente →</a>
    <a class="btn light" href="/?i={pending}">Ir a pendiente</a></p>
    {f'<p class="notice">{e(error)}</p>' if error else ''}
    <div class="grid"><section class="panel"><img src="/imagen?i={idx}" alt="Fotograma para anotar">
    <p class="meta">Clip: {e(fila.get('clip_id',''))} · foto: {e(fila.get('fotograma',''))} · segundo: {e(fila.get('segundo_s',''))}<br>
    Caja: {e(fila.get('bbox','sin bbox; fila de fotograma'))}</p>
    <p class="meta">La caja roja es solo una ayuda visual. Comprueba la postura mirando la imagen, no la predicción de YOLO.</p></section>
    <section class="panel"><h2>Etiquetar {e(tipo)}</h2>
    <form method="post" action="/guardar"><input type="hidden" name="i" value="{idx}">
    <input type="hidden" name="token" value="{e(token)}">{campos}
    <button type="submit">Guardar y siguiente pendiente</button></form>
    <p class="meta">No modifica nombres de archivo, IDs ni bbox. Los cambios quedan guardados en el CSV local.</p></section></div></main></body></html>'''


class Estado:
    def __init__(self, csv_path: Path, frames_root: Path):
        self.csv_path = csv_path
        self.frames_root = frames_root
        self.rows = leer_csv_crudo(csv_path)
        if not self.rows:
            raise ValueError('El CSV está vacío; primero ejecuta el extractor con YOLO.')
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()


def crear_handler(estado: Estado):
    class Etiquetador(BaseHTTPRequestHandler):
        def enviar(self, contenido: bytes, codigo: int, tipo: str):
            self.send_response(codigo)
            self.send_header('Content-Type', tipo)
            self.send_header('Content-Length', str(len(contenido)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(contenido)

        def indice(self, query: dict) -> int:
            try: return max(0, min(len(estado.rows)-1, int(query.get('i', ['0'])[0])))
            except (ValueError, TypeError): return 0

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            idx = self.indice(urllib.parse.parse_qs(url.query))
            if url.path == '/':
                self.enviar(formulario(estado.rows, idx, estado.token).encode('utf-8'),
                            200, 'text/html; charset=utf-8')
            elif url.path == '/imagen':
                imagen = cargar_imagen(estado.rows[idx], estado.frames_root)
                if imagen is None:
                    self.enviar(b'Imagen ausente o ilegible.', 404, 'text/plain; charset=utf-8')
                else:
                    self.enviar(imagen, 200, 'image/jpeg')
            else:
                self.enviar(b'Ruta inexistente', 404, 'text/plain')

        def do_POST(self):
            if self.path != '/guardar':
                return self.enviar(b'Ruta inexistente', 404, 'text/plain')
            try:
                longitud = int(self.headers.get('Content-Length', '-1'))
                if not 0 <= longitud <= 20000:
                    return self.enviar(b'Formulario demasiado grande', 413, 'text/plain')
                datos = urllib.parse.parse_qs(self.rfile.read(longitud).decode('utf-8'), keep_blank_values=True)
                if datos.get('token', [''])[0] != estado.token:
                    return self.enviar(b'Formulario no autorizado', 403, 'text/plain')
                idx = self.indice(datos)
                valores = {k: v[0] for k, v in datos.items()}
                with estado.lock:
                    nueva = aplicar_etiquetas(estado.rows[idx], valores)
                    copia = [dict(r) for r in estado.rows]
                    copia[idx] = nueva
                    persistir(estado.csv_path, copia)
                    estado.rows = copia
                    siguiente = siguiente_pendiente(estado.rows, idx)
                self.send_response(303)
                self.send_header('Location', f'/?i={siguiente}')
                self.send_header('Content-Length', '0')
                self.end_headers()
            except (ValueError, OSError) as exc:
                self.enviar(f'Error al guardar: {exc}'.encode('utf-8'), 400,
                            'text/plain; charset=utf-8')

        def log_message(self, format, *args):
            pass
    return Etiquetador


def main(argv=None):
    parser = argparse.ArgumentParser(description='Etiquetado manual de fotos desde el navegador, 100% local.')
    parser.add_argument('--etiquetas', type=Path, default=Path('datos_propios/etiquetas.csv'))
    parser.add_argument('--fotogramas', type=Path, default=Path('datos_propios/fotogramas'))
    parser.add_argument('--puerto', type=int, default=8765)
    args = parser.parse_args(argv)
    try:
        estado = Estado(args.etiquetas, args.fotogramas)
        with ThreadingHTTPServer(('127.0.0.1', args.puerto), crear_handler(estado)) as web:
            print(f'Abre http://127.0.0.1:{args.puerto} (Ctrl+C para detener).')
            print(f'Archivo de trabajo: {args.etiquetas} ({len(estado.rows)} filas).')
            web.serve_forever()
    except (FileNotFoundError, ValueError, OSError) as e:
        parser.exit(2, f'Error: {e}\n')
    except KeyboardInterrupt:
        print('\nEtiquetador detenido. El CSV ya está guardado.')


if __name__ == '__main__':
    main()
