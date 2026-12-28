"""War Room mensual de Dentour Protocol MT5.

Estado funcional documentado en este archivo:
- Valida que el periodo solicitado sea un mes calendario cerrado.
- Convierte las fronteras del calendario COT a UTC.
- Localiza las particiones M1 creadas por ingest.py.
- Consulta archivos Parquet directamente mediante DuckDB.
- Convierte timestamps a America/Bogota para calendario y presentación.
- Calcula cobertura básica por día laborable de calendario.
- Renderiza una interfaz HTML mínima.
- No escribe resultados ni mantiene estado analítico entre solicitudes.

Este módulo corresponde a la primera capa de War Room. Los indicadores
financieros mensuales deben construirse sobre estos contratos y evitar cargar
ticks mensuales completos en memoria.
"""

# Pospone la resolución de anotaciones para facilitar tipos modernos.
from __future__ import annotations

# Escapa mensajes antes de insertarlos dentro del HTML generado.
import html
# Registra métricas y tracebacks de errores operativos.
import logging
# Lee variables de entorno para rutas y símbolo.
import os
# Proporciona nombres de meses para etiquetas legibles.
from calendar import month_name
# Reduce código repetitivo en contratos inmutables.
from dataclasses import dataclass
# Tipos de fecha, instantes, diferencias temporales y UTC.
from datetime import date, datetime, timedelta, timezone
# Construcción segura de rutas.
from pathlib import Path
# Medición de duración con reloj monotónico de alta resolución.
from time import perf_counter
# Declara constantes que no deberían reasignarse.
from typing import Final
# Maneja zonas horarias IANA.
from zoneinfo import ZoneInfo

# DuckDB consulta Parquet directamente mediante SQL analítico.
import duckdb
# Polars recibe resultados columnares y calcula cobertura.
import polars as pl
import plotly.graph_objects as go
from plotly.subplots import make_subplots
# APIRouter permite integrar War Room sin crear otra aplicación FastAPI.
from fastapi import APIRouter, Query
# HTMLResponse devuelve la interfaz directamente al navegador.
from fastapi.responses import HTMLResponse


# Logger específico para identificar eventos originados en War Room.
logger = logging.getLogger("warroom")

# Raíz del Data Lake. Puede sobrescribirse sin modificar código.
DATA_LAKE_DIR: Final[Path] = Path(
    os.getenv("DATA_LAKE_DIR", "./data_lake")
)

# Archivo DuckDB local. En esta fase se usa como motor de conexión aunque las
# consultas lean directamente los Parquet.
DB_PATH: Final[str] = os.getenv(
    "DB_PATH",
    "./local_analytics.duckdb",
)

# Símbolo documentado por el módulo. La fase actual no lo usa en el SQL porque
# las particiones ya corresponden al instrumento ingerido.
SYMBOL: Final[str] = os.getenv("MT5_SYMBOL", "XAUUSDm")

# Zona operativa de Colombia y objeto reutilizable.
TZ_COT_NAME: Final[str] = "America/Bogota"
TZ_COT: Final[ZoneInfo] = ZoneInfo(TZ_COT_NAME)

# UTC estándar utilizado para parametrizar las consultas.
TZ_UTC: Final[timezone] = timezone.utc

# Todas las rutas de este módulo quedan bajo /war-room.
router = APIRouter(
    prefix="/war-room",
    tags=["War Room"],
)


@dataclass(frozen=True, slots=True)
class PeriodoMensual:
    """Mes calendario cerrado expresado simultáneamente en COT y UTC.

    Las fronteras COT definen el significado operativo del mes. Las fronteras
    UTC se utilizan para consultar timestamps almacenados en Parquet.
    """

    year: int
    month: int
    inicio_cot: datetime
    fin_cot: datetime
    inicio_utc: datetime
    fin_utc: datetime

    @property
    def etiqueta(self) -> str:
        """Devuelve una etiqueta como ``August 2026``.

        ``calendar.month_name`` utiliza los nombres configurados por Python,
        normalmente en inglés salvo configuración regional adicional.
        """

        return f"{month_name[self.month]} {self.year}"


@dataclass(frozen=True, slots=True)
class CoberturaMensual:
    """Resumen de disponibilidad de barras M1 por fecha COT.

    La cobertura compara días con datos contra días de lunes a viernes. No usa
    todavía un calendario oficial de festivos o cierres extraordinarios.
    """

    dias_con_datos: int
    dias_laborables_calendario: int
    barras: int
    primer_timestamp: datetime | None
    ultimo_timestamp: datetime | None

    @property
    def porcentaje(self) -> float:
        """Calcula cobertura porcentual evitando división por cero."""

        if self.dias_laborables_calendario == 0:
            return 0.0

        return (
            100.0
            * self.dias_con_datos
            / self.dias_laborables_calendario
        )


@dataclass(frozen=True, slots=True)
class AnalisisMensual:
    """Resultados mensuales compactos listos para presentación."""

    barras: pl.DataFrame
    perfil: pl.DataFrame
    diarios: pl.DataFrame
    niveles: dict[str, float]
    sweeps: pl.DataFrame


def calcular_analisis_mensual(barras_m1: pl.DataFrame) -> AnalisisMensual:
    """Calcula AVWAP, CVD proxy, perfil M1, ATR, expansión y sweeps.

    El CVD es una aproximación por dirección de vela M1 y el perfil distribuye
    el volumen de cada barra sobre su precio típico. No se cargan ticks del mes.
    """
    if barras_m1.is_empty():
        vacio = pl.DataFrame()
        return AnalisisMensual(vacio, vacio, vacio, {}, vacio)

    barras = barras_m1.sort("timestamp")
    tp = (pl.col("high") + pl.col("low") + pl.col("close")) / 3.0
    volumen = pl.col("volume").cast(pl.Float64).fill_null(0.0)
    direccion = (
        pl.when(pl.col("close") > pl.col("open")).then(1.0)
        .when(pl.col("close") < pl.col("open")).then(-1.0)
        .otherwise(0.0)
    )
    barras = (
        barras.with_columns(
            precio_tipico=tp,
            volumen_f=volumen,
            delta_proxy=direccion * volumen,
            fecha=pl.col("timestamp").dt.date(),
        )
        .with_columns(
            volumen_acum=pl.col("volumen_f").cum_sum(),
            pv_acum=(pl.col("precio_tipico") * pl.col("volumen_f")).cum_sum(),
            cvd_proxy=pl.col("delta_proxy").cum_sum(),
        )
        .with_columns(
            avwap=pl.when(pl.col("volumen_acum") > 0)
            .then(pl.col("pv_acum") / pl.col("volumen_acum"))
            .otherwise(pl.col("precio_tipico"))
        )
    )

    minimo = float(barras["low"].min())
    maximo = float(barras["high"].max())
    rango = maximo - minimo
    paso = max(rango / 120.0, 0.01)
    perfil = (
        barras.with_columns(
            nivel=((pl.col("precio_tipico") / paso).round() * paso).alias("nivel")
        )
        .group_by("nivel")
        .agg(pl.col("volumen_f").sum().alias("volumen"))
        .sort("nivel")
    )
    poc = float(perfil.sort("volumen", descending=True)["nivel"][0])

    diarios = (
        barras.group_by("fecha")
        .agg(
            pl.col("open").first().alias("open"),
            pl.col("high").max().alias("high"),
            pl.col("low").min().alias("low"),
            pl.col("close").last().alias("close"),
            pl.col("volumen_f").sum().alias("volumen"),
            pl.len().alias("barras"),
        )
        .sort("fecha")
        .with_columns(pl.col("close").shift(1).alias("cierre_previo"))
        .with_columns(
            pl.max_horizontal(
                pl.col("high") - pl.col("low"),
                (pl.col("high") - pl.col("cierre_previo")).abs(),
                (pl.col("low") - pl.col("cierre_previo")).abs(),
            ).alias("tr")
        )
        .with_columns(
            pl.col("tr").rolling_mean(window_size=14, min_samples=1).alias("atr14")
        )
        .with_columns(
            ((pl.col("high") - pl.col("low")) / pl.col("atr14"))
            .fill_nan(0.0)
            .fill_null(0.0)
            .alias("expansion_atr")
        )
    )

    apertura = float(barras["open"][0])
    cierre = float(barras["close"][-1])
    niveles = {
        "Apertura mensual": apertura,
        "Máximo mensual": maximo,
        "Mínimo mensual": minimo,
        "Cierre mensual": cierre,
        "POC proxy": poc,
        "AVWAP final": float(barras["avwap"][-1]),
    }

    candidatos = (
        diarios.with_columns(
            pl.col("high").cum_max().shift(1).alias("maximo_previo"),
            pl.col("low").cum_min().shift(1).alias("minimo_previo"),
        )
        .filter(
            ((pl.col("high") > pl.col("maximo_previo")) & (pl.col("close") < pl.col("maximo_previo")))
            | ((pl.col("low") < pl.col("minimo_previo")) & (pl.col("close") > pl.col("minimo_previo")))
        )
        .select(
            "fecha",
            pl.when(pl.col("high") > pl.col("maximo_previo"))
            .then(pl.lit("Barrido de máximo"))
            .otherwise(pl.lit("Barrido de mínimo"))
            .alias("tipo"),
            pl.when(pl.col("high") > pl.col("maximo_previo"))
            .then(pl.col("high"))
            .otherwise(pl.col("low"))
            .alias("precio"),
            "close",
        )
    )
    return AnalisisMensual(barras, perfil, diarios, niveles, candidatos)


def construir_figura_mensual(analisis: AnalisisMensual, etiqueta: str) -> str:
    """Construye precio/AVWAP, perfil, CVD proxy y expansión diaria."""
    if analisis.barras.is_empty():
        return ""
    b = analisis.barras
    p = analisis.perfil
    d = analisis.diarios
    fig = make_subplots(
        rows=3, cols=2,
        specs=[[{"colspan": 2}, None], [{"colspan": 2}, None], [{}, {}]],
        row_heights=[0.50, 0.22, 0.28],
        vertical_spacing=0.07,
        horizontal_spacing=0.08,
        subplot_titles=(
            f"Precio M1 y AVWAP · {etiqueta}",
            "CVD proxy M1",
            "Composite Volume Profile proxy",
            "Rango diario / ATR14",
        ),
    )
    fig.add_trace(go.Scattergl(x=b["timestamp"], y=b["close"], name="Cierre M1", line={"color": "#e4e4e7", "width": 1}), row=1, col=1)
    fig.add_trace(go.Scattergl(x=b["timestamp"], y=b["avwap"], name="AVWAP mensual", line={"color": "#3b82f6", "width": 2}), row=1, col=1)
    for nombre, valor in analisis.niveles.items():
        if nombre in {"Máximo mensual", "Mínimo mensual", "POC proxy"}:
            fig.add_hline(y=valor, line_dash="dot", line_width=1, annotation_text=nombre, row=1, col=1)
    fig.add_trace(go.Scattergl(x=b["timestamp"], y=b["cvd_proxy"], name="CVD proxy", fill="tozeroy", line={"color": "#d29922"}), row=2, col=1)
    fig.add_trace(go.Bar(x=p["volumen"], y=p["nivel"], orientation="h", name="Volumen M1", marker_color="#10b981"), row=3, col=1)
    fig.add_trace(go.Bar(x=d["fecha"], y=d["expansion_atr"], name="Expansión ATR", marker_color="#8b5cf6"), row=3, col=2)
    fig.add_hline(y=1.0, line_dash="dash", line_color="#f59e0b", row=3, col=2)
    fig.update_layout(template="plotly_dark", height=1050, paper_bgcolor="#09090b", plot_bgcolor="#18181b", margin={"l": 55, "r": 25, "t": 75, "b": 40}, legend={"orientation": "h"})
    fig.update_xaxes(rangeslider_visible=False)
    return fig.to_html(full_html=False, include_plotlyjs="cdn")


_MESES_ES: Final[tuple[str, ...]] = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
)
_MESES_CORTOS: Final[tuple[str, ...]] = (
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
)


def _ayuda(termino: str, tip: str) -> str:
    return (
        f'<a class="help-link" href="/glossary/?q={html.escape(termino)}" '
        f'title="{escape_tip(tip)}">?<span class="sr-only">Ayuda sobre {html.escape(termino)}</span></a>'
    )


def escape_tip(texto: str) -> str:
    return html.escape(texto, quote=True)


def _formatear_fecha_legible(valor: datetime | None) -> str:
    if valor is None:
        return "Sin datos"
    mes_corto = _MESES_CORTOS[valor.month - 1]
    return f"{valor.day} {mes_corto} {valor.year}, {valor:%H:%M}"


def tabla_analisis(analisis: AnalisisMensual) -> str:
    """Renderiza tablas compactas sin introducir nuevas reglas CSS."""
    if analisis.barras.is_empty():
        return '<section class="details"><p>Sin datos de velas de 1 min (M1) para el análisis mensual.</p></section>'
    ayudas_nivel = {
        "POC proxy": _ayuda("HVN", "Nivel aproximado donde se concentró más volumen en el mes."),
        "AVWAP final": _ayuda("AVWAP", "Precio promedio ponderado por volumen anclado al inicio del mes."),
    }
    niveles = "".join(
        f"<tr><td>{html.escape(nombre)}{ayudas_nivel.get(nombre, '')}</td><td>{valor:,.4f}</td></tr>"
        for nombre, valor in analisis.niveles.items()
    )
    ultimos = analisis.diarios.tail(10).select("fecha", "open", "high", "low", "close", "atr14", "expansion_atr").to_dicts()
    diarios = "".join(
        f"<tr><td>{fila['fecha']}</td><td>{fila['open']:,.4f}</td><td>{fila['high']:,.4f}</td><td>{fila['low']:,.4f}</td><td>{fila['close']:,.4f}</td><td>{fila['atr14']:,.4f}</td><td>{fila['expansion_atr']:,.2f}</td></tr>"
        for fila in ultimos
    )
    sweeps_rows = analisis.sweeps.to_dicts()
    sweeps = "".join(
        f"<tr><td>{fila['fecha']}</td><td>{html.escape(fila['tipo'])}</td><td>{fila['precio']:,.4f}</td><td>{fila['close']:,.4f}</td></tr>"
        for fila in sweeps_rows
    ) or '<tr><td colspan="4">Sin barridos diarios confirmados.</td></tr>'
    ayuda_atr = _ayuda("ATR", "Promedio del rango diario verdadero de 14 días; mide volatilidad.")
    ayuda_sweep = _ayuda("Barrido", "El precio rompe un máximo o mínimo previo y cierra de nuevo dentro del rango.")
    ayuda_avwap = _ayuda("AVWAP", "Precio promedio ponderado por volumen desde el inicio del mes.")
    return f"""<section class="details"><h3>Niveles clave del mes {ayuda_avwap}</h3><table><thead><tr><th>Nivel</th><th>Precio</th></tr></thead><tbody>{niveles}</tbody></table></section>
<section class="details"><h3>Últimos 10 días: volatilidad (ATR14) y expansión {ayuda_atr}</h3><table><thead><tr><th>Fecha</th><th>Apertura</th><th>Máximo</th><th>Mínimo</th><th>Cierre</th><th>ATR14</th><th>Rango/ATR</th></tr></thead><tbody>{diarios}</tbody></table></section>
<section class="details"><h3>Barridos de liquidez diarios (Sweeps) {ayuda_sweep}</h3><table><thead><tr><th>Fecha</th><th>Tipo</th><th>Extremo</th><th>Cierre</th></tr></thead><tbody>{sweeps}</tbody></table></section>"""


def crear_periodo_mensual(
    year: int,
    month: int,
) -> PeriodoMensual:
    """Valida y construye un mes completamente cerrado.

    El mes se define primero en America/Bogota. Solo después se convierte a UTC,
    evitando interpretar agosto según la fecha UTC literal.
    """

    if not 1 <= month <= 12:
        raise ValueError(
            "El mes debe estar entre 1 y 12."
        )

    if year < 1970 or year > 9998:
        raise ValueError(
            "El año debe estar entre 1970 y 9998."
        )

    # Inicio incluido del mes solicitado.
    inicio_cot = datetime(
        year,
        month,
        1,
        tzinfo=TZ_COT,
    )

    # Fin exclusivo. Diciembre requiere avanzar al año siguiente.
    fin_cot = (
        datetime(
            year + 1,
            1,
            1,
            tzinfo=TZ_COT,
        )
        if month == 12
        else datetime(
            year,
            month + 1,
            1,
            tzinfo=TZ_COT,
        )
    )

    # Se calcula el inicio del mes actual para rechazar meses incompletos.
    ahora_cot = datetime.now(TZ_COT)
    inicio_mes_actual = datetime(
        ahora_cot.year,
        ahora_cot.month,
        1,
        tzinfo=TZ_COT,
    )

    # Un mes es válido únicamente cuando su fin exclusivo no supera el inicio
    # del mes actual. Esto permite el último mes cerrado y rechaza el actual.
    if fin_cot > inicio_mes_actual:
        raise ValueError(
            "War Room solo permite meses calendario completamente finalizados."
        )

    return PeriodoMensual(
        year=year,
        month=month,
        inicio_cot=inicio_cot,
        fin_cot=fin_cot,
        inicio_utc=inicio_cot.astimezone(TZ_UTC),
        fin_utc=fin_cot.astimezone(TZ_UTC),
    )


def _fechas_cot_a_escanear(
    periodo: PeriodoMensual,
) -> tuple[date, ...]:
    """Enumera cada fecha COT incluida en el mes.

    ingest.py crea las carpetas Hive usando la fecha COT solicitada, aunque los
    timestamps dentro del archivo estén almacenados en UTC. Por esa razón no se
    debe descubrir particiones basándose en la fecha UTC.
    """

    cantidad = (
        periodo.fin_cot.date()
        - periodo.inicio_cot.date()
    ).days

    return tuple(
        periodo.inicio_cot.date()
        + timedelta(days=offset)
        for offset in range(cantidad)
    )


def localizar_parquet_m1(
    periodo: PeriodoMensual,
) -> tuple[Path, ...]:
    """Localiza Parquet M1 en las particiones Hive del mes.

    Las carpetas inexistentes no producen error inmediato; simplemente no
    aportan archivos. El resultado final puede estar vacío y será tratado por
    ``consultar_m1_mensual``.
    """

    archivos: list[Path] = []
    raiz = DATA_LAKE_DIR / "m1"

    for dia_cot in _fechas_cot_a_escanear(periodo):
        particion = (
            raiz
            / f"year={dia_cot:%Y}"
            / f"month={dia_cot:%m}"
            / f"day={dia_cot:%d}"
        )

        if particion.is_dir():
            archivos.extend(
                sorted(particion.glob("*.parquet"))
            )

    # dict conserva el orden de inserción y elimina rutas repetidas.
    return tuple(dict.fromkeys(archivos))


def conexion() -> duckdb.DuckDBPyConnection:
    """Abre DuckDB en memoria y aplica límites operativos del proyecto.

    Quien llama es responsable de cerrar la conexión, preferiblemente dentro de
    ``finally``.
    """

    con = duckdb.connect(":memory:")

    # Cuatro hilos controlan uso de CPU durante la consulta mensual.
    con.execute("PRAGMA threads=4")

    # El límite restringe el máximo permitido, no reserva 8 GB inmediatamente.
    con.execute("PRAGMA memory_limit='8GB'")

    # DuckDB puede optimizar sin conservar el orden físico de lectura. El SQL
    # final ordena explícitamente por timestamp.
    con.execute("PRAGMA preserve_insertion_order=false")

    return con


def consultar_m1_mensual(
    con: duckdb.DuckDBPyConnection,
    periodo: PeriodoMensual,
    archivos: tuple[Path, ...],
) -> pl.DataFrame:
    """Consulta M1 del mes y devuelve timestamps localizados en COT.

    La consulta selecciona columnas explícitas, filtra mediante parámetros UTC y
    descarta sábados y domingos después de convertir cada instante a COT.
    """

    if not archivos:
        # Un DataFrame vacío con esquema estable permite que cobertura y render
        # continúen sin errores de columnas ausentes.
        return pl.DataFrame(
            schema={
                "timestamp": pl.Datetime(
                    "us",
                    time_zone=TZ_COT_NAME,
                ),
                "open": pl.Float64,
                "high": pl.Float64,
                "low": pl.Float64,
                "close": pl.Float64,
                "volume": pl.Int64,
                "spread": pl.Int32,
                "real_volume": pl.Int64,
            }
        )

    # DuckDB recibe rutas absolutas para evitar dependencia del cwd.
    rutas = [
        str(path.resolve())
        for path in archivos
    ]

    # No se colocan comentarios Python dentro del SQL. Los parámetros ? evitan
    # concatenar valores y mantienen límites temporales tipados.
    consulta = """
        WITH base AS (
            SELECT
                timezone('America/Bogota', timestamp) AS timestamp_cot,
                open,
                high,
                low,
                close,
                volume,
                spread,
                real_volume
            FROM read_parquet(?, union_by_name=true)
            WHERE timestamp >= ?
              AND timestamp < ?
        )
        SELECT
            timestamp_cot AS timestamp,
            open,
            high,
            low,
            close,
            volume,
            spread,
            real_volume
        FROM base
        WHERE extract('isodow' FROM timestamp_cot) BETWEEN 1 AND 5
        ORDER BY timestamp_cot
    """

    return con.execute(
        consulta,
        [
            rutas,
            periodo.inicio_utc,
            periodo.fin_utc,
        ],
    ).pl()


def calcular_cobertura(
    barras_m1: pl.DataFrame,
    periodo: PeriodoMensual,
) -> CoberturaMensual:
    """Resume días observados, barras y límites temporales.

    Los días laborables son lunes a viernes. Festivos y cierres particulares del
    mercado todavía no se descuentan, por lo que el porcentaje es una cobertura
    de calendario, no una auditoría bursátil oficial.
    """

    dias_laborables = sum(
        1
        for offset in range(
            (
                periodo.fin_cot.date()
                - periodo.inicio_cot.date()
            ).days
        )
        if (
            periodo.inicio_cot.date()
            + timedelta(days=offset)
        ).weekday() < 5
    )

    if barras_m1.is_empty():
        return CoberturaMensual(
            dias_con_datos=0,
            dias_laborables_calendario=dias_laborables,
            barras=0,
            primer_timestamp=None,
            ultimo_timestamp=None,
        )

    # Polars calcula todos los agregados en una única selección.
    resumen = barras_m1.select(
        pl.col("timestamp")
        .dt.date()
        .n_unique()
        .alias("dias"),
        pl.len().alias("barras"),
        pl.col("timestamp").min().alias("primero"),
        pl.col("timestamp").max().alias("ultimo"),
    ).row(0, named=True)

    return CoberturaMensual(
        dias_con_datos=int(resumen["dias"]),
        dias_laborables_calendario=dias_laborables,
        barras=int(resumen["barras"]),
        primer_timestamp=resumen["primero"],
        ultimo_timestamp=resumen["ultimo"],
    )


def _selector_periodo(
    year: int,
    month: int,
) -> str:
    """Genera el formulario HTML para seleccionar año y mes."""

    opciones_mes = "".join(
        (
            f'<option value="{candidate}" '
            f'{"selected" if candidate == month else ""}>'
            f'{_MESES_ES[candidate - 1]}'
            f'</option>'
        )
        for candidate in range(1, 13)
    )

    return f"""
    <form method="get" action="/war-room/" class="selector" data-loading-form data-loading-text="Cargando…">
    <label>
        Año
        <input type="number" name="year" value="{year}" min="1970" max="9998" required>
    </label>
    <label>
        Mes
        <select name="month">{opciones_mes}</select>
    </label>
    <button type="submit" class="primary">Cargar mes</button>
    <span class="submit-hint hidden" data-loading-hint aria-live="polite"></span>
</form>
    """


def render_war_room(
    year: int,
    month: int,
    mensaje: str = "",
    periodo: PeriodoMensual | None = None,
    cobertura: CoberturaMensual | None = None,
    archivos: int = 0,
    duracion_ms: float | None = None,
    grafico: str = "",
    analitica_html: str = "",
) -> HTMLResponse:
    """Renderiza el estado mensual sin persistir resultados.

    La interfaz está deliberadamente contenida en esta fase. A medida que War
    Room crezca, conviene migrar HTML y CSS a plantillas y archivos estáticos.
    """

    # El mensaje se escapa para impedir que una excepción inyecte HTML.
    aviso = (
        f'<section class="error">'
        f'{html.escape(mensaje)}'
        f'</section>'
        if mensaje
        else ""
    )

    resumen = ""

    if periodo is not None and cobertura is not None:
        primero_legible = _formatear_fecha_legible(cobertura.primer_timestamp)
        ultimo_legible = _formatear_fecha_legible(cobertura.ultimo_timestamp)
        periodo_es = f"{_MESES_ES[periodo.month - 1]} {periodo.year}"
        primero = (
            cobertura.primer_timestamp.isoformat()
            if cobertura.primer_timestamp
            else "Sin datos"
        )
        ultimo = (
            cobertura.ultimo_timestamp.isoformat()
            if cobertura.ultimo_timestamp
            else "Sin datos"
        )

        # duracion_ms llega como float en ejecuciones exitosas.
        consulta_ms = 0.0 if duracion_ms is None else duracion_ms

        resumen = f"""
        <section class="grid">
    <article><span>Periodo</span><strong>{html.escape(periodo_es)}</strong></article>
    <article><span>Archivos (1 min)</span><strong>{archivos}</strong></article>
    <article><span>Velas de 1 min (M1)</span><strong>{cobertura.barras:,}</strong></article>
    <article><span>Días con datos</span><strong>{cobertura.dias_con_datos}/{cobertura.dias_laborables_calendario}</strong></article>
    <article><span>Cobertura calendario</span><strong>{cobertura.porcentaje:.1f}%</strong></article>
    <article><span>Tiempo de carga</span><strong>{consulta_ms:.1f} ms</strong></article>
</section>
<section class="details">
    <p><b>Rango analizado (Hora Colombia):</b> {html.escape(_formatear_fecha_legible(periodo.inicio_cot))} → {html.escape(_formatear_fecha_legible(periodo.fin_cot))}</p>
    <p><b>Primera vela:</b> {html.escape(primero_legible)} · <b>Última vela:</b> {html.escape(ultimo_legible)}</p>
    <details class="tech-details">
        <summary>Ver detalles técnicos</summary>
        <p><b>Inicio COT (ISO):</b> {periodo.inicio_cot.isoformat()}</p>
        <p><b>Fin COT exclusivo (ISO):</b> {periodo.fin_cot.isoformat()}</p>
        <p><b>Inicio UTC (ISO):</b> {periodo.inicio_utc.isoformat()}</p>
        <p><b>Fin UTC exclusivo (ISO):</b> {periodo.fin_utc.isoformat()}</p>
        <p><b>Primera barra (ISO):</b> {html.escape(primero)}</p>
        <p><b>Última barra (ISO):</b> {html.escape(ultimo)}</p>
    </details>
</section>
        """

    return HTMLResponse(
        f"""<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>War Room | Dentour Protocol MT5</title>
<link rel="icon" type="image/x-icon" href="/static/favicon.ico?v=2">
<script>(function(){{try{{var t=localStorage.getItem("dentour-theme")||"dark";document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}}})();</script>
<link rel="stylesheet" href="/static/theme.css">
<style>
.selector {{
    display: flex;
    gap: 10px;
    align-items: end;
    flex-wrap: wrap;
    background: var(--accent-soft);
    border: 1px solid var(--accent);
    padding: 16px;
    border-radius: var(--radius);
}}

.grid {{
    margin-top: 18px;
    background: var(--success-soft);
    border: 1px solid var(--success);
    border-radius: var(--radius);
    padding: 14px;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
}}

article {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 14px;
}}

article span {{ display: block; color: var(--text-muted); margin-bottom: 8px; }}
article strong {{ font-size: 1.25rem; color: var(--accent); }}

.details {{ margin-top: 14px; }}
.details p {{ margin: 7px 0; }}
.details table {{ margin-top: 12px; }}
</style>
</head>
<body>
<header class="topbar">
    <h2>War Room · Dentour Protocol MT5</h2>
    <div class="topbar-actions">
        <nav class="topnav" aria-label="Navegación principal">
            <a href="/">Inicio</a>
            <a href="/war-room/" aria-current="page">War Room</a>
            <a href="/news/">Novedades</a>
            <a href="/datalake/">Data Lake</a>
            <a href="/glossary/">Glosario</a>
        </nav>
        <button type="button" class="theme-toggle" data-theme-toggle></button>
    </div>
</header>
<main class="container">
{_selector_periodo(year, month)}
{aviso}
{resumen}
{grafico}
{analitica_html}
</main>
<script src="/static/theme.js" defer></script>
</body>
</html>"""
    )


@router.get(
    "/",
    response_class=HTMLResponse,
)
def war_room_home(
    year: int | None = Query(
        default=None,
        ge=1970,
        le=9998,
    ),
    month: int | None = Query(
        default=None,
        ge=1,
        le=12,
    ),
) -> HTMLResponse:
    """Carga cobertura M1 de un mes cerrado sin persistir resultados."""

    hoy_cot = datetime.now(TZ_COT).date()

    if year is None or month is None:
        # La primera visita selecciona automáticamente el último mes cerrado.
        primero_actual = date(
            hoy_cot.year,
            hoy_cot.month,
            1,
        )
        ultimo_cerrado = primero_actual - timedelta(days=1)
        year = ultimo_cerrado.year
        month = ultimo_cerrado.month

    try:
        # Valida el periodo antes de escanear archivos o abrir DuckDB.
        periodo = crear_periodo_mensual(year, month)

        inicio_medicion = perf_counter()
        archivos = localizar_parquet_m1(periodo)

        # La conexión se cierra incluso si DuckDB lanza una excepción.
        con = conexion()
        try:
            barras = consultar_m1_mensual(
                con,
                periodo,
                archivos,
            )
        finally:
            con.close()

        cobertura = calcular_cobertura(
            barras,
            periodo,
        )
        analisis = calcular_analisis_mensual(barras)
        grafico = construir_figura_mensual(analisis, periodo.etiqueta)
        analitica_html = tabla_analisis(analisis)
        duracion_ms = (
            perf_counter() - inicio_medicion
        ) * 1000.0

        logger.info(
            (
                "War Room mes=%04d-%02d archivos=%d "
                "barras=%d dias=%d duracion_ms=%.1f"
            ),
            year,
            month,
            len(archivos),
            cobertura.barras,
            cobertura.dias_con_datos,
            duracion_ms,
        )

        return render_war_room(
            year=year,
            month=month,
            periodo=periodo,
            cobertura=cobertura,
            archivos=len(archivos),
            duracion_ms=duracion_ms,
            grafico=grafico,
            analitica_html=analitica_html,
        )

    except ValueError as exc:
        # Los errores de validación se presentan sin traceback al usuario.
        return render_war_room(
            year,
            month,
            mensaje=str(exc),
        )

    except Exception as exc:
        # Los errores técnicos se registran con traceback completo en logs.
        logger.exception(
            "Fallo al cargar War Room para %04d-%02d",
            year,
            month,
        )
        return render_war_room(
            year,
            month,
            mensaje=f"Error técnico: {exc}",
        )
