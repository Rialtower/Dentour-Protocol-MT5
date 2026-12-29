# Contratos temporales

## Zonas horarias

- **Almacenamiento y filtrado SQL:** `UTC` (`timestamp` en Parquet con tipo Arrow `timestamp[us, tz=UTC]`).
- **Calendario operativo y visualización:** `America/Bogota` (`COT`, UTC-5 sin horario de verano).
- **Contraste del servidor del broker:** `Europe/Athens` (`EET/EEST` con horario de verano), solo en la tabla horaria del dashboard diario (`app.py`).

## Intervalos semiabiertos

Toda extracción y consulta usa:

```text
[inicio, fin)
```

El límite inicial se incluye y el final se excluye para evitar duplicar barras en fronteras diarias o mensuales.

## Protección de medianoche COT

`ingest.py` no permite descargar el día en curso (`hoy_cot`) antes de medianoche COT ni fechas futuras. El límite máximo permitido es ayer (`23:59:59 COT`, equivalente a `hoy_cot 00:00 COT` como extremo exclusivo).

## Sesiones dinámicas

`sessions.py` centraliza los presets `asia` (19:00–23:00), `london` (02:00–05:00), `new_york` (07:00–10:00), `full_day` (00:00–00:00) y `custom`. Si una sesión cruza medianoche (ej. `22:00–02:00`), `session_date` conserva el día en que comenzó la sesión.
