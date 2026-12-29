# Esquemas de datos

Todos los archivos del Data Lake usan compresión **ZSTD** (Parquet v2.6), estadísticas por columna y timestamps `timestamp[us, tz=UTC]`, sin valores nulos permitidos.

## `SCHEMA_BARRAS` (`m1`, `m15`, `h1`)

| Columna | Tipo Arrow | Descripción |
|---|---|---|
| `timestamp` | `timestamp[us, tz=UTC]` | Hora de apertura de la barra en UTC |
| `open`, `high`, `low`, `close` | `float64` | Precios OHLC |
| `volume` | `int64` | Volumen de ticks (`tick_volume` de MT5) |
| `spread` | `int32` | Spread reportado por MT5 |
| `real_volume` | `int64` | Volumen real si el bróker lo entrega |

## `SCHEMA_TICKS` (`ticks`)

| Columna | Tipo Arrow | Descripción |
|---|---|---|
| `timestamp` | `timestamp[us, tz=UTC]` | Instante del tick (ms si `time_msc` está disponible) |
| `bid`, `ask` | `float64` | Cotizaciones estrictamente positivas (`ask >= bid`) |
| `last` | `float64` | Último precio operado (o `0` si no aplica) |
| `volume`, `volume_real` | `float64` | Volumen del tick y volumen real |
| `flags` | `uint32` | Banderas de cambio de MT5 |
