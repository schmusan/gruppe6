"""Tests für das Dashboard (Serving, LN2).

1. Alle fünf Seiten und alle Bedienelemente laufen ohne Fehler, auch bei
   Grenzfällen (keine Station, eine Station, wenige gemeinsame Jahre).
2. Die im Dashboard angezeigten Zahlen stimmen mit der Auswertung der Pipeline
   überein (docs/results/, erzeugt von analysis/run_analysis.py).

Braucht polar.duckdb (./run_pipeline.sh --skip-ingest); fehlt sie, werden die
Tests übersprungen.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import pytest

from analysis import data

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "dashboard" / "app.py")
RESULTS = ROOT / "docs" / "results"
PAGES = ["uebersicht", "stationen", "trends", "sensitivitaet", "interpretation"]

pytestmark = pytest.mark.skipif(not data.db_path().exists(), reason="polar.duckdb fehlt (Pipeline zuerst ausführen)")


def run(page: str, **state):
    from streamlit.testing.v1 import AppTest

    os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    at = AppTest.from_file(APP, default_timeout=180)
    at.session_state["nav"] = page
    for k, v in state.items():
        at.session_state[k] = v
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


# --------------------------------------------------------------------------
# 1. Seiten und Bedienelemente
# --------------------------------------------------------------------------

@pytest.mark.parametrize("page", PAGES)
def test_page_reference_settings(page):
    at = run(page)
    assert not at.warning  # bei der Referenz keine Warnung


@pytest.mark.parametrize("thr", [0.6, 0.7, 0.8, 0.9, 0.95])
@pytest.mark.parametrize("page", ["uebersicht", "stationen", "trends", "sensitivitaet"])
def test_every_threshold(page, thr):
    at = run(page, thr=thr)
    side = "\n".join(m.value for m in at.sidebar.markdown)
    assert ("· explorativ" in side) == (thr != 0.8)  # Hinweis am Schwellen-Bedienelement
    bar = next(m.value for m in at.markdown if 'class="fbar' in m.value)
    assert ("explorativ" in bar) == (thr != 0.8)  # und in der Leiste «Aktive Filter»


@pytest.mark.parametrize("page", PAGES)
@pytest.mark.parametrize("sites", [[], ["SUM"], ["BRW", "SPO"]])
def test_station_selection(page, sites):
    at = run(page, sites=sites)
    if not sites and page in ("stationen", "trends", "sensitivitaet"):
        assert any("Keine Station" in w.value for w in at.warning)


@pytest.mark.parametrize("period,yr", [("gemeinsam", None), ("eigen", (2020, 2025)), ("eigen", (1979, 1985)),
                                       ("eigen", (2025, 2025))])
def test_periods(period, yr):
    state = {"period": period}
    if yr:
        state["yr"] = yr
    run("trends", **state)


def test_empty_selection_warns():
    # Summit hat vor 2009 keine vollständigen Jahre
    at = run("trends", sites=["SUM"], period="eigen", yr=(1979, 1985))
    assert any("keine vollständigen Jahre" in w.value for w in at.warning)


def test_pair_same_station_and_too_few_years():
    at = run("trends", a="SPO", b="SPO")
    assert any("zwei verschiedene" in i.value for i in at.info)
    at = run("trends", thr=0.95, a="BRW", b="SUM")  # nur 3 gemeinsame Jahre
    assert any("gemeinsame vollständige Jahre" in w.value for w in at.warning)


def test_reset_restores_reference():
    at = run("trends", thr=0.6, sites=["SUM"], period="eigen", yr=(2000, 2010))
    next(b for b in at.button if "Referenz" in b.label).click().run()
    assert at.session_state["thr"] == 0.8
    assert at.session_state["sites"] == ["BRW", "SUM", "SPO"]
    assert at.session_state["period"] == "voll"


def test_deselected_controls_fall_back_to_reference():
    run("uebersicht", thr=None, period=None)


# Welche Einstellung auf welcher Seite gesperrt ist (muss zu SCOPE in app.py passen)
LOCKED = {
    "uebersicht": {"sites", "period"},
    "stationen": {"period"},
    "trends": set(),
    "sensitivitaet": {"period"},
    "interpretation": {"thr", "sites", "period"},
}


def text(at) -> str:
    return "\n".join(m.value for m in at.markdown)


@pytest.mark.parametrize("page", PAGES)
def test_inapplicable_controls_are_disabled_and_labelled(page):
    at = run(page, thr=0.7, period="eigen", yr=(2000, 2020))
    widgets = {"thr": at.sidebar.segmented_control(key="thr"), "sites": at.sidebar.pills(key="sites"),
               "period": at.sidebar.segmented_control(key="period"), "yr": at.sidebar.slider(key="yr")}
    for name, w in widgets.items():
        locked = (name if name != "yr" else "period") in LOCKED[page]
        assert w.disabled == locked, (page, name)
    side = "\n".join(m.value for m in at.sidebar.markdown)
    assert side.count("hier fest") == len(LOCKED[page])
    assert 'class="fbar' in text(at)  # Leiste «Aktive Filter» auf jeder Seite
    assert ("· explorativ" in side) == ("thr" not in LOCKED[page])  # Schwelle 70 %: explorativ, wo sie wirkt


@pytest.mark.parametrize("page", ["uebersicht", "stationen", "trends"])
def test_page_threshold_control_syncs_with_sidebar(page):
    at = run(page)
    at.segmented_control(key="thr_page").set_value(0.7).run()
    assert not at.exception
    assert at.session_state["thr"] == 0.7
    assert at.sidebar.segmented_control(key="thr").value == 0.7
    # Vergleich mit der Referenz erscheint (Tabelle bzw. Jahre in den Stationskarten)
    assert ("<th>Ref. 80 %</th>" if page != "stationen" else "bei Referenz 80 %") in text(at)
    next(b for b in at.button if "Referenz" in b.label).click().run()
    assert at.session_state["thr"] == 0.8 and at.segmented_control(key="thr_page").value == 0.8


def test_fixed_pages_ignore_filters():
    """Interpretation und die Kernaussagen der Übersicht hängen nicht von der Auswahl ab."""
    base = text(run("interpretation"))
    for state in [dict(thr=0.6), dict(thr=0.95, sites=["SUM"]), dict(period="gemeinsam", sites=["BRW", "SPO"])]:
        assert text(run("interpretation", **state)) == base, state
    def kern(at):
        return next(m.value for m in at.markdown if "class=\"igrid\"" in m.value)
    ref = kern(run("uebersicht"))
    for thr in [0.6, 0.7, 0.9, 0.95]:
        assert kern(run("uebersicht", thr=thr)) == ref, thr


# --------------------------------------------------------------------------
# Alle Filterkombinationen: angezeigte Werte = unabhängig berechnete Werte
# --------------------------------------------------------------------------

THRS = [0.6, 0.7, 0.8, 0.9, 0.95]
SUBSETS = [["BRW"], ["SUM"], ["SPO"], ["BRW", "SUM"], ["BRW", "SPO"], ["SUM", "SPO"], ["BRW", "SUM", "SPO"]]


def expected_trends(thr, sites, period, yr):
    """Trend je Station direkt aus dem Mart und analysis.trends (ohne dashboard.compute)."""
    from analysis import trends

    s = data.annual_sensitivity()
    s = s[(s.coverage_threshold.round(4) == thr) & s.is_complete & s.site_code.isin(sites)]
    if period == "gemeinsam":
        s = s[s.year.isin(trends.matched_years(s, sites))]
    elif period == "eigen":
        s = s[s.year.between(*yr)]
    out = {}
    for site in sites:
        g = s[s.site_code == site]
        out[site] = trends.trend_summary(g.year, g.t2m_annual_c) if len(g) >= 5 else None
    return out


@pytest.mark.parametrize("period,yr", [("voll", None), ("gemeinsam", None), ("eigen", (1995, 2020))])
@pytest.mark.parametrize("sites", SUBSETS, ids=lambda x: "+".join(x))
@pytest.mark.parametrize("thr", THRS)
def test_trends_all_combinations(thr, sites, period, yr):
    state = dict(thr=thr, sites=sites, period=period)
    if yr:
        state["yr"] = yr
    at = run("trends", **state)
    t = text(at)
    exp = expected_trends(thr, sites, period, yr)
    if all(r is None for r in exp.values()) and not any(
            "keine vollständigen Jahre" in w.value for w in at.warning):
        # Jahre vorhanden, aber unter 5: Karten zeigen «–»
        assert "weniger als 5 vollständige Jahre" in t
    for site, r in exp.items():
        if r is not None:
            assert f'{r["slope"]:+.2f} <span>°C pro Jahrzehnt' in t, (site, r["slope"])
            assert f'{r["n"]} vollständige Jahre' in t
            if thr != 0.8:
                ref = expected_trends(0.8, sites, period, yr)[site]
                if ref is not None:
                    assert f"<td>{r['slope']:+.2f}</td><td class='ref'>{ref['slope']:+.2f}</td>" in t


@pytest.mark.parametrize("sites", SUBSETS, ids=lambda x: "+".join(x))
@pytest.mark.parametrize("thr", THRS)
def test_stations_and_sensitivity_all_combinations(thr, sites):
    at = run("stationen", thr=thr, sites=sites)
    s = data.annual_sensitivity()
    n = int((s[(s.coverage_threshold.round(4) == thr) & s.is_complete].site_code.isin(sites)).sum())
    cov = data.monthly_coverage()
    cov = cov[cov.site_code.isin(sites)]
    t = text(at)
    assert f'<div class="val">{n}</div>' in t  # KPI vollständige Jahre
    assert f"{int((cov.coverage >= thr).sum()):,}".replace(",", "'") in t  # KPI Monate über der Schwelle
    run("sensitivitaet", thr=thr, sites=sites)


@pytest.mark.parametrize("thr", THRS)
def test_overview_all_thresholds(thr):
    at = run("uebersicht", thr=thr)
    t = text(at)
    for site, r in expected_trends(thr, ["BRW", "SUM", "SPO"], "voll", None).items():
        assert f'{r["slope"]:+.2f} <span>°C pro Jahrzehnt' in t, site
    assert "1'075'602" in t and "124" in t  # fester Datenbestand


# --------------------------------------------------------------------------
# 2. Zahlen im Dashboard = Auswertung der Pipeline
# --------------------------------------------------------------------------

@pytest.fixture(scope="module")
def compute():
    from dashboard import compute as c

    return c


def close(a, b, rel=2e-3, abs_=2e-4):
    return a == pytest.approx(b, rel=rel, abs=abs_)


def test_h1_reference_trends(compute):
    ref = pd.read_csv(RESULTS / "h1_trends_reference.csv").set_index("site_code")
    res = compute.site_trends(0.8, tuple(compute.SITES), "voll", None)
    for site, r in res.items():
        e = ref.loc[site]
        assert r["n"] == e.n and r["start"] == e.start and r["end"] == e.end
        for col in ["slope", "ci_low", "ci_high", "p", "sen_slope", "mk_p"]:
            assert close(r[col], e[col]), (site, col)


def test_h2_pairs(compute):
    ref = pd.read_csv(RESULTS / "h2_slope_differences_reference.csv").set_index("pair")
    for a, b in [("BRW", "SPO"), ("SUM", "SPO")]:
        r, e = compute.pair(0.8, a, b), ref.loc[f"{a}−{b}"]
        assert r["n_common"] == e.n_common
        for col in ["diff", "ci_low", "ci_high", "p", "diffseries_p"]:
            assert close(r[col], e[col]), (a, b, col)


def test_sensitivity_by_threshold(compute):
    ref = pd.read_csv(RESULTS / "sensitivity_coverage_sites.csv")
    tt = compute.threshold_table()
    for _, e in ref.iterrows():
        r = tt[(tt.threshold == e.coverage_threshold) & (tt.site == e.site_code)].iloc[0]
        assert r.n_years == e.n_complete_years and r.n_valid_months == e.n_valid_months
        if pd.notna(e.slope):
            for col in ["slope", "ci_low", "ci_high", "p", "mk_p"]:
                assert close(r[col], e[col]), (e.coverage_threshold, e.site_code, col)


def test_pairs_by_threshold(compute):
    ref = pd.read_csv(RESULTS / "sensitivity_coverage_pairs.csv")
    pt = compute.pair_table()
    for _, e in ref.iterrows():
        a, b = e.pair.split("−")
        r = pt[(pt.threshold == e.coverage_threshold) & (pt.a == a) & (pt.b == b)].iloc[0]
        assert r.n_common == e.n_common
        if pd.notna(e["diff"]):
            assert close(r["diff"], e["diff"]) and close(r.p, e.p)


def test_common_years_and_seasons(compute):
    ref = pd.read_csv(RESULTS / "common_period_trends.csv").set_index("site_code")
    fvc = compute.full_vs_common(0.8, tuple(compute.SITES))
    for site in compute.SITES:
        r = fvc[(fvc["mode"] == "gemeinsam") & (fvc.site == site)].iloc[0]
        assert r.n == ref.loc[site, "n"] and close(r.slope, ref.loc[site, "slope"])
    seas = pd.read_csv(RESULTS / "h3_seasonal_trends.csv")
    st_ = compute.seasonal_trends()
    for _, e in seas.iterrows():
        r = st_[(st_.site == e.site_code) & (st_.season == e.season_name)].iloc[0]
        assert r.n == e.n and close(r.slope, e.slope) and close(r.p, e.p)


def test_start_year_curve(compute):
    ref = pd.read_csv(RESULTS / "sensitivity_start_year.csv")
    for site, g in ref.groupby("site_code"):
        cur = compute.start_year_curve(0.8, site).set_index("start")
        for _, e in g.iterrows():
            if e.start_year in cur.index:
                assert close(cur.loc[e.start_year, "slope"], e.slope)


def test_station_overview_counts(compute):
    d = compute.load()
    obs = d["obs"].set_index("site_code")
    assert int(obs.n_files.sum()) == 124  # eingefrorene Rohdateien (Manifest)
    cov, stn = d["coverage"], d["stations"].set_index("site_code")
    for site in compute.SITES:
        g = cov[cov.site_code == site]
        assert int((g.n_valid_hours == 0).sum()) == stn.loc[site, "n_months_without_data"]


def test_h3_confirmatory_and_alternatives(compute):
    ref = pd.read_csv(RESULTS / "h3_winter_minus_summer.csv")
    ref = ref[ref.site_code == "BRW"].set_index("method")
    ln1, e = compute.h3_ln1(), ref.loc["LN1: alle Saisons"]
    assert ln1["n_winter"] + ln1["n_summer"] == e.n_seasons
    for col in ["diff", "ci_low", "ci_high", "p"]:
        assert close(ln1[col], e[col]), col
    alt, e = compute.h3_winter_summer(), ref.loc["LN2: gemeinsame Jahre"]
    assert alt["n_common"] == e.n_common
    for col in ["diff", "p", "diffseries_p", "diffseries_hac_p"]:
        assert close(alt[col], e[col]), col
