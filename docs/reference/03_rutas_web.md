# Rutas web

| Método | Ruta | Módulo | Descripción |
|---|---|---|---|
| `GET` | `/welcome` | `app.py` | Pantalla de presentación con logo, tema y botón `Continuar` |
| `GET` | `/` | `app.py` | Dashboard diario y panel de descarga histórica |
| `POST` | `/analizar` | `app.py` | Ejecuta el análisis diario por fecha, temporalidad y sesión |
| `POST` | `/ejecutar_ingesta` | `app.py` | Descarga un día o rango cerrado vía `ingest.py` (`303` → `/resultado`) |
| `GET` | `/resultado` | `app.py` | Resultado tras descarga, propagando parámetros de sesión |
| `GET` | `/war-room/` | `warroom.py` | Análisis mensual cerrado solo sobre M1 |
| `GET` | `/news/` | `news.py` | Panel de novedades mensual (tag OpenAPI: `News`) |
| `GET` | `/datalake/` | `datalake_status.py` | Estado y días faltantes del Data Lake |
| `GET` | `/glossary/` | `glossary.py` | Glosario buscable (`?q=`, `?cat=`) y videos |
| `GET` | `/docs`, `/openapi.json` | FastAPI | Documentación automática OpenAPI |
| `GET` | `/static/*` | `StaticFiles` | `theme.css`, `theme.js`, `favicon.ico` |
