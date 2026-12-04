# Parte C · Informe de avance y plan de grabación

## Estado de la Parte C

Se incorporaron 19 videos nuevos al proyecto. Doce aportaron muestras para entrenamiento y siete quedaron reservados completos. La comparación de posturas se hizo en seis clips de prueba. El séptimo se usó para una revisión funcional de oclusiones. Los originales, las etiquetas y los modelos se conservan localmente.

El panel muestra **De pie** y **Sentada o agachada**. La inclinación queda como observación de pose. **Horizontal** se revisa por separado. Agrupar las salidas del SVM detallado obtuvo **37 de 49 aciertos, 75,5 % de exactitud y F1 macro de 0,737**. El SVM reentrenado con dos clases obtuvo **35 de 49, 71,4 % y F1 macro de 0,693**. La demostración usa el primer modelo. La regla de pose omitió el único caso horizontal de la prueba.

| Clase del panel | Precisión | Recall | F1 |
|---|---:|---:|---:|
| De pie | 69,4 % | 96,2 % | 0,806 |
| Sentada o agachada | 92,3 % | 52,2 % | 0,667 |

El panel quedó dividido en **Exposición**, **Video en vivo** e **Imagen técnica**. Permite comparar el original con gamma, CLAHE, el tratamiento adaptativo y los contornos. La revisión rápida usa 1 s entre instantes y la detallada usa 0,2 s. Hay 117 fotogramas de exposición de tres clips. En el encuadre calibrado se descartaron cinco cajas del cartel. En el nuevo encuadre parcial siguieron apareciendo falsos positivos. El amarillo identifica un indicio de postura y el rojo identifica un aviso alto emitido por Video.

La evaluación piloto de postura está documentada. Para cerrar la validación de la Parte C quedan el celular en mano, la prueba de objetos con anotaciones por caja, las referencias horizontales, la cámara física y una comprobación con personas pasando delante del cartel. El alcance y los cambios técnicos están en [el informe del piloto agrupado](parte_c_piloto_agrupado.md).

## Pruebas adicionales con objetos

| Objeto | Material revisado | Resultado |
|---|---|---|
| Celular en mano | 11 fotogramas de la reserva anterior, con 8 referencias positivas y 5 controles negativos | La configuración actual acertó 0 de 8 positivos y 5 de 5 controles. Una pasada experimental sobre el recorte de persona produjo dos cajas de celular, pero ninguna quedó asociada a una mano en esta evaluación. Se conservó la configuración actual. |
| Mochila | Tres cajas de referencia dibujadas sobre fotos existentes y cuatro instantes del clip concurrido | Una de las tres cajas de referencia coincidió con una detección a IoU ≥ 0,50, con IoU de 0,892. En el segundo 2 del clip concurrido aparecieron dos cajas de mochila. En un clip del archivo se comprobó otra detección de mochila visible. |
| Botella | Dos referencias visibles en fotos y un instante de un clip del archivo | El detector omitió las dos referencias de las fotos. En el segmento `s09` de la grabación de las 11:28:58 del 10 de octubre también se ve una botella en la mano a los 5 s y no aparece una caja de botella. |

Las referencias de mochila y botella son una comprobación visual preliminar. Un recorte experimental alrededor de la persona tampoco recuperó esas referencias con el umbral de producción. Las fotos incluyen fotogramas cercanos de una misma escena y requieren anotaciones completas en varias grabaciones para estimar precisión y recall de objetos. Los resultados por foto y por instante están guardados localmente en `runs/imagen/parte_c_objetos/resultado_pruebas_objetos.json`. El montaje `segmentos_archivo_objetos.jpg` compara seis instantes de dos segmentos del archivo con sus detecciones.

## Cuánto grabar

Recomiendo **24 videos originales nuevos**, de **8 a 10 segundos cada uno**. Son **18 para desarrollo y entrenamiento**, más **6 de prueba** que se apartan antes de extraer fotogramas o ajustar modelos. En total son **3 min 12 s a 4 min de video**. Es una meta de ampliación para el piloto. La cobertura de personas, escenas y objetos determinará si basta para la validación final.

| Tomas a grabar | Para desarrollo | Para prueba | Qué debe verse |
|---|---:|---:|---|
| De pie y caminando | 3 | 1 | Subir, bajar o caminar en el descanso con el cuerpo visible. Incluir un control con las manos vacías. |
| De pie con inclinación | 3 | 1 | Inclinar el tronco y volver a la posición normal, con los pies apoyados. Este caso sigue dentro de **De pie**. |
| Sentada, agachada y transición | 3 | 1 | Alternar sentada con agachada. Mostrar la postura estable durante al menos dos segundos. |
| Horizontal para revisión | 3 | 1 | Persona ya recostada en un descanso plano, con el cuerpo completo visible. |
| Objetos visibles | 3 | 1 | Mostrar celular, mochila y botella por separado y en combinación. Incluir un tramo con manos vacías. |
| Cartel y paso de una persona | 3 | 1 | Mostrar el cartel solo al inicio y después a una persona pasando delante. Incluir la vista frontal y el encuadre lateral. |
| **Total** | **18** | **6** | **24 videos originales** |

### Cómo grabar cada toma

- Usar **2 s de contexto**, **4 a 6 s para la acción o postura** y **2 s de cierre**. Mantener la cámara fija dentro de cada toma y variar el ángulo entre videos.
- Si el teléfono lo permite, grabar en horizontal a **1080p y 30 fps**. Procurar al menos tres personas y dos vistas o sesiones. Reservar grabaciones completas con diversidad de iluminación y distancia. Mantener copias, segmentos y fotogramas de una misma grabación en la misma partición.
- Repartir los objetos entre los seis clips reservados. Una combinación concreta es celular en las tomas de pie, sentada y objetos; botella en inclinación, objetos y cartel; mochila en sentada, objetos y cartel. Usar la toma horizontal como control y registrar también ejemplos con las manos vacías.
- Para el SVM, etiquetar inicialmente a **1 fotograma por segundo** y añadir fotogramas a **0,2 s** en las transiciones. Para exponer, usar 0,2 s en el intervalo elegido. Quince cuadros consecutivos de una misma toma representan una grabación y conservan la misma partición.
- Guardar los originales con nombres de escena, como `sentada_celular_01.mp4`. Por fotograma de prueba, anotar clase, caja y visibilidad del objeto. Para celular en mano, registrar también si el objeto está en la mano, cerca de ella o fuera de alcance visible. Para el cartel, anotar su caja y las personas reales que pasen delante.
