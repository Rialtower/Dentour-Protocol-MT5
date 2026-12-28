from __future__ import annotations

import re
import unicodedata
from html import escape
from urllib.parse import parse_qs, urlparse

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/glossary", tags=["Glossary"])

GLOSSARY_TERMS: list[dict[str, str]] = [
    {
        "term": "ATR",
        "category": "Volatilidad",
        "description": "Average True Range: promedio del rango verdadero de las últimas N velas (normalmente 14), incluyendo huecos. Mide cuánto se mueve el precio, no en qué dirección.",
        "example": "Si el ATR(14) en M1 es de 2 puntos, un stop de 0,5 puntos probablemente salte por simple ruido.",
    },
    {
        "term": "MFI",
        "category": "Momentum",
        "description": "Money Flow Index: oscilador de 0 a 100 que combina precio y volumen. Sobre 80 suele indicar sobrecompra y bajo 20 sobreventa.",
        "example": "El precio marca un máximo nuevo pero el MFI marca uno menor: divergencia que sugiere pérdida de fuerza.",
    },
    {
        "term": "Volume",
        "category": "Volumen",
        "description": "Actividad negociada en un periodo. En Forex y CFD suele ser volumen de ticks (cambios de precio), no contratos reales.",
        "example": "Una ruptura con el doble del volumen promedio tiene más respaldo que una con volumen bajo.",
    },
    {
        "term": "VWAP",
        "category": "Precio y volumen",
        "description": "Precio promedio ponderado por volumen desde el inicio de la sesión. Sirve como referencia del valor justo del día.",
        "example": "Precio sobre un VWAP ascendente indica que los compradores dominan la sesión.",
    },
    {
        "term": "AVWAP",
        "category": "Precio y volumen",
        "description": "VWAP anclado: se calcula desde un punto elegido, como un máximo, un mínimo o una noticia, en lugar del inicio de la sesión.",
        "example": "Anclado al mínimo semanal, muestra el precio promedio de quienes participaron desde ese giro.",
    },
    {
        "term": "CVD",
        "category": "Flujo de órdenes",
        "description": "Cumulative Volume Delta: suma acumulada del volumen comprador agresivo menos el vendedor. Sin datos de transacciones reales solo puede estimarse.",
        "example": "El precio sube pero el CVD cae: la subida podría estar siendo absorbida por vendedores.",
    },
    {
        "term": "HVN / LVN",
        "category": "Perfil de volumen",
        "description": "Nodos de alto y bajo volumen. Un HVN es una zona de aceptación donde el precio tiende a frenarse; un LVN es una zona que suele cruzar rápido.",
        "example": "Tras atravesar un LVN, el precio suele buscar el siguiente HVN.",
    },
    {
        "term": "OR15 / OR30",
        "category": "Sesión",
        "description": "Rango de apertura: máximo y mínimo de los primeros 15 o 30 minutos de la sesión.",
        "example": "Una vela que cierra sobre el máximo del OR30 con volumen puede marcar ruptura alcista.",
    },
    {
        "term": "Barrido (Sweep)",
        "category": "Liquidez",
        "description": "El precio supera un máximo o mínimo relevante, activa las órdenes acumuladas allí y regresa con rapidez.",
        "example": "Perfora el mínimo del día anterior y la misma vela cierra de nuevo por encima.",
    },
]

YOUTUBE_VIDEOS: list[dict[str, str]] = [
    {
        "title": "Introducción al VWAP",
        "description": "Cómo leer el VWAP durante la sesión.",
        "url": "https://www.youtube.com/watch?v=REEMPLAZAR_1",
    },
    {
        "title": "Perfil de volumen",
        "description": "Identificar zonas HVN y LVN.",
        "url": "https://youtu.be/REEMPLAZAR_2",
    },
    {
        "title": "Barridos de liquidez",
        "description": "Reconocer un sweep y su confirmación.",
        "url": "https://youtu.be/REEMPLAZAR_3",
    },
]

_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def _embed_url(url: str) -> str | None:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None
    if parsed.scheme != "https":
        return None

    host = parsed.netloc.lower()
    video_id = ""
    if host == "youtu.be":
        video_id = parsed.path.strip("/")
    elif host in _HOSTS:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith("/embed/"):
            video_id = parsed.path.removeprefix("/embed/").strip("/")

    if not _VIDEO_ID.fullmatch(video_id):
        return None
    return f"https://www.youtube.com/embed/{video_id}"


def _normalizar(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _tarjeta_termino(item: dict[str, str]) -> str:
    return (
        f'<article class="card"><small>{escape(item["category"])}</small>'
        f"<h3>{escape(item['term'])}</h3><p>{escape(item['description'])}</p>"
        f"<p><b>Ejemplo:</b> {escape(item['example'])}</p></article>"
    )


def _tarjeta_video(item: dict[str, str]) -> str:
    embed = _embed_url(item["url"])
    media = (
        f'<iframe src="{escape(embed)}" title="{escape(item["title"])}" loading="lazy" '
        'referrerpolicy="strict-origin-when-cross-origin" '
        'allow="encrypted-media; picture-in-picture" allowfullscreen></iframe>'
        if embed
        else '<div class="empty">Video pendiente</div>'
    )
    return (
        f'<article class="card">{media}<h3>{escape(item["title"])}</h3>'
        f"<p>{escape(item['description'])}</p></article>"
    )


@router.get("/", response_class=HTMLResponse)
def ver_glosario(q: str | None = Query(None, max_length=100)) -> HTMLResponse:
    consulta = (q or "").strip()
    filtro = _normalizar(consulta)
    terminos = [
        t for t in GLOSSARY_TERMS
        if filtro in _normalizar(t["term"]) or filtro in _normalizar(t["description"])
    ]
    tarjetas = (
        "".join(map(_tarjeta_termino, terminos))
        or f"<p>Sin resultados para “{escape(consulta)}”.</p>"
    )
    videos = "".join(map(_tarjeta_video, YOUTUBE_VIDEOS))

    return HTMLResponse(f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Glosario</title>
<style>
body{{margin:0;background:#0d1117;color:#e6edf3;font-family:system-ui,sans-serif}}
main{{max-width:960px;margin:auto;padding:24px}}
form{{display:flex;gap:8px;margin-bottom:16px}}
input{{flex:1;min-width:0;padding:10px;border-radius:8px;border:1px solid #30363d;background:#161b22;color:#e6edf3}}
button,.back{{padding:10px 18px;border:0;border-radius:8px;background:#238636;color:#fff;text-decoration:none;cursor:pointer}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:16px}}
.card h3{{margin:6px 0}}
small,p{{color:#8b949e}}
iframe,.empty{{width:100%;aspect-ratio:16/9;border:0;border-radius:8px}}
.empty{{display:grid;place-items:center;background:#0d1117;color:#8b949e}}
.back{{display:inline-block;margin-top:20px}}
</style>
</head>
<body>
<main>
<h1>Glosario</h1>
<form method="get" action="/glossary/">
<input type="search" name="q" value="{escape(consulta)}" maxlength="100" placeholder="Buscar término…">
<button type="submit">Buscar</button>
</form>
<section class="grid">{tarjetas}</section>
<h2>Videos</h2>
<section class="grid">{videos}</section>
<a class="back" href="/">Volver</a>
</main>
</body>
</html>""")