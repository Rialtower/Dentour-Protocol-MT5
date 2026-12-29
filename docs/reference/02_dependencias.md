# Dependencias

Versiones directas declaradas en `requirements.txt` (entorno validado: Windows 64-bit, Python `3.14.7`):

- **Web:** `fastapi==0.141.1`, `uvicorn==0.52.4`, `python-multipart==0.0.32`, `Jinja2==3.1.6`.
- **Datos:** `duckdb==1.5.5`, `polars==1.44.0`, `pandas==3.0.5`, `pyarrow==25.0.1`, `numpy==2.5.2`, `tzdata`.
- **Visualización:** `plotly==7.0.0`.
- **MetaTrader 5:** `MetaTrader5==5.0.6147` (exclusivo en `ingest.py`).
- **Otras declaradas:** `scikit-learn==1.9.1` y `httpx2==2.13.0` (no importadas actualmente por los módulos activos).
