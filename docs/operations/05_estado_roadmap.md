# Estado actual y roadmap

## Disponible (v5.11)

- `ingest.py`: descarga MT5 → Parquet ZSTD con protección de medianoche COT, rangos personalizados y arranque automático de `terminal64.exe`.
- `app.py`: pantalla `/welcome`, dashboard diario (`/`, `/analizar`, `/ejecutar_ingesta`, `/resultado`), errores amigables y sesiones sincronizadas.
- `sessions.py`: contrato compartido entre `app.py` y `warroom.py`.
- `warroom.py`: análisis mensual cerrado en DuckDB `:memory:`, fechas legibles, meses en español y detalles técnicos colapsables.
- `news.py`: resumen mensual comparativo (`/news/`) con navegación entre meses y DuckDB `:memory:`.
- `datalake_status.py`: estado de particiones Hive (`/datalake/`) con leyenda de colores.
- `glossary.py`: glosario buscable/filtrable por categoría (`/glossary/`) con videos pendientes colapsados.
- `static/theme.css` + `static/theme.js`: tema oscuro/claro persistente, sincronización de Plotly, `.topnav` uniforme y loader en formularios.
- Suite `unittest`: 30 pruebas smoke y unitarias en verde.

## Pendientes sugeridos

- Reemplazar los enlaces `REEMPLAZAR_1/2/3` en `glossary.py` por videos definitivos de YouTube.
- Desacoplar `app.py` del import top-level de `ingest.py` / `MetaTrader5` si se desea levantar la web en entornos sin MT5.
- Añadir pruebas unitarias específicas para `ingest.py` (rangos/protección COT y mock de arranque MT5), `news.py`, `glossary.py` y `datalake_status.py`.
