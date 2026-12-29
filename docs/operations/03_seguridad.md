# Seguridad y datos sensibles

- **Credenciales y secretos:** nunca versionar `.env`, tokens ni credenciales MT5. Solo `.env.example` forma parte del repositorio.
- **HTML seguro:** todo texto dinámico o proveniente del usuario se escapa con `html.escape()` antes de insertarse en las vistas.
- **SQL parametrizado:** todas las consultas DuckDB usan parámetros `?`, columnas explícitas y rutas resueltas; no se concatenan entradas del usuario.
- **URLs externas:** `glossary.py` valida esquema `https`, host permitido de YouTube y formato de ID de 11 caracteres antes de generar `<iframe>`.
- **Datos del bróker:** `data_lake/` y cualquier archivo Parquet/CSV/DuckDB están excluidos en `.gitignore`.
- **Solo lectura informativa:** DPMT5 no incluye lógica de envío de órdenes ni gestión de capital.
