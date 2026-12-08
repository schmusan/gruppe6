"""Berechnungen für das Dashboard (gecacht).

Alle Zahlen kommen aus den dbt-Marts (analysis.data) und den Statistik-
funktionen aus analysis.trends, dieselben wie im Notebook und in
analysis/run_analysis.py. Hier wird nichts von Hand eingetragen; das Modul
bündelt nur Abfragen, damit die Seiten schnell reagieren.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from analysis import data, trends

SITES = data.SITE_ORDER  # ["BRW", "SUM", "SPO"]
THRESHOLDS = [0.6, 0.7, 0.8, 0.9, 0.95]
REF = 0.8  # Referenzschwelle aus LN1 (bestätigende Tests)
MIN_YEARS = 5  # darunter keine Trendaussage (wie analysis.trends.trends_by_site)
MIN_YEARS_CONFIRM = 20  # darunter nur explorative Einordnung
PAIRS = [("BRW", "SPO"), ("SUM", "SPO"), ("BRW", "SUM")]


@st.cache_data(show_spinner=False)
def load() -> dict[str, pd.DataFrame]:
    return {
        "stations": data.stations(),
        "coverage": data.monthly_coverage(),
        "sens": data.annual_sensitivity(),
        "seasonal": data.seasonal(),
        "obs": data.observation_summary(),
    }


def complete_years(threshold: float) -> pd.DataFrame:
    s = load()["sens"]
    s = s[(s.coverage_threshold.round(4) == round(threshold, 4)) & s.is_complete]
    return s[["site_code", "year", "t2m_annual_c"]].reset_index(drop=True)


def category(res: dict | None) -> str:
    """Einordnung in Worten. Signifikant heisst hier: OLS UND Mann-Kendall p < 0.05.

    Unter 20 Jahren dominieren natürliche Schwankungen von Jahr zu Jahr; ein
    p-Wert unter 0.05 kann dann von einzelnen Jahren abhängen (Summit).
    """
    if res is None:
        return "zu wenige"
    if res["n"] < MIN_YEARS_CONFIRM:
        return "explorativ"
    if res["p"] < 0.05 and res["mk_p"] < 0.05:
        return "robust"
    if res["p"] < 0.05 or res["mk_p"] < 0.05:
        return "unsicher"
    return "nicht"


VERDICT_TEXT = {
    "robust": "robust (beide Tests p < 0.05)",
    "unsicher": "unsicher (Tests uneinig)",
    "explorativ": "kurze Reihe: nur explorativ",
    "nicht": "nicht nachweisbar",
    "zu wenige": "zu wenige Jahre",
}


def summarize(df: pd.DataFrame) -> dict | None:
    """trend_summary einer Station; None unter MIN_YEARS."""
    if len(df) < MIN_YEARS:
        return None
    return trends.trend_summary(df.year, df.t2m_annual_c)


def select_years(threshold: float, sites: list[str], mode: str, year_range: tuple[int, int] | None) -> pd.DataFrame:
    """Vollständige Jahre nach Schwelle, Stationen und Zeitraum-Modus."""
    df = complete_years(threshold)
    df = df[df.site_code.isin(sites)]
    if mode == "gemeinsam" and sites:
        df = df[df.year.isin(trends.matched_years(df, sites))]
    elif mode == "eigen" and year_range:
        df = df[df.year.between(*year_range)]
    return df.reset_index(drop=True)


@st.cache_data(show_spinner=False)
def site_trends(threshold: float, sites: tuple[str, ...], mode: str,
                year_range: tuple[int, int] | None) -> dict[str, dict | None]:
    df = select_years(threshold, list(sites), mode, year_range)
    return {s: summarize(df[df.site_code == s]) for s in sites}


@st.cache_data(show_spinner=False)
def full_vs_common(threshold: float, sites: tuple[str, ...]) -> pd.DataFrame:
    """Trend je Station über den vollen Zeitraum und über die gemeinsamen Jahre der Auswahl."""
    rows = []
    for mode in ["voll", "gemeinsam"]:
        df = select_years(threshold, list(sites), mode, None)
        for s in sites:
            r = summarize(df[df.site_code == s])
            rows.append({"mode": mode, "site": s, **(r or {"n": len(df[df.site_code == s])})})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def threshold_table() -> pd.DataFrame:
    """Trend je Station und Schwelle, voller Zeitraum (Sensitivität)."""
    sens = load()["sens"]
    rows = []
    for thr in THRESHOLDS:
        cy = complete_years(thr)
        s_thr = sens[sens.coverage_threshold.round(4) == round(thr, 4)]
        for site in SITES:
            g = cy[cy.site_code == site]
            r = summarize(g)
            rows.append({"threshold": thr, "site": site, "n_years": len(g),
                         "n_valid_months": int(s_thr[s_thr.site_code == site].n_valid_months.sum()),
                         "category": category(r), **(r or {})})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def pair(threshold: float, a: str, b: str, year_range: tuple[int, int] | None = None) -> dict:
    df = complete_years(threshold)
    if year_range:
        df = df[df.year.between(*year_range)]
    return trends.slope_difference(df, a, b)


@st.cache_data(show_spinner=False)
def pair_table() -> pd.DataFrame:
    rows = []
    for thr in THRESHOLDS:
        for a, b in PAIRS:
            r = pair(thr, a, b)
            rows.append({"threshold": thr, "a": a, "b": b, **r})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def start_year_curve(threshold: float, site: str, min_years: int = 10) -> pd.DataFrame:
    """Trend vom Startjahr bis zum letzten vollständigen Jahr (mindestens min_years Jahre)."""
    g = complete_years(threshold)
    g = g[g.site_code == site]
    pts = []
    if len(g) >= min_years:
        for start in range(int(g.year.min()), int(g.year.max()) - 8):
            gg = g[g.year >= start]
            if len(gg) >= min_years:
                r = trends.ols_trend(gg.year, gg.t2m_annual_c)
                pts.append((start, r["slope"], r["ci_low"], r["ci_high"], r["n"], r["p"]))
    return pd.DataFrame(pts, columns=["start", "slope", "lo", "hi", "n", "p"])


@st.cache_data(show_spinner=False)
def seasonal_trends() -> pd.DataFrame:
    """Trend je Station und Jahreszeit (fest 80 %, voller Zeitraum; mart_seasonal_temp)."""
    rows = []
    for (site, season), g in load()["seasonal"].groupby(["site_code", "season_name"]):
        r = trends.trend_summary(g.season_year, g.t2m_season_c)
        rows.append({"site": site, "season": season, **r})
    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False)
def h3_winter_summer() -> dict:
    ws = load()["seasonal"]
    ws = ws[(ws.site_code == "BRW") & ws.season_name.isin(["Winter", "Sommer"])]
    return trends.slope_difference(ws.assign(site_code=ws.season_name), "Winter", "Sommer",
                                   value_col="t2m_season_c", year_col="season_year")


@st.cache_data(show_spinner=False)
def h3_ln1() -> dict:
    """Bestätigender H3-Test aus LN1: Interaktionsmodell auf ALLEN vollständigen Winter- und Sommersaisons
    in Utqiaġvik (80 %). Gleiches Modell wie analysis/run_analysis.seasonal_trends («LN1: alle Saisons»)."""
    import statsmodels.formula.api as smf

    ws = load()["seasonal"]
    b = ws[(ws.site_code == "BRW") & ws.season_name.isin(["Winter", "Sommer"])]
    b = b.assign(winter=(b.season_name == "Winter").astype(int))
    m = smf.ols("t2m_season_c ~ season_year * winter", b).fit()
    ci = m.conf_int().loc["season_year:winter"]
    return {"n_winter": int(b.winter.sum()), "n_summer": int((1 - b.winter).sum()),
            "diff": m.params["season_year:winter"] * 10, "ci_low": ci.iloc[0] * 10, "ci_high": ci.iloc[1] * 10,
            "p": m.pvalues["season_year:winter"]}


def trend_rows(res: dict[str, dict | None], names: dict[str, str]) -> pd.DataFrame:
    """Detailtabelle (für Aufklapper und CSV-Download)."""
    rows = []
    for site, r in res.items():
        if r is None:
            rows.append({"Station": names[site], "Einordnung": VERDICT_TEXT["zu wenige"]})
            continue
        rows.append({
            "Station": names[site], "Zeitraum": f"{r['start']}–{r['end']}", "Jahre (n)": r["n"],
            "Trend OLS (°C/Jz)": round(r["slope"], 3), "KI unten": round(r["ci_low"], 3),
            "KI oben": round(r["ci_high"], 3), "p (OLS)": r["p"], "Sen (°C/Jz)": round(r["sen_slope"], 3),
            "p (Mann-Kendall)": r["mk_p"], "p (Hamed-Rao)": r["mk_hr_p"],
            "Einordnung": VERDICT_TEXT[category(r)],
        })
    return pd.DataFrame(rows)
