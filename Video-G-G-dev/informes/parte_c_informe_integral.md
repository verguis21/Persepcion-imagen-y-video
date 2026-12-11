# Parte C · Informe integral de avance y cierre

**Fecha de revisión** 4 de diciembre de 2026. **Alcance** prototipo universitario de análisis de imágenes de escaleras, integración local con Video, pruebas y condiciones para una futura web y app. La revisión normativa toma al Perú como jurisdicción de referencia y distingue entre el piloto académico, la difusión de la exposición y una operación permanente.

## 1. Qué implementamos y cómo avanzamos

| Etapa | Resultado y evidencia |
|---|---|
| Preparación de datos | Se copiaron y verificaron por SHA-256 19 originales nuevos. Se asignaron 12 a entrenamiento y siete a reserva antes de ajustar. Se extrajeron 187 fotogramas a 1 fps y se incorporaron 105 recortes nuevos al entrenamiento inicial. Se conservaron la procedencia por grabación y la reserva anterior. |
| Etiquetado y corroboración | Se revisaron 57 cajas en seis clips reservados. La revisión corregida coincidió en 35 de 57 con la primera lectura visual. La diferencia sigue siendo relevante al interpretar las métricas. Los falsos positivos del cartel tienen etiqueta propia. |
| Detección y tratamiento de imagen | YOLO detecta personas y clases de objetos configuradas. YOLO Pose aporta articulaciones, inclinación y proximidad a muñecas o pasamanos. El original se compara con gamma, CLAHE y tratamiento adaptativo. El panel muestra el mapa de contornos y registra operaciones y mediciones por fotograma. |
| Postura | Se comparó el SVM HOG + LBP detallado con un SVM reentrenado en dos clases. Se eligió el detallado con las salidas agrupadas en **De pie** y **Sentada o agachada**. La postura horizontal queda como señal separada para revisión. |
| Cartel y objetos | Se añadió una referencia visual por vista para descartar cajas del cartel conocido. El panel muestra detecciones por clase de objeto y proximidad a una mano cuando existe esa evidencia. Se hicieron pruebas visuales con celulares, mochilas y botellas. |
| Integración de demostración | El puente con Video v5 enlaza el clip con un fotograma disparador mediante su identificador, dimensiones y cajas. La respuesta de Imagen se validó contra `imagen-evidencia-1.0`. Se verificaron la carga desde el navegador y el flujo manual con un fotograma reproducido. |
| Exposición | Se separaron **Exposición**, **Video en vivo** e **Imagen técnica**. El carrusel ofrece intervalos de 1 s o 0,2 s. Se guardaron 117 fotogramas de exposición a 5 fps de tres clips. El amarillo marca un indicio de Imagen y el rojo identifica una señal alta emitida por Video. |

**Estado de entrega.** La demostración local funciona en navegador y se verificó su presentación a 390 píxeles de ancho. El modo integrado admite captura de Video, pero el flujo completo con cámara física sigue pendiente. La web pública, la app móvil y la recepción final de evidencias por Audio y Predicción requieren trabajo adicional. La última suite completa registrada de la Parte C pasó 162 pruebas. Después se verificaron cuatro pruebas del puente de Imagen y la navegación y carga reales del panel.

[Detalle del piloto](parte_c_piloto_agrupado.md) · [Plan de grabación y auditoría de objetos](parte_c_avance_y_grabacion.md) · [Guía de exposición](../../docs/sustentacion-imagen.md)

## 2. Qué dicen las pruebas

| Prueba | Resultado observado | Alcance |
|---|---|---|
| SVM detallado con presentación agrupada | 37 de 49 aciertos, 75,5 % de exactitud y F1 macro de 0,737 | Seis clips reservados. La clase horizontal se evaluó aparte. |
| SVM entrenado con dos clases | 35 de 49 aciertos, 71,4 % de exactitud y F1 macro de 0,693 | Misma reserva y mismas etiquetas. Quedó como candidato experimental. |
| De pie | Precisión de 69,4 %, recall de 96,2 % y F1 de 0,806 | 26 referencias de prueba. |
| Sentada o agachada | Precisión de 92,3 %, recall de 52,2 % y F1 de 0,667 | 23 referencias de prueba. Conviene atacar las omisiones de esta clase. |
| Horizontal | 0 de 1 referencias marcadas por la regla de pose | La cobertura actual resulta insuficiente para evaluar de forma concluyente. |
| Cartel en encuadre calibrado | Cinco descartes y siete cajas de persona conservadas en cinco muestras | En otro encuadre, el sistema conservó tres de cinco falsos positivos anotados. |
| Celular en mano | 0 de 8 positivos y 5 de 5 controles negativos | El recorte experimental produjo dos cajas que quedaron sin asociación de mano. Se mantuvo el detector configurado. |
| Mochila y botella | Una de tres mochilas de referencia coincidió a IoU ≥ 0,50. En el segundo 2 del clip concurrido aparecieron dos cajas de mochila. La botella se omitió en dos fotos y un instante de archivo. | Comprobación preliminar en material disponible. Falta etiquetar por caja grabaciones independientes para estimar precisión y recall por objeto. |

Las métricas describen clasificación de postura y detección en estas muestras. Para evaluar el sistema de alerta completo todavía se necesitan eventos anotados, controles sin evento, falsas alertas por hora y tiempos de respuesta con cámara. La revisión humana debe conservar la posibilidad de confirmar o descartar un indicio.

### Actualización del 8 de diciembre de 2026

Se volvieron a procesar 38 fotogramas de seis videos reservados. Para las categorías agrupadas del panel, el candidato de 583 recortes reprodujo 16 aciertos de 21 y un F1 macro de 0,692. Se conserva como candidato experimental.

| Detección | Resultado en la reserva a IoU ≥ 0,50 |
|---|---|
| Persona | 27 de 42 referencias recuperadas y 10 falsos positivos. |
| Mochila | 3 de 23 referencias recuperadas y 1 falso positivo. |
| Botella | 0 de 3 referencias recuperadas. |
| Celular | 1 de 1 referencias confirmadas recuperada, con IoU de 0,749 y asociación a una mano. |

La hoja inicial omitía el celular del segundo 2,00. La revisión ampliada confirmó el objeto y reclasificó como acierto la caja que se había contado como falso positivo. Dos instantes cercanos de la misma toma requieren corroboración. En desarrollo se confirmaron ocho fotogramas con celular de cuatro grabaciones. El flujo actual no lo vinculó a una mano en ninguno. La única caja global en esos ocho cuadros quedó fuera del objeto. Hace falta ampliar la reserva con grabaciones independientes para estimar el rendimiento por clase.

En la prueba de navegador se cargó un MP4 real. El panel devolvió siete fotogramas separados por 0,2 s y descartó el cartel en los siete dentro del encuadre calibrado. También se comprobaron la comparación con contornos, el contrato de evidencia y el diseño a 390 píxeles. La revisión de celulares actualiza las referencias de evaluación. El panel sigue usando el detector configurado.

### Actualización del 10 de diciembre de 2026

[Historial por época, configuración y métricas de los dos candidatos](entrenamiento_objetos_2026-12-10/README.md)

Se copiaron 19 originales y se verificó su SHA-256. No hubo coincidencias exactas con otros 35 originales de los dos lotes previos consultados. Antes de evaluar se apartaron cinco tomas completas (`V02`, `V08`, `V13`, `V15` y `V19`) y se excluyeron tres fragmentos cortos del ajuste. Se extrajeron 57 fotogramas de referencia y se ampliaron 104 recortes de manos. Las cajas manuales comprenden 11 mochilas y 13 objetos en mano, repartidos entre desarrollo, validación y reserva. Las tomas comparten escena, sujeto aparente y contraluz, por lo que esta es una validación interna del encuadre.

| Comparación en la reserva, IoU ≥ 0,50 | Aciertos | Falsos positivos | F1 |
|---|---:|---:|---:|
| Mochila, YOLO11n global a 0,35 | 0 de 6 | 0 | 0,000 |
| Mochila, YOLO11n global a 0,15 | 2 de 6 | 0 | 0,500 |
| Mochila, YOLO11n a 0,15 sobre el recorte de persona | 3 de 6 | 0 | 0,667 |
| Mochila, candidato entrenado a 0,15 | 0 de 6 | 0 | 0,000 |
| Botella, detector base y candidato sobre recortes de muñeca a 0,15 | 0 de 2 en ambos | 0 en ambos | 0,000 |
| Celular, detector base sobre recortes de muñeca a 0,15 | 0 de 3 | 1 | 0,000 |
| Celular, candidato sobre los mismos recortes a 0,15 | 0 de 3 | 0 | 0,000 |

La prueba de mochila utilizó 15 fotogramas y la prueba de mano utilizó ocho recortes. Los YOLO11n ajustados completaron 16 épocas para mochila y 20 para celular y botella. También se probó YOLOv8s en ambas muestras y obtuvo los mismos totales que YOLO11n base a 0,15. El recorte de persona es la mejor variante observada para mochila en la reserva de este encuadre. Su precisión observada fue 3 de 3 y su recall fue 3 de 6. En la validación de desarrollo omitió las dos mochilas. Se mantienen los parámetros del panel y los pesos experimentales se conservan localmente.

En los 15 fotogramas reservados de la comparación visual, gamma redujo la mediana de zonas oscuras de 25,20 % a 5,63 %. CLAHE elevó la varianza mediana del Laplaciano de 142,88 a 311,19. El tratamiento adaptativo con restauración la elevó a 298,48. Esa medida responde al realce de bordes. A 0,35, los tres tratamientos omitieron las seis mochilas. A 0,15, gamma y adaptativo recuperaron dos y CLAHE una. Los resultados respaldan mostrar gamma cuando interese aclarar sombras y conservar la comparación de tratamientos en la exposición.

El [evaluador de cajas](../scripts/imagen_medir_objetos.py) calcula precisión, recall y F1 por clase sobre etiquetas YOLO completas. Un archivo de etiqueta vacío representa un control confirmado. Se verificaron 162 pruebas de Parte C y cuatro comprobaciones directas del conteo y las métricas. Los videos, recortes, referencias y pesos del lote están en `datos_nuevos_c/lote_2026-12-10/` en el equipo de trabajo. La subcarpeta `exposicion/` contiene tres casos con fotogramas cada 0,2 s, comparativas, contornos y cajas de referencia humana. Antes de activar el recorte de persona o volver a ajustar pesos, ampliar las cajas de objetos con distintas personas, iluminación y vistas, y reservar una sesión completa de otra jornada.

## 3. Qué vamos a agregar y cómo se comprueba

| Orden | Trabajo pendiente | Evidencia para darlo por verificado |
|---|---|---|
| 1. Preparar la siguiente grabación | Confirmar autorización de la universidad y la base aplicable para grabar, usar y mostrar imágenes. Grabar 24 originales de 8–10 s como siguiente meta del piloto. Separar 18 de desarrollo y seis de prueba por grabación y comprobar duplicados. Cubrir de pie, inclinación, sentada/agachada, horizontal en descanso plano, objetos y persona delante del cartel. | Inventario con procedencia, permisos, partición fija y variedad de personas, encuadres e iluminación. |
| 2. Completar las etiquetas y evaluar | Corroborar posturas y marcar las cajas por clase, visibilidad, objetos en mano, conteos y contactos de pasamanos cuando sean observables. Acordar criterios y metas con el equipo antes de ver la nueva reserva. | Acuerdo documentado, cobertura por clase, matrices, exactitud, precisión, recall y F1. Para objetos, añadir IoU y métricas por clase. Para alertas, contar omisiones y falsas alertas por hora. |
| 3. Probar cámara y objetos | Calibrar escalera, pasamanos y cartel en la instalación prevista. Probar persona delante del cartel, contraluz, oclusiones, celular pequeño y manos vacías. Ajustar con desarrollo y evaluar una vez en la reserva. | Cajas y capturas comprobadas, registro de errores por condición y verificación de que una persona real se conserva delante del cartel. |
| 4. Integrar Video, Imagen, Audio y Predicción | Acordar identificador de evento, hora común, versiones del esquema y responsables por ruta. Probar que Predicción reciba evidencia y que Audio pueda asociarse con el mismo evento cuando se habilite. | Prueba de extremo a extremo con mensajes faltantes, retrasados o repetidos, y resultado que se pueda rastrear hasta sus entradas. |
| 5. Preparar web y app | Preparar un entorno de pruebas con HTTPS, acceso por rol, límites de carga, registros y manejo de errores. Validar en un teléfono real permisos de cámara, reintentos, pérdida de conexión, latencia y concurrencia. Elegir con el equipo entre web instalable y cliente nativo según la entrega. | Despliegue reproducible, pruebas con dispositivo real y revisión de acceso y datos antes de habilitar usuarios externos. |

## 4. Revisión de seguridad y protección de datos

### Controles y hallazgos del prototipo

- **Acceso.** El iniciador escucha en `127.0.0.1`. Video v5 dispone de un secreto compartido mediante `PANEL_TOKEN`. Ese control permite el modo local abierto si la variable está ausente. Antes de exponer el servicio, se requiere acceso individual, roles, autorización por recurso y pruebas de que cámara, evidencias, descargas y funciones administrativas conservan los límites de acceso detrás del servidor web.
- **Archivos y evidencias.** La revisión aplica un límite de 18 MB, un tiempo máximo de clip y un directorio temporal. Video v5 tiene lógica de pixelado para evidencia de alertas. La comparación de Imagen también genera JPEG de la vista original y sus variantes. Se debe comprobar la protección en cada salida y no extender el supuesto de pixelado de Video al resto del recorrido.
- **Material compartido.** Los originales nuevos y los resultados locales están excluidos por Git. El historial del proyecto ya contiene fotos del desarrollo y la demostración anterior conserva vistas incrustadas en HTML y JSON. Antes de distribuirla, inventariar el material, comprobar el permiso y alcance de difusión, y preparar una versión anonimizada o una demostración alternativa si corresponde. Cualquier intervención sobre el historial se coordina con el equipo.
- **Datos a inventariar.** Originales, audio si se activa, miniaturas, imágenes de alerta, JSON, etiquetas, registros y copias. Una imagen exportada dentro de un JSON sigue siendo una imagen. Las coordenadas y posturas se deben tratar como vinculables mientras puedan asociarse con la persona o la grabación. El análisis de postura y el reconocimiento de identidad requieren una evaluación distinta según el uso real.

### Normativa peruana que corresponde revisar

| Referencia | Qué debe confirmar la universidad o el responsable |
|---|---|
| **Ley N.° 29733 y D. S. N.° 016-2024-JUS** | Identificar al responsable y a los encargados, justificar la base aplicable, informar finalidades y destinatarios, limitar datos y conservación, atender derechos ARCO y documentar seguridad. Evaluar inscripción si se forma un banco de datos personales. Revisar alojamiento o transferencias al exterior si se usa nube. [Ley N.° 29733](https://www.gob.pe/institucion/congreso-de-la-republica/normas-legales/243470) · [Reglamento vigente](https://www.gob.pe/institucion/smv/normas-legales/6426760-016-2024-jus) · [Trámite de inscripción](https://www.gob.pe/institucion/anpd/pages/8060-inscribir-banco-de-datos-en-el-registro-nacional-de-proteccion-de-datos-personales) |
| **Directiva N.° 01-2020-JUS/DGTAIPD** | Si la instalación opera como videovigilancia, verificar aviso visible, información al público, acceso restringido, retención y eliminación. La regla general de la Directiva prevé 30 a 60 días para imágenes o voces grabadas, con reglas específicas y excepciones. Las tomas académicas y la difusión de la demostración requieren evaluar su propia finalidad, permiso y plazo. [Directiva de videovigilancia](https://www.gob.pe/institucion/anpd/informes-publicaciones/1938476-directiva-para-el-tratamiento-de-datos-personales-mediante-sistemas-de-videovigilancia) |
| **Incidentes de datos personales** | Documentar los incidentes y definir responsable y canal de escalamiento. El artículo 34 del Reglamento establece notificación a la ANPD dentro de 48 horas desde que se conoce el incidente en los supuestos que describe. También se debe verificar cuándo avisar a las personas afectadas y al Centro Nacional de Seguridad Digital. [Reglamento oficial, artículos 34 a 36](https://cdn.www.gob.pe/uploads/document/file/7568330/6426760-decreto-supremo-n-016-2024-jus-reglamento-de-la-ley-n-29733-ley-de-proteccion-de-datos-personales-publicado-nov-2024.pdf#page=10) |
| **Ley N.° 31814 y D. S. N.° 115-2025-PCM** | Verificar el alcance según el uso real de las alertas, la clase de personas monitoreadas y el grado de automatización. Revisar la clasificación de riesgo, transparencia, supervisión humana y privacidad. La etiqueta «señal alta» del panel es operativa y la clasificación jurídica emplea sus propios criterios. [Reglamento de IA](https://www.gob.pe/institucion/pcm/normas-legales/7133522-115-2025-) |
| **ISO/IEC 27001:2022 y RQNF14** | Usar la norma como referencia del requisito académico para gestión de riesgos, controles de acceso, registros, retención, incidentes y responsables. El trabajo de prototipo y las pruebas técnicas documentan controles concretos. Una evaluación del sistema de gestión sería un trabajo adicional. [ISO/IEC 27001:2022](https://www.iso.org/standard/27001) · [Decisiones de RQNF14 y RQNF19](../DECISIONES_3.md) |

### Evidencia que debe acompañar la revisión final

Antes de nuevas grabaciones conviene disponer de las autorizaciones y del texto informativo que corresponda, con finalidades separadas para entrenamiento, evaluación y difusión. Para un piloto en un espacio transitado, la universidad debe definir cómo tratar a visitantes, terceros visibles, audio y menores si los hubiera. Conviene reducir el encuadre al área necesaria y decidir desde el inicio qué evidencia se conserva.

Antes de abrir la web o app se debe reunir el inventario y flujo de datos, responsable y proveedores, avisos y permisos, matriz de accesos, retención y borrado, registro de incidentes, pruebas de anonimización y acceso, y procedimiento para solicitudes ARCO y retiro de material. La validación técnica y la revisión formal con la universidad forman dos controles de salida del proyecto.
