"""Exclusión conservadora de un cartel conocido en una vista calibrada."""
from pathlib import Path

import cv2


def cargar_referencia_cartel(camara_id, carpeta):
    if not camara_id or any(c in camara_id for c in ('/', '\\', ':')):
        return None
    nombre = 'cartel_' + camara_id
    carpeta = Path(carpeta).resolve()
    ruta = (carpeta / f'{nombre}.png').resolve()
    if ruta.parent != carpeta or not ruta.is_file():
        return None
    return cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)


def localizar_cartel(frame, referencia):
    """Devuelve la zona solo si la textura del cartel está claramente visible."""
    if referencia is None:
        return None
    alto, ancho = frame.shape[:2]
    ancho_ref, alto_ref = 848, 478
    if abs(ancho / alto - ancho_ref / alto_ref) > .08:
        return None
    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    reducida = cv2.resize(gris, (ancho_ref, alto_ref), interpolation=cv2.INTER_AREA)
    busqueda = reducida[80:300, :120]
    h, w = referencia.shape
    if not (0 < h <= busqueda.shape[0] and 0 < w <= busqueda.shape[1]) or referencia.std() < 5:
        return None
    similitud = cv2.matchTemplate(busqueda, referencia, cv2.TM_CCOEFF_NORMED)
    _, valor, _, (x, y) = cv2.minMaxLoc(similitud)
    if valor < .91:
        return None
    y += 80
    zona = (max(0, x - 24), y - 18, x + w + 24, y + h + 18)
    fx, fy = ancho / ancho_ref, alto / alto_ref
    return (zona[0] * fx, zona[1] * fy, zona[2] * fx, zona[3] * fy)


def caja_de_cartel(caja, zona):
    if not zona or caja is None or len(caja) != 4:
        return False
    x1, y1, x2, y2 = caja
    area = (x2 - x1) * (y2 - y1)
    if x2 <= x1 or y2 <= y1:
        return False
    ancho_comun = max(0, min(x2, zona[2]) - max(x1, zona[0]))
    alto_comun = max(0, min(y2, zona[3]) - max(y1, zona[1]))
    if ancho_comun * alto_comun / area >= .70:
        return True
    # Algunas cajas cubren también la parte inferior impresa del cartel.
    alto_zona = zona[3] - zona[1]
    return (ancho_comun / (x2 - x1) >= .85
            and zona[1] <= y1 <= zona[1] + .5 * alto_zona
            and zona[3] < y2 <= zona[3] + alto_zona)
