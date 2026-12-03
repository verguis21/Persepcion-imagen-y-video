# Evaluación del módulo Imagen — integrante C

**Estado:** piloto experimental con referencias preliminares. Esta reserva se reutilizó para comparar rondas. La validación final requiere grabaciones nuevas y revisión independiente de las etiquetas. Véase el [estado de la Parte C y el plan de integración](parte_c_piloto_agrupado.md).

**Datos:** solo videos originales separados para prueba (sin reutilizar entrenamiento).
**Videos de prueba:** WhatsApp Video 2026-10-09 at 10.25.03 PM (1), WhatsApp Video 2026-10-09 at 10.25.04 PM, WhatsApp Video 2026-10-10 at 11.30.33 AM, WhatsApp Video 2026-11-27 at 10.23.51 PM (1), WhatsApp Video 2026-11-27 at 10.23.51 PM (3), WhatsApp Video 2026-11-27 at 10.23.52 PM, WhatsApp Video 2026-11-27 at 10.23.52 PM (3), WhatsApp Video 2026-11-27 at 10.23.53 PM (1), WhatsApp Video 2026-11-27 at 10.23.54 PM (2), WhatsApp Video 2026-11-27 at 10.23.55 PM (2), WhatsApp Video 2026-11-27 at 10.23.55 PM (3), WhatsApp Video 2026-11-27 at 10.59.47 PM (1)
**Detección doble habilitada:** no

## 1. Posturas: SVM frente a regla actual

### SVM (HOG + LBP)
Aciertos: 85 de 111 (76.6 %).
F1 macro: 0.350.

| Etiqueta real | erguida | inclinada | agachada_o_sentada | horizontal | no_evaluable | no_disponible | no_detectada |
|---|---:|---:|---:|---:|---:|---:|---:|
| erguida | 74 | 11 | 0 | 0 | 0 | 0 | 0 |
| inclinada | 4 | 11 | 0 | 0 | 0 | 0 | 0 |
| agachada_o_sentada | 6 | 3 | 0 | 0 | 0 | 0 | 0 |
| horizontal | 0 | 2 | 0 | 0 | 0 | 0 | 0 |

| Clase | Recall |
|---|---|
| erguida | 74 de 85 (87.1 %) |
| inclinada | 11 de 15 (73.3 %) |
| agachada_o_sentada | 0 de 9 (0.0 %) |
| horizontal | 0 de 2 (0.0 %) |

![Matriz de confusión](imagen_evaluacion_matriz_svm.png)

### Regla de pose
Aciertos: 85 de 111 (76.6 %).
F1 macro: 0.466.

| Etiqueta real | erguida | inclinada | agachada_o_sentada | horizontal | no_evaluable | no_disponible | no_detectada |
|---|---:|---:|---:|---:|---:|---:|---:|
| erguida | 83 | 0 | 0 | 0 | 2 | 0 | 0 |
| inclinada | 15 | 0 | 0 | 0 | 0 | 0 | 0 |
| agachada_o_sentada | 9 | 0 | 0 | 0 | 0 | 0 | 0 |
| horizontal | 0 | 0 | 0 | 2 | 0 | 0 | 0 |

| Clase | Recall |
|---|---|
| erguida | 83 de 85 (97.6 %) |
| inclinada | 0 de 15 (0.0 %) |
| agachada_o_sentada | 0 de 9 (0.0 %) |
| horizontal | 2 de 2 (100.0 %) |

![Matriz de confusión](imagen_evaluacion_matriz_regla.png)

**Referencia trivial (siempre erguida):** 85 de 111 (76.6 %).
**Limitación de la regla:** no predice `agachada_o_sentada`.
Las columnas `no_detectada`, `no_evaluable` y `no_disponible` conservan errores en lugar de ocultarlos.
**Etiquetas no_se_ve excluidas:** 0.
**Falsos positivos (afiches/fotos) excluidos:** 0.
**Filas de persona sin correspondencia IoU ≥ 0,5:** 0.
**Personas sin fila de detector (según conteos manuales):** 1.

### Cobertura de las etiquetas de referencia

| Campo | Referencias utilizables |
|---|---:|
| Postura | 111 de 312 filas de persona |
| Celular en mano | 13 de 312 filas de persona |
| Contacto con pasamanos | 11 de 312 filas de persona |
| Calidad visual | 15 de 191 fotogramas |
| Conteo de personas | 33 de 191 fotogramas |
| Conteo de celulares | 5 de 191 fotogramas |

Fotogramas del CSV sin correspondencia temporal: 0.

## 2. Celular en mano

Precisión: 0 de 0 (no evaluable).
Recall: 0 de 8 (0.0 %).
Filas con etiqueta de objeto: 13.

## 3. Contacto con pasamanos

Exactitud: 6 de 11 (54.5 %).
Clips con calibración: 3 de 14.
Exactitud en clips calibrados: 6 de 6 (100.0 %).
Recall de ausencia de contacto (`no`): 1 de 6 (16.7 %).
Predicciones `no_evaluable`: 5.
Personas de referencia sin detección emparejada: 0.
Etiquetas `no_se_ve` excluidas: 0.

## 4. Calidad visual

**Nítidas:** mediana 186.06; rango 152.92–536.18 (n=15).
**Borrosas:** Sin datos.
![Histograma de nitidez](imagen_evaluacion_histograma_nitidez.png)

## 5. Tiempos y detección doble

Clips analizados: 14.
Fotogramas analizados: 191.
Tiempo medio por clip: 14472.8 ms.
Tiempo medio estimado por fotograma: 1060.8 ms (tiempo total de análisis / fotogramas; incluye sobrecarga por clip).
Detecciones solo tras restauración: 0 en 0 fotogramas.

## 6. Casos a revisar (sin incluir imágenes de personas)

| Clip y fotograma | Etiqueta real | Predicción SVM |
|---|---|---|
| `WhatsApp Video 2026-10-09 at 10.25.03 PM (1)/frame_006.jpg` | inclinada | erguida |
| `WhatsApp Video 2026-10-09 at 10.25.04 PM/frame_006.jpg` | horizontal | inclinada |
| `WhatsApp Video 2026-10-09 at 10.25.04 PM/frame_009.jpg` | horizontal | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (1)/frame_002.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (3)_s01/frame_015.jpg` | agachada_o_sentada | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (3)_s01/frame_016.jpg` | agachada_o_sentada | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (3)_s01/frame_019.jpg` | agachada_o_sentada | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (3)_s02/frame_003.jpg` | agachada_o_sentada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (3)_s02/frame_006.jpg` | agachada_o_sentada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.51 PM (3)_s02/frame_007.jpg` | agachada_o_sentada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM (3)/frame_001.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM (3)/frame_002.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM (3)/frame_003.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM (3)/frame_004.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM (3)/frame_005.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM (3)/frame_006.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM/frame_001.jpg` | agachada_o_sentada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM/frame_003.jpg` | agachada_o_sentada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.52 PM/frame_005.jpg` | agachada_o_sentada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.53 PM (1)/frame_003.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.53 PM (1)/frame_015.jpg` | inclinada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.54 PM (2)_s01/frame_001.jpg` | inclinada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.54 PM (2)_s01/frame_011.jpg` | inclinada | erguida |
| `WhatsApp Video 2026-11-27 at 10.23.54 PM (2)_s01/frame_013.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.54 PM (2)_s01/frame_018.jpg` | erguida | inclinada |
| `WhatsApp Video 2026-11-27 at 10.23.55 PM (3)/frame_014.jpg` | erguida | inclinada |

## 7. Limitaciones

- Las etiquetas de referencia se ingresaron manualmente; verificar concordancia entre dos evaluadores.
- Las cajas automáticas pueden no incluir personas que el detector nunca vio. Los conteos manuales indican esos faltantes.
- La postura se infiere de una proyección 2D; no se confirma caída ni accidente.
- Los resultados valen para los videos de prueba aquí enumerados y no demuestran generalización a cualquier escalera.
- Las etiquetas sin pose visible y las predicciones no evaluables se cuentan explícitamente.
