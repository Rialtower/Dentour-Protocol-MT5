# Arquitectura del sistema

```text
app.py (FastAPI + /, /welcome, /analizar, /ejecutar_ingesta, /resultado)
├── static/                 (theme.css, theme.js, favicon.ico)
├── warroom.py              (router /war-room/)
├── news.py                 (router /news/)
├── datalake_status.py      (router /datalake/)
├── glossary.py             (router /glossary/)
├── sessions.py             (contrato compartido SessionWindow)
└── ingest.py               (única frontera con MetaTrader 5)
        └── data_lake/      (Parquet ZSTD particionado estilo Hive)
```

## Separación de responsabilidades

1. **Adquisición:** solo `ingest.py` importa `MetaTrader5`, lanza el terminal si está cerrado y escribe archivos Parquet auditados.
2. **Almacenamiento:** `data_lake/{m1,m15,h1,ticks}/year=YYYY/month=MM/day=DD/*.parquet` es la única fuente de verdad histórica.
3. **Consulta y cálculo:** DuckDB lee Parquet directamente (`:memory:` en solo lectura en `warroom.py` y `news.py`; archivo configurable `DB_PATH` en `app.py`), Polars realiza las transformaciones y Pandas genera únicamente tablas HTML pequeñas.
4. **Presentación:** FastAPI devuelve HTML unificado con `static/theme.css` y `static/theme.js` (modo oscuro/claro persistente, sincronización de tema en Plotly y navegación global).
5. **Coordinación:** `SYNC.md` actúa como fuente única de verdad para el equipo y los agentes (Gemini, Claude y GitHub Copilot).
