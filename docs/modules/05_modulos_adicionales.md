# Novedades, Glosario y Estado del Data Lake

Tres routers independientes integrados en `app.py` que comparten `static/theme.css`, `static/theme.js` y la barra `.topnav`.

## `news.py` (`/news/`, tag `"News"`)

- Resume el mes en curso (o `?year=&month=`) usando M1 vía **`duckdb.connect(":memory:")`** → Polars y lo compara contra el mes anterior.
- Incluye navegación `← Mes anterior` / `Mes siguiente →`, tooltips `?` en volatilidad/liquidez y nota aclaratoria (*"Resumen estadístico pasado; no es asesoría financiera."*).

## `datalake_status.py` (`/datalake/`, tag `"Data Lake"`)

- Escanea las particiones Hive `year=*/month=*/day=*` en `DATA_LAKE_DIR` para `m1`, `m15`, `h1` y `ticks` sin leer el contenido de los Parquet.
- Muestra filtro por temporalidad (`?timeframe=`), resumen por mes y leyenda explícita (`Verde = datos guardados · Rojo = sin archivo, incluye fines de semana y festivos`).

## `glossary.py` (`/glossary/`, tag `"Glossary"`)

- Glosario de términos financieros con búsqueda insensible a tildes (`?q=`), filtro por categoría (`?cat=`), chips y enlace *"Limpiar búsqueda"*.
- Valida URLs de YouTube (`https`, host permitido e ID de 11 caracteres); agrupa videos pendientes en un `<details>` colapsado.
