# Bandeja web de alertas

La PC de la cámara sigue ejecutando el panel integrado. Esta bandeja recibe una alerta con identificador, cámara, ubicación, hora, severidad y un JPEG. El operador abre la evidencia y registra si confirma o descarta el evento. Mientras la bandeja está abierta, avisa de las nuevas alertas que recibe.

## Analizar un clip desde cualquier equipo

En la bandeja publicada, inicia sesión y abre **Analizar un clip**. Indica dónde se grabó y elige un video de hasta 18 MB. El navegador ejecuta MediaPipe Pose Landmarker sobre los primeros 10,5 segundos. Si el códec no se puede reproducir, la web envía el clip a Render para preparar una copia temporal H.264. La conversión elimina sus archivos temporales al terminar y devuelve el video sin audio. Cuando la misma región muestra una postura horizontal en dos cuadros consecutivos, se registra un indicio y se guarda solo el fotograma pixelado. Puedes reintentar con el mismo clip y ubicación sin duplicar el evento. Esta revisión de postura es independiente de los resultados del motor completo de Video e Imagen. [Modelo web de MediaPipe](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker?tab=Web)

En **Analizar un clip**, después del análisis puedes reproducir el video y seleccionar cualquiera de los fotogramas muestreados cada 0,25 s. Las miniaturas distinguen una pose localizada de una postura horizontal propuesta. La galería se conserva en el navegador aunque no haya alerta.

Abre **Revisión por etapas** para recorrer la interfaz integrada con el caso preanalizado del proyecto. Incluye el fotograma de referencia de Video, el carrusel, calidad óptica, tratamientos, detecciones, contornos, postura y descargas de evidencia. El caso se reproduce desde los datos del repositorio. Las cargas propias se procesan desde **Analizar un clip**.

## Ejecutar en local

Desde la raíz del repositorio, instala las dependencias de `web_alertas/requirements.txt` en un entorno Python. Configura tres secretos independientes de al menos 24 caracteres en `ALERTAS_SESSION_KEY`, `ALERTAS_CLAVE_REVISION` y `ALERTAS_TOKEN_CAMARA`. Ejecuta:

```powershell
python -m flask --app web_alertas.app:crear_app run --host 127.0.0.1 --port 5092
```

En otra terminal, configura el mismo `ALERTAS_TOKEN_CAMARA` y ejecuta:

```powershell
python -m web_alertas.enviar http://127.0.0.1:5092 --demo
```

Abre el panel en `http://127.0.0.1:5092` con la clave de revisión. El evento etiquetado como **simulado** incluye un JPEG generado para la prueba. Para enviar una alerta de Video con evidencia autorizada, usa `--evento ID --panel http://127.0.0.1:5087 --camara "Cámara 1" --ubicacion "Escalera 1"`. Si el panel local requiere `PANEL_TOKEN`, configúralo solo en la terminal del emisor.

## Despliegue en Render

El Blueprint para el piloto está en [`render.alertas.yaml`](../render.alertas.yaml). Define un servicio web y un Postgres de prueba en la misma región.

- Build: `pip install -r web_alertas/requirements.txt`
- Inicio: `gunicorn --bind 0.0.0.0:$PORT 'web_alertas.app:crear_app()'`
- Salud: `/salud`
- Variables: los tres secretos anteriores y `DATABASE_URL` con la conexión interna del Postgres del servicio. En local, sin `DATABASE_URL`, se guarda en SQLite bajo `.alertas-local/`.

## Conectar la PC de la cámara

En Windows, con el panel de Video ya preparado y el archivo local `.alertas-local/acceso_render.json`, ejecuta `./Iniciar_alertas_web.ps1`. Se puede indicar la instalación con `-PanelDir`, un entorno con `-Python`, y el nombre de la cámara y escalera con `-Camara` y `-Ubicacion`. Abre el panel local para activar Video en vivo o cargar un clip en Exposición.

Las alertas altas nuevas de Video viajan con el fotograma guardado por el motor. En clips subidos, dos fotogramas consecutivos con postura horizontal y cajas que coinciden generan un **indicio para revisar** de severidad media. Se envía el segundo fotograma con pixelado de la vista. El pixelado reduce detalle identificable sin garantizar anonimización completa. Los reintentos salen de una cola SQLite y conservan el mismo identificador. La revisión en Render sigue siendo necesaria para confirmar o descartar el evento.

El piloto usa acceso compartido para revisión y conserva el JPEG en la base de datos. Para operación continua falta acceso individual, políticas de retención y notificaciones con el navegador cerrado. La app móvil y la asignación al guardia se integrarán después sobre el identificador de alerta existente.

## Entrada opcional en Vercel

Importa el repositorio en Vercel con **Root Directory** `deploy/vercel` y sin un framework adicional. La configuración publicada reenvía las páginas, los recursos y la API al mismo servicio de Render. Conserva el backend, la base de datos y la clave de revisión. Antes de repartir el enlace de Vercel, verifica el inicio de sesión, la galería y la conversión de un MP4V de hasta 18 MB a través de la dirección nueva. [Reenvíos a un origen externo en Vercel](https://vercel.com/docs/routing/rewrites)
