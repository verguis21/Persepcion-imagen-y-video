# Análisis de clips desde el navegador

El [piloto gratuito](../web_alertas/README.md#analizar-un-clip-desde-cualquier-equipo) usa el navegador del operador para ejecutar el modelo de postura. La configuración que sigue corresponde al motor completo en un servidor dedicado.

La bandeja ya publicada recibe la alerta y la foto. El nuevo servicio ejecuta los modelos en un servidor aparte. El operador inicia sesión, abre **Imagen · Revisión de clips** y sube un MP4, MOV o WebM. Si el análisis encuentra postura horizontal repetida en la misma región, guarda el segundo y encola una imagen para revisión en la bandeja. El servidor procesa una carga de clips a la vez.

## Publicar el servicio de análisis

El [Blueprint de análisis](../render.analisis.yaml) define un servicio Docker de 2 GB y un disco para preservar los envíos pendientes. Se aplica por separado del [piloto de alertas](../render.alertas.yaml), que conserva su dirección y su base de datos. La configuración de 2 GB es un punto de partida. Durante la prueba hay que registrar memoria y latencia con clips representativos.

En Render, selecciona la rama que contiene el Blueprint y la ruta `render.analisis.yaml`. Configura `ALERTAS_TOKEN_CAMARA` con el valor de ingestión del servicio de alertas. `PANEL_TOKEN` es la clave independiente del analizador y `ALERTAS_DESTINO` indica a qué bandeja se envían las evidencias. Render comprueba `/salud`, que responde correctamente cuando el módulo de Imagen está disponible. [Despliegue de contenedores en Render](https://render.com/docs/docker)

En un servidor Linux existente se puede usar la misma imagen. Desde la raíz del repositorio:

```sh
docker build -f deploy/analisis.Dockerfile -t escaleras-analisis:piloto .
docker run --rm -p 127.0.0.1:10000:10000 --env-file analisis.env \
  -v cola-alertas:/datos escaleras-analisis:piloto
```

El archivo `analisis.env` vive fuera del control de versiones. Define `PANEL_TOKEN`, `ALERTAS_TOKEN_CAMARA` y `ALERTAS_DESTINO`. Sitúa el servicio detrás de un proxy HTTPS para accederlo desde otros equipos.

## Prueba de entrega

Desde otra computadora, abre la URL del analizador, inicia sesión y sube un clip sin indicios y otro con una postura horizontal anotada. Comprueba que solo el segundo produce una alerta y que el segundo marcado y el fotograma coinciden en la bandeja. Vuelve a cargar el mismo clip y verifica que se conserva un solo evento. El servicio de análisis publicado en esta etapa admite archivos. Video en vivo y las notificaciones de la app se incorporan después.
