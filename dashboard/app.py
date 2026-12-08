"""Dashboard (Serving, LN2, Option A «Analytik»): Temperaturtrends an drei Polarstationen der NOAA.

Start lokal:   uv run streamlit run dashboard/app.py
Start Docker:  docker build -t polar-dashboard . && docker run --rm -p 8501:8501 polar-dashboard

Zielgruppe: klimainteressierte Nicht-Fachleute mit Grundkenntnissen in
Statistik (Studierende, Datenanalystinnen und -analysten, Forschende anderer
Disziplinen). Sie sollen Trends zweier Stationen fair vergleichen können und
dabei sehen, wie lang die Reihen sind, wo Daten fehlen und wie unsicher die
Schätzungen sind (Feedback Kolloquium 1, Frage 1).

Alle Zahlen werden zur Laufzeit aus den dbt-Marts in polar.duckdb berechnet
(analysis.data, analysis.trends über dashboard/compute.py). Nichts ist von
Hand eingetragen. Das Dashboard braucht zur Laufzeit kein Internet.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # Repo-Root für `analysis` und `dashboard`
from dashboard import compute, ui  # noqa: E402
from dashboard.compute import REF, SITES, THRESHOLDS  # noqa: E402
from dashboard.ui import COLORS, NAMES, SHORT  # noqa: E402

st.set_page_config(page_title="Polar-Temperaturtrends · Gruppe 6", page_icon="❄️", layout="wide",
                   initial_sidebar_state="expanded")
ui.inject_css()

try:
    D = compute.load()
except FileNotFoundError as exc:
    st.error(f"Datenbank nicht gefunden: {exc}")
    st.stop()

PAGES = {
    "uebersicht": ":material/dashboard: Übersicht",
    "stationen": ":material/sensors: Stationen und Datenlage",
    "trends": ":material/show_chart: Temperaturtrends",
    "sensitivitaet": ":material/tune: Sensitivität",
    "interpretation": ":material/fact_check: Interpretation",
}
CHART_H = 380  # gleiche Höhe für nebeneinanderliegende Diagramme
PERIODS = {"voll": "Voller Zeitraum", "gemeinsam": "Gemeinsame Jahre", "eigen": "Eigener Zeitraum"}
PERIODS_SHORT = {"voll": "Voll", "gemeinsam": "Gemeinsam", "eigen": "Eigen"}
_years = D["sens"][D["sens"].is_complete].year
YEAR_MIN, YEAR_MAX = int(_years.min()), int(_years.max())

# Referenzeinstellungen (LN1): 80 %, alle Stationen, voller Zeitraum
DEFAULTS = {"thr": REF, "sites": list(SITES), "period": "voll", "yr": (YEAR_MIN, YEAR_MAX),
            "anom": True, "a": "BRW", "b": "SPO"}
st.session_state.setdefault("nav", "uebersicht")
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)

# Welche Einstellung wirkt auf welcher Seite?
#   on   = wirkt auf die Seite
#   part = wirkt nur auf einen Teil (Hinweis im Text)
#   fix  = auf dieser Seite fest vorgegeben, das Bedienelement ist gesperrt
SCOPE: dict[str, dict[str, tuple[str, str]]] = {
    "uebersicht": {"thr": ("on", ""), "sites": ("fix", "alle drei"), "period": ("fix", "voll")},
    "stationen": {"thr": ("on", ""), "sites": ("on", ""), "period": ("fix", "ganze Reihe")},
    "trends": {"thr": ("on", ""), "sites": ("on", ""), "period": ("on", "")},
    "sensitivitaet": {"thr": ("part", "Startjahr-Kurve"), "sites": ("on", ""), "period": ("fix", "voll")},
    "interpretation": {"thr": ("fix", "80 %"), "sites": ("fix", "alle drei"), "period": ("fix", "voll")},
}


def reset_settings() -> None:
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


def pct(x: float) -> str:
    return f"{x * 100:.0f} %"


def thr_label(x: float) -> str:
    return f"{x * 100:.0f}" + ("★" if x == REF else "")


def control_label(name: str, control: str, help_text: str = "") -> bool:
    """Beschriftung eines Bedienelements mit Status für die aktuelle Seite. Gibt True zurück, wenn es gesperrt ist."""
    kind, note = SCOPE[st.session_state.nav][control]
    status = {"on": "wirkt hier", "part": "teilweise", "fix": f"hier fest: {note}"}[kind]
    if kind == "part":
        help_text = f"Wirkt auf dieser Seite nur auf: {note}. " + help_text
    if control == "thr" and kind != "fix" and (st.session_state.thr or REF) != REF:
        # Abweichung von der Referenz: Hinweis direkt am Bedienelement statt eigener Warnbox (spart Platz)
        kind, status = "part", status + " · explorativ"
        help_text = f"Explorativ: Die bestätigenden Tests aus LN1 gelten nur für {pct(REF)}. " + help_text
    title = ui.esc(help_text).replace('"', "&quot;")
    st.markdown(f'<div class="ctl" title="{title}"><span class="lab{" off" if kind == "fix" else ""}">{ui.esc(name)}'
                f'</span><span class="st {kind}">{ui.esc(status)}</span></div>', unsafe_allow_html=True)
    return kind == "fix"


# --------------------------------------------------------------------------
# Seitenleiste: Navigation und Einstellungen
# --------------------------------------------------------------------------

with st.sidebar:
    st.markdown('<div class="brand">❄ Polar-Temperaturtrends<small>ZHAW Data Engineering HS26 · Gruppe 6</small></div>',
                unsafe_allow_html=True)
    st.markdown('<div class="side-label">Navigation</div>', unsafe_allow_html=True)
    st.radio("Navigation", list(PAGES), key="nav", format_func=PAGES.get, label_visibility="collapsed")

    st.markdown('<div class="side-label">Einstellungen</div>', unsafe_allow_html=True)
    off = control_label("Mindestabdeckung (%)", "thr",
                        "Ein Monat zählt nur, wenn mindestens dieser Anteil der Stunden einen gültigen Wert hat. "
                        "Ein Jahr zählt nur mit 12 gültigen Monaten. ★ = Referenz aus LN1 (bestätigende Tests).")
    st.segmented_control("Mindestabdeckung pro Monat (%)", THRESHOLDS, key="thr", width="stretch", required=True,
                         format_func=thr_label, disabled=off, label_visibility="collapsed")
    off = control_label("Stationen", "sites", "Welche Stationen in Karten, Grafiken und Tabellen erscheinen.")
    st.pills("Stationen", SITES, key="sites", selection_mode="multi", format_func=SHORT.get, disabled=off,
             label_visibility="collapsed")
    off = control_label("Zeitraum", "period",
                        "Voll = alle vollständigen Jahre je Station. Gemeinsam = nur Jahre, die bei allen gewählten "
                        "Stationen vollständig sind. Eigen = Jahre frei wählen.")
    st.segmented_control("Zeitraum", list(PERIODS), key="period", format_func=PERIODS_SHORT.get, width="stretch",
                         required=True, disabled=off, label_visibility="collapsed")
    if st.session_state.period == "eigen":
        st.slider("Jahre", YEAR_MIN, YEAR_MAX, key="yr", disabled=off, label_visibility="collapsed")
    st.button("Referenz wiederherstellen", on_click=reset_settings, icon=":material/restart_alt:",
              width="stretch", help="80 %, alle drei Stationen, voller Zeitraum")

# Aktuelle Auswahl (Fallback auf die Referenz, falls ein Wert fehlt)
thr: float = st.session_state.thr or REF
sites: list[str] = [s for s in SITES if s in (st.session_state.sites or [])]
period: str = st.session_state.period or "voll"
yr: tuple[int, int] | None = tuple(st.session_state.yr) if period == "eigen" else None

with st.sidebar:
    st.markdown('<div class="note">Daten: NOAA Global Monitoring Laboratory, Stand 23.10.2026, eingefroren. '
                'Auswertung der Gruppe, nicht von NOAA geprüft.</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------
# Hilfsfunktionen für Seiten
# --------------------------------------------------------------------------

def where(site: str) -> str:
    r = D["stations"].set_index("site_code").loc[site]
    return f"{r.region} · {r.setting} · {ui.num(r.elevation_m)} m ü. M."


def period_label() -> str:
    if period == "eigen" and yr:
        return f"{yr[0]}–{yr[1]}"
    return PERIODS[period]


def extra_note(res: dict | None) -> str:
    """Hinweis, wenn ein p-Wert unter 0.05 liegt, die Reihe aber zu kurz für eine Bestätigung ist."""
    if res and compute.category(res) == "explorativ" and (res["p"] < 0.05 or res["mk_p"] < 0.05):
        return (f'<div class="meta" style="color:{ui.AMBER}">p &lt; 0.05, aber unter '
                f'{compute.MIN_YEARS_CONFIRM} Jahren: nicht bestätigend</div>')
    return ""


def station_cards(res: dict[str, dict | None]) -> None:
    """Stationskarten in einem Raster: alle gleich hoch, bei wenig Platz untereinander."""
    cards = []
    for site, r in res.items():
        per = f"{r['start']}–{r['end']}" if r else ""
        cards.append(ui.station_card(site, where(site), r, per, compute.category(r), extra_note(r)))
    ui.grid(cards, "s3")


def geo_figure(height: int = 300, label_size: int = 13) -> go.Figure:
    """Lage als zwei Polardiagramme (Blick von oben auf Nord- und Südpol).

    Bewusst ohne Weltkarte: Plotly lädt Kartendaten aus dem Internet, das
    Dashboard soll aber auch ohne Netz (z. B. im Docker-Container) laufen.
    Radius = Abstand zum jeweiligen Pol in Breitengraden, Winkel = Länge.
    Feste Bereiche für beide Kreise, Titel als Anmerkung darüber: nichts überlappt.
    """
    stn = D["stations"]
    fig = go.Figure()
    for i, hemi in enumerate(["Nord", "Süd"], start=1):
        sub = "polar" if i == 1 else "polar2"
        fig.add_trace(go.Scatterpolar(r=[90 - 66.56] * 361, theta=list(range(361)), mode="lines", subplot=sub,
                                      line=dict(color=ui.MUTED, dash="dot", width=1), name="Polarkreis",
                                      hovertemplate="Polarkreis 66.56°<extra></extra>"))
        for _, r in stn[stn.hemisphere == hemi].iterrows():
            fig.add_trace(go.Scatterpolar(
                r=[90 - abs(r.latitude_deg)], theta=[r.longitude_deg], mode="markers+text", subplot=sub,
                cliponaxis=False,
                marker=dict(size=16, color=COLORS[r.site_code], line=dict(width=2, color=ui.BG)),
                text=[f"<b>{SHORT[r.site_code]}</b><br>{ui.num(r.elevation_m)} m"],
                textposition="bottom center" if r.site_code == "SUM" else "top center",
                textfont=dict(color=COLORS[r.site_code], size=label_size), name=NAMES[r.site_code],
                hovertemplate=f"<b>{NAMES[r.site_code]}</b><br>{r.setting}<br>{r.latitude_deg:.2f}°, "
                              f"{r.longitude_deg:.2f}°<br>{ui.num(r.elevation_m)} m ü. M.<extra></extra>"))
    polar = dict(bgcolor=ui.CARD,
                 radialaxis=dict(range=[0, 30], tickvals=[10, 20, 30], showticklabels=False, gridcolor=ui.LINE,
                                 linecolor=ui.LINE),
                 angularaxis=dict(rotation=-90, tickvals=[0, 90, 180, 270], showticklabels=False,
                                  gridcolor=ui.LINE, linecolor=ui.LINE))
    fig.update_layout(
        polar={**polar, "domain": dict(x=[0.02, 0.47], y=[0.04, 0.86]),
               "angularaxis": {**polar["angularaxis"], "direction": "counterclockwise"}},
        polar2={**polar, "domain": dict(x=[0.53, 0.98], y=[0.04, 0.86]),
                "angularaxis": {**polar["angularaxis"], "direction": "clockwise"}},
        annotations=[dict(text=t, x=x, y=0.99, xref="paper", yref="paper", xanchor="center", yanchor="top",
                          showarrow=False, font=dict(size=14, color=ui.TEXT))
                     for t, x in [("Nordpolargebiet", 0.245), ("Südpolargebiet", 0.755)]])
    ui.style(fig, height, legend=False)
    fig.update_layout(margin=dict(l=8, r=8, t=8, b=8))
    return fig


def forest(rows: list[dict], height: int = 300, title: str | None = None, x_title: str = "°C pro Jahrzehnt") -> go.Figure:
    """Punkt mit 95 %-KI je Zeile. rows: label, value, lo, hi, color, filled, hover."""
    fig = go.Figure()
    for i, r in enumerate(rows):
        y = len(rows) - 1 - i
        fig.add_trace(go.Scatter(
            x=[r["value"]], y=[y], mode="markers",
            marker=dict(size=15, color=r["color"] if r.get("filled", True) else ui.BG, symbol=r.get("symbol", "circle"),
                        line=dict(width=2.5, color=r["color"])),
            error_x=dict(type="data", symmetric=False, array=[r["hi"] - r["value"]],
                         arrayminus=[r["value"] - r["lo"]], color=r["color"], thickness=2.5, width=7),
            name=r["label"], hovertemplate=r.get("hover", "") + "<extra></extra>"))
    fig.add_vline(x=0, line_color=ui.MUTED, line_width=1.2)
    fig.update_yaxes(tickvals=list(range(len(rows))), ticktext=[r["label"] for r in reversed(rows)],
                     range=[-0.6, len(rows) - 0.4], showgrid=False, tickfont=dict(size=13, color=ui.TEXT))
    fig.update_xaxes(title_text=x_title)
    return ui.style(fig, height, title, legend=False)


def hover_trend(name: str, r: dict) -> str:
    return (f"<b>{name}</b><br>{r['slope']:+.2f} °C/Jz (KI {r['ci_low']:+.2f} bis {r['ci_high']:+.2f})"
            f"<br>{r['n']} Jahre, {r['start']}–{r['end']}<br>p {ui.fmt_p(r['p'])} (OLS), "
            f"{ui.fmt_p(r['mk_p'])} (Mann-Kendall)<br>{compute.VERDICT_TEXT[compute.category(r)]}")


def csv_button(df: pd.DataFrame, name: str, label: str = "Als CSV herunterladen") -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), file_name=name, mime="text/csv",
                       icon=":material/download:")


def need_sites() -> bool:
    if not sites:
        st.warning("Keine Station gewählt. Bitte in der Seitenleiste mindestens eine Station auswählen.",
                   icon=":material/info:")
        return False
    return True


def thr_chip() -> tuple[str, str, str]:
    if thr == REF:
        return ("Schwelle", f"{pct(thr)} · Referenz, bestätigend", "on")
    return ("Schwelle", f"{pct(thr)} · explorativ", "warn")


def sites_chip() -> tuple[str, str, str]:
    return ("Stationen", ", ".join(SHORT[s] for s in sites) or "keine", "on" if sites else "warn")


def period_chip() -> tuple[str, str, str]:
    return ("Zeitraum", period_label() if period != "eigen" else f"eigener, {period_label()}", "on")


def thr_tag() -> tuple[str, str]:
    return (f"Schwelle {pct(thr)}", "on" if thr == REF else "warn")


def _thr_from_page() -> None:
    if st.session_state.get("thr_page") is not None:
        st.session_state.thr = st.session_state.thr_page


def thr_control() -> None:
    """Schwelle direkt über den Ergebnissen wählen; mit der Seitenleiste verbunden (gleicher Wert)."""
    st.session_state.thr_page = thr
    st.segmented_control("Schwelle hier ändern", THRESHOLDS, key="thr_page", format_func=thr_label,
                         required=True, width="stretch", on_change=_thr_from_page,
                         help="Gleiche Einstellung wie in der Seitenleiste. ★ = Referenz aus LN1.")
    if thr == REF:
        st.markdown('<div class="cmp-note">★ = Referenz aus LN1, aktuell gewählt.</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="cmp-note" style="color:{ui.AMBER}">Explorativ: bestätigend getestet wurde '
                    f'nur bei {pct(REF)}. Abweichungen zeigen, wie stark das Ergebnis von der Schwelle '
                    f'abhängt.</div>', unsafe_allow_html=True)


def threshold_block(sel: list[str], mode: str = "voll", year_range: tuple[int, int] | None = None) -> None:
    """Schwelle wählen und für die gewählten Stationen mit der Referenz 80 % vergleichen
    (Trend, Anzahl Jahre und Einordnung bei der aktuellen Schwelle und bei 80 %)."""
    c1, c2 = st.columns([1.1, 2.5], vertical_alignment="top")
    with c1:
        thr_control()
    with c2:
        if thr == REF:
            st.markdown(ui.panel("Vergleich mit der Referenz", (
                f"<p>Die Auswahl entspricht der Referenz {pct(REF)} (bestätigende Tests aus LN1); die Werte stehen "
                "in den Karten unten.</p><p>Eine andere Schwelle wählen: Hier erscheinen dann Trend, Anzahl Jahre "
                f"und Einordnung bei der gewählten Schwelle neben den Werten bei {pct(REF)}.</p>")),
                unsafe_allow_html=True)
            return
        cur = compute.site_trends(thr, tuple(sel), mode, year_range)
        ref = compute.site_trends(REF, tuple(sel), mode, year_range)
        st.markdown(compare_table(sel, cur, ref, mode, year_range), unsafe_allow_html=True)


def compare_table(sel: list[str], cur: dict, ref: dict, mode: str, year_range: tuple[int, int] | None) -> str:
    same = thr == REF
    head = (f"<tr><th>Station</th><th>{ui.esc(pct(thr))}</th>"
            + ("" if same else f"<th>Ref. {ui.esc(pct(REF))}</th><th>Differenz</th>")
            + "<th>Jahre</th><th>Einordnung</th></tr>")
    body = []
    for s in sel:
        c, r = cur.get(s), ref.get(s)
        n_c = c["n"] if c else len(compute.select_years(thr, [s], mode, year_range))
        n_r = r["n"] if r else len(compute.select_years(REF, [s], mode, year_range))
        if same:
            cells = f"<td>{ui.fmt_trend(c['slope'] if c else None)}</td>"
            years = f"<td>{n_c}</td>"
            verdict = f"<td>{ui.badge(compute.category(c))}</td>"
        else:
            d = c["slope"] - r["slope"] if c and r else None
            cells = (f"<td>{ui.fmt_trend(c['slope'] if c else None)}</td>"
                     f"<td class='ref'>{ui.fmt_trend(r['slope'] if r else None)}</td>"
                     f"<td class='d'>{ui.fmt_trend(d)}</td>")
            years = f"<td>{n_c} <span style='color:{ui.MUTED}'>({n_r})</span></td>"
            cat_c, cat_r = compute.category(c), compute.category(r)
            verdict = (f"<td>{ui.badge(cat_c)}" + ("" if cat_c == cat_r else
                       f"<div style='font-size:.72rem;color:{ui.MUTED}'>bei {ui.esc(pct(REF))}: "
                       f"{ui.esc(ui.VERDICT_STYLE[cat_r][1])}</div>") + "</td>")
        body.append(f"<tr><td style='color:{COLORS[s]};font-weight:700'>{ui.esc(SHORT[s])}</td>"
                    f"{cells}{years}{verdict}</tr>")
    unit = "Trend in °C pro Jahrzehnt" + ("" if same else " · Jahre: Auswahl (Referenz)")
    return f'<table class="cmp">{head}{"".join(body)}</table><div class="cmp-note">{ui.esc(unit)}</div>'


# --------------------------------------------------------------------------
# 1 · Übersicht
# --------------------------------------------------------------------------

def page_overview() -> None:
    ui.header("Übersicht", "Erwärmt sich die Arktis schneller als die Antarktis?",
              "Drei NOAA-Observatorien · stündliche 2-m-Lufttemperatur · eingefrorener Datenstand vom 23.10.2026",
              center=True)
    ui.filter_bar([thr_chip()], [("Stationen", "alle drei"), ("Zeitraum", "voll")],
                  "Kernaussagen und Datenbestand bleiben fest", center=True)
    obs = D["obs"].set_index("site_code")
    res = compute.site_trends(thr, tuple(SITES), "voll", None)
    ref = compute.site_trends(REF, tuple(SITES), "voll", None)
    n_years = {s: len(compute.complete_years(thr).query("site_code == @s")) for s in SITES}
    n_ref = {s: len(compute.complete_years(REF).query("site_code == @s")) for s in SITES}

    ui.grid([
        ui.kpi("Rohdateien", ui.num(obs.n_files.sum()), " · ".join(f"{s} {obs.n_files[s]}" for s in SITES), "fixd"),
        ui.kpi("Stundenwerte", ui.num(obs.n_rows.sum()),
               f"davon {ui.num(obs.n_valid_temp.sum())} gültige 2-m-Temperaturen "
               f"({obs.n_valid_temp.sum() / obs.n_rows.sum() * 100:.1f} %)", "fixd"),
        ui.kpi("Messzeitraum", f"{obs.first_year.min()}–{obs.last_year.max()}",
               "Download 23.10.2026, danach eingefroren", "fixd"),
        ui.kpi("Vollständige Jahre", " · ".join(str(n_years[s]) for s in SITES),
               f"BRW · SUM · SPO bei {pct(thr)}" + ("" if thr == REF else
                                                   f" · bei {pct(REF)}: " + " · ".join(str(n_ref[s]) for s in SITES)),
               "dyn"),
    ], "k4")

    ui.section("Trend je Station bei gewählter Schwelle", tags=[thr_tag(), ("alle drei Stationen", "fix"),
                                                                ("voller Zeitraum", "fix")])
    threshold_block(list(SITES))
    station_cards(res)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        ui.section("Lage der Stationen", tags=[("alle drei Stationen", "fix")])
        ui.show(geo_figure(CHART_H), key="geo_overview")
        st.caption("Blick von oben auf die Pole; Ringe bei 80°, 70° und 60° Breite, gepunktet der Polarkreis.")
    with c2:
        ui.section("Trend mit 95 %-Konfidenzintervall", tags=[thr_tag()] + (
            [] if thr == REF else [(f"grau = Referenz {pct(REF)}", "fix")]))
        rows = []
        for s, r in res.items():
            if r:
                rows.append(dict(label=f"{SHORT[s]} · {pct(thr)}" if thr != REF else SHORT[s], value=r["slope"],
                                 lo=r["ci_low"], hi=r["ci_high"], color=COLORS[s],
                                 filled=compute.category(r) == "robust", hover=hover_trend(NAMES[s], r)))
            rr = ref.get(s)
            if thr != REF and rr:
                rows.append(dict(label=f"Referenz {pct(REF)}", value=rr["slope"], lo=rr["ci_low"], hi=rr["ci_high"],
                                 color=ui.GREY, symbol="diamond", filled=compute.category(rr) == "robust",
                                 hover=hover_trend(f"{NAMES[s]}, Referenz {pct(REF)}", rr)))
        ui.show(forest(rows, CHART_H), key="forest_overview")
        st.caption("Gefüllt = robust (OLS und Mann-Kendall p < 0.05, mindestens 20 Jahre).")

    ui.section("Kernaussagen", tags=[(f"Referenz {pct(REF)}", "fix"), ("bestätigend", "fix")])
    st.markdown(f'<div class="kwrap"><div class="igrid">{findings_cards(ref)}</div></div>'
                f'<div class="limit"><b>Grenze:</b> drei Punktstationen in sehr unterschiedlicher Lage; die Aussagen '
                'gelten für diese Orte, nicht für ganze Polargebiete.</div>', unsafe_allow_html=True)

    with st.expander("Forschungsfragen, Hypothesen, Zielgruppe und Begriffe", icon=":material/menu_book:"):
        c1, c2 = st.columns([1.25, 1])
        c1.markdown(
            "**Forschungsfragen und Hypothesen (aus LN1, unverändert)**\n\n"
            "| | Forschungsfrage | Hypothese |\n|---|---|---|\n"
            "| FF1 | Wie stark sind die Jahresmittel gestiegen? | H1: Utqiaġvik zeigt einen signifikant positiven Trend. |\n"
            "| FF2 | Erwärmt sich die Arktis schneller als die Antarktis? | H2: Der Trend in Utqiaġvik ist steiler als am Südpol. |\n"
            "| FF3 | In welcher Jahreszeit ist die Erwärmung am stärksten? | H3: In Utqiaġvik erwärmt sich der Winter stärker als der Sommer. |\n\n"
            "**Für wen?** Klimainteressierte Nicht-Fachleute mit Grundkenntnissen in Statistik: Studierende, "
            "Datenanalystinnen und -analysten sowie Forschende anderer Disziplinen. **Nicht geeignet** für Aussagen "
            "über ganze Polargebiete, Prognosen oder lokale Entscheide: Es sind drei einzelne Messpunkte.")
        c2.markdown(
            "**Begriffe in einem Satz**\n"
            "- **Datenabdeckung:** Anteil der Stunden eines Monats mit gültigem Messwert (Nenner: Tage × 24).\n"
            "- **Vollständiges Jahr:** alle 12 Monate erreichen die Mindestabdeckung; Jahresmittel = Mittel der 12 Monatsmittel.\n"
            "- **Trend (°C pro Jahrzehnt):** Steigung einer Geraden durch die Jahresmittel, mal 10.\n"
            "- **95 %-Konfidenzintervall (KI):** Bereich plausibler Trendwerte. Enthält er 0, ist kein Trend nachgewiesen.\n"
            "- **p-Wert:** Wie überraschend wäre der Trend, wenn es in Wahrheit keinen gäbe? Unter 0.05 gilt als signifikant.\n"
            "- **Mann-Kendall / Sen:** robuste Gegenprobe ohne Normalverteilungsannahme.\n"
            "- **Gemeinsame Jahre:** nur Jahre, in denen alle verglichenen Stationen vollständig sind.")
        st.caption("Daten: NOAA Global Monitoring Laboratory, Meteorologie in situ, Stundenwerte, "
                   "https://gml.noaa.gov/aftp/data/meteorology/in-situ/ · Koordinaten und Höhen: "
                   "NOAA-GML-Stationsverzeichnis, geprüft am 8.12.2026.")


def findings_cards(res: dict[str, dict | None]) -> str:
    """Kernaussagen bei der Referenz 80 % (bestätigende Tests aus LN1) als kompakte Karten.
    Hängen nicht von der Auswahl ab."""
    cards = []
    b, s, m = res["BRW"], res["SPO"], res["SUM"]
    if b:
        cards.append(ui.insight("Utqiaġvik", f"{b['slope']:+.2f}", "°C pro Jahrzehnt",
                                f"KI {b['ci_low']:+.2f} bis {b['ci_high']:+.2f} · "
                                f"{compute.VERDICT_TEXT[compute.category(b)]}", COLORS["BRW"]))
    pr = compute.pair(REF, "BRW", "SPO")
    if "diff" in pr:
        sig = "signifikant schneller als der Südpol" if pr["p"] < 0.05 else "Unterschied nicht nachweisbar"
        cards.append(ui.insight("Utqiaġvik − Südpol", f"{pr['diff']:+.2f}", "°C pro Jahrzehnt",
                                f"{pr['n_common']} gemeinsame Jahre · {ui.p_text(pr['p'])} · {sig}", ui.CYAN))
    if s:
        cards.append(ui.insight("Südpol", f"{s['slope']:+.2f}", "°C pro Jahrzehnt",
                                f"{compute.VERDICT_TEXT[compute.category(s)]} · stark abhängig vom Startjahr",
                                COLORS["SPO"]))
    if m:
        cards.append(ui.insight("Summit", f"{m['slope']:+.2f}", "°C pro Jahrzehnt",
                                f"nur {m['n']} Jahre ({m['start']}–{m['end']}) · positiv, aber statistisch "
                                "unsicher und methodisch sensitiv", COLORS["SUM"]))
    return "".join(cards)


# --------------------------------------------------------------------------
# 2 · Stationen und Datenlage
# --------------------------------------------------------------------------

MONTHS = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]


def coverage_figure(sel: list[str]) -> go.Figure:
    cov = D["coverage"]
    years = list(range(int(cov.year.min()), int(cov.year.max()) + 1))
    titles = []
    for s in sel:
        g = cov[cov.site_code == s]
        titles.append(f"<b>{NAMES[s]}</b> · {int((g.coverage < thr).sum())} Monate unter {pct(thr)} · "
                      f"{int((g.n_valid_hours == 0).sum())} ohne Daten")
    fig = make_subplots(rows=len(sel), cols=1, shared_xaxes=True, vertical_spacing=0.11 if len(sel) > 1 else 0.05,
                        subplot_titles=titles)
    # Zweiteilige Farbskala: unter der Schwelle orange (zählt nicht), darüber blau bis cyan
    scale = [[0, "#4A1C06"], [thr, "#F59E42"], [thr, "#16426B"], [1, ui.CYAN]]
    for i, s in enumerate(sel, start=1):
        g = cov[cov.site_code == s]
        z = g.pivot(index="month", columns="year", values="coverage").reindex(index=range(1, 13), columns=years)
        hv = g.pivot(index="month", columns="year", values="n_valid_hours").reindex(index=range(1, 13), columns=years)
        hx = g.pivot(index="month", columns="year", values="n_expected_hours").reindex(index=range(1, 13), columns=years)
        cd = np.dstack([hv.values, hx.values])
        fig.add_trace(go.Heatmap(
            z=z.values, x=years, y=MONTHS, zmin=0, zmax=1, colorscale=scale, customdata=cd, xgap=1, ygap=1,
            showscale=(i == 1), hoverongaps=False,
            colorbar=dict(title=dict(text="gültige<br>Stunden", font=dict(color=ui.MUTED, size=12)),
                          tickvals=[0, thr, 1], ticktext=["0 %", pct(thr), "100 %"],
                          tickfont=dict(color=ui.TEXT, size=12), len=0.9, thickness=14, outlinewidth=0),
            hovertemplate=f"<b>{SHORT[s]}</b> %{{y}} %{{x}}<br>%{{z:.1%}} gültig "
                          "(%{customdata[0]:.0f} von %{customdata[1]:.0f} Stunden)<extra></extra>"), i, 1)
        fig.update_yaxes(tickvals=["Jan", "Apr", "Jul", "Okt"], autorange="reversed", showgrid=False, row=i, col=1)
    fig.update_xaxes(showgrid=False, dtick=5)
    ui.style(fig, 175 * len(sel) + 50, legend=False)
    fig.update_layout(plot_bgcolor="#2B3743", margin=dict(l=10, r=10, t=32, b=10))
    fig.update_annotations(font=dict(size=14, color=ui.TEXT), x=0, xanchor="left")
    return fig


def page_stations() -> None:
    ui.header("Datenqualität", "Stationen und Datenlage",
              "Wo die Stationen liegen, wie lang die Reihen sind und wo Daten fehlen")
    ui.filter_bar([thr_chip(), sites_chip()], [("Zeitraum", "ganze Messreihe")])
    if not need_sites():
        return
    cov = D["coverage"][D["coverage"].site_code.isin(sites)]
    obs_sel = D["obs"][D["obs"].site_code.isin(sites)]
    n_ok, n_ok_ref = int((cov.coverage >= thr).sum()), int((cov.coverage >= REF).sum())
    yrs = len(compute.complete_years(thr).query("site_code in @sites"))
    yrs_ref = len(compute.complete_years(REF).query("site_code in @sites"))
    # Schwelle über den Kennzahlen statt daneben: so bleiben die drei Karten auch bei 125 % Zoom nebeneinander
    c0, c1 = st.columns([1.2, 2], vertical_alignment="center")
    with c0:
        thr_control()
    c1.markdown(f'<div class="cmp-note">Kennzahlen, Stationskarten und Heatmap folgen dieser Schwelle '
                f'(gleiche Einstellung wie in der Seitenleiste).</div>', unsafe_allow_html=True)
    ref_note = "" if thr == REF else f" · bei {pct(REF)}: "
    ui.grid([
        ui.kpi("Gültige Stunden", ui.num(obs_sel.n_valid_temp.sum()),
               f"von {ui.num(obs_sel.n_rows.sum())} Zeilen · {obs_sel.n_files.sum()} Dateien", "dyn"),
        ui.kpi(f"Monate ≥ {pct(thr)}", ui.num(n_ok),
               f"von {ui.num(len(cov))} Monaten" + (ref_note + ui.num(n_ok_ref) if ref_note else ""), "dyn"),
        ui.kpi("Vollständige Jahre", str(yrs), "Summe der Stationen"
               + (ref_note + str(yrs_ref) if ref_note else ""), "dyn"),
    ], "k3")
    stn = D["stations"].set_index("site_code")
    obs = D["obs"].set_index("site_code")
    cy = compute.complete_years(thr)
    cy_ref = compute.complete_years(REF)
    cards = []
    for s in sites:
        r, o, g = stn.loc[s], obs.loc[s], cy[cy.site_code == s]
        span = f"{g.year.min()}–{g.year.max()}" if len(g) else "–"
        ref_line = (f'<div class="ci" style="color:{ui.MUTED}">bei Referenz {pct(REF)}: '
                    f'{int((cy_ref.site_code == s).sum())} Jahre</div>') if thr != REF else ""
        cards.append(
            f'<div class="stn" style="--c:{COLORS[s]}"><div class="name">{NAMES[s]}</div>'
            f'<div class="where">{r.setting} · {r.latitude_deg:.2f}°, {r.longitude_deg:.2f}° · '
            f'{ui.num(r.elevation_m)} m ü. M.</div>'
            f'<div class="trend">{len(g)} <span>vollständige Jahre bei {pct(thr)} ({span})</span></div>{ref_line}'
            f'<div class="meta">{o.n_files} Dateien · {ui.num(o.n_rows)} Stunden · '
            f'{r.share_valid_hours * 100:.1f} % gültig · {r.n_months_without_data} Monate ohne gültige Daten</div></div>')
    ui.grid(cards, "s3")

    # Heatmap über die volle Breite (Titel und Jahresachse werden nicht abgeschnitten), Karte darunter
    ui.section("Datenabdeckung pro Monat", f"orange = unter {pct(thr)}, zählt nicht · grau = ausserhalb der Messreihe",
               [thr_tag(), ("Stationen", "on")])
    ui.show(coverage_figure(sites), key="coverage", tools=True)

    c1, c2 = st.columns(2, gap="medium")
    with c1:
        ui.section("Lage", tags=[("alle drei Stationen", "fix")])
        ui.show(geo_figure(270, 12), key="geo_stations")
        st.caption("Ringe bei 80°, 70° und 60° Breite, gepunktet der Polarkreis (66.56°).")
    with c2:
        ui.section("Warum die Lage zählt")
        st.markdown(ui.panel(
            "Küste gegen Eisschild",
            "<p>Utqiaġvik liegt auf Meereshöhe an der Küste des Nordpolarmeers, wo Meereis und offenes Wasser "
            "die Lufttemperatur direkt beeinflussen. Summit und der Südpol liegen auf Eisschilden in rund "
            "3'000 m Höhe, weit weg vom Meer. Ein Unterschied im Trend kann darum auch an der Lage liegen, "
            "nicht nur an «Arktis gegen Antarktis».</p>"), unsafe_allow_html=True)

    c1, c2 = st.columns([1.4, 1])
    with c1:
        ui.section("Wie viele Jahre bleiben je Schwelle?", "kräftig = gewählte Schwelle",
                   [("Stationen", "on"), ("alle Schwellen", "fix")])
        tt = compute.threshold_table()
        fig = go.Figure()
        for s in sites:
            g = tt[tt.site == s]
            fig.add_trace(go.Bar(
                x=[pct(t) for t in g.threshold], y=g.n_years, name=SHORT[s], marker_color=COLORS[s],
                marker_opacity=[1 if t == thr else 0.45 for t in g.threshold], text=g.n_years,
                textposition="outside", textfont=dict(color=ui.TEXT, size=12),
                customdata=g.n_valid_months,
                hovertemplate=f"<b>{SHORT[s]}</b> %{{x}}: %{{y}} vollständige Jahre<br>"
                              "%{customdata} gültige Monate<extra></extra>"))
        fig.add_vrect(x0=1.5, x1=2.5, fillcolor=ui.CYAN, opacity=0.07, line_width=0,
                      annotation_text="Referenz LN1", annotation_position="top", annotation_font_color=ui.CYAN)
        fig.update_layout(barmode="group", yaxis_title="vollständige Jahre", xaxis_title="Mindestabdeckung pro Monat",
                          xaxis_type="category", yaxis_range=[0, tt.n_years.max() * 1.3])
        ui.show(ui.style(fig, 330), key="years_per_threshold")
    with c2:
        ui.section("Wie Lücken behandelt werden")
        st.markdown(ui.panel("Regeln aus der Pipeline", (
            "<ul><li>Abdeckung = gültige Stunden ÷ (Tage × 24), Schaltjahre berücksichtigt.</li>"
            "<li>Monate ganz ohne Zeilen zählen als Abdeckung 0 und erscheinen nie als 0 °C.</li>"
            "<li>Fehlcodes der NOAA werden zu fehlenden Werten.</li>"
            "<li>Ein Jahr zählt nur mit 12 gültigen Monaten; Jahresmittel = Mittel der 12 Monatsmittel.</li>"
            "<li>Höhere Schwelle = weniger, aber verlässlichere Jahre.</li></ul>")), unsafe_allow_html=True)

    with st.expander("Steckbrief und Daten zum Herunterladen", icon=":material/table:"):
        live = cy.groupby("site_code").year.agg(["count", "min", "max"])
        tbl = pd.DataFrame({
            "Station": [NAMES[s] for s in sites],
            "Lage": [stn.loc[s, "setting"] for s in sites],
            "Breite": [stn.loc[s, "latitude_deg"] for s in sites],
            "Länge": [stn.loc[s, "longitude_deg"] for s in sites],
            "Höhe (m)": [stn.loc[s, "elevation_m"] for s in sites],
            "Dateien": [int(obs.loc[s, "n_files"]) for s in sites],
            "gültige Temperatur": [f"{stn.loc[s, 'first_valid_month']:%m.%Y}–{stn.loc[s, 'last_valid_month']:%m.%Y}"
                                   for s in sites],
            "Monate ohne gültige Daten": [int(stn.loc[s, "n_months_without_data"]) for s in sites],
            f"vollst. Jahre ({pct(thr)})": [int(live["count"].get(s, 0)) for s in sites],
        })
        st.dataframe(tbl, hide_index=True, width="stretch")
        st.caption("Koordinaten und Höhen: NOAA-GML-Stationsverzeichnis, geprüft am 8.12.2026. Es sind Stationswerte, "
                   "keine historisch geprüften Instrumentenstandorte.")
        cov = D["coverage"][D["coverage"].site_code.isin(sites)]
        csv_button(cov[["site_code", "year", "month", "n_expected_hours", "n_valid_hours", "coverage", "t2m_mean_c"]],
                   "monatsabdeckung.csv", "Monatsabdeckung als CSV")


# --------------------------------------------------------------------------
# 3 · Temperaturtrends
# --------------------------------------------------------------------------

def page_trends() -> None:
    ui.header("FF1 · FF2 · FF3", "Temperaturtrends",
              "Jahresmittel der vollständigen Jahre, linearer Trend mit 95 %-Konfidenzintervall")
    ui.filter_bar([thr_chip(), sites_chip(), period_chip()], [], "Ausnahmen sind an den Abschnitten markiert")
    if not need_sites():
        return
    df = compute.select_years(thr, sites, period, yr)
    res = compute.site_trends(thr, tuple(sites), period, yr)
    if period == "gemeinsam":
        yrs = sorted(df.year.unique())
        st.caption(f"Gemeinsame vollständige Jahre der gewählten Stationen: **{len(yrs)}** "
                   f"({', '.join(map(str, yrs)) or 'keine'}).")
    if df.empty:
        st.warning("Für diese Auswahl gibt es keine vollständigen Jahre. Schwelle, Stationen oder Zeitraum anpassen.",
                   icon=":material/warning:")
        return
    ui.section("Trend je Station", tags=[thr_tag(), ("Stationen", "on"), (f"Zeitraum: {period_label()}", "on")])
    threshold_block(sites, period, yr)
    station_cards(res)

    ui.section("Jahresmittel und Trendlinien", tags=[thr_tag(), ("Stationen", "on"),
                                                     (f"Zeitraum: {period_label()}", "on")])
    c1, c2 = st.columns([1.5, 1], gap="medium")
    with c1:
        anom = st.toggle("Als Anomalie zeigen", key="anom",
                         help="Anomalie = Abweichung vom Mittel der gezeigten Jahre. Die Stationen liegen bei rund −11, −29 und −49 °C. Als Anomalie passen sie in eine "
                              "Grafik. Die Steigung ändert sich dadurch nicht.")
        fig = go.Figure()
        for s in sites:
            g = df[df.site_code == s].sort_values("year")
            if g.empty:
                continue
            y = g.t2m_annual_c - (g.t2m_annual_c.mean() if anom else 0)
            fig.add_trace(go.Scatter(
                x=g.year, y=y, mode="lines+markers", name=SHORT[s], line=dict(color=ui.rgba(COLORS[s], 0.35), width=1),
                showlegend=False,
                marker=dict(color=COLORS[s], size=8), customdata=g.t2m_annual_c,
                hovertemplate=f"<b>{SHORT[s]}</b> %{{x}}<br>Jahresmittel %{{customdata:.2f}} °C"
                              + ("<br>Anomalie %{y:+.2f} °C" if anom else "") + "<extra></extra>"))
            r = res.get(s)
            if r:
                b, a = np.polyfit(g.year, y, 1)
                xs = np.array([g.year.min(), g.year.max()])
                fig.add_trace(go.Scatter(x=xs, y=a + b * xs, mode="lines", line=dict(color=COLORS[s], width=3.5),
                                         name=f"{SHORT[s]} {r['slope']:+.2f} °C/Jz",
                                         hovertemplate=hover_trend(NAMES[s], r) + "<extra></extra>"))
        fig.update_layout(xaxis_title="Jahr", yaxis_title="Anomalie (°C)" if anom else "Jahresmittel 2 m (°C)")
        ui.show(ui.style(fig, 400), key="timeseries", tools=True)
    with c2:
        fvc = compute.full_vs_common(thr, tuple(sites))
        rows = []
        for s in sites:
            for mode, sym, lab in [("voll", "circle", "voll"), ("gemeinsam", "diamond", "gemeinsam")]:
                r = fvc[(fvc.site == s) & (fvc["mode"] == mode)].iloc[0].to_dict()
                if pd.notna(r.get("slope")):
                    rows.append(dict(label=f"{SHORT[s]}<br>{lab}, {int(r['n'])} J.", value=r["slope"], lo=r["ci_low"],
                                     hi=r["ci_high"], color=COLORS[s], symbol=sym,
                                     filled=compute.category(r) == "robust", hover=hover_trend(NAMES[s], r)))
        if rows:
            ui.show(forest(rows, 400, "Voller Zeitraum vs. gemeinsame Jahre"), key="full_vs_common")
            st.caption("Zeigt immer beide Zeiträume nebeneinander; die Zeitraum-Wahl wirkt hier nicht.")
        if len(sites) < 2:
            st.caption("Für gemeinsame Jahre mindestens zwei Stationen wählen.")

    ui.section("Stationen vergleichen (FF2, H2)", "immer auf den gemeinsamen vollständigen Jahren des Paars",
               [thr_tag(), ((f"Zeitraum: {period_label()}", "on") if yr else ("gemeinsame Jahre des Paars", "fix")),
                ("Paar unten wählen, nicht Seitenleiste", "fix")])
    # Auswahl untereinander, damit die Namen auch in schmalen Spalten (125 % Zoom) ganz lesbar bleiben
    c1, c3 = st.columns([1.05, 3.2], gap="medium")
    a = c1.selectbox("Station A", SITES, key="a", format_func=SHORT.get)
    b = c1.selectbox("Station B", SITES, key="b", format_func=SHORT.get)
    with c3:
        if a == b:
            st.info("Bitte zwei verschiedene Stationen wählen.", icon=":material/info:")
        else:
            pr = compute.pair(thr, a, b, yr)
            if "diff" not in pr:
                st.warning(f"Nur {pr['n_common']} gemeinsame vollständige Jahre: Vergleich nicht sinnvoll "
                           f"(mindestens 5 nötig).", icon=":material/warning:")
            else:
                cy = compute.complete_years(thr)
                common = cy[cy.year.between(pr["start"], pr["end"]) & cy.site_code.isin([a, b])]
                common = common[common.year.isin(compute.trends.matched_years(common, [a, b]))]
                ra, rb = (compute.summarize(common[common.site_code == x]) for x in (a, b))
                sig = pr["p"] < 0.05
                rows = [dict(label=f"{SHORT[a]} (A)", value=ra["slope"], lo=ra["ci_low"], hi=ra["ci_high"],
                             color=COLORS[a], hover=hover_trend(NAMES[a], ra)),
                        dict(label=f"{SHORT[b]} (B)", value=rb["slope"], lo=rb["ci_low"], hi=rb["ci_high"],
                             color=COLORS[b], hover=hover_trend(NAMES[b], rb)),
                        dict(label="Differenz A − B", value=pr["diff"], lo=pr["ci_low"], hi=pr["ci_high"],
                             color=ui.CYAN if sig else ui.AMBER, filled=sig,
                             hover=f"<b>A − B</b><br>{pr['diff']:+.2f} °C/Jz (KI {pr['ci_low']:+.2f} bis "
                                   f"{pr['ci_high']:+.2f})<br>{ui.p_text(pr['p'])}")]
                ui.grid([
                    ui.kpi("Gemeinsame Jahre", str(pr["n_common"]), f"{pr['start']}–{pr['end']}, mit Lücken"),
                    ui.kpi("Differenz A − B", f"{pr['diff']:+.2f}", "°C pro Jahrzehnt"),
                    ui.kpi("95 %-KI", f"{pr['ci_low']:+.2f} bis {pr['ci_high']:+.2f}", "°C pro Jahrzehnt"),
                    ui.kpi("p-Wert", ui.fmt_p(pr["p"]), "signifikant (p < 0.05)" if sig
                           else "kein Unterschied nachgewiesen"),
                ], "k4")
                ui.show(forest(rows, 230), key="pair_forest")
                st.caption(f"Interaktionsmodell wie in LN1. Gepaarte Differenzreihe (OLS): {ui.p_text(pr['diffseries_p'])}. "
                           "Ist 0 im KI, ist kein Unterschied nachgewiesen.")

    ui.section("Jahreszeiten (FF3, H3)", "aus mart_seasonal_temp; am Südpol ist Dez–Feb Sommer",
               [("Stationen", "on"), (f"fest {pct(REF)}", "fix"), ("voller Zeitraum", "fix")])
    stt = compute.seasonal_trends()
    stt = stt[stt.site.isin(sites)]
    order = ["Winter", "Frühling", "Sommer", "Herbst"]
    fig = go.Figure()
    for s in sites:
        g = stt[stt.site == s].set_index("season").reindex(order)
        fig.add_trace(go.Bar(
            x=order, y=g.slope, name=SHORT[s], marker_color=COLORS[s],
            error_y=dict(type="data", symmetric=False, array=g.ci_high - g.slope, arrayminus=g.slope - g.ci_low,
                         thickness=1.5, color=ui.TEXT),
            customdata=np.stack([g.ci_low, g.ci_high, g.p, g.n], axis=-1),
            hovertemplate=f"<b>{SHORT[s]}</b> %{{x}}: %{{y:+.2f}} °C/Jz<br>KI %{{customdata[0]:+.2f}} bis "
                          "%{customdata[1]:+.2f}<br>p %{customdata[2]:.3g} · %{customdata[3]} Jahre<extra></extra>"))
    fig.add_hline(y=0, line_color=ui.MUTED, line_width=1)
    fig.update_layout(barmode="group", yaxis_title="Trend (°C pro Jahrzehnt), 95 %-KI")
    ui.show(ui.style(fig, 330), key="seasons")

    with st.expander("Detailtabellen und Downloads", icon=":material/table:"):
        tr = compute.trend_rows(res, NAMES)
        st.markdown("**Trend pro Station** (aktuelle Auswahl)")
        st.dataframe(tr, hide_index=True, width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="%.3g") for c in tr.columns if c.startswith("p (")})
        csv_button(tr, f"trends_{int(thr * 100)}.csv")
        st.markdown("**Jahreszeiten** (80 %, voller Zeitraum)")
        seas = stt.assign(Station=stt.site.map(NAMES))[["Station", "season", "n", "start", "end", "slope", "ci_low",
                                                        "ci_high", "p", "mk_p"]]
        st.dataframe(seas.rename(columns={"season": "Saison", "slope": "Trend (°C/Jz)", "ci_low": "KI unten",
                                          "ci_high": "KI oben", "p": "p (OLS)", "mk_p": "p (MK)"}).round(3),
                     hide_index=True, width="stretch")
        csv_button(seas, "jahreszeiten.csv")


# --------------------------------------------------------------------------
# 4 · Sensitivität
# --------------------------------------------------------------------------

CAT_CODE = {"zu wenige": 0, "nicht": 1, "explorativ": 2, "unsicher": 3, "robust": 4}


def page_sensitivity() -> None:
    ui.header("Methodische Entscheide", "Hängen die Ergebnisse von unseren Entscheiden ab?",
              "Mindestabdeckung und Beobachtungszeitraum geprüft · explorative Analysen")
    t_name, t_val, t_kind = thr_chip()
    ui.filter_bar([sites_chip(), (t_name, f"{pct(thr)}{' · explorativ' if thr != REF else ''} · nur Startjahr-Kurve, grosser Punkt",
                                  t_kind)],
                  [("Schwellen", "alle 60–95 %"), ("Zeitraum", "voll")])
    if not need_sites():
        return
    tt = compute.threshold_table()
    tt = tt[tt.site.isin(sites)]

    ui.section("Wirkung der Mindestabdeckung", tags=[("Stationen", "on"), ("alle Schwellen", "fix"),
                                                     (f"grosser Punkt = {pct(thr)}", "on" if thr == REF else "warn")])
    c1, c2 = st.columns([1.35, 1])
    with c1:
        fig = go.Figure()
        for s in sites:
            g = tt[(tt.site == s) & tt.slope.notna()]
            fig.add_trace(go.Scatter(x=list(g.threshold) + list(g.threshold[::-1]),
                                     y=list(g.ci_high) + list(g.ci_low[::-1]), fill="toself",
                                     fillcolor=ui.rgba(COLORS[s], 0.13), line=dict(width=0), hoverinfo="skip",
                                     showlegend=False, mode="lines"))
            fig.add_trace(go.Scatter(
                x=g.threshold, y=g.slope, mode="lines+markers", name=SHORT[s], line=dict(color=COLORS[s], width=3),
                marker=dict(size=[15 if t == thr else 9 for t in g.threshold], color=COLORS[s],
                            line=dict(width=2, color=ui.BG)),
                customdata=np.stack([g.n_years, g.ci_low, g.ci_high, g.p, g.mk_p,
                                     g.category.map(compute.VERDICT_TEXT)], axis=-1),
                hovertemplate=f"<b>{SHORT[s]}</b> bei %{{x:.0%}}<br>%{{y:+.2f}} °C/Jz (KI %{{customdata[1]:+.2f}} bis "
                              "%{customdata[2]:+.2f})<br>%{customdata[0]} Jahre · p %{customdata[3]:.3g} (OLS), "
                              "%{customdata[4]:.3g} (MK)<br>%{customdata[5]}<extra></extra>"))
        fig.add_vrect(x0=REF - 0.02, x1=REF + 0.02, fillcolor=ui.CYAN, opacity=0.08, line_width=0,
                      annotation_text="Referenz LN1", annotation_position="top", annotation_font_color=ui.CYAN)
        fig.add_hline(y=0, line_color=ui.MUTED, line_width=1)
        fig.update_layout(xaxis=dict(tickvals=THRESHOLDS, tickformat=".0%", title="Mindestabdeckung pro Monat"),
                          yaxis_title="Trend (°C pro Jahrzehnt), 95 %-KI")
        ui.show(ui.style(fig, 390, "Trend je Schwelle (grosser Punkt = aktuelle Auswahl)"), key="thr_lines")
    with c2:
        piv = tt.pivot(index="site", columns="threshold", values="category").reindex(sites)
        slope = tt.pivot(index="site", columns="threshold", values="slope").reindex(sites)
        n = tt.pivot(index="site", columns="threshold", values="n_years").reindex(sites)
        # Schwellen als Zeilen, Stationen als Spalten: breitere Zellen, Text passt auch bei schmalen Spalten
        z = piv.map(CAT_CODE.get).values.T
        text = [[f"{slope.iloc[i, j]:+.2f}<br>{int(n.iloc[i, j])} J." if pd.notna(slope.iloc[i, j])
                 else f"–<br>{int(n.iloc[i, j])} J." for i in range(len(sites))] for j in range(len(THRESHOLDS))]
        hover = [[f"<b>{SHORT[sites[i]]}</b> bei {pct(THRESHOLDS[j])}<br>{compute.VERDICT_TEXT[piv.iloc[i, j]]}"
                  for i in range(len(sites))] for j in range(len(THRESHOLDS))]
        cs = [[0, "#26323D"], [0.2, "#26323D"], [0.2, "#3A4654"], [0.4, "#3A4654"], [0.4, "#6B5420"],
              [0.6, "#6B5420"], [0.6, "#8A6A1E"], [0.8, "#8A6A1E"], [0.8, "#0E6E8C"], [1, "#0E6E8C"]]
        fig = go.Figure(go.Heatmap(
            z=z, y=[thr_label(t) + " %" for t in THRESHOLDS], x=[SHORT[s] for s in sites], zmin=-0.5, zmax=4.5,
            colorscale=cs, showscale=False, text=text, texttemplate="%{text}", textfont=dict(size=11, color=ui.TEXT),
            customdata=hover, hovertemplate="%{customdata}<extra></extra>", xgap=3, ygap=3))
        fig.update_yaxes(autorange="reversed", showgrid=False, type="category", tickfont=dict(size=13, color=ui.TEXT))
        fig.update_xaxes(showgrid=False, type="category", side="top", tickfont=dict(size=13, color=ui.TEXT))
        ui.show(ui.style(fig, 360, "Einordnung je Station und Schwelle", legend=False), key="matrix")
        legend = "".join(f'<span class="chip" style="border-color:{c};color:{c}">{t}</span>' for c, t in [
            ("#4FD1FF", "robust: OLS und MK p < 0.05"), (ui.AMBER, "unsicher oder kurze Reihe"),
            (ui.MUTED, "nicht nachweisbar")])
        st.markdown(f'<div class="chips" style="justify-content:flex-start">{legend}</div>', unsafe_allow_html=True)

    ui.section("Stationsvergleich und Startjahr", tags=[("Stationen", "on"), ("Paare: alle Schwellen", "fix"),
                                                         (f"Startjahr-Kurve: {pct(thr)}", "on" if thr == REF else "warn")])
    c1, c2 = st.columns(2)
    with c1:
        pt = compute.pair_table()
        pt = pt[pt.a.isin(sites) & pt.b.isin(sites)]
        fig = go.Figure()
        offs = {"BRW": -0.012, "SUM": 0.012}
        for (a, b), g in pt.groupby(["a", "b"], sort=False):
            g = g[g["diff"].notna()]
            if g.empty:
                continue
            x = g.threshold + (0 if (a, b) == ("BRW", "SPO") else offs.get(a, 0) * (1 if b == "SPO" else -1))
            color = COLORS[a] if b == "SPO" else ui.MUTED
            fig.add_trace(go.Scatter(
                x=x, y=g["diff"], mode="markers", name=f"{SHORT[a]} − {SHORT[b]}",
                marker=dict(size=12, color=[color if p < 0.05 else ui.BG for p in g.p], line=dict(width=2, color=color)),
                error_y=dict(type="data", symmetric=False, array=g.ci_high - g["diff"],
                             arrayminus=g["diff"] - g.ci_low, color=color, thickness=2),
                customdata=np.stack([g.threshold, g.n_common, g.p, g.ci_low, g.ci_high], axis=-1),
                hovertemplate=f"<b>{SHORT[a]} − {SHORT[b]}</b> bei %{{customdata[0]:.0%}}<br>%{{y:+.2f}} °C/Jz (KI "
                              "%{customdata[3]:+.2f} bis %{customdata[4]:+.2f})<br>%{customdata[1]} gemeinsame Jahre · "
                              "p %{customdata[2]:.3g}<extra></extra>"))
        fig.add_hline(y=0, line_color=ui.MUTED, line_width=1)
        fig.add_vrect(x0=REF - 0.02, x1=REF + 0.02, fillcolor=ui.CYAN, opacity=0.08, line_width=0)
        fig.update_layout(xaxis=dict(tickvals=THRESHOLDS, tickformat=".0%", title="Mindestabdeckung pro Monat"),
                          yaxis_title="Differenz (°C pro Jahrzehnt)")
        ui.style(fig, 360, "Stationsvergleich je Schwelle (gefüllt = p < 0.05)")
        fig.update_xaxes(tickangle=0, tickfont=dict(size=11, color=ui.MUTED))
        ui.show(fig, key="pairs")
        if pt.empty:
            st.caption("Für einen Paarvergleich mindestens zwei Stationen wählen.")
        else:
            st.caption("Je Paar und Schwelle auf den gemeinsamen vollständigen Jahren. Unter 5 gemeinsamen Jahren kein Wert.")
    with c2:
        fig = go.Figure()
        for s in sites:
            p = compute.start_year_curve(thr, s)
            if p.empty:
                continue
            fig.add_trace(go.Scatter(x=list(p.start) + list(p.start[::-1]), y=list(p.hi) + list(p.lo[::-1]),
                                     fill="toself", fillcolor=ui.rgba(COLORS[s], 0.13), line=dict(width=0),
                                     hoverinfo="skip", showlegend=False, mode="lines"))
            fig.add_trace(go.Scatter(x=p.start, y=p.slope, mode="lines", name=SHORT[s], line=dict(color=COLORS[s], width=3),
                                     customdata=np.stack([p.n, p.p], axis=-1),
                                     hovertemplate=f"<b>{SHORT[s]}</b> ab %{{x}}: %{{y:+.2f}} °C/Jz<br>"
                                                   "%{customdata[0]} Jahre · p %{customdata[1]:.3g}<extra></extra>"))
        fig.add_hline(y=0, line_color=ui.MUTED, line_width=1)
        fig.update_layout(xaxis_title="Startjahr", yaxis_title="Trend bis zum letzten vollständigen Jahr")
        ui.show(ui.style(fig, 360, f"Trend je Startjahr · Schwelle {pct(thr)}, mind. 10 Jahre"), key="start_year")
        st.caption("Flache Kurve = Ergebnis hängt wenig vom Beginn der Reihe ab.")

    with st.expander("Detailtabellen und Downloads", icon=":material/table:"):
        out = tt.assign(Station=tt.site.map(NAMES), Schwelle=tt.threshold.map(pct),
                        Einordnung=tt.category.map(compute.VERDICT_TEXT))
        out = out[["Schwelle", "Station", "n_valid_months", "n_years", "start", "end", "slope", "ci_low", "ci_high",
                   "p", "mk_p", "Einordnung"]].rename(columns={
                       "n_valid_months": "gültige Monate", "n_years": "vollst. Jahre", "slope": "Trend (°C/Jz)",
                       "ci_low": "KI unten", "ci_high": "KI oben", "p": "p (OLS)", "mk_p": "p (MK)"})
        st.dataframe(out, hide_index=True, width="stretch",
                     column_config={"p (OLS)": st.column_config.NumberColumn(format="%.3g"),
                                    "p (MK)": st.column_config.NumberColumn(format="%.3g"),
                                    "Trend (°C/Jz)": st.column_config.NumberColumn(format="%+.2f"),
                                    "KI unten": st.column_config.NumberColumn(format="%+.2f"),
                                    "KI oben": st.column_config.NumberColumn(format="%+.2f")})
        csv_button(out, "sensitivitaet_schwellen.csv")
        if not pt.empty:
            po = pt.assign(Paar=pt.a + " − " + pt.b, Schwelle=pt.threshold.map(pct))
            po = po[["Schwelle", "Paar", "n_common", "diff", "ci_low", "ci_high", "p"]].rename(
                columns={"n_common": "gemeinsame Jahre", "diff": "Differenz (°C/Jz)", "ci_low": "KI unten",
                         "ci_high": "KI oben"})
            st.dataframe(po, hide_index=True, width="stretch")
            csv_button(po, "sensitivitaet_paare.csv", "Paarvergleich als CSV")


# --------------------------------------------------------------------------
# 5 · Interpretation
# --------------------------------------------------------------------------

def page_interpretation() -> None:
    ui.header("Einordnung", "Was zeigen die Daten, und was nicht?",
              "Feste Auswertung, damit die Aussagen nicht von der aktuellen Auswahl abhängen")
    ui.filter_bar([], [("Schwelle", f"Referenz {pct(REF)}; Spannweiten über alle Schwellen"),
                       ("Stationen", "alle drei"), ("Zeitraum", "voll")],
                  "Die Einstellungen der Seitenleiste wirken hier nicht")
    tt = compute.threshold_table()
    rng = {s: tt[(tt.site == s) & tt.slope.notna()] for s in SITES}
    pt = compute.pair_table()
    brw_spo = pt[(pt.a == "BRW") & (pt.b == "SPO")]
    pair_sig = ", ".join(pct(t) for t, p in zip(brw_spo.threshold, brw_spo.p) if p < 0.05)
    pr = compute.pair(REF, "BRW", "SPO")
    h3 = compute.h3_winter_summer()
    h3c = compute.h3_ln1()
    _lows = [h3c["ci_low"], h3["ci_low"], h3["diffseries_ci_low"], h3["diffseries_hac_ci_low"]]
    h3_lo_min, h3_lo_max = min(_lows), max(_lows)
    ref = compute.complete_years(REF)
    common = compute.trends.matched_years(ref, SITES)
    brw = compute.summarize(ref[ref.site_code == "BRW"])
    brw_total = brw["slope"] / 10 * (brw["end"] - brw["start"])
    spo = rng["SPO"]
    spo_ols = ", ".join(pct(t) for t, p in zip(spo.threshold, spo.p) if p < 0.05) or "keiner"
    spo_mk = ", ".join(pct(t) for t, p in zip(spo.threshold, spo.mk_p) if p < 0.05) or "keiner"
    brw_all = bool(((rng["BRW"].p < 0.05) & (rng["BRW"].mk_p < 0.05)).all())
    sm = rng["SUM"]

    robust = (
        f"<ul><li><b>Utqiaġvik erwärmt sich deutlich.</b> Über alle geprüften Schwellen "
        f"{rng['BRW'].slope.min():+.2f} bis {rng['BRW'].slope.max():+.2f} °C pro Jahrzehnt"
        + (", bei allen Schwellen p < 0.05 (OLS und Mann-Kendall)." if brw_all else ".") + "</li>"
        f"<li><b>Utqiaġvik erwärmt sich schneller als der Südpol.</b> Auf {pr['n_common']} gemeinsamen Jahren "
        f"{pr['diff']:+.2f} °C pro Jahrzehnt (95 %-KI {pr['ci_low']:+.2f} bis {pr['ci_high']:+.2f}, "
        f"{ui.p_text(pr['p'])}). Signifikant bei den Schwellen {pair_sig}.</li></ul>")
    depends = (
        f"<ul><li><b>Winter gegen Sommer in Utqiaġvik (H3).</b> <i>Bestätigender Test</i> (LN1, vorab festgelegt: "
        f"Interaktionsmodell auf allen {h3c['n_winter']} Winter- und {h3c['n_summer']} Sommersaisons, 80 %): "
        f"{h3c['diff']:+.2f} °C/Jz (KI {h3c['ci_low']:+.2f} bis {h3c['ci_high']:+.2f}), {ui.p_text(h3c['p'])}, "
        f"{'formal signifikant' if h3c['p'] < 0.05 else 'nicht signifikant'}. <i>Alternative Spezifikationen</i> "
        f"auf den {h3['n_common']} gemeinsamen Jahren: Interaktionsmodell {ui.p_text(h3['p'])}, Differenzreihe "
        f"{ui.p_text(h3['diffseries_p'])}{'' if h3['diffseries_p'] < 0.05 else ' (nicht signifikant)'}, mit HAC "
        f"{ui.p_text(h3['diffseries_hac_p'])}. Die Richtung ist überall gleich, die unteren KI-Grenzen liegen nahe "
        f"null ({h3_lo_min:+.3f} bis {h3_lo_max:+.3f}). H3 ist damit formal bestätigt, aber nicht robust "
        "gegenüber der Wahl der Methode: nur eingeschränkt gestützt.</li>"
        f"<li><b>Südpol:</b> {spo.slope.min():+.2f} bis {spo.slope.max():+.2f} °C/Jz je nach Schwelle; OLS p < 0.05 bei "
        f"{spo_ols}, Mann-Kendall bei {spo_mk}. Reihen, die später beginnen, zeigen eine stärkere Erwärmung. "
        "Deshalb nur eine <b>schwache, unsichere</b> Erwärmung.</li>"
        f"<li><b>Summit:</b> positiver, aber statistisch unsicherer und methodisch sensitiver Trend: je nach Schwelle "
        f"nur {int(sm.n_years.min())}–{int(sm.n_years.max())} vollständige Jahre seit {int(sm.start.min())}, Trend "
        f"{sm.slope.min():+.2f} bis {sm.slope.max():+.2f} °C/Jz, weil einzelne Jahre hinzukommen oder wegfallen.</li></ul>")
    not_shown = (
        f"<ul><li><b>Belastbarer Dreiervergleich:</b> Auf den {len(common)} gemeinsamen Jahren aller drei Stationen "
        f"({common[0]}–{common[-1]}, mit Lücken) ist kein Trend signifikant; die Aussagekraft ist gering.</li>"
        "<li><b>«Die Arktis» gegen «die Antarktis»:</b> Drei Punktstationen (Küste auf Meereshöhe gegenüber Eisschild "
        "auf rund 3'000 m) stehen nicht für ganze Polargebiete. Dafür braucht es flächige Daten (Reanalysen, "
        "Stationsnetze). Mit der Literatur vereinbar, aber kein Beleg.</li>"
        "<li><b>Ursachen:</b> Das Dashboard zeigt Trends, keine Ursachen. Die starke Herbst-Erwärmung in Utqiaġvik "
        "passt zur Erklärung über späteres Zufrieren des Meeres, wurde aber nicht selbst getestet.</li></ul>")
    ui.grid([ui.panel("Robust", robust, ui.CYAN), ui.panel("Abhängig von Entscheiden", depends, ui.AMBER),
             ui.panel("Mit diesen Daten nicht zu belegen", not_shown, ui.CORAL)], "p3")

    # Diagramm über die volle Breite, damit die Achsenbeschriftungen nicht überlappen
    ui.section("Warum Datenqualität zählt", "gleiche Station, andere Mindestabdeckung")
    fig = make_subplots(rows=1, cols=len(SITES), subplot_titles=[SHORT[s] for s in SITES], shared_yaxes=True,
                        horizontal_spacing=0.04)
    for i, s in enumerate(SITES, start=1):
        g = rng[s]
        fig.add_trace(go.Bar(
            x=[f"{pct(t)}<br>{int(n)} J." for t, n in zip(g.threshold, g.n_years)], y=g.slope,
            marker=dict(color=[COLORS[s] if cat == "robust" else ui.rgba(COLORS[s], 0.3) for cat in g.category],
                        line=dict(color=COLORS[s], width=1.5)),
            error_y=dict(type="data", symmetric=False, array=g.ci_high - g.slope, arrayminus=g.slope - g.ci_low,
                         color=ui.TEXT, thickness=1.3),
            customdata=np.stack([g.n_years, g.p, g.mk_p, g.category.map(compute.VERDICT_TEXT)], axis=-1),
            hovertemplate=f"<b>{SHORT[s]}</b> bei %{{x}}: %{{y:+.2f}} °C/Jz<br>%{{customdata[0]}} Jahre · "
                          "p %{customdata[1]:.3g} (OLS), %{customdata[2]:.3g} (MK)<br>%{customdata[3]}<extra></extra>"),
            1, i)
    fig.add_hline(y=0, line_color=ui.MUTED, line_width=1)
    fig.update_yaxes(title_text="Trend (°C/Jz), 95 %-KI", row=1, col=1)
    ui.style(fig, 360, legend=False)
    fig.update_xaxes(tickangle=0, tickfont=dict(size=11, color=ui.MUTED))
    fig.update_layout(margin=dict(l=10, r=10, t=36, b=10))
    fig.update_annotations(font=dict(size=14, color=ui.TEXT))
    ui.show(fig, key="quality")
    st.caption("Gefüllt = robust (OLS und Mann-Kendall p < 0.05, mindestens 20 Jahre). J. = Anzahl vollständiger Jahre "
               "bei dieser Schwelle.")
    ui.section("Statistische und klimatische Bedeutung")
    ui.grid([ui.panel("Signifikant ≠ bedeutend", (
        "<p>Ein signifikanter Trend heisst nur, dass er sich vom Zufall unterscheiden lässt. Ob er klimatisch "
        f"bedeutend ist, zeigt die Grösse: {brw['slope']:+.2f} °C pro Jahrzehnt in Utqiaġvik entspricht über "
        f"{brw['end'] - brw['start']} Jahre ({brw['start']}–{brw['end']}) rund {brw_total:.1f} °C.</p>"
        "<p>Umgekehrt beweist ein nicht signifikanter Trend (Summit) nicht, dass keine Erwärmung stattfindet; "
        "die Reihe ist schlicht zu kurz.</p>")),
        ui.panel("Grenzen", (
            "<ul><li>Kurze und lückenhafte Reihen, vor allem Summit.</li>"
            "<li>Keine Homogenisierung der Messreihen.</li>"
            "<li>p-Werte nahe 0.05 hängen vom Verfahren ab.</li>"
            "<li>Methoden und Quellen: README und docs/resultate_ln2.md.</li></ul>"), ui.CORAL)], "p3")


# --------------------------------------------------------------------------
# Seite anzeigen
# --------------------------------------------------------------------------

{
    "uebersicht": page_overview,
    "stationen": page_stations,
    "trends": page_trends,
    "sensitivitaet": page_sensitivity,
    "interpretation": page_interpretation,
}[st.session_state.nav]()
