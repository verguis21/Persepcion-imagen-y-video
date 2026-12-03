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

La revisión de los 14 fotogramas candidatos con menor nitidez relativa por clip no aportó referencias fiables de desenfoque global. En algunos se observa movimiento de la persona con la escena enfocada. El umbral de nitidez queda pendiente de tomas borrosas confirmadas. La auditoría ciega registra 0 respuestas de 40 hasta que una segunda persona complete su copia.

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
