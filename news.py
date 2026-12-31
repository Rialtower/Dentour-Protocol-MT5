"""Panel mensual de novedades (/news/) de Dentour Protocol MT5.

Consulta barras M1 del mes en curso (o un mes histórico) y del mes anterior
usando DuckDB en memoria y Polars, calcula métricas descriptivas de rango,
volumen y sesgo direccional, y renderiza HTML escapado con el tema común.
"""

from __future__ import annotations

import os
from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb
import polars as pl
from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/news", tags=["News"])

DATA_LAKE_DIR = os.getenv("DATA_LAKE_DIR", "data_lake")
OPERATING_TIMEZONE = os.getenv("OPERATING_TIMEZONE", "America/Bogota")

_TZ = ZoneInfo(OPERATING_TIMEZONE)
_PRECIOS = ("open", "high", "low", "close")
_SCHEMA = {
    "timestamp": pl.Datetime("us", OPERATING_TIMEZONE),
    **{c: pl.Float64 for c in _PRECIOS},
    "volume": pl.Float64,
}
_MESES = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)


def _ayuda(termino: str, tip: str) -> str:
    return (
        f'<a class="help-link" href="/glossary/?q={escape(termino)}" '
        f'title="{escape(tip)}">?<span class="sr-only">Ayuda sobre {escape(termino)}</span></a>'
    )


def _mes_vecino(year: int, month: int, delta: int) -> tuple[int, int]:
    total = year * 12 + (month - 1) + delta
    return divmod(total, 12)[0], divmod(total, 12)[1] + 1


def obtener_rango_mes_en_curso(fecha_ref: date | None = None) -> tuple[date, date]:
    """Devuelve ``(inicio, fin)`` COT del mes de referencia (tope hoy si es el mes actual)."""
    hoy = datetime.now(_TZ).date()
    ref = fecha_ref or hoy
    inicio = ref.replace(day=1)
    fin = ref.replace(day=monthrange(ref.year, ref.month)[1])
    if (ref.year, ref.month) == (hoy.year, hoy.month):
        fin = hoy
    return inicio, fin


def cargar_m1_rango(inicio: date, fin: date) -> pl.DataFrame:
    """Lee particiones Hive M1 en DuckDB ``:memory:`` y filtra ``[inicio, fin]`` en COT."""
    vacio = pl.DataFrame(schema=_SCHEMA)
    if fin < inicio:
        return vacio

    desde = datetime.combine(inicio, time.min, _TZ)
    hasta = datetime.combine(fin + timedelta(days=1), time.min, _TZ)
    # Convierte el rango COT a fechas UTC para cubrir particiones desplazadas por huso horario.
    dia = desde.astimezone(timezone.utc).date()
    ultimo = hasta.astimezone(timezone.utc).date()

    archivos: list[str] = []
    while dia <= ultimo:
        carpeta = Path(DATA_LAKE_DIR, "m1", f"year={dia.year}", f"month={dia:%m}", f"day={dia:%d}")
        archivos.extend(str(p) for p in sorted(carpeta.glob("*.parquet")))
        dia += timedelta(days=1)
    if not archivos:
        return vacio

    # DuckDB lee solo los Parquet descubiertos en memoria para evitar bloqueos en disco.
    con = duckdb.connect(":memory:")
    try:
        con.execute("SET TimeZone='UTC'")
        df = con.execute(
            "SELECT * FROM read_parquet(?, union_by_name=true, hive_partitioning=false)",
            [archivos],
        ).pl()
    finally:
        con.close()

    # Compatibilidad con archivos que traigan tick_volume en lugar de volume.
    volumenes = [c for c in ("tick_volume", "volume") if c in df.columns]
    ts = pl.col("timestamp")
    # Trata timestamps ingenuos como UTC antes de convertir a zona operativa COT.
    if df.schema["timestamp"].time_zone is None:
        ts = ts.dt.replace_time_zone("UTC")

    return (
        df.select(
            ts.dt.convert_time_zone(OPERATING_TIMEZONE).dt.cast_time_unit("us"),
            *(pl.col(c).cast(pl.Float64) for c in _PRECIOS),
            (pl.coalesce(volumenes) if volumenes else pl.lit(None)).cast(pl.Float64).alias("volume"),
        )
        .drop_nulls(["timestamp", *_PRECIOS])
        .filter((pl.col("timestamp") >= desde) & (pl.col("timestamp") < hasta))
        .unique("timestamp", keep="last")
        .sort("timestamp")
    )


def _metricas(df: pl.DataFrame) -> dict:
    diario = df.group_by(pl.col("timestamp").dt.date().alias("dia")).agg(
        (pl.col("high").max() - pl.col("low").min()).alias("rango"),
        pl.col("volume").sum().alias("volumen"),
        pl.col("volume").mean().alias("volumen_vela"),
    ).sort("dia")
    volumen_vela = df["volume"].mean()
    ultimo_volumen = diario["volumen_vela"][-1]
    return {
        "apertura": df["open"][0],
        "cierre": df["close"][-1],
        "maximo": df["high"].max(),
        "minimo": df["low"].min(),
        "rango_vela_promedio": (df["high"] - df["low"]).mean(),
        "rango_diario_promedio": diario["rango"].mean(),
        "volumen_vela_promedio": volumen_vela,
        "volumen_diario_promedio": diario["volumen"].mean() if volumen_vela is not None else None,
        "volumen_relativo": (
            ultimo_volumen / volumen_vela if volumen_vela and ultimo_volumen is not None else None
        ),
        "dias": diario.height,
        "velas": df.height,
    }


def _sesgo(df: pl.DataFrame, m: dict) -> tuple[float, str]:
    """Calcula un índice descriptivo [-100, 100] combinando posición, impulso y balance de velas."""
    rango = m["maximo"] - m["minimo"]
    posicion = (m["cierre"] - m["minimo"]) / rango * 2 - 1 if rango else 0.0
    impulso = (m["cierre"] - m["apertura"]) / rango if rango else 0.0
    alcistas = df.filter(pl.col("close") > pl.col("open")).height
    bajistas = df.filter(pl.col("close") < pl.col("open")).height
    balance = (alcistas - bajistas) / (alcistas + bajistas) if alcistas + bajistas else 0.0
    score = round(max(-100.0, min(100.0, 100 * (0.35 * posicion + 0.35 * impulso + 0.30 * balance))), 1)

    if score <= -50:
        etiqueta = "Venta Fuerte"
    elif score <= -10:
        etiqueta = "Venta"
    elif score < 10:
        etiqueta = "Neutral"
    elif score < 50:
        etiqueta = "Compra"
    else:
        etiqueta = "Compra Fuerte"
    return score, etiqueta


def calcular_resumen_novedades(df_actual: pl.DataFrame, df_previo: pl.DataFrame | None = None) -> dict:
    """Resume métricas del periodo y variación porcentual respecto al mes previo."""
    if df_actual.is_empty():
        return {"disponible": False}

    df = df_actual.sort("timestamp")
    actual = _metricas(df)
    score, etiqueta = _sesgo(df, actual)
    resumen = {"disponible": True, **actual, "score": score, "etiqueta": etiqueta, "comparativa": None}

    if df_previo is not None and not df_previo.is_empty():
        previo = _metricas(df_previo.sort("timestamp"))
        claves = ("maximo", "minimo", "cierre", "rango_diario_promedio", "volumen_vela_promedio")
        resumen["comparativa"] = {
            k: (actual[k] / previo[k] - 1) * 100 if actual[k] is not None and previo[k] else None
            for k in claves
        }
    return resumen


def _num(valor: float | None, sufijo: str = "") -> str:
    if valor is None:
        return "—"
    decimales = 5 if abs(valor) < 10 else 3 if abs(valor) < 1000 else 2
    return f"{valor:,.{decimales}f}{sufijo}"


def _tarjeta(titulo: str, valor: str, detalle: str = "", ayuda_html: str = "") -> str:
    return (
        f'<div class="card"><small>{escape(titulo)}{ayuda_html}</small>'
        f"<strong>{escape(valor)}</strong><span>{escape(detalle)}</span></div>"
    )


def _fila(titulo: str, valor: float | None) -> str:
    if valor is None:
        return f"<li>{escape(titulo)}<b>—</b></li>"
    clase = "up" if valor > 0 else "down" if valor < 0 else ""
    return f'<li>{escape(titulo)}<b class="{clase}">{valor:+.2f}%</b></li>'


def _render(resumen: dict, inicio: date, fin: date) -> str:
    titulo = f"Novedades · {_MESES[inicio.month - 1]} {inicio.year}"
    hoy = datetime.now(_TZ).date()
    prev_y, prev_m = _mes_vecino(inicio.year, inicio.month, -1)
    next_y, next_m = _mes_vecino(inicio.year, inicio.month, 1)
    en_mes_actual = (inicio.year, inicio.month) >= (hoy.year, hoy.month)
    nav_meses = (
        f'<div class="month-nav">'
        f'<a class="module-link" href="/news/?year={prev_y}&month={prev_m}">← Mes anterior ({_MESES[prev_m - 1]} {prev_y})</a>'
        + (
            '<a class="module-link disabled" aria-disabled="true">Mes siguiente →</a>'
            if en_mes_actual
            else f'<a class="module-link" href="/news/?year={next_y}&month={next_m}">Mes siguiente ({_MESES[next_m - 1]} {next_y}) →</a>'
        )
        + '</div>'
    )

    if not resumen["disponible"]:
        cuerpo = '<div class="card">Sin datos de precio guardados para este periodo. Revisa disponibilidad en <a href="/datalake/">Data Lake</a>.</div>'
    else:
        relativo = resumen["volumen_relativo"]
        tarjetas = "".join((
            _tarjeta("Máximo", _num(resumen["maximo"])),
            _tarjeta("Mínimo", _num(resumen["minimo"])),
            _tarjeta(
                "Volatilidad (rango diario)",
                _num(resumen["rango_diario_promedio"]),
                f"Por vela de 1 min (M1): {_num(resumen['rango_vela_promedio'])}",
                _ayuda("ATR", "Cuánto se mueve el precio en promedio cada día (ver ATR en el glosario)."),
            ),
            _tarjeta(
                "Liquidez (volumen diario)",
                "—" if resumen["volumen_diario_promedio"] is None else f"{resumen['volumen_diario_promedio']:,.0f}",
                "—" if relativo is None else f"Último día: {relativo:.2f}x el promedio",
                _ayuda("Volume", "Actividad negociada promedio diaria en el periodo (en Forex/CFD suele ser volumen de ticks)."),
            ),
        ))
        comparativa = resumen["comparativa"]
        filas = (
            "<ul>" + "".join(
                _fila(nombre, comparativa[clave])
                for nombre, clave in (
                    ("Máximo", "maximo"),
                    ("Mínimo", "minimo"),
                    ("Último cierre", "cierre"),
                    ("Volatilidad diaria", "rango_diario_promedio"),
                    ("Volumen por vela (1 min)", "volumen_vela_promedio"),
                )
            ) + "</ul>"
            if comparativa
            else "<p>Sin datos del mes anterior.</p>"
        )
        cuerpo = (
            f'<div class="grid">{tarjetas}</div>'
            f'<div class="card"><small>Sesgo de precio</small>'
            f"<strong>{escape(resumen['etiqueta'])} ({resumen['score']:+.1f})</strong>"
            f'<div class="bar"><i style="left:{(resumen["score"] + 100) / 2:.1f}%"></i></div>'
            f'<div class="ends"><span>Venta</span><span>Neutral</span><span>Compra</span></div>'
            f'<p class="disclaimer">Resumen estadístico pasado; no es asesoría financiera.</p></div>'
            f'<div class="card"><small>Comparativa vs mes anterior</small>{filas}</div>'
        )

    return f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(titulo)}</title>
<link rel="icon" type="image/x-icon" href="/static/favicon.ico?v=2">
<script>(function(){{try{{var t=localStorage.getItem("dentour-theme")||"dark";document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/static/theme.css?v=6">
<style>
.card{{margin-top:12px}}
.card small,.card strong,.card span{{display:block}}
.card strong{{font-size:1.5rem;margin:6px 0;color:var(--text)}}
.bar{{position:relative;height:12px;border-radius:6px;background:linear-gradient(90deg,var(--danger),var(--text-muted),var(--success))}}
.bar i{{position:absolute;top:-4px;width:4px;height:20px;margin-left:-2px;background:var(--text)}}
.ends{{display:flex;justify-content:space-between;font-size:.8rem;margin-top:8px}}
ul{{list-style:none;padding:0;margin:8px 0 0}}
li{{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid var(--border)}}
.up{{color:var(--success)}}
.down{{color:var(--danger)}}
</style>
</head>
<body>
<header class="topbar">
<a href="/welcome" class="brand-link"><img src="/static/favicon.ico" alt="Dentour Protocol" class="brand-logo"><span>Dentour Protocol MT5 v5.11</span></a>
<div class="topbar-actions">
<nav class="topnav" aria-label="Navegación principal">
<a href="/">Inicio</a>
<a href="/war-room/">War Room</a>
<a href="/news/" aria-current="page">Novedades</a>
<a href="/datalake/">Data Lake</a>
<a href="/glossary/">Glosario</a>
</nav>
<button type="button" class="theme-toggle" data-theme-toggle></button>
</div>
</header>
<main>
<h1>{escape(titulo)}</h1>
{nav_meses}
<p title="{escape(OPERATING_TIMEZONE)}">{escape(inicio.isoformat())} → {escape(fin.isoformat())} · Hora Colombia</p>
{cuerpo}
</main>
<script src="/static/theme.js?v=2" defer></script>
</body>
</html>"""


@router.get("/", response_class=HTMLResponse)
def ver_novedades(
    year: int | None = Query(None, ge=2000, le=2100),
    month: int | None = Query(None, ge=1, le=12),
) -> HTMLResponse:
    """Renderiza el panel de novedades para el mes solicitado (o el actual en COT)."""
    hoy = datetime.now(_TZ).date()
    inicio, fin = obtener_rango_mes_en_curso(date(year or hoy.year, month or hoy.month, 1))
    df_actual = cargar_m1_rango(inicio, fin)
    df_previo = cargar_m1_rango(*obtener_rango_mes_en_curso(inicio - timedelta(days=1)))
    return HTMLResponse(_render(calcular_resumen_novedades(df_actual, df_previo), inicio, fin))