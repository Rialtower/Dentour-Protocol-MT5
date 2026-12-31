"""Glosario financiero y videos educativos (/glossary/) de Dentour Protocol MT5.

Permite buscar términos sin distinguir tildes ni mayúsculas, filtrar por
categoría y embeber únicamente URLs válidas de YouTube sobre HTTPS.
"""

from __future__ import annotations

import re
import unicodedata
from html import escape
from urllib.parse import parse_qs, urlencode, urlparse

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
        "title": "MetaTrader 5 y estrategia",
        "description": "Origen en Brad Goh, qué implica operar oro (XAUUSDm), bases del trading, uso de MT5 y Dentour Visual Helper.",
        "url": "https://www.youtube.com/watch?v=REEMPLAZAR_1",
    },
    {
        "title": "Backtesting y GoCharting",
        "description": "Qué es el backtesting, GoCharting como alternativa a TradingView y pasos para registrar tu seguimiento.",
        "url": "https://youtu.be/REEMPLAZAR_2",
    },
    {
        "title": "Dentour Protocol y apoyo",
        "description": "Ecosistema completo (Drive y Notebook), instalación, uso de la app y mensaje para tu proceso en trading.",
        "url": "https://youtu.be/REEMPLAZAR_3",
    },
]

REPOSITORY_URL = "https://REEMPLAZAR_CON_TU_LINK"
NOTEBOOK_URL = "https://REEMPLAZAR_CON_TU_NOTEBOOK"
SUPPORT_PHONE_DISPLAY = "+57 3052984361"
SUPPORT_WHATSAPP_URL = "https://wa.me/573052984361"

_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com"}
_VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")


def _valid_https_url(url: str) -> str | None:
    """Acepta únicamente enlaces con esquema ``https://`` y host no vacío."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None
    if parsed.scheme != "https" or not parsed.netloc:
        return None
    return url.strip()


def _valid_whatsapp_url(url: str) -> str | None:
    """Acepta únicamente enlaces HTTPS al host exacto ``wa.me``."""
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None
    if parsed.scheme != "https" or parsed.netloc.lower() != "wa.me" or not parsed.path.strip("/"):
        return None
    return url.strip()


def _embed_url(url: str) -> str | None:
    """Valida host HTTPS de YouTube e ID de 11 caracteres antes de permitir el iframe."""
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
    """Pasa a minúsculas y elimina marcas diacríticas para búsquedas insensibles a tildes."""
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
        else '<div class="empty">Próximamente disponible</div>'
    )
    return (
        f'<article class="card">{media}<h3>{escape(item["title"])}</h3>'
        f"<p>{escape(item['description'])}</p></article>"
    )


@router.get("/", response_class=HTMLResponse)
def ver_glosario(
    q: str | None = Query(None, max_length=100),
    cat: str | None = Query(None, max_length=40),
) -> HTMLResponse:
    """Filtra el glosario por texto y categoría, y colapsa videos aún pendientes."""
    consulta = (q or "").strip()
    categoria = (cat or "").strip()
    filtro = _normalizar(consulta)
    filtro_cat = _normalizar(categoria)

    categorias = list(dict.fromkeys(t["category"] for t in GLOSSARY_TERMS))

    def _href_cat(valor: str) -> str:
        params: dict[str, str] = {}
        if consulta:
            params["q"] = consulta
        if valor:
            params["cat"] = valor
        return f"/glossary/?{urlencode(params)}" if params else "/glossary/"

    chips = "".join(
        f'<a class="{"on" if _normalizar(valor) == filtro_cat else ""}" href="{escape(_href_cat(valor))}">'
        f'{escape(valor or "Todas")}</a>'
        for valor in ("", *categorias)
    )

    terminos = [
        t for t in GLOSSARY_TERMS
        if (not filtro or filtro in _normalizar(t["term"]) or filtro in _normalizar(t["description"]))
        and (not filtro_cat or _normalizar(t["category"]) == filtro_cat)
    ]
    tarjetas = (
        "".join(map(_tarjeta_termino, terminos))
        or f"<p>Sin resultados para “{escape(consulta or categoria)}”.</p>"
    )
    limpiar_html = (
        '<a class="module-link" href="/glossary/">Limpiar búsqueda</a>'
        if (consulta or categoria)
        else ""
    )
    input_cat = (
        f'<input type="hidden" name="cat" value="{escape(categoria)}">'
        if categoria
        else ""
    )

    publicados = [v for v in YOUTUBE_VIDEOS if _embed_url(v["url"]) is not None]
    pendientes = [v for v in YOUTUBE_VIDEOS if _embed_url(v["url"]) is None]
    videos_html = ""
    if publicados:
        videos_html += f'<h2>Videos</h2><section class="grid">{"".join(map(_tarjeta_video, publicados))}</section>'
    if pendientes:
        videos_html += (
            f'<details class="tech-details" style="margin-top:20px" open>'
            f'<summary>Guías en video ({len(pendientes)})</summary>'
            f'<section class="grid">{"".join(map(_tarjeta_video, pendientes))}</section>'
            f'</details>'
        )

    repo_url = _valid_https_url(REPOSITORY_URL)
    repo_banner_html = (
        f'<div class="repo-banner">'
        f'<div class="repo-banner-info">'
        f'<strong>Repositorio de información</strong>'
        f'<p>Accede a documentos, guías y material adicional.</p>'
        f'</div>'
        f'<a href="{escape(repo_url, quote=True)}" target="_blank" rel="noopener noreferrer" '
        f'class="repo-banner-btn">Abrir repositorio ↗</a>'
        f'</div>'
        if repo_url
        else ""
    )

    notebook_url = _valid_https_url(NOTEBOOK_URL)
    notebook_banner_html = (
        f'<section class="glossary-notebook-banner" aria-label="Asistente IA Notebook">'
        f'<div class="glossary-notebook-copy">'
        f'<h3 class="glossary-notebook-title">Asistente IA · Notebook</h3>'
        f'<p class="glossary-notebook-desc">¿Dudas sobre la plataforma o la estrategia? Pregunta al asistente basado en la documentación y apuntes oficiales de Dentour Protocol. (Requiere cuenta de Google.)</p>'
        f'</div>'
        f'<a class="glossary-notebook-btn" href="{escape(notebook_url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">Abrir Notebook ↗</a>'
        f'</section>'
        if notebook_url
        else ""
    )

    support_url = _valid_whatsapp_url(SUPPORT_WHATSAPP_URL)
    support_banner_html = (
        f'<section class="glossary-support-banner" aria-label="Soporte técnico por WhatsApp">'
        f'<div class="glossary-support-copy">'
        f'<h3 class="glossary-support-title">Soporte técnico</h3>'
        f'<p class="glossary-support-desc">¿Tienes dudas o algún problema con la plataforma? Escríbenos por WhatsApp al {escape(SUPPORT_PHONE_DISPLAY)}.</p>'
        f'</div>'
        f'<a class="glossary-support-btn" href="{escape(support_url, quote=True)}" '
        f'target="_blank" rel="noopener noreferrer">Abrir WhatsApp &#8599;</a>'
        f'</section>'
        if support_url
        else ""
    )

    return HTMLResponse(f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Glosario</title>
<link rel="icon" type="image/x-icon" href="/static/favicon.ico?v=2">
<script>(function(){{try{{var t=localStorage.getItem("dentour-theme")||"dark";document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/static/theme.css?v=6">
<style>
form{{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:12px}}
input[type="search"]{{flex:1;min-width:200px}}
.grid{{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}}
.card h3{{margin:6px 0}}
iframe,.empty{{width:100%;aspect-ratio:16/9;border:0;border-radius:8px}}
.empty{{display:grid;place-items:center;background:var(--surface-2);color:var(--text-muted);border:1px dashed var(--border)}}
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
<a href="/datalake/">Data Lake</a>
<a href="/glossary/" aria-current="page">Glosario</a>
</nav>
<button type="button" class="theme-toggle" data-theme-toggle></button>
</div>
</header>
<main>
<h1>Glosario y Videos</h1>
<form method="get" action="/glossary/">
{input_cat}
<input type="search" name="q" value="{escape(consulta)}" maxlength="100" placeholder="Buscar término…">
<button type="submit" class="primary">Buscar</button>
{limpiar_html}
</form>
<nav class="chip-bar" aria-label="Filtrar por categoría">{chips}</nav>
<section class="grid">{tarjetas}</section>
{videos_html}
{repo_banner_html}
{notebook_banner_html}
{support_banner_html}
</main>
<script src="/static/theme.js?v=2" defer></script>
</body>
</html>""")