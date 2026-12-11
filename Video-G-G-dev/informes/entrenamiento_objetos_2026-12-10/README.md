# Parte C · Entrenamiento de objetos del 10 de diciembre de 2026

Se ajustaron dos candidatos desde YOLO11n con semilla 42 en CPU. La tabla cuenta también los recortes adicionales de las imágenes de ajuste. Los fotogramas de las tomas reservadas se excluyeron del ajuste y de la validación.

| Candidato | Épocas | Imágenes de ajuste | Imágenes de validación | Imágenes de reserva |
|---|---:|---:|---:|---:|
| Mochila en imagen completa | 16 | 18 | 5 | 15 |
| Botella y celular en recortes de muñeca | 20 | 21 | 3 | 8 |

![Curvas de pérdida de caja y mAP por época en validación](curvas.png)

La columna derecha muestra el mAP por época en **validación**. Para el candidato de manos, esa partición solo contiene tres recortes, dos con objetos. La tabla siguiente mide los candidatos en la **reserva**, con IoU de 0,50 y confianza mínima de 0,15.

| Clase | Aciertos / referencias | Falsos positivos | Recall | F1 |
|---|---:|---:|---:|---:|
| Mochila | 0 / 6 | 0 | 0 % | 0,000 |
| Botella | 0 / 2 | 0 | 0 % | 0,000 |
| Celular | 0 / 3 | 0 | 0 % | 0,000 |

La precisión queda indefinida cuando el candidato no produce detecciones por encima del umbral. En la misma reserva de mochilas, el detector base sobre recortes de persona recuperó **3 de 6** con **F1 de 0,667**. El panel conserva el detector actual. [Comparación completa y alcance de la reserva](../parte_c_informe_integral.md#actualización-del-10-de-diciembre-de-2026)

- Historial de [mochila](epocas_mochila.csv) y [botella y celular](epocas_manos.csv).
- [Configuración, métricas de reserva y SHA-256 de los pesos](resumen.json).
- [Evaluador de cajas](../../scripts/imagen_medir_objetos.py). Los pesos, videos y etiquetas originales se conservan en el equipo de trabajo, en `datos_nuevos_c/lote_2026-12-10/`.
