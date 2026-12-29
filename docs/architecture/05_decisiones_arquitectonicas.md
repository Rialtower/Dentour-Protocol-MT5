# Decisiones arquitectónicas

- **Data Lake Parquet (ZSTD) como fuente de verdad:** evita duplicar datos históricos y permite lectura columnar selectiva con DuckDB.
- **DuckDB `:memory:` en consultas de solo lectura:** `warroom.py` y `news.py` abren conexiones en memoria (cerradas en `finally`) para eliminar bloqueos por contención sobre archivos `.duckdb`.
- **Frontera MT5 única con arranque automático:** solo `ingest.py` interactúa con `MetaTrader5`, busca `terminal64.exe` y reintenta la conexión antes de fallar con un mensaje claro.
- **Protección de días cerrados en COT:** la ingesta bloquea `hoy_cot` y fechas futuras para impedir particiones incompletas en el Data Lake.
- **Contrato único de sesiones (`sessions.py`):** evita divergencias en el cálculo de sesiones normales y nocturnas.
- **Cómputo *on-the-fly*:** las vistas recalculan directamente desde Parquet sin tablas materializadas que puedan quedar desactualizadas.
- **Tema web unificado (`static/theme.css` + `static/theme.js`):** garantiza coherencia visual claro/oscuro, sincronización de gráficos Plotly y prevención de doble envío en formularios.
- **Fuente única de coordinación (`SYNC.md`):** registra estado real, restricciones `.gitignore` y decisiones técnicas para humanos y agentes.
