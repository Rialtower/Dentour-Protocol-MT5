from __future__ import annotations

import os
import re
from calendar import monthrange
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/datalake", tags=["Data Lake"])

DATA_LAKE_DIR = os.getenv("DATA_LAKE_DIR", "data_lake")
TIMEFRAMES = ("m1", "m15", "h1", "ticks")

_PARTICION = re.compile(r"year=(\d{4})/month=(\d{2})/day=(\d{2})")


def scan_datalake(base_dir: str | Path = DATA_LAKE_DIR) -> dict:
    hoy = datetime.now(timezone.utc).date()
    ayer = hoy - timedelta(days=1)
    resultado: dict[str, dict[str, dict]] = {}

    for tf in TIMEFRAMES:
        raiz = Path(base_dir) / tf
        meses: dict[tuple[int, int], set[date]] = {}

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
<style>
body{{margin:0;background:#0d1117;color:#e6edf3;font-family:system-ui,sans-serif}}
main{{max-width:960px;margin:auto;padding:24px}}
nav{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:16px}}
a{{padding:8px 14px;border-radius:8px;border:1px solid #30363d;color:#e6edf3;text-decoration:none}}
a.on,a.back{{background:#238636;border-color:#238636}}
a.back{{display:inline-block;margin-top:20px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:16px}}
.card h3{{margin:0 0 8px}}
p,span{{color:#8b949e}}
i{{display:inline-block;min-width:22px;margin:2px;padding:2px 4px;border-radius:4px;font-style:normal;font-size:.75rem;text-align:center}}
.ok{{background:#1b4721;color:#7ee787}}
.miss{{background:#4d1f1f;color:#ff9b95}}
</style>
</head>
<body>
<main>
<h1>Data Lake</h1>
<nav>{filtros}</nav>
<section class="grid">{resumen}</section>
{detalle}
<a class="back" href="/">Volver</a>
</main>
</body>
</html>""")