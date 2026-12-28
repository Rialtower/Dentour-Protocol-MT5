# Dentour Protocol MT5

<p align="center">
  <img src="https://img.shields.io/badge/estado-en%20desarrollo-informational?style=flat-square" alt="Estado: en desarrollo">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/DuckDB-FFF000?style=flat-square&logo=duckdb&logoColor=black" alt="DuckDB">
  <img src="https://img.shields.io/badge/Polars-CD792C?style=flat-square&logo=polars&logoColor=white" alt="Polars">
  <img src="https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" alt="scikit-learn">
</p>

**Dentour Protocol MT5**, abreviado **DPMT5**, es una plataforma local de ingeniería de datos, análisis de mercado e investigación cuantitativa construida alrededor de MetaTrader 5.

El proyecto transforma información histórica de mercado en un flujo reproducible y auditable: extrae datos desde MetaTrader 5, los organiza en un Data Lake basado en Parquet, ejecuta análisis diarios y mensuales, y construye experimentos probabilísticos orientados al estudio de expansiones futuras.

> **Aviso importante:** DPMT5 es un proyecto exclusivamente educativo e investigativo. No ejecuta operaciones, no administra capital, no garantiza resultados y no debe interpretarse como asesoría financiera ni como un sistema de señales.

### Inicio rápido (sin terminal / usuarios principiantes)

El proyecto incluye el archivo **`Iniciar_Dentour.bat`** en la carpeta raíz (junto a `app.py`).

1. Haz clic derecho sobre **`Iniciar_Dentour.bat`** → **Enviar a** → **Escritorio (crear acceso directo)** *(en Windows 11: clic derecho → Mostrar más opciones → Enviar a → Escritorio)*.
2. Haz doble clic en el nuevo acceso directo del escritorio cada vez que quieras abrir la aplicación.
3. El navegador se abrirá automáticamente en `http://127.0.0.1:8000` (no cierres la ventana negra mientras uses Dentour Protocol MT5).

---

### Inicio manual (desde terminal)

---

## Índice

- [Visión del proyecto](#visión-del-proyecto)
- [Objetivos](#objetivos)
- [Principios de diseño](#principios-de-diseño)
- [Arquitectura general](#arquitectura-general)
- [Tecnologías principales](#tecnologías-principales)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Data Lake](#data-lake)
- [Módulos principales](#módulos-principales)
- [Sesiones dinámicas](#sesiones-dinámicas)
- [Instalación](#instalación)
- [Configuración](#configuración)
- [Ejecución](#ejecución)
- [Validación sintáctica](#validación-sintáctica)
- [Flujo de trabajo académico](#flujo-de-trabajo-académico)
- [Estado actual](#estado-actual)
- [Limitaciones actuales](#limitaciones-actuales)
- [Seguridad y publicación](#seguridad-y-publicación)
- [Roadmap](#roadmap)
- [Filosofía final](#filosofía-final)

---

## Visión del proyecto

La esencia de DPMT5 es separar correctamente cuatro responsabilidades:

```text
Adquisición de datos
        ↓
Análisis descriptivo
        ↓
Investigación probabilística
        ↓
Evaluación temporal y estadística
```

El proyecto no comienza preguntando si el mercado debe comprarse o venderse. Comienza con preguntas medibles:

- ¿Qué ocurrió históricamente dentro de una sesión determinada?
- ¿Cómo se comportaron el precio, el volumen, la volatilidad y el VWAP?
- ¿Qué expansión máxima apareció durante un horizonte futuro definido?
- ¿Cuánto retroceso ocurrió antes de esa expansión?
- ¿Cuánto tiempo tardó en aparecer el máximo?
- ¿Las relaciones observadas se mantienen en periodos que el modelo no utilizó para aprender?
- ¿Un modelo probabilístico supera referencias estadísticas simples?

DPMT5 prioriza la trazabilidad, la separación temporal y la honestidad estadística por encima de resultados visualmente atractivos.

---

## Objetivos

### Objetivo general

Construir una plataforma local capaz de convertir datos históricos de MetaTrader 5 en análisis reproducibles y experimentos cuantitativos auditables.

### Objetivos específicos

- Extraer barras M1, M15, H1 y ticks desde MetaTrader 5.
- Convertir fechas operativas de Colombia en intervalos UTC consistentes.
- Persistir información original en archivos Parquet comprimidos.
- Mantener un Data Lake como única fuente de verdad.
- Ejecutar análisis intradiarios desde una interfaz FastAPI.
- Comparar sesiones de Asia, Londres y Nueva York.
- Analizar meses cerrados mediante War Room.
- Construir features causales sin información futura.
- Construir targets históricos como MFE, MAE y triple barrera.
- Crear datasets separados por sesión y versionados.
- Comparar modelos experimentales contra baselines simples.
- Validar cronológicamente mediante train, validation, test, purga, embargo y walk-forward.
- Documentar tanto los resultados positivos como los negativos.

---

## Principios de diseño

### 1. El Data Lake es la fuente de verdad

Los archivos Parquet originales representan el registro histórico base. Los módulos analíticos consultan ese origen directamente.

### 2. UTC para almacenamiento, COT para operación

Los timestamps se almacenan y procesan internamente en UTC. El calendario operativo utiliza `America/Bogota`.

La zona `Europe/Athens` se utiliza para representar la configuración horaria del servidor del broker cuando es necesario contrastarla.

### 3. Intervalos semiabiertos

DPMT5 utiliza la convención:

```text
[inicio, fin)
```

El inicio se incluye y el final se excluye. Esta regla evita duplicar barras en fronteras diarias y mantiene consultas temporales consistentes.

### 4. Disponibilidad temporal explícita

MetaTrader 5 identifica normalmente una barra por su hora de apertura. DPMT5 distingue entre el momento de apertura y el momento en que la barra está completamente cerrada.

```text
M1  disponible en timestamp + 1 minuto
M15 disponible en timestamp + 15 minutos
H1  disponible en timestamp + 60 minutos
```

Esta separación es esencial para evitar `look-ahead bias` y `data leakage`.

### 5. Separación de responsabilidades

- `ingest.py` adquiere y persiste datos.
- `app.py` analiza una jornada o sesión.
- `warroom.py` analiza meses cerrados.
- `news.py` resume el mes en curso y su comparativa mensual (`/news/`).
- `datalake_status.py` reporta el estado y faltantes del Data Lake (`/datalake/`).
- `glossary.py` expone el glosario buscable y videos (`/glossary/`).
- El entrenamiento no se ejecuta dentro de solicitudes HTTP normales.
- Una futura inferencia utilizará modelos previamente evaluados y congelados.

### 6. Baselines antes que complejidad

Un modelo solo aporta valor si supera referencias simples fuera de muestra. Antes de usar algoritmos avanzados, DPMT5 calcula frecuencias históricas globales, por sesión, por horario y por régimen de volatilidad.

### 7. Resultados negativos también son resultados

El proyecto conserva fallos, exclusiones, meses desfavorables y configuraciones que no superan al baseline. No se seleccionan únicamente los resultados visualmente positivos.

---

## Arquitectura general

```text
MetaTrader 5
      │
      ▼
ingest.py
      │
      ▼
Data Lake Parquet
      │
      ├─────────────────────┬─────────────────────┐
      │                     │                     │
      ▼                     ▼                     ▼
app.py                 warroom.py            news.py / datalake_status.py
Análisis diario        Análisis mensual      Novedades y estado del lago
```

---

## Tecnologías principales

| Tecnología | Responsabilidad |
|---|---|
| Python | Lenguaje principal |
| MetaTrader5 | Frontera de adquisición del terminal MT5 |
| FastAPI | Aplicación web y API local |
| Uvicorn | Servidor ASGI |
| DuckDB | Consulta y reducción directa sobre Parquet |
| Polars | Transformaciones columnares y cálculos analíticos |
| Pandas | Normalización inicial y tablas pequeñas para HTML |
| PyArrow | Esquemas y persistencia Parquet |
| Plotly | Visualizaciones interactivas |
| Jinja2 | Plantillas HTML dinámicas |
| scikit-learn | Modelos y métricas experimentales |
| NumPy | Cálculos numéricos y arrays |

---

## Estructura del repositorio

```text
Dentour-Protocol-MT5/
├── app.py
├── ingest.py
├── warroom.py
├── sessions.py
├── news.py
├── glossary.py
├── datalake_status.py
├── run_tests.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── static/
│   └── favicon.ico
├── tests/
│   ├── smoke/
│   ├── unit/
│   └── integration/
└── data_lake/              # No se versiona en Git
```

---

## Data Lake

Los datos se organizan mediante particiones Hive:

```text
data_lake/
├── m1/
│   └── year=2026/
│       └── month=08/
│           └── day=03/
├── m15/
├── h1/
└── ticks/
```

Cada archivo conserva datos originales normalizados y comprimidos con ZSTD.

El Data Lake no debe subirse al repositorio. Puede contener grandes volúmenes de información y datos sujetos a las condiciones del proveedor o broker.

---

## Módulos principales

### `ingest.py`

Es la única frontera directa con MetaTrader 5.

Responsabilidades:

- Inicializar y cerrar la conexión con MT5.
- Descargar barras y ticks.
- Convertir fechas COT a intervalos UTC.
- Normalizar columnas con Pandas.
- Aplicar esquemas explícitos de PyArrow.
- Filtrar estrictamente mediante `[inicio, fin)`.
- Escribir Parquet de forma atómica.
- Comprimir mediante ZSTD.
- Auditar filas, esquema y estadísticas.
- Utilizar locks para evitar ejecuciones concurrentes incompatibles.
- Cerrar MT5 mediante `finally`.

Los módulos analíticos no deben conectarse directamente con MetaTrader 5.

---

### `app.py`

Es la aplicación FastAPI principal y el dashboard intradiario.

Incluye análisis de:

- Precio y velas.
- VWAP y desviaciones.
- CVD aproximado a partir de ticks.
- Confluencia M1, M15 y H1.
- Clusters de volumen.
- Opening Range.
- Barridos de liquidez.
- Conversión entre horario COT y horario del broker.

También permite seleccionar sesiones dinámicas:

```text
Asia
Londres
Nueva York
Día completo
Personalizada
```

Los cálculos reciben un `SessionWindow` compartido. Las sesiones pueden cruzar medianoche.

---

### `warroom.py`

War Room es el módulo descriptivo mensual.

Características:

- Solo acepta meses calendario cerrados.
- Consulta directamente archivos Parquet.
- Calcula resultados `on-the-fly`.
- Evita vistas materializadas y redundancia analítica.
- Utiliza M1 como proxy para Composite Volume Profile.
- Calcula AVWAP mensual y semanal.
- Analiza CVD, ATR y expansión.
- Identifica niveles PMH, PML, PWH y PWL.
- Estudia barridos y contexto de liquidez.
- Filtra y agrega con DuckDB antes de transferir grandes resultados a Polars.

War Room describe el pasado. No produce predicciones.

---

## Sesiones dinámicas

El archivo `sessions.py` centraliza las ventanas horarias utilizadas por `app.py` y `warroom.py`.

Cada sesión contiene:

```text
code
name
start
end
timezone_name
duration_minutes
crosses_midnight
```

Además, agrega variables como:

```text
session_code
session_date
minute_of_session
session_progress
```

Una sesión nocturna como `22:00-02:00` conserva como `session_date` el día en que comenzó la sesión, incluso para observaciones posteriores a medianoche.

---

## Instalación

### Requisitos

- Windows de 64 bits.
- Python 3.14 compatible con las dependencias fijadas.
- MetaTrader 5 instalado.
- Terminal MT5 configurada.
- Datos históricos disponibles en el terminal.

### Crear entorno virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Instalar dependencias

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

### Verificar imports

```powershell
python -c "import fastapi, duckdb, polars, pandas, pyarrow, plotly, jinja2, sklearn, numpy, MetaTrader5; print('Dependencias DPMT5 OK')"
```

---

## Configuración

Crea un archivo `.env` local basado en `.env.example`:

```env
DATA_LAKE_DIR=./data_lake
DB_PATH=./local_analytics.duckdb
MT5_SYMBOL=XAUUSDm

MT5_LOGIN=
MT5_PASSWORD=
MT5_SERVER=

OPERATING_TIMEZONE=America/Bogota
BROKER_TIMEZONE=Europe/Athens
```

No publiques `.env` ni credenciales reales.

---

## Ejecución

```powershell
python -m uvicorn app:app --reload
```

Rutas principales:

```text
http://127.0.0.1:8000/            Dashboard diario
http://127.0.0.1:8000/war-room/   War Room
http://127.0.0.1:8000/news/       Panel de Novedades
http://127.0.0.1:8000/datalake/   Estado del Data Lake
http://127.0.0.1:8000/glossary/   Glosario y Videos
http://127.0.0.1:8000/docs        OpenAPI
```

---

## Validación sintáctica

```powershell
python -m py_compile `
    app.py `
    ingest.py `
    warroom.py `
    sessions.py `
    news.py `
    glossary.py `
    datalake_status.py
```

---

## Flujo de trabajo académico

### Fase 1. Adquisición

1. Configurar MetaTrader 5.
2. Ejecutar la ingesta por día.
3. Verificar Parquet M1, M15 y H1.
4. Auditar esquema y cantidad de filas.

### Fase 2. Inspección descriptiva

1. Revisar el estado del Data Lake en `/datalake/`.
2. Consultar métricas mensuales en `/war-room/` y `/news/`.
3. Consultar definiciones en `/glossary/`.

### Fase 3. Experimento provisional

1. Construir train, validation y test por días completos.
2. Entrenar regresión logística.
3. Seleccionar regularización con validation.
4. Evaluar test.
5. Comparar contra baseline.
6. Documentar resultados positivos y negativos.

### Fase 4. Evidencia multimensual

1. Recopilar varios meses completos.
2. Ejecutar walk-forward mensual.
3. Medir cada mes por separado.
4. Evaluar calibración y estabilidad por sesión.
5. Rechazar modelos inestables.

### Fase 5. Modelos congelados

Solo después de demostrar estabilidad razonable se considerará:

- Registro de modelos.
- Persistencia `joblib`.
- Metadatos de entrenamiento.
- Inferencia experimental.
- Monitoreo de drift.
- Abstención ante condiciones desconocidas.

---

## Estado actual

- [x] Ingesta MetaTrader 5
- [x] Data Lake Parquet
- [x] Dashboard diario
- [x] Sesiones dinámicas
- [x] War Room
- [x] Panel de Novedades (`/news/`)
- [x] Estado del Data Lake (`/datalake/`)
- [x] Glosario y Videos (`/glossary/`)
- [ ] Pruebas automatizadas completas
- [ ] Walk-forward con varios meses
- [ ] Registro formal de modelos
- [ ] Inferencia experimental
- [ ] Monitoreo de drift

---

## Limitaciones actuales

- Un solo mes no demuestra generalización.
- Las observaciones M15 consecutivas comparten parte del horizonte futuro.
- M1 no resuelve el orden intrabarra cuando ambas barreras se tocan en el mismo minuto.
- El volumen de MetaTrader 5 puede ser tick volume y no volumen centralizado.
- El Composite Volume Profile con M1 es una aproximación.
- Los horarios internacionales pueden requerir tratamiento explícito de DST.
- Los resultados dependen del broker, símbolo, servidor y especificaciones contractuales.
- El modelo inicial solo captura relaciones lineales regularizadas.
- No existe ejecución financiera.

---

## Seguridad y publicación

No deben incluirse en Git:

```text
.env
.venv/
data_lake/
*.parquet
*.duckdb
logs/
backups/
model_registry/
*.joblib
credenciales MT5
```

Antes de publicar:

```powershell
git status
git diff --cached --name-only
git diff --cached
```

Se recomienda comenzar con un repositorio privado.

---

## Roadmap

### Corto plazo

- Estabilizar HTML y CSS.
- Completar pruebas unitarias y de integración.
- Documentar esquemas de datos.
- Mejorar manejo de warmup histórico.
- Ejecutar la primera evaluación provisional de agosto.

### Mediano plazo

- Incorporar varios meses completos.
- Ejecutar walk-forward mensual.
- Comparar modelos separados y combinados por sesión.
- Agregar calibración formal.
- Implementar regresión de cuantiles para MFE.

### Largo plazo

- Registro de modelos.
- Artefactos reproducibles.
- Inferencia experimental.
- Detección fuera de distribución.
- Abstención automática.
- Monitoreo de drift y degradación.
- Comparación controlada de modelos candidatos.

---

## Filosofía final

DPMT5 no busca presentar certeza donde solo existe incertidumbre. El proyecto busca transformar datos históricos en preguntas medibles, experimentos reproducibles y conclusiones limitadas por la evidencia disponible.

La prioridad no es producir una señal visualmente convincente. La prioridad es poder responder:

```text
Qué datos se utilizaron.
Qué información estaba disponible en cada instante.
Qué ocurrió después.
Cómo se separó el pasado del futuro.
Qué baseline debía superarse.
En qué meses funcionó.
En qué meses falló.
Qué tan calibradas estuvieron las probabilidades.
```

Ese enfoque convierte a Dentour Protocol MT5 en un laboratorio de aprendizaje técnico y cuantitativo, no en una promesa de predicción financiera.
