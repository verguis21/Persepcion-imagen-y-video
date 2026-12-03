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

## Datos para la siguiente ronda

Primero conviene revisar las tomas ya grabadas y etiquetar las posturas escasas que se vean con claridad. Como meta de recolección inicial, reunir al menos siete grabaciones independientes por postura minoritaria permite reservar dos para prueba y dedicar cinco al entrenamiento. Con la cobertura actual hacen falta al menos cinco grabaciones adicionales con postura horizontal y dos con postura agachada o sentada. Buscar 30 etiquetas útiles por clase implica añadir 27 horizontales y 18 agachadas o sentadas. Es una meta operativa que debe revisarse según los errores y la variedad de personas, ángulos e iluminación. La postura horizontal se representa de manera estática en un descanso plano.

Completar las anotaciones de celular en mano, contacto con el pasamanos, calidad visual y conteos humanos en los fotogramas que se evalúen. Una segunda persona debe etiquetar 40 filas a ciegas y registrar el acuerdo antes de la evaluación final. La prueba final debe reservar grabaciones nuevas o sin uso previo en el desarrollo.
