# Convenciones de código

- **Tipado:** usar `from __future__ import annotations` y `dataclass(frozen=True, slots=True)` para contratos.
- **SQL DuckDB:** parámetros `?`, columnas explícitas, sin concatenación de entradas y sin comentarios `#` dentro del SQL. Preferir `:memory:` en consultas de solo lectura sobre Parquet y cerrar conexiones en `finally`.
- **DataFrames:** Polars para cálculos; Pandas solo para normalización inicial MT5 y tablas HTML pequeñas.
- **Tiempo:** almacenamiento/filtros en UTC, operación en `America/Bogota` e intervalos `[inicio, fin)`. Reutilizar `sessions.py`.
- **Interfaz:** reutilizar las variables `var(--...)` y clases de `static/theme.css` / `static/theme.js`; escapar todo texto dinámico con `html.escape()`.
- **Coordinación:** registrar cambios arquitectónicos en [SYNC.md](../../SYNC.md).
