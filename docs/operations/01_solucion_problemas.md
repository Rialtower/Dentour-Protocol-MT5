# Solución de problemas

## No se encontró MetaTrader 5 instalado

Si `ingest.py` muestra este error, verifica que MT5 esté instalado en Windows o define la variable de entorno `MT5_TERMINAL_PATH` apuntando a `terminal64.exe`.

## MetaTrader 5 se abrió pero no se conectó al bróker

El arranque automático esperó 20 segundos sin detectar `connected == True`. Confirma que tienes internet, que la sesión del bróker está iniciada dentro de MT5 y vuelve a intentar la descarga.

## No se puede ingerir el día en curso o una fecha futura

Por contrato temporal, `ingest.py` bloquea `hoy_cot` y fechas futuras. Descarga únicamente hasta ayer (el día actual queda disponible tras medianoche, hora Colombia).

## Lock huérfano `.ingest.lock`

Si un proceso murió abruptamente y `ingest.py` indica *"Ingesta concurrente detectada"*, confirma que no haya otra descarga activa y elimina `data_lake/.ingest.lock`.

## No hay datos descargados para esa fecha

Usa el panel **Descargar datos históricos** en `/` o revisa días disponibles en `/datalake/`. Ten en cuenta que fines de semana y festivos no generan velas de mercado.

## Gráficos no se renderizan

`app.py` y `warroom.py` cargan Plotly desde CDN (`include_plotlyjs="cdn"`), por lo que el navegador requiere acceso a internet para dibujar los gráficos interactivos.
