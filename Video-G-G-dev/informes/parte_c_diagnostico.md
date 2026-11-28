# Diagnóstico de datos — integrante C

Este reporte NO es una medición de precisión; no contiene etiquetas predichas.

- Videos encontrados: **14**.
- Duración acumulada: **134.3 segundos**.
- Videos sin lectura: **0**.

## Inventario

| Video original | Duración (s) | Estado |
|---|---:|---|
| WhatsApp Video 2026-10-09 at 10.24.41 PM.mp4 | 4.77 | legible |
| WhatsApp Video 2026-10-09 at 10.24.44 PM.mp4 | 2.33 | legible |
| WhatsApp Video 2026-10-09 at 10.25.03 PM (1).mp4 | 5.33 | legible |
| WhatsApp Video 2026-10-09 at 10.25.03 PM.mp4 | 5.07 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM (1).mp4 | 3.43 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM (2).mp4 | 6.9 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM (3).mp4 | 3.13 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM (4).mp4 | 3.63 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM (5).mp4 | 5.47 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM (6).mp4 | 3.63 | legible |
| WhatsApp Video 2026-10-09 at 10.25.04 PM.mp4 | 4.27 | legible |
| WhatsApp Video 2026-10-09 at 6.39.05 PM.mp4 | 15.72 | legible |
| WhatsApp Video 2026-10-09 at 6.39.20 PM.mp4 | 40.68 | legible |
| WhatsApp Video 2026-10-09 at 6.39.30 PM.mp4 | 29.95 | legible |

## Etiquetado

- Fotogramas en CSV: **273**.
- Filas de personas: **377**.
- Detecciones marcadas como falso positivo (excluidas de postura): **13**.
- Personas con campos pendientes: **363**.
- Fotogramas sin conteos humanos: **272**.
- Videos originales del CSV: **14**.

| Postura | Personas etiquetadas | Videos de origen distintos |
|---|---:|---:|
| erguida | 197 | 14 |
| inclinada | 28 | 8 |
| agachada_o_sentada | 2 | 1 |
| horizontal | 1 | 1 |
| no_se_ve (excluida del SVM) | 0 | — |

- Fotogramas faltantes: **0**.
- Problemas de validación: **0**.
- Cumple requisitos mínimos para entrenar: **NO**.
- Cobertura recomendable (cada postura en dos videos): **NO**.

## Próximos pasos

1. Si falta `etiquetas.csv`: ejecutar `imagen_preparar_etiquetado` sobre las 14 grabaciones.
2. Completar etiquetas reales, cajas y conteos: NO inventar categorías.
3. Obtener variedad por postura/video. Solo entonces entrenar con separación por video.
4. Evaluar únicamente videos reservados, reportando métricas y errores.
