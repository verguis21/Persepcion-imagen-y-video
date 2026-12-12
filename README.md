# Panel integrado de Video e Imagen

Para la sustentación, descarga [Comparacion_tecnica_Imagen.html](Comparacion_tecnica_Imagen.html) con **Download raw file** y ábrelo en el navegador. La muestra real de cuatro segundos permite elegir un fotograma, comparar tratamientos y descargar las mediciones. En el segundo 2, gamma eleva la luminosidad de 121,22 a 139,43 y el detector devuelve dos cajas de persona en ambas imágenes.

## Último entrenamiento de objetos

El lote del 10 de diciembre incluye los candidatos de mochila, botella y celular. El informe muestra las curvas por época, los parámetros del ajuste y los resultados con videos reservados. [Ver el entrenamiento y sus métricas](Video-G-G-dev/informes/entrenamiento_objetos_2026-12-10/README.md)

## Bandeja web de alertas

El piloto web permite recibir un evento, abrir su fotograma y registrar la revisión. [Ejecutar y desplegar la bandeja](web_alertas/README.md)

Para analizar clips desde otras computadoras, el servidor de análisis cuenta con una configuración independiente. [Despliegue de análisis web](docs/despliegue-analisis-web.md)

## Ejecutar el panel con cámara

1. Descarga o clona esta rama. Con Git y Python 3 disponibles, ejecuta `python preparar_panel.py` desde la raíz.
2. En Windows, ejecuta `.demo_local\Video-G-G-modelo-v5\instalar.bat`. En Linux o macOS, usa `./instalar.sh` dentro de la misma carpeta.
3. En Windows, abre [Iniciar_demo_local.cmd](Iniciar_demo_local.cmd). En Linux o macOS, desde el directorio del panel, ejecuta `.venv/bin/python -m backend --host 127.0.0.1 --port 5087 --device cpu --no-audio --no-sr`.
4. Visita [el panel local](http://127.0.0.1:5087/). **Exposición** abre la comparación de clips. Puedes cargar un archivo y elegir un intervalo de 1 s o 0,2 s. **Video en vivo** reúne la cámara, la zona y las alertas. Para capturar una muestra, conecta allí la cámara y vuelve a **Exposición**.

El [preparador](preparar_panel.py) obtiene la [revisión de Video usada en la demostración](https://github.com/AndyHHR1/Video-G-G/tree/cc7cffaabd4995a09e7fd3ea2109375eca9e366d) y aplica los archivos de [integración](integracion/). El clasificador SVM admite el modelo del equipo mediante la variable `IMAGEN_MODELO_POSTURA`.

El panel agrupa las salidas erguida e inclinada bajo «De pie» y presenta «Sentada o agachada» como segunda postura. La señal horizontal aparece como «Horizontal para revisión». El JSON conserva la salida y la regla de pose por separado. En la demostración se usa el SVM detallado con presentación agrupada porque obtuvo más aciertos que el SVM de dos clases en la misma reserva.

Para probar la exclusión del cartel conocido, define `IMAGEN_CARPETA_CALIBRACIONES` apuntando a la carpeta local de referencias. La carga de archivos admite `cartel_archivo_local.png` o la referencia del laboratorio `cartel_laboratorio.png`. La cámara del panel usa su propia referencia `cartel_camara_panel.png`. El filtro se aplica solo al reconocer el cartel en el fotograma. La revisión del clip indica los descartes e incluye la mejora de calidad y sus contornos.

La prueba local de `POST /api/imagen/v1/revision` decodificó cinco fotogramas del clip del cartel con la revisión de Video fijada por el preparador. Las cinco cajas del cartel quedaron fuera de la evidencia y se conservaron las siete cajas de persona fuera de esa zona. La respuesta conservó `imagen-evidencia-1.0`. Esta prueba comprobó la carga de un archivo local.

También se comprobó el flujo manual del panel con un JPEG extraído de la grabación existente. Se envió el fotograma a `POST /api/frame?overlay=0` y se reutilizaron su identificador, tamaño y cajas normalizadas en `POST /api/imagen/v1/revision`. Video devolvió cuatro cajas para el fotograma. Imagen conservó el identificador de Video, validó la evidencia y registró cinco descartes del cartel en cinco muestras. Las variantes disponibles fueron la original, la adaptativa, CLAHE y gamma. Queda pendiente repetir el recorrido con una cámara física.

[Guía de sustentación](docs/sustentacion-imagen.md) · [Evidencia y comparaciones del caso real](integracion/modulos/imagen/static/caso-pasamano.json) · [Resultados del piloto de Imagen](Video-G-G-dev/informes/imagen_evaluacion.md)
