# Ingesta y MetaTrader 5 (`ingest.py`)

`ingest.py` es la **única frontera** del proyecto con el terminal MetaTrader 5.

## Capacidades principales

- **Protección de medianoche COT:** rechaza el día en curso (`hoy_cot`) y fechas futuras; el límite máximo es ayer (`23:59:59 COT` / `hoy_cot 00:00 COT` exclusivo). Cuando no se pasa fecha, usa ayer COT por defecto.
- **Rango personalizado:** `ejecutar_pipeline(..., start_date=..., end_date=...)` y los flags CLI `--start-date` y `--end-date` descargan múltiples días cerrados en una sola sesión MT5/lock, validando `start_date <= end_date`.
- **Detección y arranque automático de MT5:** `_buscar_terminal_mt5()` revisa `MT5_TERMINAL_PATH` y rutas estándar de Windows; si MT5 no está abierto, `_inicializar_mt5()` lo lanza con `subprocess.Popen` y reintenta la conexión hasta verificar `terminal_info().connected == True` (timeout de 20 s).
- **Integridad y concurrencia:** lock en memoria (`threading.Lock`) + lock en disco (`.ingest.lock`), filtro estricto `[inicio_utc, fin_utc)`, esquemas Arrow (`SCHEMA_BARRAS`, `SCHEMA_TICKS`), escritura atómica (`temporal` + `os.replace`), compresión ZSTD y auditoría posterior.
- **Limpieza garantizada:** `mt5.shutdown()` y liberación de locks en `finally`.

## Uso por CLI

```powershell
python ingest.py --fecha 2026-08-27
python ingest.py --start-date 2026-08-01 --end-date 2026-08-05 --tipos m1,m15,h1
```
