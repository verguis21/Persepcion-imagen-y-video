"""Etiquetado rápido de posturas: muestra estratificada por VIDEO ORIGINAL.

Ejecutar desde Video-G-G-dev:
  python -m scripts.imagen_etiquetar_rapido --por-video 12
  # Abrir http://127.0.0.1:8766

Los clics/teclas 1..5 asignan etiquetas HUMANAS; 6 descarta un falso positivo.
El descarte se registra en notas, dejando postura vacía para excluirlo del SVM.
Las demás filas del CSV quedan sin alterar. No sustituye el muestreo ampliado ni
la anotación de conteos/objetos requerida para la evaluación integral.
"""
from __future__ import annotations

import argparse
import html
import secrets
import threading
import urllib.parse
from collections import defaultdict, Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from scripts.imagen_etiquetar_web import (
    POSTURAS, cargar_imagen, leer_csv_crudo, persistir,
)


MARCADOR_FALSO_POSITIVO = '[FALSO_POSITIVO]'


def es_falso_positivo(fila: dict[str, str]) -> bool:
    """Una detección falsa NO es una postura; se marca en el campo notas existente."""
    return MARCADOR_FALSO_POSITIVO in (fila.get('notas') or '')


def esta_revisada(fila: dict[str, str]) -> bool:
    return es_falso_positivo(fila) or fila.get('postura', '') in POSTURAS


def cambiar_marca(fila: dict[str, str], opcion: str) -> dict[str, str]:
    """Conserva IDs, bbox y el resto de las columnas del CSV.

    Se puede corregir un falso positivo eligiendo una postura, o volver a dejar
    una detección pendiente mediante `pendiente`. Nunca introduce una quinta
    postura incompatible con el clasificador.
    """
    if opcion not in (*POSTURAS, 'falso_positivo', 'pendiente'):
        raise ValueError('Opción de etiquetado no permitida')
    nueva = dict(fila)
    notas = (nueva.get('notas') or '').replace(MARCADOR_FALSO_POSITIVO, '').strip()
    if opcion == 'falso_positivo':
        nueva['postura'] = ''
        nueva['notas'] = (notas + '\n' + MARCADOR_FALSO_POSITIVO).strip()
        if len(nueva['notas']) > 500:
            raise ValueError('Las notas excederían el límite de 500 caracteres')
    else:
        nueva['postura'] = '' if opcion == 'pendiente' else opcion
        nueva['notas'] = notas
    return nueva


def seleccionar_muestra(filas: list[dict[str, str]], por_video: int = 12) -> list[int]:
    """Selecciona filas PERSONA distribuidas temporalmente por video original.

    Cuando hay varias personas en el mismo fotograma, puede tomar filas distintas
    si hay capacidad. Los indices son posiciones del CSV ORIGINAL, sin reordenarlo.
    El muestreo se repite exactamente entre ejecuciones para poder retomarlo.
    """
    if por_video < 1:
        raise ValueError('por_video debe ser mayor o igual a 1')
    agrupadas: dict[str, list[int]] = defaultdict(list)
    for i, fila in enumerate(filas):
        if fila.get('tipo_fila') == 'persona' and fila.get('video_origen', '').strip():
            agrupadas[fila['video_origen']].append(i)
    indices = []
    for video in sorted(agrupadas):
        candidatos = agrupadas[video]
        n = min(por_video, len(candidatos))
        if n == len(candidatos):
            elegidos = candidatos
        elif n == 1:
            elegidos = [candidatos[len(candidatos)//2]]
        else:
            # Uniforme en la secuencia; no extrapola etiquetas a otros frames.
            elegidos = [candidatos[round(k*(len(candidatos)-1)/(n-1))] for k in range(n)]
        indices.extend(elegidos)
    return indices


def primer_pendiente(indices: list[int], filas: list[dict[str, str]]) -> int:
    return next((i for i, ix in enumerate(indices)
                 if not esta_revisada(filas[ix])), 0)


def siguiente_pendiente(indices: list[int], filas: list[dict[str, str]], actual: int) -> int:
    if not indices:
        return 0
    for paso in range(1, len(indices)+1):
        pos = (actual + paso) % len(indices)
        if not esta_revisada(filas[indices[pos]]):
            return pos
    return min(actual+1, len(indices)-1)


class Sesion:
    def __init__(self, etiquetas: Path, fotogramas: Path, por_video: int):
        self.etiquetas = Path(etiquetas)
        self.fotogramas = Path(fotogramas)
        self.filas = leer_csv_crudo(self.etiquetas)
        self.indices = seleccionar_muestra(self.filas, por_video)
        if not self.indices:
            raise ValueError('No existen filas de tipo persona en el CSV.')
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()

    def resumen(self):
        seleccionadas = [self.filas[i] for i in self.indices]
        conteo = Counter(f.get('postura', '') for f in seleccionadas)
        return len(seleccionadas), sum(esta_revisada(f) for f in seleccionadas), conteo


def pagina(sesion: Sesion, pos: int) -> bytes:
    i = sesion.indices[pos]
    fila = sesion.filas[i]
    total, hechas, cuenta = sesion.resumen()
    actual = 'falso_positivo' if es_falso_positivo(fila) else fila.get('postura', '')
    opciones = [
        ('1', 'erguida', 'De pie / caminando'),
        ('2', 'inclinada', 'Inclinada'),
        ('3', 'agachada_o_sentada', 'Agachada o sentada'),
        ('4', 'horizontal', 'Horizontal'),
        ('5', 'no_se_ve', 'Persona real: postura no visible'),
        ('6', 'falso_positivo', 'FALSO POSITIVO: cartel, foto u objeto'),
        ('0', 'pendiente', 'Borrar mi marca y revisar después'),
    ]
    botonera = '\n'.join(
        f'<button type="submit" name="postura" value="{html.escape(clase)}" '
        f'class="opcion {"activa" if actual == clase else ""}"><b>{numero}</b> · {html.escape(titulo)}</button>'
        for numero, clase, titulo in opciones
    )
    def e(x): return html.escape(str(x), quote=True)
    html_doc = f'''<!doctype html><html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Parte C · Modo rápido</title>
<style>
body{{margin:0;background:#f5f7fb;color:#17243b;font:16px system-ui,Segoe UI,Arial}}
header{{background:#142a45;color:white;padding:19px 4vw}}
main{{max-width:1200px;margin:20px auto;padding:0 16px}}
.grid{{display:grid;grid-template-columns:1.5fr 1fr;gap:18px}}
.panel{{background:white;border-radius:12px;padding:18px;box-shadow:0 2px 15px #121b2c14}}
img{{max-height:70vh;max-width:100%;object-fit:contain;border-radius:8px}}
button,a.btn{{cursor:pointer;display:inline-block;text-decoration:none;border:0;background:#e6ecf6;border-radius:9px;padding:12px;margin:5px;color:#162b4a;font:inherit}}
button.opcion{{width:100%;text-align:left;background:#eaf1fc;border:1px solid #d6e1f0}}
button.opcion:hover,button.opcion:focus{{background:#b9d6ff}}
button.activa{{background:#c1f0d3;border:1px solid #13844b}}
button[value="falso_positivo"]{{background:#fff0dc;border:1px solid #e4ab5b}}
button[value="falso_positivo"].activa{{background:#ffca85}}
small{{color:#536579}}progress{{width:100%;height:17px;accent-color:#16a06e}}
@media(max-width:750px){{.grid{{grid-template-columns:1fr}}}}
</style></head><body>
<header><b>Parte C · Etiquetado rápido de posturas</b> — {hechas} / {total} de la muestra completadas
<progress max="{total}" value="{hechas}"></progress></header>
<main><p><b>Persona {pos+1}/{total}</b> · Video: <b>{e(fila.get('video_origen',''))}</b> · Fotograma: {e(fila.get('fotograma',''))}</p>
<p><a class="btn" href="/?p={max(0,pos-1)}">← Anterior</a>
<a class="btn" href="/?p={min(total-1,pos+1)}">Saltar →</a>
<a class="btn" href="/?p={siguiente_pendiente(sesion.indices,sesion.filas,pos)}">Ir a pendiente</a></p>
<div class="grid"><div class="panel"><img src="/imagen?p={pos}" alt="Persona a etiquetar">
<p><small>La caja roja señala la detección actual. Si es un afiche/foto, usa <b>6 · Falso positivo</b>. Si es una persona real cuya postura no se ve, usa <b>5</b>.</small></p></div>
<div class="panel"><h2>¿Qué postura ves?</h2><p>Un clic o teclas <b>0 a 6</b>; se guarda automáticamente.</p>
<form id="f" action="/guardar" method="post"><input type="hidden" name="token" value="{e(sesion.token)}">
<input type="hidden" name="p" value="{pos}">{botonera}</form>
<p><small>Las opciones 1–5 guardan postura. La 6 marca la detección falsa en <b>notas</b> y deja postura vacía, para excluirla del entrenamiento. No modifica IDs ni cajas.</small></p>
<p><small>Conteos de la muestra: {', '.join(f'{e(k)}: {cuenta[k]}' for k in POSTURAS)} · falsos positivos: {sum(es_falso_positivo(sesion.filas[i]) for i in sesion.indices)}</small></p></div></div>
</main><script>document.addEventListener('keydown',(ev)=>{{
if(ev.altKey||ev.ctrlKey||ev.metaKey||ev.target.matches('input, textarea, select'))return;
const ids={{'1':'erguida','2':'inclinada','3':'agachada_o_sentada','4':'horizontal','5':'no_se_ve','6':'falso_positivo','0':'pendiente'}};
const etiqueta=ids[ev.key];if(!etiqueta)return;
ev.preventDefault();document.querySelector('button[value="'+etiqueta+'"]').click();
}});</script></body></html>'''
    return html_doc.encode('utf-8')


def crear_handler(sesion: Sesion):
    class Handler(BaseHTTPRequestHandler):
        def enviar(self, contenido: bytes, status: int, mime: str):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(contenido)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.end_headers()
            self.wfile.write(contenido)

        def pos(self, consulta):
            try:
                return max(0, min(len(sesion.indices)-1, int(consulta.get('p',['0'])[0])))
            except (ValueError, IndexError):
                return 0

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            pos = self.pos(urllib.parse.parse_qs(url.query))
            if url.path == '/':
                return self.enviar(pagina(sesion,pos), 200, 'text/html; charset=utf-8')
            if url.path == '/imagen':
                jpeg = cargar_imagen(sesion.filas[sesion.indices[pos]], sesion.fotogramas)
                if jpeg is None:
                    return self.enviar('No se encontró el fotograma.'.encode('utf-8'), 404,'text/plain; charset=utf-8')
                return self.enviar(jpeg, 200,'image/jpeg')
            self.enviar(b'No existe',404,'text/plain')

        def do_POST(self):
            if self.path != '/guardar':
                return self.enviar(b'No existe',404,'text/plain')
            try:
                length = int(self.headers.get('Content-Length','-1'))
                if length < 0 or length > 8000:
                    return self.enviar(b'Formulario demasiado grande',413,'text/plain')
                datos = urllib.parse.parse_qs(self.rfile.read(length).decode('utf-8'),keep_blank_values=True)
                if datos.get('token',[''])[0] != sesion.token:
                    return self.enviar(b'Peticion no autorizada',403,'text/plain')
                postura = datos.get('postura',[''])[0]
                if postura not in (*POSTURAS, 'falso_positivo', 'pendiente'):
                    return self.enviar(b'Opcion no valida',400,'text/plain')
                pos = self.pos(datos)
                with sesion.lock:
                    ix = sesion.indices[pos]
                    copia = [dict(f) for f in sesion.filas]
                    copia[ix] = cambiar_marca(copia[ix], postura)
                    persistir(sesion.etiquetas, copia)
                    sesion.filas = copia
                    next_pos = siguiente_pendiente(sesion.indices,sesion.filas,pos)
                self.send_response(303)
                self.send_header('Location',f'/?p={next_pos}')
                self.send_header('Content-Length','0')
                self.end_headers()
            except (OSError, ValueError) as error:
                return self.enviar(str(error).encode('utf-8'),400,'text/plain; charset=utf-8')

        def log_message(self, fmt, *args):
            pass
    return Handler


def main(argv=None):
    parser = argparse.ArgumentParser(description='Muestra repartida entre videos. Etiquetado de postura en un clic.')
    parser.add_argument('--etiquetas',type=Path,default=Path('datos_propios/etiquetas.csv'))
    parser.add_argument('--fotogramas',type=Path,default=Path('datos_propios/fotogramas'))
    parser.add_argument('--por-video',type=int,default=12,help='Máximo de personas mostradas por video original (12 por defecto).')
    parser.add_argument('--puerto',type=int,default=8766)
    args = parser.parse_args(argv)
    try:
        sesion = Sesion(args.etiquetas,args.fotogramas,args.por_video)
        total, hechas, _ = sesion.resumen()
        print(f'Seleccionadas {total} personas de {len(set(sesion.filas[i]["video_origen"] for i in sesion.indices))} videos; {hechas} etiquetadas.')
        print('Abre http://127.0.0.1:'+str(args.puerto)+' (Ctrl+C para detener).')
        print('Las etiquetas se guardan en el CSV original; se crea un respaldo.')
        print('Tecla 6 = falso positivo (cartel/foto/objeto); tecla 5 = persona real, postura no visible.')
        with ThreadingHTTPServer(('127.0.0.1',args.puerto),crear_handler(sesion)) as server:
            server.serve_forever()
    except (FileNotFoundError,ValueError,OSError) as exc:
        parser.exit(2,f'Error: {exc}\n')
    except KeyboardInterrupt:
        print('\nEtiquetado detenido. Los avances ya están guardados.')

if __name__ == '__main__':
    main()
