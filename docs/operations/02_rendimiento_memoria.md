# Rendimiento y memoria

- **DuckDB `:memory:` en solo lectura:** `warroom.py` y `news.py` consultan Parquet directamente en memoria para evitar bloqueos en disco y acelerar solicitudes concurrentes.
- **Particiones Hive:** `app.py` lee únicamente la carpeta `year=YYYY/month=MM/day=DD/` del día solicitado; `warroom.py` y `news.py` enumeran solo las carpetas del mes requerido.
- **Límites operativos DuckDB en `warroom.py`:** `PRAGMA threads=4`, `PRAGMA memory_limit='8GB'`, `PRAGMA preserve_insertion_order=false`.
- **No cargar ticks mensuales en memoria:** `warroom.py` y `news.py` usan exclusivamente barras `m1`. Los `ticks` se consultan únicamente por día individual en `app.py`.
- **Escaneo liviano:** `datalake_status.py` inspecciona nombres de carpetas y existencia de `*.parquet` sin abrir datos.
- **Prevención de doble envío:** `static/theme.js` deshabilita botones de envío durante solicitudes síncronas (`data-loading-form`).
