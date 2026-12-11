# Parte C · Piloto con grabaciones agrupadas

Se reutilizaron las 549 posturas anotadas en `datos_nuevos_c/etiquetas.csv`. La auditoría por SHA-256 encontró seis pares de originales idénticos. Dos atravesaban la separación del piloto anterior. La nueva reserva contiene 11 grupos de grabación y 14 clips. Los otros 44 grupos quedan para entrenamiento. La búsqueda de hiperparámetros agrupa las copias y puntúa los recortes originales de cada partición de validación. El ajuste puede usar las versiones aumentadas de los grupos de entrenamiento.

| Postura | Filas de entrenamiento | Grabaciones de entrenamiento | Filas de prueba | Grabaciones de prueba |
|---|---:|---:|---:|---:|
| Erguida | 357 | 44 | 85 | 11 |
| Inclinada | 77 | 25 | 15 | 4 |
| Agachada o sentada | 3 | 3 | 9 | 2 |
| Horizontal | 1 | 1 | 2 | 1 |

Los grupos de distintas posturas pueden coincidir entre filas de la tabla. La agrupación reconoce copias idénticas byte por byte. Antes de la evaluación final se debe revisar si también hay archivos recodificados o tomas de una misma sesión que deban mantenerse juntas.

## Comparación y verificación

Con cinco particiones agrupadas, el entrenamiento obtuvo un F1 macro medio de 0,294 sobre 438 recortes originales de validación. El piloto anterior obtuvo 0,479 con otra reserva y otro cálculo de validación cruzada. La auditoría detectó copias repartidas en su división de entrenamiento y prueba.

En la nueva reserva se procesaron 191 fotogramas de 14 clips, con 111 posturas etiquetadas. El SVM acertó 84 de 111 y obtuvo un F1 macro de 0,345. La regla acertó 85 de 111 y obtuvo un F1 macro de 0,466. La referencia de responder siempre «erguida» acertó 85 de 111.

| Postura | Aciertos del SVM | Aciertos de la regla |
|---|---:|---:|
| Erguida | 73 de 85 | 83 de 85 |
| Inclinada | 11 de 15 | 0 de 15 |
| Agachada o sentada | 0 de 9 | 0 de 9 |
| Horizontal | 0 de 2 | 2 de 2 |

Los dos ejemplos horizontales de prueba son de una sola grabación. Las matrices y el informe detallado están en `runs/imagen/piloto_agrupado/evaluacion/`. En la lista de errores de ese informe, el prefijo `datos_propios/fotogramas` corresponde a `datos_nuevos_c/fotogramas` para esta corrida. La escasez de etiquetas limita la evaluación a postura. El contador de personas sin fila del detector requiere conteos manuales para poder interpretarse.

La única grabación reservada e independiente para ambos modelos tenía 10 posturas etiquetadas. Ambos acertaron las ocho erguidas y una de las dos inclinadas. Esa grabación sirve para comprobar que ambos funcionan sobre un mismo clip y aporta evidencia limitada para comparar su rendimiento.

El módulo produjo `imagen-evidencia-1.0` sobre ese clip real con 11 fotogramas. Se verificó su serialización JSON sin valores no finitos y se validó el resultado tras volver a leerlo. El ejemplo quedó en `runs/imagen/piloto_agrupado/evidencia_validada.json`. Pasaron las 150 pruebas automatizadas con `.venv_imagen`.

## Reproducir en Windows

Desde `Video-G-G-dev`, con los originales, clips, fotogramas y CSV accesibles localmente, ejecutar lo siguiente. El primer comando fija la reserva en `runs/imagen/piloto_agrupado/clips_prueba.txt` y la reutiliza en corridas posteriores. La semilla predeterminada es 42.

```powershell
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_entrenar_postura --solo-etiquetadas --etiquetas datos_nuevos_c/etiquetas.csv --fotogramas datos_nuevos_c/fotogramas --videos-originales datasets/escaleras/raw/Videos_nuevos --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --salida runs/imagen/piloto_agrupado/postura_svm.joblib
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_evaluar --etiquetas datos_nuevos_c/etiquetas.csv --clips datos_nuevos_c/clips --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --modelo runs/imagen/piloto_agrupado/postura_svm.joblib --salida runs/imagen/piloto_agrupado/evaluacion
```

## Segunda ronda con fotogramas recuperados

La revisión visual aportó cuatro cuadros horizontales de una grabación y dos cuadros de personas agachadas o sentadas de dos grabaciones. Se incorporaron como etiquetas experimentales en `datos_nuevos_c/etiquetas_ronda2.csv`. La selección de referencia está en `runs/imagen/piloto_agrupado/revision_frames/candidatos_postura.csv`, con prioridad `prioritaria`. Se verificó que solo cambiaron seis celdas de postura y que los seis cuadros pertenecen al entrenamiento. La configuración y la reserva de 111 posturas se conservaron para medir el efecto de esas seis etiquetas.

| Postura | Entrenamiento anterior | Entrenamiento en la segunda ronda |
|---|---:|---:|
| Agachada o sentada | 3 filas de 3 grabaciones | 5 filas de 5 grabaciones |
| Horizontal | 1 fila de 1 grabación | 5 filas de 2 grabaciones |

Ambas rondas procesaron los mismos 14 clips y 191 fotogramas. El F1 macro de prueba del SVM pasó de 0,345 a 0,350 y los aciertos de 84 a 85 de 111. La diferencia fue un acierto en «erguida». Se mantuvieron 11 de 15 aciertos en «inclinada», 0 de 9 en «agachada o sentada» y 0 de 2 en «horizontal». La regla de pose conservó su F1 macro de 0,466. El F1 macro medio de validación cruzada del SVM pasó de 0,294 a 0,285 con el mismo procedimiento y los mismos hiperparámetros seleccionados.

La segunda versión se guarda como experimental en `runs/imagen/piloto_agrupado/ronda2/`. Las seis anotaciones quedan disponibles para un entrenamiento posterior. La prueba reutilizada sirve para esta comparación y queda pendiente una prueba final con grabaciones nuevas. La prioridad es sumar ejemplos independientes de las posturas escasas antes de modificar el clasificador.

```powershell
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_entrenar_postura --solo-etiquetadas --etiquetas datos_nuevos_c/etiquetas_ronda2.csv --fotogramas datos_nuevos_c/fotogramas --videos-originales datasets/escaleras/raw/Videos_nuevos --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --salida runs/imagen/piloto_agrupado/ronda2/postura_svm.joblib
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_evaluar --etiquetas datos_nuevos_c/etiquetas_ronda2.csv --clips datos_nuevos_c/clips --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --modelo runs/imagen/piloto_agrupado/ronda2/postura_svm.joblib --salida runs/imagen/piloto_agrupado/ronda2/evaluacion
```

## Revisión ampliada de fotogramas

Se rastrearon 1.025 fotogramas con cajas pendientes de 78 clips de entrenamiento. Se omitieron copias exactas de los originales y se usó YOLO Pose para ordenar candidatos. La inspección visual confirmó una persona agachada a los 4,504 s de un segmento sin ejemplos previos de esa postura. La caja corresponde a la persona en primer plano, con las rodillas flexionadas y la mano cerca del piso. El mismo cuadro había sido propuesto también como horizontal por la estimación del torso. Los demás candidatos mostraron inclinaciones, pasos u oclusiones que impedían confirmar una muestra adicional. La búsqueda no confirmó una toma horizontal nueva.

La etiqueta se incorporó en `datos_nuevos_c/etiquetas_revision_ampliada.csv`. El entrenamiento pasa a tener seis recortes de personas agachadas o sentadas de seis grabaciones. Conserva cinco ejemplos horizontales de dos grabaciones. Se verificó que solo cambió una celda respecto de `etiquetas_ronda2.csv` y que la reserva permanece intacta. La referencia del cuadro está en `runs/imagen/piloto_agrupado/revision_pose/incorporacion.json`. Los resultados de la segunda ronda corresponden al CSV anterior.

## Datos para la siguiente ronda

Buscar 30 etiquetas útiles por clase implica añadir 23 horizontales y 15 agachadas o sentadas en total. La prioridad es reunir tres grabaciones horizontales adicionales para alcanzar cinco en entrenamiento y reservar dos grabaciones nuevas de esa clase para la evaluación final. La reserva final también debe incluir al menos dos grabaciones nuevas de personas agachadas o sentadas. Estas metas se pueden revisar según los errores y la variedad de personas, ángulos e iluminación. La postura horizontal se representa de manera estática en un descanso plano.

Completar las anotaciones de celular en mano, contacto con el pasamanos, calidad visual y conteos humanos en los fotogramas que se evalúen. Una segunda persona debe etiquetar 40 filas a ciegas y registrar el acuerdo antes de la evaluación final. La prueba final debe reservar grabaciones nuevas o sin uso previo en el desarrollo.

## Etiquetas pendientes de evaluación

El informe de Imagen ahora muestra la cobertura de cada campo y distingue la falta de referencia humana de un conteo de cero. La corrida `runs/imagen/piloto_agrupado/ronda2/evaluacion_cobertura/` verificó 111 posturas de 312 filas de persona y 191 fotogramas alineados en 14 clips. Antes de incorporar las nuevas etiquetas, el CSV de prueba carece de referencias de celular, pasamanos, calidad y conteos. Se reprodujo el F1 macro de 0,350 del SVM. Los casos de postura se identifican por clip y fotograma dentro de `datos_nuevos_c/fotogramas`.

En `datos_nuevos_c/revision_pendiente/` hay una muestra de 40 fotogramas y 61 cajas de persona, de 13 clips y 11 grabaciones de la reserva piloto. `muestra_evaluacion_preanotada.csv` contiene una primera lectura visual para confirmar. Hay 33 conteos de personas, 5 conteos de celulares, 15 etiquetas de calidad, 13 etiquetas de objetos en mano y 11 de contacto con el pasamanos. Las celdas restantes requieren revisión. Usar `0` solo si se puede confirmar que no aparece ninguno y dejar vacío un conteo que no se pueda determinar. La medida de nitidez necesita ejemplos anotados de imágenes nítidas y borrosas.

`auditoria_postura_40.csv` contiene 40 filas de entrenamiento de 25 grabaciones. Las respuestas de postura, las notas y las demás etiquetas se ocultaron. Una segunda persona puede completar esta copia y se compararán las respuestas con las filas correspondientes de `etiquetas_revision_ampliada.csv`. La muestra incluye las posturas minoritarias y sirve para revisar el acuerdo en las definiciones.

Para corroborar, abrir el etiquetador rápido en `http://127.0.0.1:8766/` en la computadora donde se ejecuta. Evaluar únicamente a la persona del recuadro rojo. Cada clic guarda la respuesta y pasa a la siguiente fila. Usar «Persona real: postura no visible» si el recuadro sí corresponde a una persona pero la postura queda oculta. Usar «Falso positivo» si el recuadro no contiene una persona. La corroboración termina al llegar a 40 de 40.

Desde `Video-G-G-dev`, estos comandos abren las copias de trabajo en los etiquetadores locales. Cada comando imprime la dirección que debe abrirse en el navegador.

```powershell
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_etiquetar_web --etiquetas datos_nuevos_c/revision_pendiente/muestra_evaluacion_preanotada.csv --fotogramas datos_nuevos_c/fotogramas --puerto 8765
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_etiquetar_rapido --etiquetas datos_nuevos_c/revision_pendiente/auditoria_postura_40.csv --fotogramas datos_nuevos_c/fotogramas --por-video 40 --puerto 8766
```

Las anotaciones quedan en esas copias hasta que se revisen. Para medir el contacto con el pasamanos, la predicción necesita una calibración que corresponda a la vista del clip. La calibración de ejemplo del repositorio corresponde a `prueba`.

## Piloto con referencias de evaluación y cámaras por clip

Se incorporaron las preanotaciones visuales en `datos_nuevos_c/etiquetas_piloto_integral.csv` para medir el flujo como piloto. La consolidación valida que los identificadores, los segundos y las cajas coincidan con el CSV base. Copia los campos de evaluación con valores y conserva las posturas originales. La validación final requiere confirmar estas referencias y evaluar una reserva nueva.

El mapa local `datos_nuevos_c/revision_pendiente/mapa_camaras.json` aplica tres calibraciones aproximadas a sus clips correspondientes. Cada vista tiene un fotograma de referencia y una imagen con los segmentos dibujados en `revision_pendiente/calibraciones/`. Los demás clips se evalúan sin calibración. El informe distingue el desempeño del pasamanos sobre todas las referencias y sobre los clips calibrados.

Para esta corrida se entrenó el SVM con 445 filas de 44 grupos. El F1 macro medio de validación cruzada fue 0,285. La reserva de 111 posturas se conservó para comparación exploratoria.

El informe en `runs/imagen/piloto_integral/evaluacion/informe.md` cubre 14 clips y 191 fotogramas. El SVM obtuvo 85 de 111 posturas correctas y F1 macro de 0,350. Seguía con 0 de 9 agachadas o sentadas y 0 de 2 horizontales. La regla de pose obtuvo un F1 macro de 0,466.

El piloto detectó 0 de 8 celulares en mano anotados. Al reprocesar los ocho fotogramas se emparejaron las ocho personas y el detector no devolvió cajas de celular. El diagnóstico está en `runs/imagen/piloto_integral/diagnostico_celular.json`. En pasamanos acertó 6 de 11 referencias totales y 6 de 6 en clips calibrados. Las otras cinco estuvieron sin predicción evaluable. La nitidez de los 15 fotogramas marcados como nítidos tuvo una mediana de 186,06 y un rango de 152,92 a 536,18. Estas métricas surgen de referencias preliminares y tamaños de muestra pequeños.

Se validó un JSON `imagen-evidencia-1.0` generado con nueve fotogramas de un clip calibrado real y con el modelo de esta corrida. El ejemplo está en `runs/imagen/piloto_integral/evidencia_validada.json`. Pasaron 153 pruebas automatizadas.

La revisión de los 14 fotogramas candidatos con menor nitidez relativa por clip no aportó referencias fiables de desenfoque global. En algunos se observa movimiento de la persona con la escena enfocada. El umbral de nitidez queda pendiente de tomas borrosas confirmadas.

```powershell
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_consolidar_revision fusionar --base datos_nuevos_c/etiquetas_revision_ampliada.csv --revision datos_nuevos_c/revision_pendiente/muestra_evaluacion_preanotada.csv --salida datos_nuevos_c/etiquetas_piloto_integral.csv
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_consolidar_revision auditar --base datos_nuevos_c/etiquetas_revision_ampliada.csv --revision datos_nuevos_c/revision_pendiente/auditoria_postura_40.csv
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_entrenar_postura --solo-etiquetadas --etiquetas datos_nuevos_c/etiquetas_piloto_integral.csv --fotogramas datos_nuevos_c/fotogramas --videos-originales datasets/escaleras/raw/Videos_nuevos --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --salida runs/imagen/piloto_integral/postura_svm.joblib
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_evaluar --etiquetas datos_nuevos_c/etiquetas_piloto_integral.csv --clips datos_nuevos_c/clips --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --modelo runs/imagen/piloto_integral/postura_svm.joblib --mapa-camaras datos_nuevos_c/revision_pendiente/mapa_camaras.json --carpeta-calibraciones datos_nuevos_c/revision_pendiente/calibraciones --salida runs/imagen/piloto_integral/evaluacion
```

El comando de consolidación requiere una ruta de salida nueva. Para incorporar una revisión posterior, indicar otro destino y usar ese CSV en el entrenamiento y la evaluación.

### Comprobación de variantes para celular en mano

Se reprocesaron 11 fotogramas de cinco grabaciones de la reserva piloto. Contenían ocho referencias positivas de dos grabaciones y cinco negativas. Las variantes original, adaptativa, CLAHE, gamma y restauración normal emparejaron las 13 personas y recuperaron cero celulares en mano. La restauración normal no se activó en esos fotogramas. Al forzar reducción de ruido y enfoque se aplicaron ambas operaciones a los 11 fotogramas. El resultado siguió siendo cero aciertos y apareció un falso positivo.

Se conserva la configuración del detector. El experimento y su resultado están en `runs/imagen/piloto_integral/comparar_celular.py` y `runs/imagen/piloto_integral/comparacion_celular_variantes.json`. Para comprobar el problema en una reserva independiente hacen falta tomas nuevas con un celular claramente visible y controles con las manos vacías u objetos distintos, repartidos entre grabaciones. El resultado actual describe un fallo del detector en esta muestra.

## Cierre del plan e integración posterior

| Criterio de la Parte C | Estado |
|---|---|
| Preparación y trazabilidad | CSV, clips, grupos por grabación y control de copias exactas operativos. La reserva final requiere grabaciones independientes. |
| Clasificador propio | HOG, LBP y SVM entrenados. El piloto obtuvo F1 macro de 0,350 y falló en las dos posturas minoritarias de prueba. |
| Evaluación e informe | Matrices y métricas reproducibles. La copia de consulta está en `informes/imagen_evaluacion.md`. Los resultados corresponden al piloto. |
| Calidad, celular y pasamanos | Hay mediciones preliminares. Faltan muestras borrosas confirmadas, una evaluación independiente del celular y calibración de las vistas que se usarán en la siguiente prueba. |
| Control de anotación | La corroboración completó 40 respuestas, con 26 coincidencias (65 %). El criterio del plan es 80 %. |
| Demostración y contrato | La API local entrega JSON válido con `imagen-evidencia-1.0`. Falta verificar que el componente de Predicción de la entrega final lo consuma. |

La comparación prevista en el paso 3 se ejecutó con 33 fotogramas con conteo preliminar. La imagen original, la adaptativa y la restaurada recuperaron 50 de 51 personas y 0 de 2 fotogramas positivos de celular. Con esta muestra se mantiene apagada la detección doble. Los resultados quedaron en `runs/imagen/piloto_integral/restauracion_plan/`.

La demo calibrada se ejecutó con `scripts.imagen_demo` y el modelo del piloto. Generó una lámina y un JSON validado de cinco fotogramas en `runs/imagen/piloto_integral/demo_plan_calibrada/`. Pasaron las 155 pruebas del repositorio.

Para la defensa de C, la unidad de división es la grabación completa porque varios cuadros consecutivos comparten persona, cámara y fondo. Los descriptores HOG resumen los bordes y LBP la textura del recorte; el SVM aprende con esos valores. El F1 macro y el recall por clase dejan ver el resultado de las posturas minoritarias aunque la postura erguida domine el conjunto.

### Partes A y B en Git

`master` ya contiene código de A para calidad, restauración y evidencia, y de B para escena, pasamanos y relaciones persona–objeto. La rama publicada `origin/dev-andre` en `58fcaeee` reorganiza esos archivos y varios puntos de entrada. La simulación contra `master` reportó conflictos en `app/imagen_web/integracion.py` y `app/modulo_imagen/salida/evidencia.py`. La rama también incorpora un CSV en `datos_propios/`; debe distinguirse del CSV local antes de una unión. La simulación no modificó `master`.

Al recibir las ramas definitivas de A y B, contrastar su código con el que ya está en `master` y hacer la unión en una rama de integración. Revisar primero el esquema de evidencia, las rutas HTTP, las calibraciones, los nombres de módulos y la forma en que Predicción consume el JSON. Verificar el flujo con un clip real, el laboratorio y las pruebas automatizadas antes de actualizar `master`.

### Despliegue web y móvil

| Entrega | Base disponible | Trabajo pendiente |
|---|---|---|
| Web | Panel Flask, captura de navegador, carga de archivos, alertas y laboratorio de Imagen. | Integrar la evidencia con Video/Predicción, validar sesión y acceso a medios, empaquetar dependencias y pesos, configurar HTTPS, registros y retención, y medir concurrencia y latencia en el servidor elegido. |
| App móvil | Contrato JSON de Imagen y rutas locales que permiten probar el backend. | Definir Android y/o iOS y decidir si basta una web instalable. Compartir la API con el panel y probar permisos de cámara, captura, pérdida de conexión, reintentos y acceso a evidencias desde un dispositivo. |

La primera entrega web puede ser un piloto privado. La capacidad de inferencia en vivo se debe medir tras integrar, porque la corrida actual de Imagen procesa clips y tarda aproximadamente 0,9 s por fotograma en esta máquina. El tipo de cliente móvil y el destino web se deciden con el entorno y los requisitos de la entrega.

### Recorrido propuesto para la presentación

1. Abrir el laboratorio local y elegir un clip corto de demostración.
2. Mostrar el fotograma original y la evidencia anotada lado a lado. Seleccionar un instante con una postura reconocible o con contacto visible con el pasamanos.
3. Revisar el resumen del clip y descargar el JSON. Abrir las métricas para explicar un acierto y un fallo de la muestra.
4. Presentar la captura desde el teléfono y la consulta de alertas cuando el cliente móvil y el flujo integrado estén verificados.

### Resultado de la corroboración de posturas

Hubo 14 desacuerdos, 10 entre erguida e inclinada, dos entre inclinada y agachada o sentada, uno entre horizontal y agachada o sentada y una posible detección falsa. Los dos CSV originales se conservan. Los casos y sus recortes se guardaron localmente en `datos_nuevos_c/revision_pendiente/discrepancias_auditoria.csv` y `discrepancias_auditoria.jpg`. Para acordar las clases conviene mirar la inclinación del tronco entre hombros y cadera. Bajar la cabeza o flexionar una rodilla al subir un escalón puede seguir siendo una postura erguida. Si el tronco queda oculto, usar «no se ve». Acordar los casos dudosos antes de incorporarlos al entrenamiento y medir el acuerdo sobre una nueva muestra.

La revisión conjunta usa la copia local `consenso_postura_14.csv` en el etiquetador del puerto 8767. Al tener las 14 decisiones, se pueden aplicar al CSV consolidado con el siguiente comando. Conserva los conteos y las demás etiquetas, excluye los videos reservados y exige un destino nuevo.

```powershell
.\.venv_imagen\Scripts\python.exe -m scripts.imagen_consolidar_revision resolver --base datos_nuevos_c/etiquetas_piloto_integral.csv --revision datos_nuevos_c/revision_pendiente/consenso_postura_14.csv --clips-prueba runs/imagen/piloto_agrupado/clips_prueba.txt --salida datos_nuevos_c/etiquetas_piloto_consenso.csv
```

El laboratorio presenta los instantes analizados como un carrusel con filtros y selección por teclado. Se puede comparar el original con la salida anotada, la corrección de calidad aplicada y un mapa de contornos calculado en grises. En modo adaptativo se prueban iluminación, contraste y restauración según el fotograma. Los indicios se resaltan en amarillo con su detalle. El rojo se reserva para las alertas temporales del módulo Video cuando ese resultado se incorpore al laboratorio.

### Cartel fijo y precisión del conteo

La referencia local del cartel excluye las cajas que coinciden con su textura y ubicación. El descarte aparece en el laboratorio. Sus cajas quedan fuera del cálculo de postura, las señales y el JSON de Predicción. En diez fotogramas del clip de diagnóstico, las cajas YOLO de persona sobre el cartel bajaron de siete a cero y se conservaron las trece cajas de persona fuera de la zona. El ensayo validó el contrato HTTP y el laboratorio en Chrome. Todavía se requiere un clip real de alguien pasando frente al cartel y una comprobación con otras vistas.

La referencia `datos_nuevos_c/revision_pendiente/calibraciones/cartel_laboratorio.png` es local y proviene del recorte en grises `[143:233, 16:53]` del `frame_006.jpg` de la primera grabación del 9/10. El evaluador puede usar referencias por cámara desde la carpeta de calibración y reporta cuántos falsos positivos anotados siguen apareciendo como persona.

### Lote del 4 de diciembre de 2026

Se copiaron y verificaron por SHA-256 19 videos en `datos_nuevos_c/lote_2026-12-04/originales/`. No hubo copias exactas dentro del lote ni con los originales del piloto anterior. `particion.csv` conserva el inventario, los hashes y la separación fijada antes del ajuste. Se asignaron 12 originales a entrenamiento y siete a prueba. Se mantuvo también la reserva del piloto anterior. Los videos nuevos corresponden a la misma escalera y permiten medir variaciones de postura, encuadre y contraluz entre grabaciones.

Se extrajeron 187 fotogramas a un fotograma por segundo. En los 12 videos de entrenamiento, la revisión visual inicial produjo 105 recortes nuevos utilizables, con 54 de personas agachadas o sentadas, 43 erguidas y ocho inclinadas. Se excluyeron 15 recortes sin postura visible y dos cajas duplicadas. El SVM candidato se ajustó con 550 recortes originales y sus aumentos, agrupados en 56 grabaciones por hash. La validación cruzada agrupada de cinco particiones obtuvo un F1 macro de 0,383. El modelo candidato y su registro se guardaron en `runs/imagen/lote_2026-12-04/`.

Seis videos reservados tienen etiquetas iniciales de postura y el séptimo, con varias personas y oclusiones, queda como prueba funcional sin referencia de conteo. El evaluador admite clips de hasta 10,5 segundos. Para la comparación se recortó una toma de 11,4 segundos a sus primeros 10 segundos sin recomprimir y se usaron las etiquetas de ese intervalo. El séptimo clip también se recortó para la prueba funcional. Los originales y las etiquetas completas se conservan.

Con las mismas cajas anotadas para ambos SVM, el F1 macro en la reserva nueva pasó de 0,228 a 0,444 sobre 47 recortes de las tres posturas presentes. En los 111 recortes de la reserva anterior pasó de 0,349 a 0,479. En la reserva nueva el candidato acertó 11 de 18 posturas agachadas o sentadas, frente a cero del modelo anterior, y 5 de 18 erguidas frente a 8 del anterior. La postura horizontal no aparece en la reserva nueva y ambos modelos obtuvieron cero aciertos en sus dos recortes de la reserva anterior.

Al ejecutar el análisis completo de Imagen sobre los mismos seis clips, el SVM anterior acertó 12 de 47 posturas con F1 macro de 0,148 y el candidato acertó 22 de 47 con F1 macro de 0,349. El evaluador cuenta las cuatro clases en ese F1 y conserva los errores de detección. En ambos recorridos quedaron tres de cinco falsos positivos anotados. En la toma con el cartel cortado por el borde, la referencia ya calibrada se localizó en cero de nueve fotogramas. La prueba con el clip concurrido produjo evidencia válida en 11 fotogramas. Sus cajas se conservan como salida del detector para revisar oclusiones y el conteo real queda pendiente.

Las etiquetas nuevas son una primera pasada visual. `revision_independiente.csv` deja en blanco 57 decisiones de los seis clips de prueba para una segunda revisión a ciegas. Las etiquetas y los videos permanecen locales. El modelo desplegado conserva el peso anterior mientras se corrobora la referencia y se revisan los errores pendientes.

### Evaluación con las etiquetas corregidas

Se recibieron las 57 decisiones revisadas. Coincidieron 35 de 57 con la primera lectura visual. Entre ambas lecturas hay 12 cambios de erguida a inclinada. La evaluación usa la revisión del equipo y conserva la reserva completa fuera del ajuste. De las 57 decisiones, cinco corresponden al cartel y dos quedan fuera del recorte temporal del análisis. Los informes generados incluyen exactitud, precisión, recall y F1 por clase, además de los conteos usados para cada medida.

| SVM | Aciertos | Exactitud | F1 macro |
|---|---:|---:|---:|
| Anterior | 12 de 50 | 24,0 % | 0,163 |
| Candidato | 26 de 50 | 52,0 % | 0,358 |

El candidato acertó 12 de 23 personas agachadas o sentadas, 12 de 21 inclinadas, 2 de 5 erguidas y 0 de 1 horizontal. La precisión para esas tres primeras clases fue 85,7 %, 63,2 % y 11,8 %, respectivamente. El SVM ya estaba entrenado cuando se revisaron estos clips. El candidato permanece como opción de prueba y el panel conserva el modelo anterior.

La reserva nueva carece de anotaciones de celular en mano. En la reserva anterior se reprodujeron ocho falsos negativos y cinco verdaderos negativos de celular en mano en 11 fotogramas, con las 13 personas de referencia emparejadas. El recall fue 0 de 8, el F1 fue 0 y la precisión quedó sin denominador porque el detector no devolvió cajas de celular. Las fotografías adicionales sirvieron como prueba funcional y el detector devolvió cajas de mochila en dos de cinco fotos. La demostración integrada presenta las detecciones por clase y los objetos asociados por proximidad a una muñeca visible. Para medir la precisión de otras clases hacen falta referencias por caja y ejemplos independientes por objeto.

Los informes de ambos modelos están en `runs/imagen/lote_2026-12-04/evaluacion_base_revision_final/` y `runs/imagen/lote_2026-12-04/evaluacion_candidato_revision_final/`. El resultado de los objetos está en `runs/imagen/lote_2026-12-04/verificacion_objetos_revision.json`. En el encuadre nuevo del cartel, el análisis sigue reportando tres de los cinco falsos positivos anotados. Quedan pendientes una validación del cartel con una persona pasando por delante, más ejemplos horizontales confirmados en un descanso plano y grabaciones con celulares visibles y controles negativos.

### Comparación con dos posturas visibles en el panel

Se agruparon erguida e inclinada bajo «De pie» y se conservó «Sentada o agachada». Horizontal queda para revisión mediante la regla de pose. Se mantuvo la reserva por video y por hash, incluidos los siete originales del lote nuevo. El SVM de dos clases se ajustó con 545 recortes originales de 56 grabaciones agrupadas y obtuvo F1 macro de validación cruzada de 0,626. Las posturas originales siguen disponibles en las hojas de etiquetas.

| Estrategia evaluada en los mismos seis clips | Aciertos | Exactitud | F1 macro |
|---|---:|---:|---:|
| Agrupar las salidas del SVM detallado | 37 de 49 | 75,5 % | 0,737 |
| Reentrenar el SVM con dos clases | 35 de 49 | 71,4 % | 0,693 |

Se eligió para la demostración el SVM detallado con presentación agrupada. Su precisión y recall fueron 69,4 % y 96,2 % para «De pie», y 92,3 % y 52,2 % para «Sentada o agachada». El SVM binario sigue disponible como prueba. La referencia horizontal se midió por separado y la regla omitió ese único caso. Los informes están en `runs/imagen/lote_2026-12-04/evaluacion_compartido_dos_posturas/` y `runs/imagen/lote_2026-12-04/evaluacion_agrupado_dos_posturas/`.

La prueba de carga del panel con el SVM de dos clases devolvió evidencia válida para tres clips. En el encuadre calibrado se descartaron cinco cajas del cartel y se conservaron siete cajas de persona. En el encuadre nuevo, la referencia del cartel no coincidió y se aplicó CLAHE. El clip concurrido mostró seis cajas de mochila en diez fotogramas y aplicó CLAHE y enfoque. Se revisaron el original, gamma, la calidad adaptada, los contornos y las detecciones. En el fotograma comparado del clip concurrido, gamma aumentó la luminosidad media 17,79 puntos. Las cajas de objetos son resultados del detector y requieren anotaciones de referencia para estimar su precisión.

También se subió desde el formulario del navegador el clip calibrado al panel con el SVM detallado y la presentación agrupada. La carga devolvió cinco muestras y cinco descartes. Se verificaron la etiqueta «De pie» y las imágenes de original, mejora adaptativa, contornos y detecciones.
