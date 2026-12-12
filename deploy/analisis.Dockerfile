FROM python:3.12-slim-bookworm

ENV PYTHONUNBUFFERED=1 YOLO_AUTOINSTALL=false OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
RUN apt-get update && apt-get install -y --no-install-recommends git gosu libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY preparar_panel.py ./
COPY integracion ./integracion
RUN python preparar_panel.py --destino /srv/panel

WORKDIR /srv/panel
RUN pip install --no-cache-dir -r requirements/torch-cpu.txt \
    && pip install --no-cache-dir -r requirements/base.txt -r requirements/modulos.txt 'gunicorn>=23,<27'
RUN python -c 'from tools.download_models import MODELS, ensure; required = [m for m in MODELS if m["path"].startswith(("models/detector/", "models/coco/", "models/pose/", "models/imagen/"))]; assert all([ensure(m, False) for m in required])'

RUN useradd --create-home --uid 10001 panel && mkdir -p /datos \
    && chown -R panel:panel /srv/panel /datos
ENV ALERTAS_COLA_LOCAL=/datos/cola.sqlite3

CMD ["sh", "-c", "install -d -o panel -g panel /datos && exec gosu panel gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 4 --timeout 180 'analisis_web:crear_app()'"]
