# Flujo de datos

## 1. Descarga histórica (`ingest.py`)

```text
Fecha o rango COT cerrado [start_date, end_date]
  → validación (< hoy_cot)
  → lock en memoria + .ingest.lock
  → inicialización / arranque automático de terminal64.exe
  → descarga M1, M15, H1 y/o ticks por día [inicio_utc, fin_utc)
  → normalización Pandas y validación estricta de precios
  → escritura Parquet ZSTD temporal + os.replace atómico
  → auditoría de filas, esquema Arrow, codec ZSTD y estadísticas
  → mt5.shutdown() y liberación de locks en finally
```

## 2. Dashboard diario (`app.py`)

Lee únicamente la partición diaria solicitada (H1, M15, M1 y ticks) con DuckDB → Polars (VWAP, ticks firmados, CVD, confluencia H1/M15/M1, Opening Range, clusters HVN/LVN y barridos) → Plotly HTML.

## 3. Vistas mensuales y monitoreo

- **`warroom.py` (`/war-room/`):** meses cerrados, solo M1 vía DuckDB `:memory:` → Polars (AVWAP mensual, CVD proxy, perfil M1, ATR14/expansión y sweeps).
- **`news.py` (`/news/`):** mes actual (o `?year=&month=`) comparado contra el mes previo vía DuckDB `:memory:` → Polars.
- **`datalake_status.py` (`/datalake/`):** escaneo del sistema de archivos Hive (`year=*/month=*/day=*`) sin abrir DuckDB ni leer filas de Parquet.
