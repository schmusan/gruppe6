"""Unit-Tests der Trendstatistik mit synthetischen Reihen (Ergebnis bekannt).

Ausführen: uv run pytest
"""

import numpy as np
import pandas as pd
import pytest

from analysis import trends


def test_exact_linear_trend():
    # y = 0.05 °C pro Jahr = 0.5 °C pro Jahrzehnt, ohne Rauschen
    years = np.arange(1980, 2021)
    res = trends.trend_summary(years, 0.05 * (years - 1980))
    assert res["slope"] == pytest.approx(0.5)
    assert res["sen_slope"] == pytest.approx(0.5)
    assert res["n"] == 41 and res["start"] == 1980 and res["end"] == 2020


def test_gaps_use_real_years():
    # Fehlende Jahre dürfen die Steigung nicht verändern (x = echte Jahreszahl)
    years = np.array([1980, 1981, 1985, 1990, 1991, 2000, 2010])
    res = trends.ols_trend(years, 0.1 * years)
    assert res["slope"] == pytest.approx(1.0)


def test_unsorted_input_is_sorted():
    years = np.array([2005, 2001, 2003, 2002, 2004, 2000])
    vals = 2 * years
    assert trends.ols_trend(years, vals)["slope"] == pytest.approx(20.0)


def test_noise_without_trend_not_significant():
    rng = np.random.default_rng(42)
    years = np.arange(1980, 2020)
    res = trends.trend_summary(years, rng.normal(0, 1, len(years)))
    assert res["p"] > 0.05 and res["mk_p"] > 0.05
    assert res["ci_low"] < 0 < res["ci_high"]


def test_ci_contains_true_slope_and_hac_reported():
    rng = np.random.default_rng(1)
    years = np.arange(1978, 2026)
    res = trends.ols_trend(years, 0.03 * years + rng.normal(0, 0.5, len(years)))
    assert res["ci_low"] < 0.3 < res["ci_high"]
    assert res["hac_lags"] == trends.newey_west_lags(len(years))
    assert res["hac_ci_low"] < res["slope"] < res["hac_ci_high"]


def test_hac_suppressed_for_short_series():
    years = np.arange(2009, 2023)  # 14 Jahre wie Summit
    res = trends.ols_trend(years, 0.1 * years + np.sin(years))
    assert np.isnan(res["hac_p"]) and not np.isnan(res["p"])


def test_slope_difference_too_few_common_years():
    df = pd.DataFrame({"site_code": ["A"] * 3 + ["B"] * 3, "year": [1, 2, 3] * 2, "t2m_annual_c": [1.0] * 6})
    res = trends.slope_difference(df, "A", "B")
    assert res["n_common"] == 3 and "diff" not in res


def test_newey_west_lags():
    assert trends.newey_west_lags(14) == 2
    assert trends.newey_west_lags(34) == 3
    assert trends.newey_west_lags(3) >= 1


def test_slope_difference_matched_years():
    # A: 1.0 °C/Jz, B: 0.2 °C/Jz -> Differenz 0.8. B hat zusätzliche Jahre,
    # die NICHT in den Vergleich eingehen dürfen.
    rng = np.random.default_rng(7)
    ya = np.arange(1990, 2020)
    yb = np.arange(1980, 2025)
    df = pd.concat([
        pd.DataFrame({"site_code": "A", "year": ya, "t2m_annual_c": 0.1 * ya + rng.normal(0, 0.05, len(ya))}),
        pd.DataFrame({"site_code": "B", "year": yb, "t2m_annual_c": 0.02 * yb + rng.normal(0, 0.05, len(yb))}),
    ])
    res = trends.slope_difference(df, "A", "B")
    assert res["n_common"] == 30 and res["start"] == 1990 and res["end"] == 2019
    assert res["diff"] == pytest.approx(0.8, abs=0.05)
    assert res["p"] < 0.001 and res["diffseries_hac_p"] < 0.001


def test_matched_years():
    df = pd.DataFrame({"site_code": ["A", "A", "B", "B", "C"], "year": [1, 2, 2, 3, 2]})
    assert trends.matched_years(df, ["A", "B", "C"]) == [2]


def test_diffseries_same_slope_other_uncertainty():
    # Gleiche Steigungsdifferenz im Interaktionsmodell und in der gepaarten
    # Differenzreihe; nur die Unsicherheit (KI, p) darf sich unterscheiden.
    rng = np.random.default_rng(3)
    yrs = np.arange(1980, 2015)
    common = rng.normal(0, 1.0, len(yrs))  # gemeinsame Jahresschwankung
    df = pd.concat([
        pd.DataFrame({"site_code": "A", "year": yrs, "t2m_annual_c": 0.05 * yrs + common + rng.normal(0, 0.2, len(yrs))}),
        pd.DataFrame({"site_code": "B", "year": yrs, "t2m_annual_c": 0.01 * yrs + common + rng.normal(0, 0.2, len(yrs))}),
    ])
    res = trends.slope_difference(df, "A", "B")
    d = df.pivot(index="year", columns="site_code", values="t2m_annual_c")
    direct = trends.ols_trend(d.index, (d.A - d.B).values)
    assert res["diff"] == pytest.approx(direct["slope"])
    assert res["diffseries_p"] == pytest.approx(direct["p"])
    assert res["diffseries_ci_low"] == pytest.approx(direct["ci_low"])
    # Paarung entfernt die gemeinsame Schwankung -> engeres KI als im Interaktionsmodell
    assert (res["diffseries_ci_high"] - res["diffseries_ci_low"]) < (res["ci_high"] - res["ci_low"])
