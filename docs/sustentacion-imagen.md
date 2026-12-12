# Sustentación del módulo Imagen

## Qué mostrar primero

Abre **Imagen · Revisión de clips** y elige el instante **2 s** del caso preanalizado. El selector de etapas mantiene ese instante. En **Calidad óptica** se lee el original. En **Mejora de imagen** se comparan los tratamientos. **Personas y objetos** muestra el resultado anotado del flujo adaptativo y las cajas globales del tratamiento elegido. **Entorno** distingue el mapa de contornos de las mediciones que requieren calibración. **Postura** muestra la clase estimada, la regla geométrica y las relaciones observables por persona. Si falta un resultado, la vista indica su disponibilidad.

Para mostrar la entrega, abre **Video en vivo**, conecta la cámara y vuelve a **Imagen · Revisión de clips** con el botón del panel. En **Entrada del clip**, puedes marcar cuatro segundos o habilitar la captura ante riesgo alto. La entrada indica si el clip viene de Video o de un archivo local. Abre **Detalles técnicos y contrato JSON** para explicar la ruta REST y descargar la evidencia.

En **Mejora de imagen**, alterna Gamma, CLAHE y Adaptativo. El original permanece visible. Las dos columnas se miden antes de comprimir las vistas previas.

| Tratamiento en 2 s | Luminosidad media (gris de 0 a 255) | Cajas de persona de YOLO global |
|---|---:|---:|
| Original | 121,22 | 2 |
| Gamma | 139,43 | 2 |
| CLAHE | 124,12 | 2 |
| Adaptativo | 121,22 | 2 |

**Qué decir.** «Gamma aclaró la toma en 18,21 niveles. El modo adaptativo conservó este fotograma. YOLO devolvió dos cajas de persona con los tres tratamientos y con el original. Para saber si una caja es correcta hace falta la anotación humana». El botón de comparación descarga las medidas, las operaciones y las coordenadas por tratamiento. En Postura se muestran por separado las salidas de la regla y del SVM. En Detalles técnicos se identifican las técnicas y se conserva el JSON sin resumir.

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



## Cierre de la demostración

El laboratorio muestra, por fotograma, calidad óptica, correcciones, personas y objetos, entorno y postura. Media y desviación del gris describen luminosidad y contraste. Laplaciano y Fourier aportan indicadores de detalle. Gamma, CLAHE y el modo adaptativo se comparan sobre el mismo instante y se conserva el original. YOLO11 localiza personas y objetos. YOLO11-pose estima articulaciones; IoU asocia sus recuadros. Si solo se obtiene la pose, su caja también sirve para el acercamiento y para el clasificador. La calibración es específica del encuadre y Canny/Hough cuenta líneas dentro de la zona calibrada. En una vista sin calibración, la interfaz deja esa medición como no evaluable.

El SVM recibe los recortes de persona, con HOG y LBP, escalado y PCA. La interfaz muestra por separado la clase estimada y la regla geométrica de hombros y caderas. La salida horizontal de una regla visual se presenta como indicio. En el piloto, se añadieron etiquetas de desarrollo de dos lotes a las históricas y se evaluaron 32 recortes de seis grabaciones reservadas del lote del 8 de diciembre. La evaluación mide la clasificación con cajas previamente anotadas.

| Clase | SVM histórico | SVM ampliado |
|---|---:|---:|
| Erguida | 8/10 | 9/10 |
| Inclinada | 2/3 | 2/3 |
| Sentada o agachada | 4/8 | 5/8 |
| Horizontal | 0/11 | 0/11 |
| Total | 14/32 | 16/32 |

Para repetir el entrenamiento desde `Video-G-G-dev`, ejecutar `python -m scripts.imagen_piloto_posturas --datos RUTA_DATOS --salida RUTA_RESULTADOS`. Colocar el candidato elegido en `runs/imagen/postura_svm.joblib` o pasar `--modelo-postura RUTA_MODELO` al iniciar el laboratorio. En el panel integrado usar `IMAGEN_MODELO_POSTURA`. Los pesos de celular se instalan localmente como `Video-G-G-dev/weights/celular_fpi.pt` en el laboratorio y `models/imagen/celular_fpi.pt` en el panel integrado. Con ese archivo, el especialista produce las cajas de celular y el general las demás clases.

**Resultados y contratiempos.** En la muestra local de calidad hubo 3/23 mochilas y 0/3 botellas acertadas, sin aumento al aplicar los tratamientos. El especialista encontró los dos celulares anotados de una misma toma, junto a la escalera. En 80 imágenes externas de prueba, a 640 px y umbral 0,45, obtuvo 17 aciertos de 40 y 8 falsos positivos. La baja cobertura de posturas horizontales y objetos pequeños, los falsos positivos y la calibración por encuadre limitan el piloto. Las cifras corresponden a sus respectivas muestras.

**Límite entre Video e Imagen.** Video v5 procesa la cámara y emite la señal temporal y el identificador del cuadro. En Imagen · Revisión de clips, la cámara del navegador graba los cuatro segundos posteriores al paso a señal alta si está habilitada la captura automática. También permite marcar manualmente o cargar un archivo. Imagen empieza al recibir el clip por REST y devuelve evidencia `imagen-evidencia-1.0` para un consumidor de Predicción. La recepción efectiva por el módulo de Predicción y la validación en una escalera con cámara física quedan pendientes. La demostración usa un servidor local.

**Normativa peruana y evidencia.** La Ley 29733 y su Reglamento (D. S. 016-2024-JUS), así como la directiva peruana de videovigilancia cuando corresponda, son referencias para revisar finalidad, información a las personas, acceso y conservación. En el piloto se comprobó procesamiento local y borrado del archivo temporal del servidor tras el análisis. Esto documenta controles puntuales. Una instalación real debe validar sus avisos, autorización y política de conservación con la institución. [Reglamento oficial](https://www.gob.pe/institucion/anpd/normas-legales/6554453-16-2024-jus) · [Directiva de videovigilancia](https://www.gob.pe/institucion/minjus/noticias/77861-minjusdh-aprueba-directiva-para-el-tratamiento-de-datos-personales-mediante-sistemas-de-videovigilancia).
