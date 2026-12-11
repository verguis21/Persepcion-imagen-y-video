r"""Arranque experimental aislado para Imagen + puente v1 (Video permanece intacto).

Desde la raiz del proyecto, en Windows:
    .\.venv_imagen\Scripts\python.exe -m app.servidor_imagen_integrado
"""
import argparse
from pathlib import Path

from flask import Flask
from .imagen_pruebas import imagen_bp
from .integracion_imagen import integracion_bp
from .laboratorio_imagen import laboratorio_bp

app = Flask(__name__)
# El endpoint antiguo sigue limitando las fotografias a 7MB por su cuenta.
# El puente permite clips de hasta 50MB, siempre con validacion por ruta.
app.config['MAX_CONTENT_LENGTH'] = 51 * 1024 * 1024
app.register_blueprint(imagen_bp)
app.register_blueprint(integracion_bp)
app.register_blueprint(laboratorio_bp)

def main(argv=None):
    parser = argparse.ArgumentParser(description='Servidor de pruebas local de Imagen.')
    parser.add_argument('--puerto', type=int, default=5051)
    parser.add_argument('--modelo-postura', type=Path, help='Archivo joblib del piloto que se va a probar')
    parser.add_argument('--carpeta-calibraciones', type=Path)
    args = parser.parse_args(argv)
    if args.modelo_postura is not None:
        if not args.modelo_postura.is_file():
            parser.error('No existe el archivo indicado en --modelo-postura')
        app.config['IMAGEN_MODELO_POSTURA'] = args.modelo_postura.resolve()
    if args.carpeta_calibraciones is not None:
        if not args.carpeta_calibraciones.is_dir():
            parser.error('No existe la carpeta indicada en --carpeta-calibraciones')
        app.config['IMAGEN_CARPETA_CALIBRACIONES'] = args.carpeta_calibraciones.resolve()
    pesos_celular = Path(__file__).resolve().parents[1] / 'weights' / 'celular_fpi.pt'
    if pesos_celular.is_file():
        from .modulo_imagen.detector import configurar_modelo_celular

        configurar_modelo_celular(pesos_celular)
    app.run(host='127.0.0.1', port=args.puerto, debug=False, threaded=True)


if __name__ == '__main__':
    main()
