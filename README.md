# Panel integrado de Video e Imagen

Para la sustentación, descarga [Comparacion_tecnica_Imagen.html](Comparacion_tecnica_Imagen.html) con **Download raw file** y ábrelo en el navegador. La muestra real de cuatro segundos permite elegir un fotograma, comparar tratamientos y descargar las mediciones. En el segundo 2, gamma eleva la luminosidad de 121,22 a 139,43 y el detector devuelve dos cajas de persona en ambas imágenes.

## Ejecutar el panel con cámara

1. Descarga o clona esta rama. Con Git y Python 3 disponibles, ejecuta `python preparar_panel.py` desde la raíz.
2. En Windows, ejecuta `.demo_local\Video-G-G-modelo-v5\instalar.bat`. En Linux o macOS, usa `./instalar.sh` dentro de la misma carpeta.
3. En Windows, abre [Iniciar_demo_local.cmd](Iniciar_demo_local.cmd). En Linux o macOS, desde el directorio del panel, ejecuta `.venv/bin/python -m backend --host 127.0.0.1 --port 5087 --device cpu --no-audio --no-sr`.
4. Visita [el panel local](http://127.0.0.1:5087/). En **Recibir otro clip** puedes abrir un archivo o marcar cuatro segundos desde la cámara del navegador.

El [preparador](preparar_panel.py) obtiene la [revisión de Video usada en la demostración](https://github.com/AndyHHR1/Video-G-G/tree/cc7cffaabd4995a09e7fd3ea2109375eca9e366d) y aplica los archivos de [integración](integracion/). El clasificador SVM admite el modelo del equipo mediante la variable `IMAGEN_MODELO_POSTURA`.

[Guía de sustentación](docs/sustentacion-imagen.md) · [Evidencia y comparaciones del caso real](integracion/modulos/imagen/static/caso-pasamano.json) · [Resultados del piloto de Imagen](Video-G-G-dev/informes/imagen_evaluacion.md)
