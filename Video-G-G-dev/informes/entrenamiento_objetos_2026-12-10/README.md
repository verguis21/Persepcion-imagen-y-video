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
- [Evaluador de cajas](../../scripts/imagen_medir_objetos.py).

## Etiquetas y reconstrucción local

El repositorio incluye las [referencias de mochila](etiquetas/referencias_mochila.json), las [referencias de manos](etiquetas/referencias_manos.csv) y el [índice de fotogramas](etiquetas/indice.json). Las coordenadas de las cajas están en píxeles `x1, y1, x2, y2` del cuadro de origen. Una referencia vacía corresponde a un control revisado para la clase o el recorte indicado. El índice identifica cada MP4 por SHA-256 y registra el número de cuadro desde cero, el segundo y la partición. Los pesos y los MP4 se conservan en el equipo de trabajo, en `datos_nuevos_c/lote_2026-12-10/`.

Desde `Video-G-G-dev`, ejecuta el siguiente comando con el entorno de Imagen activo. La salida se crea como carpeta nueva y los MP4 pueden conservar su nombre original.

```powershell
python scripts/imagen_reconstruir_objetos.py datos_nuevos_c/lote_2026-12-10/originales runs/imagen/lote_objetos_reconstruido --particion todas
```

La salida contiene las carpetas `dataset_mochila` y `dataset_manos`, con `images` y `labels` por partición. Los IDs YOLO son `0` para mochila en su conjunto y `0` para botella y `1` para celular en el conjunto de manos. Para reconstruir únicamente la reserva, usa `--particion test`.
