"""Monitor de cobertura del Data Lake Parquet (/datalake/) de Dentour Protocol MT5.

Inspecciona únicamente nombres de carpetas Hive (``year=YYYY/month=MM/day=DD``)
y presencia de archivos ``*.parquet`` para reportar días almacenados y faltantes
sin abrir el contenido de los datos.
"""

from __future__ import annotations

import os
import re
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/datalake", tags=["Data Lake"])

DATA_LAKE_DIR = os.getenv("DATA_LAKE_DIR", "data_lake")
TIMEFRAMES = ("m1", "m15", "h1", "ticks")

_PARTICION = re.compile(r"year=(\d{4})/month=(\d{2})/day=(\d{2})")


def scan_datalake(base_dir: str | Path = DATA_LAKE_DIR) -> dict:
    """Escanea particiones Hive válidas y calcula días presentes y faltantes hasta ayer (UTC)."""
    hoy = datetime.now(ZoneInfo("America/Bogota")).date()
    ayer = hoy - timedelta(days=1)
    resultado: dict[str, dict[str, dict]] = {}

    for tf in TIMEFRAMES:
        raiz = Path(base_dir) / tf
        meses: dict[tuple[int, int], set[date]] = {}

        # Valida la estructura exacta year=YYYY/month=MM/day=DD y evita contar carpetas vacías.
        for carpeta in raiz.glob("year=*/month=*/day=*"):
            match = _PARTICION.fullmatch(carpeta.relative_to(raiz).as_posix())
            if not match or not any(p.is_file() for p in carpeta.glob("*.parquet")):
                continue
            try:
                dia = date(*map(int, match.groups()))
            except ValueError:
                continue
            meses.setdefault((dia.year, dia.month), set()).add(dia)

        resultado[tf] = {}
        for (anio, mes), dias in sorted(meses.items()):
            inicio = date(anio, mes, 1)
            # Limita el mes en curso hasta ayer para no marcar hoy ni días futuros como faltantes.
            fin = min(date(anio, mes, monthrange(anio, mes)[1]), ayer)
            esperados = (inicio + timedelta(days=i) for i in range((fin - inicio).days + 1))
            resultado[tf][f"{anio:04d}-{mes:02d}"] = {
                "days": [d.isoformat() for d in sorted(dias)],
                "present": len(dias),
                "missing": [d.isoformat() for d in esperados if d not in dias],
            }

    return resultado


def _chips(dias: list[str], clase: str) -> str:
    return "".join(f'<i class="{clase}">{escape(d[-2:])}</i>' for d in dias) or "<span>—</span>"


def _tarjeta_mes(mes: str, info: dict) -> str:
    return (
        f'<article class="card"><h3>{escape(mes)}</h3>'
        f'<p>Almacenados: {info["present"]}</p><div>{_chips(info["days"], "ok")}</div>'
        f'<p>Faltantes: {len(info["missing"])}</p><div>{_chips(info["missing"], "miss")}</div></article>'
    )


@router.get("/", response_class=HTMLResponse)
def ver_estado(timeframe: str | None = Query(None, max_length=10)) -> HTMLResponse:
    """Renderiza el resumen de cobertura por temporalidad y mes (422 si ``timeframe`` es inválido)."""
    seleccion = (timeframe or "").strip().lower()
    if seleccion and seleccion not in TIMEFRAMES:
        raise HTTPException(422, f"timeframe debe ser uno de: {', '.join(TIMEFRAMES)}")

    datos = scan_datalake()
    visibles = (seleccion,) if seleccion else TIMEFRAMES

    filtros = "".join(
        f'<a class="{"on" if valor == seleccion else ""}" href="/datalake/{"?timeframe=" + valor if valor else ""}">'
        f"{escape(valor.upper() or 'TODOS')}</a>"
        for valor in ("", *TIMEFRAMES)
    )
    resumen = "".join(
        f'<article class="card"><h3>{escape(tf.upper())}</h3>'
        f"<p>Meses: {len(datos[tf])}<br>"
        f"Días almacenados: {sum(m['present'] for m in datos[tf].values())}<br>"
        f"Días faltantes: {sum(len(m['missing']) for m in datos[tf].values())}</p></article>"
        for tf in visibles
    )
    detalle = "".join(
        f"<h2>{escape(tf.upper())}</h2>"
        + (
            '<section class="grid">'
            + "".join(_tarjeta_mes(mes, info) for mes, info in reversed(datos[tf].items()))
            + "</section>"
            if datos[tf]
            else "<p>Sin datos.</p>"
        )
        for tf in visibles
    )

    return HTMLResponse(f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Data Lake</title>
<link rel="icon" type="image/x-icon" href="/static/favicon.ico?v=2">
<script>(function(){{try{{var t=localStorage.getItem("dentour-theme")||"dark";document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/static/theme.css?v=6">
<style>
nav.filters{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}}
nav.filters a{{padding:8px 14px;border-radius:8px;border:1px solid var(--border);background:var(--surface-2);color:var(--text);text-decoration:none}}
nav.filters a.on{{background:var(--accent);border-color:var(--accent);color:#fff}}
i{{display:inline-block;min-width:24px;margin:2px;padding:2px 5px;border-radius:4px;font-style:normal;font-size:.75rem;text-align:center;font-weight:600}}
.ok{{background:var(--success-soft);color:var(--success);border:1px solid var(--success)}}
.miss{{background:var(--danger-soft);color:var(--danger);border:1px solid var(--danger)}}
</style>
</head>
<body>
<header class="topbar">
<a href="/welcome" class="brand-link"><img src="/static/favicon.ico" alt="Dentour Protocol" class="brand-logo"><span>Dentour Protocol MT5 v5.11</span></a>
<div class="topbar-actions">
<nav class="topnav" aria-label="Navegación principal">
<a href="/">Inicio</a>
<a href="/war-room/">War Room</a>
<a href="/news/">Novedades</a>
<a href="/datalake/" aria-current="page">Data Lake</a>
<a href="/glossary/">Glosario</a>
</nav>
<button type="button" class="theme-toggle" data-theme-toggle></button>
</div>
</header>
<main>
<h1>Data Lake</h1>
<nav class="filters">{filtros}</nav>
<p class="legend" role="note">
<span><i class="legend-dot ok" aria-hidden="true"></i><b>Verde</b> = datos guardados</span>
<span aria-hidden="true">·</span>
<span><i class="legend-dot miss" aria-hidden="true"></i><b>Rojo</b> = sin archivo (incluye fines de semana y festivos)</span>
</p>
<section class="grid">{resumen}</section>
{detalle}
</main>
<script src="/static/theme.js?v=2" defer></script>
</body>
</html>""")