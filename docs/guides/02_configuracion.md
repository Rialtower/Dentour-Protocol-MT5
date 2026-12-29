# Configuración y variables de entorno

Copia `.env.example` a `.env` para personalizar rutas o símbolo sin modificar código (`.env` está ignorado por `.gitignore`).

| Variable | Uso | Valor por defecto |
|---|---|---|
| `DATA_LAKE_DIR` | Carpeta raíz del Data Lake Parquet | `./data_lake` |
| `DB_PATH` | Ruta DuckDB usada por `app.py` | `local_analytics.duckdb` |
| `MT5_SYMBOL` | Símbolo exacto del bróker en `ingest.py` | `XAUUSDm` |
| `MT5_TERMINAL_PATH` | Ruta explícita a `terminal64.exe` si MT5 no está en una carpeta estándar | Detección automática |
| `OPERATING_TIMEZONE` | Zona operativa leída por `news.py` | `America/Bogota` |
| `MT5_LOGIN` / `MT5_PASSWORD` / `MT5_SERVER` | Reservadas en `.env.example` (no consumidas por el código actual; MT5 usa la sesión del terminal) | — |
| `BROKER_TIMEZONE` | Reservada en `.env.example` (`app.py` usa `Europe/Athens`) | `Europe/Athens` |

## Coordinación con `SYNC.md`

Antes de cambiar arquitectura, rutas o contratos, actualiza la sección **Registro de Decisiones Técnicas** en [SYNC.md](../../SYNC.md). Ese archivo centraliza el mapa real del repo, las restricciones de `.gitignore` y el rol de cada agente (Gemini, Claude y GitHub Copilot).
