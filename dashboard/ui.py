"""Gestaltung des Dashboards: Farben, CSS, Plotly-Vorlage und kleine Bausteine.

Farben und Stil entsprechen der LN2-Präsentation (dunkles Polar-Design).
Hier stehen keine Zahlen und keine Statistik, nur Darstellung.
"""

from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Grundfarben (wie Präsentation)
BG = "#050E17"
CARD = "#0C1F30"
CARD2 = "#10293F"
LINE = "#1B3A55"
TEXT = "#E6EEF5"
MUTED = "#8FA6BA"
CYAN = "#4FD1FF"
AMBER = "#F5B942"
CORAL = "#FF8A6B"
GREY = "#5B6B7A"

# Stationsfarben: überall gleich (Karten, Diagramme, Tabellen)
COLORS = {"BRW": "#5AA9E6", "SUM": "#5CC46A", "SPO": "#FF6B6B"}
NAMES = {"BRW": "Utqiaġvik (BRW)", "SUM": "Summit (SUM)", "SPO": "Südpol (SPO)"}
SHORT = {"BRW": "Utqiaġvik", "SUM": "Summit", "SPO": "Südpol"}

# Einordnung eines Trends -> Farbe und Kurztext für Abzeichen
VERDICT_STYLE = {
    "robust": (CYAN, "signifikant · robust"),
    "unsicher": (AMBER, "unsicher · Tests uneinig"),
    "explorativ": (AMBER, "kurze Reihe · explorativ"),
    "nicht": (GREY, "nicht nachweisbar"),
    "zu wenige": (GREY, "zu wenige Jahre"),
}


def num(x: float | int) -> str:
    """Schweizer Tausendertrennzeichen: 1'075'602."""
    return f"{x:,.0f}".replace(",", "'")


def rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    return f"rgba({int(h[0:2], 16)}, {int(h[2:4], 16)}, {int(h[4:6], 16)}, {alpha})"


CSS = f"""
<style>
  .block-container {{padding-top: 2.2rem; padding-bottom: 1.5rem; max-width: 1680px;}}
  [data-testid="stHeader"] {{background: transparent;}}
  h1, h2, h3 {{letter-spacing: -0.01em;}}
  [data-testid="stSidebar"] {{border-right: 1px solid {LINE}; width: 345px !important; min-width: 345px !important;}}
  [data-testid="stSidebar"] .block-container, [data-testid="stSidebarUserContent"] {{padding-top: 1.2rem;}}
  .brand {{font-size: 1.15rem; font-weight: 700; color: {TEXT}; line-height: 1.2;}}
  .brand small {{display:block; font-size: .78rem; font-weight: 400; color: {MUTED}; margin-top: .2rem;}}
  .side-label {{font-size: .72rem; letter-spacing: .14em; color: {CYAN}; font-weight: 700;
               text-transform: uppercase; margin: .9rem 0 .2rem 0;}}
  /* Navigation: Radio als Menü */
  .st-key-nav div[role="radiogroup"] {{gap: 0;}}
  .st-key-nav [data-testid="stRadioOption"] {{width: 100%; padding: .3rem .7rem; border-radius: 8px;
      margin: 0 0 .1rem 0; min-height: 0; border: 1px solid transparent; transition: background .15s;}}
  .st-key-nav [data-testid="stRadioOption"]:hover {{background: {CARD2};}}
  .st-key-nav [data-testid="stRadioOption"] > div > div:first-child {{display: none;}}
  .st-key-nav [data-testid="stRadioOption"] p {{font-size: .98rem;}}
  .st-key-nav [data-testid="stRadioOption"][data-selected="true"] {{background: {CARD2};
      border-color: {LINE}; box-shadow: inset 3px 0 0 {CYAN};}}
  .st-key-nav [data-testid="stRadioOption"][data-selected="true"] p {{color: {CYAN}; font-weight: 700;}}
  /* Seitenkopf */
  .kicker {{font-size: .78rem; letter-spacing: .22em; color: {CYAN}; font-weight: 700; text-transform: uppercase;}}
  .page-title {{font-size: 2.05rem; font-weight: 700; color: {TEXT}; margin: .15rem 0 .1rem 0; line-height: 1.2;}}
  .page-sub {{color: {MUTED}; font-size: 1rem; margin-bottom: .2rem;}}
  .chips {{display: flex; flex-wrap: wrap; gap: .4rem; justify-content: flex-end; margin-top: .4rem;}}
  .chip {{font-size: .78rem; padding: .22rem .6rem; border-radius: 999px; border: 1px solid {LINE};
          color: {MUTED}; background: {CARD}; white-space: nowrap;}}
  .chip.on {{border-color: {CYAN}; color: {CYAN};}}
  .chip.fix {{border-style: dashed;}}
  /* Karten */
  .kpi {{background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: .75rem 1rem; height: 100%;
          box-sizing: border-box; container-type: inline-size; min-width: 0;}}
  .kpi .lab {{font-size: .74rem; letter-spacing: .1em; text-transform: uppercase; color: {MUTED};}}
  /* Wert nie umbrechen; Schriftgrösse folgt der Kartenbreite (cqi = 1 % der Kartenbreite) */
  .kpi .val {{font-size: clamp(1.1rem, 10.5cqi, 1.9rem); font-weight: 700; color: {TEXT}; line-height: 1.25;
              margin-top: .15rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}}
  .kpi .sub {{font-size: .85rem; color: {MUTED}; margin-top: .1rem;}}
  /* Kartenraster: gleich hohe Karten, 4 nebeneinander oder 2 × 2, wenn der Platz nicht reicht */
  .kwrap {{container-type: inline-size; margin: .2rem 0 .4rem 0;}}
  .kgrid {{display: grid; gap: .75rem; grid-template-columns: repeat(var(--cols, 4), minmax(0, 1fr));
           align-items: stretch;}}
  @container (max-width: 800px) {{ .kgrid.k4 {{grid-template-columns: repeat(2, minmax(0, 1fr));}} }}
  @container (max-width: 430px) {{ .kgrid.k3 {{grid-template-columns: minmax(0, 1fr);}} }}
  @container (max-width: 720px) {{ .kgrid.p3 {{grid-template-columns: minmax(0, 1fr);}} }}
  @container (max-width: 720px) {{ .kgrid.s3 {{grid-template-columns: minmax(0, 1fr);}} }}
  /* Erkenntnis-Karten (Kernaussagen) */
  .igrid {{display: grid; gap: .75rem; grid-template-columns: repeat(4, minmax(0, 1fr));}}
  @container (max-width: 800px) {{ .igrid {{grid-template-columns: repeat(2, minmax(0, 1fr));}} }}
  .limit {{font-size: .88rem; color: {MUTED}; border-left: 3px solid {CORAL}; padding: .35rem .8rem;
           margin: .6rem 0 .4rem 0; background: {CARD}; border-radius: 0 8px 8px 0;}}
  .limit b {{color: {CORAL};}}
  /* niedrige Bildschirme (z. B. 1366 × 768 mit 125 % Zoom): Seitenleiste enger */
  @media (max-height: 700px) {{
    .brand small {{display: none;}}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{gap: .35rem;}}
    .st-key-nav [data-testid="stRadioOption"] {{padding: .08rem .7rem;}}
    [data-testid="stSidebar"] .side-label {{margin-top: .2rem;}}
    [data-testid="stSidebar"] .note {{font-size: .74rem;}}
  }}
  .ins {{background: {CARD}; border: 1px solid {LINE}; border-top: 3px solid var(--c, {CYAN}); border-radius: 12px;
         padding: .65rem .9rem; height: 100%; box-sizing: border-box; container-type: inline-size;}}
  .ins .t {{font-size: .74rem; letter-spacing: .1em; text-transform: uppercase; color: var(--c, {CYAN});
            font-weight: 700;}}
  .ins .v {{font-size: clamp(1.1rem, 9cqi, 1.5rem); font-weight: 700; color: {TEXT}; white-space: nowrap;
            line-height: 1.25;
            margin: .1rem 0 .15rem 0;}}
  .ins .v span {{font-size: .8rem; font-weight: 400; color: {MUTED};}}
  .ins p {{font-size: .86rem; color: {MUTED}; line-height: 1.4; margin: 0;}}
  /* Diagrammtitel als HTML: bricht um statt abgeschnitten zu werden */
  .chart-title {{font-size: .98rem; font-weight: 700; color: {TEXT}; margin: .1rem 0 -.2rem 0; line-height: 1.3;}}
  .page-head.center {{text-align: center;}}
  .fbar.center {{justify-content: center;}}
  .stn {{background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: .8rem 1.05rem;
         border-top: 4px solid var(--c); height: 100%; box-sizing: border-box; container-type: inline-size;
         min-width: 0;}}
  .stn .name {{font-weight: 700; color: var(--c); font-size: 1.02rem;}}
  .stn .where {{font-size: .82rem; color: {MUTED};}}
  .stn .trend {{font-size: clamp(1.5rem, 8cqi, 2.1rem); font-weight: 700; color: {TEXT}; line-height: 1.15;
                margin-top: .3rem;}}
  .stn .trend span {{font-size: .95rem; font-weight: 400; color: {MUTED};}}
  .stn .ci {{font-size: .9rem; color: {TEXT};}}
  .stn .meta {{font-size: .82rem; color: {MUTED}; margin-top: .25rem;}}
  .badge {{display: inline-block; font-size: .76rem; font-weight: 700; padding: .16rem .55rem; border-radius: 999px;
           border: 1px solid var(--b); color: var(--b); margin-top: .45rem;}}
  .panel {{background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: .9rem 1.1rem; height: 100%;}}
  .panel h4 {{font-size: .78rem; letter-spacing: .16em; text-transform: uppercase; color: var(--h, {CYAN});
              margin: 0 0 .45rem 0; padding: 0;}}
  .panel ul {{margin: 0; padding-left: 1.05rem;}}
  .panel li {{margin-bottom: .38rem; font-size: .93rem; line-height: 1.4;}}
  .panel p {{font-size: .93rem; line-height: 1.45; margin: 0 0 .4rem 0;}}
  .note {{font-size: .82rem; color: {MUTED};}}
  .sec {{font-size: 1.12rem; font-weight: 700; color: {TEXT}; margin: 1.1rem 0 .1rem 0;}}
  .sec small {{font-weight: 400; color: {MUTED}; font-size: .85rem; margin-left: .4rem;}}
  [data-testid="stExpander"] details {{border-color: {LINE}; background: {CARD};}}
  [data-testid="stMetric"] {{background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: .6rem .9rem;}}
  /* Seitenleiste kompakt: alles ohne Scrollen ab 1366 x 768 */
  [data-testid="stSidebarHeader"] {{height: 2rem; min-height: 0; padding: .4rem 1rem 0 1rem;}}
  [data-testid="stSidebarUserContent"] {{padding-top: 0 !important; padding-bottom: .6rem;}}
  [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{gap: .5rem;}}
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{margin-bottom: 0 !important;}}
  [data-testid="stSidebar"] .side-label {{margin: .5rem 0 0 0;}}
  [data-testid="stSidebar"] [data-testid="stAlert"] > div {{padding: .45rem .7rem;}}
  [data-testid="stSidebar"] [data-testid="stAlert"] p {{font-size: .84rem;}}
  .st-key-nav [data-testid="stRadioOption"] {{padding: .2rem .7rem;}}
  /* Bedienelement mit Status, ob es auf dieser Seite wirkt */
  .st-key-thr_page button, .st-key-thr button {{padding-left: .3rem; padding-right: .3rem; min-width: 0;}}
  .ctl {{display: flex; justify-content: space-between; align-items: center; gap: .5rem; margin-top: .25rem;}}
  .ctl .lab {{font-size: .9rem; color: {TEXT};}}
  .ctl .lab.off {{color: {MUTED};}}
  .st {{font-size: .7rem; font-weight: 700; padding: .08rem .5rem; border-radius: 999px; white-space: nowrap;
        border: 1px solid {LINE}; color: {MUTED};}}
  .st.on {{border-color: {CYAN}; color: {CYAN};}}
  .st.part {{border-color: {AMBER}; color: {AMBER};}}
  .st.fix {{border-style: dashed;}}
  /* Leiste «Aktive Filter» über den Inhalten */
  .fbar {{display: flex; flex-wrap: wrap; align-items: center; gap: .45rem .5rem; background: {CARD};
          border: 1px solid {LINE}; border-left: 4px solid {CYAN}; border-radius: 10px; padding: .5rem .8rem;
          margin: .5rem 0 .9rem 0;}}
  .fbar .grp {{font-size: .7rem; letter-spacing: .14em; text-transform: uppercase; color: {MUTED}; font-weight: 700;
               margin-right: .1rem;}}
  .fbar .sep {{width: 1px; align-self: stretch; background: {LINE}; margin: 0 .35rem;}}
  .fchip {{font-size: .86rem; padding: .2rem .65rem; border-radius: 999px; border: 1px solid {LINE};
           color: {TEXT}; background: {CARD2}; white-space: nowrap;}}
  .fchip b {{color: {MUTED}; font-weight: 400; margin-right: .3rem;}}
  .fchip.on {{border-color: {CYAN};}}
  .fchip.warn {{border-color: {AMBER}; color: {AMBER};}}
  .fchip.warn b {{color: {AMBER};}}
  .fchip.fix {{border-style: dashed; color: {MUTED}; background: transparent;}}
  /* kleine Etiketten an Abschnitten: welche Filter wirken auf diese Grafik */
  .tags {{display: inline-flex; flex-wrap: wrap; gap: .3rem; margin-left: .6rem; vertical-align: middle;}}
  .tag {{font-size: .72rem; font-weight: 600; padding: .05rem .5rem; border-radius: 999px; border: 1px solid {LINE};
         color: {MUTED}; white-space: nowrap;}}
  .tag.on {{border-color: {CYAN}; color: {CYAN};}}
  .tag.warn {{border-color: {AMBER}; color: {AMBER};}}
  .tag.fix {{border-style: dashed;}}
  .kpi.dyn, .kpi.fixd {{position: relative; padding-bottom: 1.9rem;}}
  .kpi .tagline {{position: absolute; right: .8rem; bottom: .6rem;}}
  .kpi.dyn {{border-left: 4px solid {CYAN};}}
  .kpi.fixd {{border-left: 4px solid {GREY};}}
  /* Vergleich Auswahl gegen Referenz */
  .cmp {{width: 100%; border-collapse: collapse; font-size: .9rem; background: {CARD}; border: 1px solid {LINE};
         border-radius: 10px; overflow: hidden;}}
  .cmp th {{font-size: .7rem; letter-spacing: .1em; text-transform: uppercase; color: {MUTED}; font-weight: 700;
            text-align: right; padding: .4rem .7rem; border-bottom: 1px solid {LINE}; white-space: nowrap;}}
  .cmp th:first-child, .cmp td:first-child {{text-align: left;}}
  .cmp td {{padding: .36rem .7rem; text-align: right; color: {TEXT}; border-bottom: 1px solid {LINE};
            font-variant-numeric: tabular-nums;}}
  .cmp tr:last-child td {{border-bottom: 0;}}
  .cmp td.ref {{color: {MUTED};}}
  .cmp td.d {{font-weight: 700;}}
  .cmp .badge {{margin-top: 0; font-size: .7rem; white-space: nowrap;}}
  .panel h4 .tag {{text-transform: none; letter-spacing: 0; font-size: .7rem;}}
  .cmp-note {{font-size: .82rem; color: {MUTED}; margin-top: .3rem;}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


# --------------------------------------------------------------------------
# Bausteine
# --------------------------------------------------------------------------

def header(kicker: str, title: str, sub: str, center: bool = False) -> None:
    st.markdown(f'<div class="page-head{" center" if center else ""}"><div class="kicker">{esc(kicker)}</div>'
                f'<div class="page-title">{esc(title)}</div><div class="page-sub">{esc(sub)}</div></div>',
                unsafe_allow_html=True)


def filter_bar(active: list[tuple[str, str, str]], fixed: list[tuple[str, str]], note: str = "",
               center: bool = False) -> None:
    """Leiste über den Inhalten: welche Filter wirken auf dieser Seite und mit welchem Wert.

    active: (Name, Wert, Art) mit Art «on» oder «warn» (z. B. explorative Schwelle).
    fixed: (Name, Wert) für Einstellungen, die auf dieser Seite fest vorgegeben sind.
    """
    parts = []
    if active:
        parts.append('<span class="grp">Aktive Filter</span>')
        parts += [f'<span class="fchip {kind}"><b>{esc(n)}</b>{esc(v)}</span>' for n, v, kind in active]
    if fixed:
        if active:
            parts.append('<span class="sep"></span>')
        parts.append('<span class="grp">Fest auf dieser Seite</span>')
        parts += [f'<span class="fchip fix"><b>{esc(n)}</b>{esc(v)}</span>' for n, v in fixed]
    if note:
        parts.append(f'<span class="note"{"" if center else " style=\"margin-left:auto\""}>{esc(note)}</span>')
    st.markdown(f'<div class="fbar{" center" if center else ""}">{"".join(parts)}</div>', unsafe_allow_html=True)


def tags_html(tags: list[tuple[str, str]]) -> str:
    """Kleine Etiketten (Text, Art) mit Art «on», «warn» oder «fix»."""
    if not tags:
        return ""
    return '<span class="tags">' + "".join(f'<span class="tag {k}">{esc(t)}</span>' for t, k in tags) + "</span>"


def section(title: str, note: str = "", tags: list[tuple[str, str]] | None = None) -> None:
    small = f"<small>{esc(note)}</small>" if note else ""
    st.markdown(f'<div class="sec">{esc(title)}{tags_html(tags or [])}{small}</div>', unsafe_allow_html=True)


def kpi(label: str, value: str, sub: str = "", kind: str | None = None) -> str:
    """KPI-Karte. kind: «dyn» = folgt der Auswahl, «fixd» = fester Wert (Datenbestand oder Referenz)."""
    tag = {"dyn": '<span class="tag on tagline">Auswahl</span>',
           "fixd": '<span class="tag fix tagline">fest</span>'}.get(kind or "", "")
    return (f'<div class="kpi {kind or ""}">{tag}<div class="lab">{esc(label)}</div><div class="val">{esc(value)}</div>'
            f'<div class="sub">{esc(sub)}</div></div>')


def grid(cards: list[str], kind: str = "k4") -> None:
    """Karten in einem Raster mit gleich hohen Zeilen. kind: «k4» (4 oder 2 × 2), «k3» (3 oder 1), «s3» (Stationen), «p3» (Textpanels, 1 Spalte unter 720 px)."""
    st.markdown(f'<div class="kwrap"><div class="kgrid {kind}" style="--cols:{len(cards)}">{"".join(cards)}</div></div>',
                unsafe_allow_html=True)


def insight(title: str, value: str, unit: str, text: str, color: str = CYAN) -> str:
    """Kompakte Erkenntnis-Karte: Titel, Kennzahl, ein Satz."""
    return (f'<div class="ins" style="--c:{color}"><div class="t">{esc(title)}</div>'
            f'<div class="v">{esc(value)} <span>{esc(unit)}</span></div><p>{text}</p></div>')


def badge(category: str) -> str:
    color, text = VERDICT_STYLE.get(category, (GREY, category))
    return f'<span class="badge" style="--b:{color}">{esc(text)}</span>'


def station_card(site: str, where: str, res: dict | None, period: str, category: str, extra: str = "") -> str:
    c = COLORS[site]
    if res is None:
        body = '<div class="trend">–</div><div class="meta">weniger als 5 vollständige Jahre</div>'
    else:
        body = (f'<div class="trend">{res["slope"]:+.2f} <span>°C pro Jahrzehnt</span></div>'
                f'<div class="ci">95 %-KI {res["ci_low"]:+.2f} bis {res["ci_high"]:+.2f}</div>'
                f'<div class="meta">{res["n"]} vollständige Jahre · {esc(period)} · '
                f'p {fmt_p(res["p"])} (OLS) · {fmt_p(res["mk_p"])} (MK)</div>')
    return (f'<div class="stn" style="--c:{c}"><div class="name">{esc(NAMES[site])}</div>'
            f'<div class="where">{esc(where)}</div>{body}{badge(category)}{extra}</div>')


def panel(title: str, inner_html: str, color: str = CYAN, tags: list[tuple[str, str]] | None = None) -> str:
    return f'<div class="panel" style="--h:{color}"><h4>{esc(title)}{tags_html(tags or [])}</h4>{inner_html}</div>'


def fmt_p(p) -> str:
    if p is None or pd.isna(p):
        return "–"
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def p_text(p) -> str:
    f = fmt_p(p)
    return f"p {f}" if f.startswith("<") else f"p = {f}"


def fmt_trend(x) -> str:
    return "–" if x is None or pd.isna(x) else f"{x:+.2f}"


# --------------------------------------------------------------------------
# Plotly
# --------------------------------------------------------------------------

PLOT_CONFIG = {"displaylogo": False, "displayModeBar": False, "responsive": True}
PLOT_CONFIG_TOOLS = {"displaylogo": False, "displayModeBar": "hover", "responsive": True,
                     "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
                     "toImageButtonOptions": {"format": "png", "scale": 2}}


def style(fig: go.Figure, height: int = 360, title: str | None = None, legend: bool = True) -> go.Figure:
    """Einheitliches dunkles Layout für alle Diagramme.

    Der Titel wird nicht in Plotly gesetzt (dort wird er bei schmalen Spalten abgeschnitten), sondern
    in fig.layout.meta abgelegt und von show() als umbrechender HTML-Titel über dem Diagramm gezeigt.
    """
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Source Sans Pro, Segoe UI, Arial, sans-serif", size=14, color=TEXT),
        margin=dict(l=10, r=10, t=40 if legend else 12, b=10),
        title=None, meta={"chart_title": title} if title else None,
        showlegend=legend,
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, bgcolor="rgba(0,0,0,0)",
                    font=dict(size=13, color=TEXT)) if legend else None,
        hoverlabel=dict(bgcolor=CARD2, bordercolor=LINE, font=dict(color=TEXT, size=13)),
    )
    fig.update_xaxes(gridcolor=LINE, zerolinecolor=LINE, linecolor=LINE, tickfont=dict(color=MUTED, size=12),
                     title_font=dict(color=MUTED, size=13), automargin=True)
    fig.update_yaxes(gridcolor=LINE, zerolinecolor=LINE, linecolor=LINE, tickfont=dict(color=MUTED, size=12),
                     title_font=dict(color=MUTED, size=13), automargin=True)
    return fig


def show(fig: go.Figure, key: str | None = None, tools: bool = False) -> None:
    """Diagramm zeigen. Werkzeugleiste nur, wo Zoomen hilft (tools=True); Tooltips gibt es immer."""
    meta = fig.layout.meta if isinstance(fig.layout.meta, dict) else {}
    if meta.get("chart_title"):
        st.markdown(f'<div class="chart-title">{esc(meta["chart_title"])}</div>', unsafe_allow_html=True)
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG_TOOLS if tools else PLOT_CONFIG, key=key)
