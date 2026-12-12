# Panel integrado de Video e Imagen

La pantalla principal tiene **Video** arriba e **Imagen** abajo. Abre un archivo una sola vez en Video o conecta una webcam. Envía el video completo si dura hasta 10,5 s, o usa **Grabar clip** para capturar hasta 10 s y analizar el tramo.

## Preparar una copia nueva en Windows

Necesitas Git, Python 3.11 o 3.12 de 64 bits y un navegador actual. Usa Edge o Chrome para reproducir un archivo como fuente y grabar desde esa fuente. La webcam es opcional. La instalación inicial requiere Internet para clonar, instalar dependencias y descargar los pesos públicos. La demostración usa CPU y escucha en 127.0.0.1.

Desde PowerShell:

```powershell
git clone --branch video_e_imagen_andre --single-branch https://github.com/verguis21/Persepcion-imagen-y-video.git
cd Persepcion-imagen-y-video
py -3.11 preparar_panel.py
cd .demo_local\Video-G-G-modelo-v5
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements\torch-cpu.txt
.\.venv\Scripts\python.exe -m pip install -r requirements\demo-local.txt
.\.venv\Scripts\python.exe arrancar_demo.py --preparar-pesos
.\.venv\Scripts\python.exe arrancar_demo.py
```

Si solo tienes Python 3.12, cambia `py -3.11` por `py -3.12`. Abre [el panel local](http://127.0.0.1:5087/) y deja la terminal abierta. En los arranques siguientes, puedes abrir [Iniciar_demo_local.cmd](Iniciar_demo_local.cmd) desde la raíz del repositorio. Si el puerto está ocupado, ejecuta `arrancar_demo.py --port 5089` y abre el puerto elegido.

El [preparador](preparar_panel.py) descarga la revisión fija de Video y aplica los archivos de [integración](integracion/). Si ya preparaste otra versión, conserva esa carpeta y usa `python preparar_panel.py --destino .demo_local/actualizada` para preparar una nueva. Ejecuta la instalación y el arranque desde la carpeta nueva.

La rama incluye el detector de celular actual, el candidato opcional y el SVM de postura usados en la demostración. Los otros pesos se descargan con el instalador de modelos. La codificación de video usa el FFmpeg incluido en `imageio-ffmpeg`. Para el flujo descrito, el arrancador desactiva Audio y Real-ESRGAN en Video. En Linux y macOS usa el ejecutable `.venv/bin/python` y la instalación de PyTorch que corresponda al sistema en lugar de las rutas de Windows.

## Probar el flujo

1. Arriba, pulsa **Abrir video local** y elige un MP4, MOV o WebM. Para probar la otra fuente, pulsa **Conectar webcam** y concede permiso al navegador.
2. Pulsa **Analizar video en Imagen**, o pulsa **Grabar clip** y luego **Guardar ahora**. En **Opciones para enviar a Imagen** puedes escoger el intervalo de análisis. **Volver a reproducir** reinicia el archivo ya seleccionado.
3. Abajo, elige un instante. Revisa calidad óptica, comparación de mejora, personas y objetos, pose y postura, y entorno. **Datos y descarga** muestra el JSON del instante y permite descargar el JSON completo del clip.
4. Para probar el pasamanos y los escalones con cámara, usa **Configurar zona** sobre una vista fija antes de grabar. Los archivos locales necesitan una referencia de su propio encuadre para que el pasamanos sea evaluable. La cercanía en la imagen es un indicio visual.

También puedes abrir [la comparación técnica guardada](Comparacion_tecnica_Imagen.html), que contiene un caso preanalizado. El panel permite abrirlo desde **Ver caso de muestra**. Puedes usar un clip propio para probar la inferencia.

[Guía de sustentación](docs/sustentacion-imagen.md) · [Ejemplo de evidencia](integracion/modulos/imagen/static/caso-pasamano.json)
