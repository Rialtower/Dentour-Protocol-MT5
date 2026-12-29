# Suite de pruebas automatizadas

DPMT5 ejecuta sus pruebas con `unittest` (sin depender de datos reales en `data_lake/` ni de MetaTrader 5 abierto).

## Ejecución

```powershell
# Ejecución directa
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -t . -v

# Ejecución con informe TXT/JSON en reports/ (ignorado por .gitignore)
.\.venv\Scripts\python.exe run_tests.py
```

## Estructura actual (`tests/`)

- `tests/helpers.py`: `required_project_files()` (valida módulos principales y `static/theme.{css,js}`) y fixtures sintéticos.
- `tests/smoke/test_imports_and_templates.py`: importación de módulos activos y existencia de `static/favicon.ico`.
- `tests/smoke/test_project_structure.py`: presencia de archivos requeridos.
- `tests/smoke/test_structure_imports_web.py`: imports, activos `/static/theme.{css,js}`, respuestas `200` de `/`, `/war-room/`, `/news/`, `/datalake/`, `/glossary/`, integración de tema y OpenAPI.
- `tests/smoke/test_web_routes.py`: `GET /welcome` (`200`), `GET /`, rutas directas `200` sin redirect y ausencia de rutas retiradas en OpenAPI.
- `tests/test_web_smoke.py`: humo de rutas web y verificación `404` en `/research/`.
- `tests/test_sessions.py` y `tests/unit/test_sessions.py`: contratos de `sessions.py` (presets, cruce de medianoche, overflow Int8 y errores).
- `tests/test_ingest.py` y `tests/test_app.py`: archivos heredados de estilo `pytest` (`test_app.py` omitido con `pytest.mark.skip`).

## Nota sobre entornos

La suite principal de `unittest` (30 pruebas) no requiere `pytest` ni conexión con MT5.
