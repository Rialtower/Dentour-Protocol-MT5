# Visión general

**Dentour Protocol MT5 (DPMT5)** es una plataforma local en Windows para descargar históricos desde MetaTrader 5, almacenarlos en un Data Lake Parquet y explorar métricas descriptivas de mercado desde el navegador.

## Módulos activos

- **Ingesta (`ingest.py`):** única frontera con MetaTrader 5, con arranque automático de `terminal64.exe`, protección del día en curso (COT) y soporte de rangos personalizados.
- **Dashboard (`app.py`):** pantalla de bienvenida (`/welcome`), análisis intradiario (`/`, `/analizar`, `/resultado`) y formulario de descarga de datos (`/ejecutar_ingesta`).
- **Sesiones (`sessions.py`):** contrato único de ventanas horarias compartido entre `app.py` y `warroom.py`.
- **War Room (`warroom.py`):** análisis mensual cerrado solo sobre M1 (`/war-room/`).
- **Panel de Novedades (`news.py`):** resumen comparativo del mes en curso o histórico (`/news/`).
- **Estado del Data Lake (`datalake_status.py`):** inspección de días guardados y faltantes por temporalidad (`/datalake/`).
- **Glosario y Videos (`glossary.py`):** definiciones buscables y filtrables por categoría (`/glossary/`).

## Interfaz

Todas las vistas comparten la paleta oscuro/claro persistente definida en `static/theme.css` y `static/theme.js` (clave `localStorage["dentour-theme"]`), además de una barra `.topnav` uniforme y feedback de carga en formularios.
