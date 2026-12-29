# Sesiones dinámicas (`sessions.py`)

Centraliza el contrato horario compartido por `app.py` y `warroom.py` para que los módulos interpreten cada ventana exactamente igual.

## Componentes

- `SessionWindow` (`frozen=True, slots=True`): define `code`, `name`, `start`, `end` y `timezone_name` (por defecto `America/Bogota`).
- Propiedades útiles: `is_full_day`, `crosses_midnight`, `duration_minutes`, `label` y `bounds(session_date)`.
- `SESSION_PRESETS`: `asia` (19:00–23:00), `london` (02:00–05:00), `new_york` (07:00–10:00, por defecto) y `full_day` (00:00–00:00).
- `resolve_session(code, start, end)`: valida presets y ventanas `custom` (rechazando horas iguales).
- `add_session_columns()` y `filter_session()`: aplican `[inicio, fin)`, manejan cruce de medianoche (operador `OR`) y asignan `session_date` al día de inicio en sesiones nocturnas.
