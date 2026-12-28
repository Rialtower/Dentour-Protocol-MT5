# SYNC.md — Fuente Única de Verdad (Dentour Protocol MT5)

Este archivo coordina el trabajo entre los 3 agentes del proyecto (**Gemini**, **Claude** y **GitHub Copilot**). Toda decisión arquitectónica, contrato modificado o cambio de estado debe reflejarse aquí.

---

## 1. Roles y protocolo de los agentes

| Agente | Rol exacto | Reglas de operación |
|---|---|---|
| **Gemini** | Arquitecto, detector de mejoras y creador de prompts milimétricos para Claude y Copilot. | Analiza arquitectura, contratos temporales, riesgos de concurrencia/integridad y deuda técnica. Diseña prompts precisos con rutas reales, firmas y criterios de aceptación. **No escribe bloques extensos de código salvo solicitud explícita.** |
| **Claude** | Generador de la primera maquetación funcional. | Crea estructura inicial, clases, dataclasses, firmas tipadas y flujo base sobre los que se iterará. Respeta estrictamente contratos y restricciones de este archivo. |
| **GitHub Copilot** | Corrector lógico, manejo de errores y complementación de código. | Refina lógica existente, fortalece validaciones y manejo de errores, completa implementaciones e ideas basándose únicamente en los archivos reales del repositorio y en el **Registro de Decisiones Técnicas**. |

Regla de sincronización: antes de proponer o editar código, los tres agentes deben contrastar sus cambios contra este mapa de archivos, las restricciones globales y las decisiones registradas en la sección 5.

---

## 2. Resumen real del proyecto

**Dentour Protocol MT5 (DPMT5)** es una plataforma local en Python (Windows 64-bit, entorno validado Python `3.14.7`) para ingeniería de datos históricos y análisis descriptivo de mercado alrededor de **MetaTrader 5** (símbolo por defecto: `XAUUSDm`).

- **Alcance actual:** proyecto estrictamente educativo e investigativo. **No** ejecuta operaciones ni administra capital. El antiguo paquete `research/` fue eliminado del repositorio.
- **Stack principal:**
  - Adquisición: `MetaTrader5==5.0.6147` (exclusivo en `ingest.py`).
  - Persistencia: archivos Parquet comprimidos con ZSTD (v2.6) y esquemas estrictos de `pyarrow==25.0.1`, particionados estilo Hive en `data_lake/{m1,m15,h1,ticks}/year=YYYY/month=MM/day=DD/`.
  - Consulta analítica: `duckdb==1.5.5` leyendo Parquet directamente (`read_parquet(..., union_by_name=true)`).
  - Transformación columnar: `polars==1.44.0`; `pandas==3.0.5` solo para normalización inicial de lotes MT5 y tablas pequeñas HTML; `numpy==2.5.2` para cálculo numérico.
  - Web y visualización: `fastapi==0.141.1`, `uvicorn==0.52.4`, `python-multipart==0.0.32`, `Jinja2==3.1.6`, `plotly==7.0.0`.
  - ML experimental declarado en dependencias (sin módulo activo tras retirar `research/`): `scikit-learn==1.9.1`.
  - Zonas horarias: `tzdata` para `zoneinfo.ZoneInfo` en Windows.
- **Contratos temporales vigentes:**
  - Almacenamiento y filtrado SQL en **UTC**; calendario operativo en **`America/Bogota` (COT)**; contraste de servidor broker en **`Europe/Athens`** (solo dashboard diario).
  - Intervalos semiabiertos **`[inicio, fin)`**.
  - Sesiones dinámicas (`asia` 19:00–23:00, `london` 02:00–05:00, `new_york` 07:00–10:00, `full_day` 00:00–00:00 y `custom`) centralizadas en `sessions.py`; una sesión que cruza medianoche conserva como `session_date` el día en que inició.
- **Rutas web activas (verificadas con FastAPI `TestClient`):**
  - `GET /` — Dashboard diario (`app.py`).
  - `POST /analizar` — Análisis diario por fecha, temporalidad y sesión (`app.py`).
  - `POST /ejecutar_ingesta` — Ejecuta `ingest.ejecutar_pipeline` (fecha única o rango `start_date`/`end_date`, rechazando el día COT en curso y fechas futuras) y redirige (`303`) a `/resultado`.
  - `GET /resultado` — Resultado tras ingesta; propaga `session_code`, `session_start` y `session_end` (`app.py`).
  - `GET /war-room/` — Analítica mensual cerrada sobre M1 (`warroom.py`).
  - `GET /news/` — Panel de novedades del mes en curso y comparativa vs mes previo (`news.py`, ruta directa unificada y visible en OpenAPI).
  - `GET /datalake/` — Estado del Data Lake por temporalidad y mes con días almacenados/faltantes (`datalake_status.py`).
  - `GET /glossary/` — Glosario buscable de términos y embeds de YouTube (`glossary.py`; actualmente con placeholders `REEMPLAZAR_1/2/3`).
  - `GET /docs`, `GET /openapi.json`, `/static/*` — Documentación OpenAPI y recursos estáticos.

---

## 3. Mapa de archivos clave

### Raíz
- `app.py` — Instancia FastAPI principal (`/`, `/analizar`, `/ejecutar_ingesta`, `/resultado`), incluye routers de `warroom.py`, `news.py`, `glossary.py` y `datalake_status.py`, reutiliza `sessions.py` y monta `/static`. *(Deuda menor pendiente: importa `ingest.py` en top-level y mantiene HTML/CSS embebido.)*
- `ingest.py` — Única frontera con MetaTrader 5. Protege el día en curso en COT (límite máximo: ayer `23:59:59 COT` / `hoy_cot 00:00 COT` exclusivo), soporta rango personalizado (`start_date`/`end_date` en `ejecutar_pipeline` y `--start-date`/`--end-date` en CLI), gestiona locks en memoria y archivo (`.ingest.lock`), normaliza barras/ticks, valida esquemas Arrow (`SCHEMA_BARRAS`, `SCHEMA_TICKS`), escribe Parquet ZSTD atómico (`os.replace`) y audita metadatos.
- `sessions.py` — Contrato compartido `SessionWindow`, `SESSION_PRESETS`, `DEFAULT_SESSION_CODE`, `resolve_session`, `add_session_columns` y `filter_session`.
- `warroom.py` — Router `/war-room/`. Analiza meses calendario cerrados leyendo solo M1 vía DuckDB → Polars (AVWAP mensual, CVD proxy, perfil M1, ATR14/expansión y sweeps diarios) y renderiza gráfico Plotly + tablas HTML embebidas.
- `news.py` — Router `/news` (tag `"News"`). Consulta M1 del mes en curso (o `year`/`month`) y del mes previo mediante DuckDB `:memory:` → Polars, calcula métricas de rango/volumen/sesgo y renderiza HTML escapado.
- `glossary.py` — Router `/glossary`. Glosario filtrable (normalizado sin tildes) y tarjetas de video de YouTube validadas por host/ID.
- `datalake_status.py` — Router `/datalake`. Escanea particiones Hive en `DATA_LAKE_DIR` para `m1`, `m15`, `h1` y `ticks`, reportando días presentes y faltantes hasta ayer (UTC).
- `run_tests.py` — Ejecutor `unittest` que descubre `tests/test_*.py` y escribe informes TXT y JSON en `reports/`.
- `requirements.txt` — Dependencias directas fijadas (incluye `httpx2==2.13.0` sin documentar; no incluye `pytest` ni `python-dotenv`).
- `.env.example` — Plantilla de variables (`DATA_LAKE_DIR`, `DB_PATH`, `MT5_SYMBOL`, `MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, `OPERATING_TIMEZONE`, `BROKER_TIMEZONE`).
- `.gitignore` — Exclusiones oficiales de Git (ver sección 4).
- `README.md` — Documentación general del repositorio *(pendiente de sincronizar tras la retirada de `research/` y la incorporación de los nuevos routers)*.
- `fallos_ingesta_2025-11_a_2026-05.txt` — Archivo plano local con fecha fallida (`2026-04-03`).
- `static/favicon.ico` — Favicon servido bajo `/static`.

### Pruebas y documentación
- `tests/helpers.py` — Lista `required_project_files()` actualizada y fixtures sintéticos deterministas (`make_bar_frame`, `make_market_context`, `make_binary_model_frame`).
- `tests/test_app.py` — Placeholder omitido con `pytest.mark.skip`.
- `tests/test_ingest.py` — Pruebas de `rango_dia_cot_en_utc` (estilo `pytest`).
- `tests/test_sessions.py` — Tests de `sessions.py`.
- `tests/test_web_smoke.py` — Smoke tests de rutas web activas y verificación de `404` en `/research/`.
- `tests/smoke/` — `test_imports_and_templates.py`, `test_project_structure.py`, `test_structure_imports_web.py`, `test_web_routes.py`.
- `tests/unit/` — `test_sessions.py`.
- `tests/integration/` — Vacío (`__init__.py`).
- `docs/` — Documentación modular en `docs/architecture/`, `docs/guides/`, `docs/modules/` (`01_ingest.md` … `04_warroom.md`), `docs/operations/`, `docs/reference/` y `docs/testing/01_TESTING.md` (índice en `docs/README.md`). *(Pendiente de sincronizar tras retirar `research/`.)*

---

## 4. Restricciones globales

### Exclusiones obligatorias de `.gitignore` (no versionar ni acoplar el código a su existencia)
- **Entornos y caché Python/herramientas:** `.venv/`, `venv/`, `env/`, `ENV/`, `__pycache__/`, `*.py[cod]`, `*$py.class`, `*.pyd`, `*.so`, `.python-version`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `.coverage`, `.coverage.*`, `htmlcov/`, `dist/`, `build/`, `*.egg-info/`, `.ipynb_checkpoints/`.
- **Secretos y credenciales:** `.env`, `.env.*` (excepto `.env.example`), `credentials.*`, `secrets.*`, `account_info.*`, `mt5_config.*`.
- **Datos financieros y bases locales:** `data_lake/`, `*.parquet`, `*.arrow`, `*.feather`, `*.csv`, `*.tsv`, `*.duckdb`, `*.duckdb.wal`, `*.db`, `*.sqlite`, `*.sqlite3`.
- **Modelos y artefactos experimentales:** `model_registry/`, `training_artifacts/`, `artifacts/`, `models_store/`, `*.joblib`, `*.pkl`, `*.pickle`, `*.onnx`.
- **Logs, temporales, backups y salidas generadas:** `logs/`, `*.log`, `*.tmp`, `*.temp`, `*.lock`, `*.pid`, `backups/`, `backup/`, `*_backup.py`, `*_before_*.py`, `*_old.py`, `*.bak`, `reports/`, `outputs/`, `results/`, `plots/`, `*.html.tmp`.
- **MetaTrader local, editores y SO:** `MQL5/`, `MetaTrader*/`, `terminal_data/`, `broker_data/`, `.vscode/`, `.idea/`, `*.code-workspace`, `.DS_Store`, `Thumbs.db`, `desktop.ini`.

### Reglas técnicas y de arquitectura
1. **Frontera MT5 única:** Solo `ingest.py` puede importar o invocar `MetaTrader5`. Los módulos analíticos y web no se conectan al terminal MT5.
2. **Integridad de ingesta:** Mantener escritura atómica (`temporal` + `os.replace`), auditoría Parquet ZSTD, cierre de MT5 y liberación de locks en `finally`. No fabricar `bid`/`ask` ni rellenar timestamps faltantes.
3. **Disciplina temporal:** Preservar UTC para almacenamiento/joins, COT para calendario operativo e intervalos `[inicio, fin)`. Toda lógica de sesiones debe consumir `sessions.py` en lugar de duplicarla.
4. **Disciplina de datos y SQL:** DuckDB para lectura/reducción parametrizada (`?`, columnas explícitas, sin concatenación ni comentarios `#` dentro de SQL); preferir `:memory:` en consultas de solo lectura sobre Parquet (como en `news.py`); Polars para transformación; Pandas solo para normalización inicial de ingestión o tablas HTML pequeñas. Cerrar siempre conexiones DuckDB en `finally`.
5. **Seguridad web:** Escapar texto de usuario en HTML (`html.escape` o autoescape Jinja2). Validar URLs externas (como en `glossary._embed_url`) y parámetros de consulta (`Query(...)`, `HTTPException`).
6. **Sin datos reales en tests obligatorios:** Las pruebas automáticas por defecto deben ejecutarse sin depender de `data_lake/` real ni de una terminal MT5 conectada.
7. **Convenciones de código:** Anotaciones de tipo modernas (`from __future__ import annotations`) y `dataclass(frozen=True, slots=True)` para contratos.
8. **Sin ejecución financiera:** Prohibido introducir lógica de envío de órdenes, gestión de capital o señales operativas.

---

## 5. Registro de Decisiones Técnicas

*(Sección reservada — sin registros todavía.)*

| ID | Fecha | Decisión | Contexto / Motivo | Módulos afectados | Estado |
|---|---|---|---|---|---|
| — | — | — | — | — | — |
