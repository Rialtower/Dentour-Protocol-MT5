# War Room mensual (`warroom.py`)

Router montado en `/war-room/` orientado al análisis descriptivo de meses calendario cerrados usando únicamente barras M1.

## Flujo y características

- Valida que el mes solicitado esté completamente cerrado en `America/Bogota`.
- Localiza particiones M1 Hive por fecha COT y consulta con **`duckdb.connect(":memory:")`** (cerrada en `finally`) filtrando por timestamps UTC `[inicio, fin)`.
- Calcula en Polars: `AVWAP` mensual, `CVD` proxy, perfil de volumen proxy (`POC`), `ATR14`, expansión diaria y barridos de niveles diarios previos (`Sweeps`).
- Presenta nombres de mes en español, fechas legibles (`1 ago 2026, 00:00`), detalles técnicos ISO/UTC colapsados en `<details>`, tooltips `?` enlazados a `/glossary/` y botón de carga en el selector.
