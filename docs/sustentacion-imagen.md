# Sustentación del módulo Imagen

## Qué mostrar primero

Abre **Exposición**. La primera vista muestra el caso preanalizado de `Pasamano.mp4`. Elige **2 s** y alterna entre **Gamma**, **CLAHE** y **Adaptativo**. A la izquierda permanece el original del mismo instante. Abre **Mediciones y detecciones por objeto** para mostrar los conteos. Ambas columnas se miden antes de comprimir las vistas previas. **Video en vivo** contiene la cámara y las alertas, e **Imagen técnica** permite inspeccionar una foto.

| Tratamiento en 2 s | Luminosidad media (gris de 0 a 255) | Cajas de persona de YOLO global |
|---|---:|---:|
| Original | 121,22 | 2 |
| Gamma | 139,43 | 2 |
| CLAHE | 124,12 | 2 |
| Adaptativo | 121,22 | 2 |

**Qué decir.** «Gamma aclaró la toma en 18,21 niveles. El modo adaptativo conservó este fotograma. YOLO devolvió dos cajas de persona con los tres tratamientos y con el original. Para saber si una caja es correcta hace falta la anotación humana». El botón de comparación descarga las medidas, las operaciones y las coordenadas por tratamiento. En el flujo adaptativo abre el detalle de pose para ver por separado las salidas de la regla y del SVM. El detalle técnico también muestra Fourier, desenfoque, restauración, objetos y geometría de escena.

## Cómo se conectan las partes

| Tramo | Qué se intercambia | Cómo comprobarlo |
|---|---|---|
| Versión de partida | El panel del equipo de Video, en `modelo-v5`, acredita la incorporación previa de Imagen desde `s7-imagen`. La copia de trabajo incorpora técnicas de `verguis21/master`. | Comparar la pestaña original de fotografía con la nueva comparación multitécnica por clip. Las revisiones de partida están enlazadas debajo. |
| Video al navegador | `POST /api/frame?overlay=0` devuelve el identificador del cuadro procesado, sus dimensiones, detecciones y señal temporal. El resultado puede llegar con retraso. | El panel busca el JPEG con el mismo `frame_id`. El ensayo guardado envió el original de 2 s por esa ruta. Video devolvió el mismo ID y cero cajas en esa respuesta. Es un resultado observable de ese intercambio. |
| Selección del intervalo | En cámara del navegador, el paso a señal alta o el botón manual inicia una grabación de los cuatro segundos siguientes. El motor de Video sigue recibiendo fotogramas. | Abrir «Recibir otro clip», conectar la cámara y marcar una muestra. El panel permite reproducir la grabación y muestra aparte el cuadro disparador. Un intervalo previo al disparo sería una ampliación. |
| Video a Imagen | `POST /api/imagen/v1/revision` recibe el clip y, para captura en vivo, el motivo, el ID, las dimensiones y las cajas normalizadas del disparador. Convierte las cajas a píxeles en ese fotograma. | Ejemplo geométrico verificable: para 640 × 360, la caja [0,25, 0,25, 0,75, 0,75] corresponde a [160, 90, 480, 270] px. El dibujo de referencia utiliza esas coordenadas exclusivamente en su JPEG. |
| Imagen a revisión | El servidor normaliza el clip a 10 fps para lectura. La revisión rápida analiza un instante por segundo y la detallada analiza cada 0,2 s. Una pasada aporta pose, relaciones y recuperación. Las comparaciones cuentan las cajas del detector global por tratamiento. | Alternar segundos y descargar los dos JSON. Ambos comparten `clip_id`. `evidencia` usa el contrato `imagen-evidencia-1.0`; el archivo de comparación conserva el vínculo con Video y las medidas por variante. |
| Imagen, Audio y Predicción | Los equipos pueden usar el identificador del evento para relacionar sus resultados. La recepción final en Predicción y la correspondencia entre los relojes de Audio y Video están pendientes. | Acordar un ID común y un reloj compartido. Reproducir un evento conocido, comparar los instantes y conservar la respuesta del consumidor. El clip de Imagen usa segundos relativos desde su inicio. |

[Video de partida, cc7cffa](https://github.com/AndyHHR1/Video-G-G/tree/cc7cffaabd4995a09e7fd3ea2109375eca9e366d) · [Imagen de partida, 1bab831](https://github.com/verguis21/Persepcion-imagen-y-video/tree/1bab831612481404e7f762f4ba249dbccd3a948a) · [Evaluación aportada por Imagen](https://github.com/verguis21/Persepcion-imagen-y-video/blob/1bab831612481404e7f762f4ba249dbccd3a948a/Video-G-G-dev/informes/imagen_evaluacion.md)

## Qué evidencia está disponible

El material local de exposición está en `Video-G-G-dev/datos_nuevos_c/lote_2026-12-04/exposicion/`. Cada caso incluye un clip, fotogramas a 5 fps, un índice con tiempos reales y una comparación visual. El caso del cartel calibrado sirve para mostrar el descarte. El encuadre nuevo sirve para explicar un indicio de postura y el límite de la calibración. En la escalera concurrida, el segundo 2 muestra dos cajas de mochila antes y después de CLAHE. Los instantes amarillos corresponden a indicios de Imagen. El aviso rojo identifica un disparo de señal alta recibido de Video. Las tomas nuevas sirven como evidencia de revisión y carecen de una caída confirmada.

En el equipo de trabajo, `Video-G-G-dev/datos_nuevos_c/lote_2026-12-10/exposicion/` contiene los ejemplos nuevos de **botella**, **celular** y **mochila**. Usa `comparacion_calidad.jpg` para mostrar el original, gamma, CLAHE y el tratamiento adaptativo. Usa `referencia_humana.jpg` para señalar dónde se anotó el objeto y explicar qué omitió el modelo. Los clips para probar el carrusel están en `originales/` del mismo lote. Los casos corresponden a `V02`, `V13` y `V19`, respectivamente. [Métricas y alcance de la validación](../Video-G-G-dev/informes/parte_c_informe_integral.md#actualización-del-10-de-diciembre-de-2026)

Los 187 fotogramas etiquetados del lote del 4 de diciembre se obtuvieron a 1 fps. La secuencia de exposición a 5 fps se generó aparte y no entra al entrenamiento. La reserva mantiene siete grabaciones completas para evaluación. Para mejorar el modelo se necesitan grabaciones independientes con más variedad de personas, encuadres, iluminación y ejemplos de las clases débiles. En particular, conviene reunir tomas horizontales en un descanso plano, celulares visibles con controles de manos vacías y una persona pasando delante del cartel.

- **Compartido previamente.** El README y el código publicado de Video acreditan la versión anterior de Imagen. El repositorio de Imagen conserva el contrato, código y métricas de su piloto. Un archivo de ejemplo de contrato sirve para probar la estructura. Para una afirmación de desempeño, usar la evaluación con etiquetas.
- **Producido en esta demostración local.** El caso preanalizado contiene observaciones de cuatro instantes. Los JSON del navegador permiten seguir desde un clip hasta las variantes de cada fotograma. El panel también puede repetir el análisis sobre un MP4, MOV o WebM propio de hasta 10,5 segundos y 18 MB.
- **Pruebas de integración.** Se verificaron 77 pruebas de Video e Imagen en la selección ejecutada, incluida la conversión de coordenadas y la validez del caso. Chrome con cámara simulada completó el camino manual y el disparo ante una señal alta controlada. El servidor procesó las grabaciones con modelos reales. La prueba móvil usó un navegador de 390 píxeles de ancho.
- **Alcance académico.** En la prueba más reciente, el panel agrupado acertó 37 de 49 posturas con F1 macro de 0,737. La regla de pose omitió la única referencia horizontal. La calibración del cartel funciona en el encuadre conocido y necesita verificación en otras vistas. Las métricas describen el piloto de posturas en las grabaciones evaluadas.
- **Calibración y despliegue.** Para cámara en vivo, dibujar el polígono de la escalera y las líneas de pasamanos en la vista correspondiente de Video. Los archivos externos se analizan sin esa calibración. Quedan por validar una cámara física sobre la escalera, HTTPS en celular, concurrencia y persistencia documental. La checklist ISO del informe continúa siendo parcial.

## Cómo abrirlo

Para repetir la comprobación de objetos con los clips locales, entra a **Exposición**, despliega **Cargar un clip o capturar desde Video**, elige **0,2 s · detallado** y usa **Abrir clip local**. En el caso reservado con celular confirmado, salta a **2,00 s** y abre **Detecciones y postura del flujo adaptativo** para comparar la caja con el original. Revisa la asociación a la persona en la evidencia descargable. En el clip del cartel, prueba el encuadre calibrado y comprueba que el panel registre el descarte. [Resultados del lote del 8 de diciembre](../Video-G-G-dev/informes/parte_c_informe_integral.md#actualización-del-8-de-diciembre-de-2026)

En esta máquina, el panel de prueba usa **http://127.0.0.1:5089**. El servicio se inició en CPU con Video e Imagen. Puedes detenerlo con el botón del panel. La muestra HTML entregada junto al proyecto abre directamente desde archivos, permite comparar los tratamientos y descargar resultados incluso sin servidor.

En otra instalación, usar el instalador del repositorio de Video, preparar los pesos que comprueba `tools/download_models.py` y ejecutar desde la raíz `python -m backend --host 127.0.0.1 --port 5087`. Para usar el SVM del equipo, definir `IMAGEN_MODELO_POSTURA` con la ruta al modelo entrenado y usar las dependencias de `requirements/modulos.txt`. Para la captura desde un teléfono se requiere un servidor accesible desde ese dispositivo por HTTPS.

Los originales del clip cargado se procesan temporalmente. Las descargas de evidencia y comparación quedan bajo control del operador. Este prototipo y sus imágenes se prepararon para demostración local.

