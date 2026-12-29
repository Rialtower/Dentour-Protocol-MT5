# Dashboard y bienvenida (`app.py`)

Instancia ASGI principal de FastAPI. Registra los routers `warroom.py`, `news.py`, `glossary.py` y `datalake_status.py`, y monta `static/` en `/static`.

## Rutas propias

- `GET /welcome` — Pantalla de presentación minimalista (`Dentour Protocol MT5 v5.11`) con switch de tema y CTA `Continuar` hacia `/`.
- `GET /` — Dashboard diario con formularios de análisis y descarga histórica.
- `POST /analizar` — Calcula VWAP, CVD de ticks, confluencia H1/M15/M1, Opening Range (`OR15`/`OR30`), clusters `HVN`/`LVN` y barridos de liquidez (`Sweeps`).
- `POST /ejecutar_ingesta` — Acepta fecha única (`fecha_ingesta`) o rango (`start_date`, `end_date`), llama a `ingest.ejecutar_pipeline` y redirige `303` a `/resultado`.
- `GET /resultado` — Muestra el resultado tras la ingesta propagando `session_code`, `session_start` y `session_end`.

## Comportamiento UX

- Usa `sessions.py` para todas las ventanas horarias; los inputs de hora solo aparecen en modo *Personalizada*.
- Etiquetas en lenguaje claro (`1 hora (H1)`, `15 min (M15)`, `1 min (M1)`, `Hora Colombia`) y tooltips `?` enlazados al Glosario.
- Traduce errores frecuentes (como falta de Parquet) a mensajes accionables mediante `_mensaje_error_amigable()`.
- Integra `static/theme.css` y `static/theme.js` (modo oscuro/claro, estado de carga en botones y sincronización de tema Plotly).
