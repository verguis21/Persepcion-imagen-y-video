# Evaluación del módulo Imagen — integrante C

**Datos:** solo videos originales separados para prueba (sin reutilizar entrenamiento).
**Videos de prueba:** WhatsApp Video 2026-10-09 at 10.25.03 PM (1), WhatsApp Video 2026-10-09 at 10.25.04 PM (1), WhatsApp Video 2026-10-09 at 6.39.20 PM, WhatsApp Video 2026-10-17 at 10.01.55 AM, WhatsApp Video 2026-11-27 at 10.23.50 PM, WhatsApp Video 2026-11-27 at 10.23.50 PM (1), WhatsApp Video 2026-11-27 at 10.23.51 PM (2), WhatsApp Video 2026-11-27 at 10.23.52 PM (1), WhatsApp Video 2026-11-27 at 10.23.54 PM (1), WhatsApp Video 2026-11-27 at 10.59.46 PM, WhatsApp Video 2026-11-27 at 10.59.47 PM, WhatsApp Video 2026-11-27 at 9.43.56 PM, WhatsApp Video 2026-11-27 at 9.45.30 PM
**Detección doble habilitada:** no

## 1. Posturas: SVM frente a regla actual

### SVM (HOG + LBP)
Aciertos: 102 de 128 (79.7 %).
F1 macro: 0.338.

| Etiqueta real | erguida | inclinada | agachada_o_sentada | horizontal | no_evaluable | no_disponible | no_detectada |
|---|---:|---:|---:|---:|---:|---:|---:|
| erguida | 91 | 12 | 0 | 0 | 0 | 0 | 0 |
| inclinada | 11 | 11 | 0 | 0 | 0 | 0 | 0 |
| agachada_o_sentada | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| horizontal | 1 | 0 | 0 | 0 | 0 | 0 | 0 |

| Clase | Recall |
|---|---|
| erguida | 91 de 103 (88.3 %) |
| inclinada | 11 de 22 (50.0 %) |
| agachada_o_sentada | 0 de 2 (0.0 %) |
| horizontal | 0 de 1 (0.0 %) |

![Matriz de confusión](imagen_evaluacion_matriz_svm.png)

### Regla de pose
Aciertos: 100 de 128 (78.1 %).
F1 macro: 0.222.

| Etiqueta real | erguida | inclinada | agachada_o_sentada | horizontal | no_evaluable | no_disponible | no_detectada |
|---|---:|---:|---:|---:|---:|---:|---:|
| erguida | 100 | 0 | 0 | 1 | 2 | 0 | 0 |
| inclinada | 20 | 0 | 0 | 2 | 0 | 0 | 0 |
| agachada_o_sentada | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| horizontal | 1 | 0 | 0 | 0 | 0 | 0 | 0 |

| Clase | Recall |
|---|---|
| erguida | 100 de 103 (97.1 %) |
| inclinada | 0 de 22 (0.0 %) |
| agachada_o_sentada | 0 de 2 (0.0 %) |
| horizontal | 0 de 1 (0.0 %) |

![Matriz de confusión](imagen_evaluacion_matriz_regla.png)

**Referencia trivial (siempre erguida):** 103 de 128 (80.5 %).
**Limitación de la regla:** no predice `agachada_o_sentada`.
Las columnas `no_detectada`, `no_evaluable` y `no_disponible` conservan errores en lugar de ocultarlos.
**Etiquetas no_se_ve excluidas:** 0.
**Falsos positivos (afiches/fotos) excluidos:** 2.
**Personas etiquetadas sin correspondencia IoU ≥ 0,5:** 12.
**Personas sin fila de detector (según conteos manuales):** 0.

## 2. Celular en mano

Precisión: 0 de 0 (no evaluable).
Recall: 0 de 0 (no evaluable).
Filas con etiqueta de objeto: 0.

## 3. Contacto con pasamanos

Exactitud: 0 de 0 (no evaluable).
Recall de ausencia de contacto (`no`): 0 de 0 (no evaluable).
Predicciones `no_evaluable`: 0.

## 4. Calidad visual

**Nítidas:** Sin datos.
**Borrosas:** Sin datos.
![Histograma de nitidez](imagen_evaluacion_histograma_nitidez.png)

## 5. Tiempos y detección doble

Clips analizados: 30.
Fotogramas analizados: 545.
Tiempo medio por clip: 11953.5 ms.
Tiempo medio estimado por fotograma: 658.0 ms (tiempo total de análisis / fotogramas; incluye sobrecarga por clip).
Detecciones solo tras restauración: 0 en 0 fotogramas.

## 6. Casos a revisar (sin incluir imágenes de personas)

| Fotograma | Etiqueta real | Predicción SVM |
|---|---|---|
| `datos_propios/fotogramas/WhatsApp Video 2026-10-09 at 10.25.03 PM (1)/frame_006.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-10-09 at 10.25.04 PM (1)/frame_005.jpg` | agachada_o_sentada | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-10-09 at 10.25.04 PM (1)/frame_006.jpg` | horizontal | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-10-09 at 10.25.04 PM (1)/frame_007.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-10-17 at 10.01.55 AM_s01/frame_010.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.50 PM_s01/frame_003.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.50 PM_s01/frame_011.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.50 PM_s01/frame_014.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.50 PM_s01/frame_017.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.51 PM (2)/frame_006.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.51 PM (2)/frame_008.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.51 PM (2)/frame_009.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.51 PM (2)/frame_011.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.51 PM (2)/frame_013.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.52 PM (1)/frame_003.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.52 PM (1)/frame_005.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.52 PM (1)/frame_006.jpg` | agachada_o_sentada | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.52 PM (1)/frame_007.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.52 PM (1)/frame_009.jpg` | inclinada | erguida |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.54 PM (1)_s01/frame_007.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.54 PM (1)_s01/frame_008.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.23.54 PM (1)_s01/frame_009.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.59.46 PM_s09/frame_009.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 10.59.46 PM_s11/frame_009.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 9.45.30 PM/frame_003.jpg` | erguida | inclinada |
| `datos_propios/fotogramas/WhatsApp Video 2026-11-27 at 9.45.30 PM/frame_004.jpg` | erguida | inclinada |

## 7. Limitaciones

- Las etiquetas de referencia se ingresaron manualmente; verificar concordancia entre dos evaluadores.
- Las cajas automáticas pueden no incluir personas que el detector nunca vio. Los conteos manuales indican esos faltantes.
- La postura se infiere de una proyección 2D; no se confirma caída ni accidente.
- Los resultados valen para los videos de prueba aquí enumerados y no demuestran generalización a cualquier escalera.
- Las etiquetas sin pose visible y las predicciones no evaluables se cuentan explícitamente.
