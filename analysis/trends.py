"""Trendstatistik für die Jahres- und Saisonmittel (LN2, Transformation Teil 2).

Zweck
    Eine Stelle für alle statistischen Verfahren, damit Notebook, Dashboard
    und das Auswertungsskript (analysis/run_analysis.py) exakt dieselben
    Zahlen liefern. Alle Trends werden in °C pro Jahrzehnt angegeben.

Verfahren und warum
    * OLS (lineare Regression): Steigung und 95 %-Konfidenzintervall, wie in LN1.
    * HAC-Standardfehler (Newey & West 1987): Aufeinanderfolgende Jahre sind
      nicht unabhängig (Autokorrelation). Normale OLS-p-Werte sind dann zu
      optimistisch. HAC korrigiert nur die Unsicherheit, nicht die Steigung.
      Lag-Länge nach der üblichen Faustregel floor(4 · (n/100)^(2/9)).
      Bei Lücken in der Jahresreihe (z. B. Utqiaġvik) wird die Reihenfolge der
      vorhandenen Jahre verwendet; das ist eine Näherung.
      WICHTIG: HAC-Standardfehler sind in kurzen Reihen selbst unzuverlässig
      (eher zu klein, also zu optimistisch). Wir geben sie deshalb erst ab
      HAC_MIN_N = 30 Jahren aus, sonst NaN. Für Summit (14 Jahre) gibt es
      darum bewusst keinen HAC-p-Wert. Die Grenze 30 ist eine pragmatische
      Projektentscheidung, keine allgemein etablierte Schwelle. Ein kleinerer
      HAC-p-Wert macht die Schätzung nicht ungültig; er ist eine Variante.
      Fehlende Kalenderjahre: Lag-1, Durbin-Watson und HAC arbeiten mit der
      Reihenfolge der vorhandenen Jahre und sind bei Lücken Näherungen.
    * Mann-Kendall-Test und Sen-Steigung (Theil-Sen): robust gegen Ausreisser,
      keine Normalverteilungsannahme. Das Konfidenzintervall der Sen-Steigung
      kommt aus scipy.stats.theilslopes und nutzt die echten Jahreszahlen.
    * Mann-Kendall nach Hamed & Rao (1998): korrigiert die Varianz des
      Mann-Kendall-Tests für Autokorrelation. Umsetzung:
      pymannkendall.hamed_rao_modification_test (Varianzkorrektur über die
      signifikanten Autokorrelationen der Ränge der trendbereinigten Reihe).
      Findet es keine signifikante Autokorrelation, ist p gleich wie beim
      Original-Test (bei unseren Jahresreihen SPO und SUM). Bei BRW weicht p
      ab (kleiner, 3.0e-13 statt 2.5e-7); der Schluss p < 0.001 bleibt gleich.
    * Durbin-Watson und Lag-1-Autokorrelation der Residuen: zeigen, ob
      Autokorrelation überhaupt ein Problem ist.

Quellen
    Hamed, K. H., & Rao, A. R. (1998). Journal of Hydrology, 204, 182–196.
        https://doi.org/10.1016/S0022-1694(97)00125-X
    Newey, W. K., & West, K. D. (1987). Econometrica, 55(3), 703–708.
        https://doi.org/10.2307/1913610
    Mann (1945), Kendall (1975), Sen (1968): siehe README, Quellen.

Vergleich zweier Stationen (H2)
    Nur gemeinsame vollständige Jahre (matched years). Zwei Wege:
    1. Interaktionsmodell wie LN1: t ~ year * station; der Koeffizient
       year:station ist die Differenz der Steigungen.
    2. Differenzreihe: pro gemeinsamem Jahr t(Arktis) − t(Südpol), Trend dieser
       Reihe mit HAC. Die Steigung ist bei gleichen Jahren identisch mit (1),
       aber Schwankungen, die beide Stationen gemeinsam haben, fallen heraus,
       und die Autokorrelation wird berücksichtigt.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pymannkendall as mk
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.stattools import durbin_watson

DECADE = 10  # Steigung pro Jahr × 10 = pro Jahrzehnt
ALPHA = 0.05
HAC_MIN_N = 30  # darunter keine HAC-Ergebnisse (siehe Moduldoku)
MIN_COMMON_YEARS = 5  # darunter kein Stationsvergleich


def newey_west_lags(n: int) -> int:
    """Faustregel für die Lag-Länge der HAC-Schätzung (mindestens 1)."""
    return max(1, math.floor(4 * (n / 100) ** (2 / 9)))


def ols_trend(years, values) -> dict:
    """Linearer Trend mit klassischem und HAC-Konfidenzintervall.

    Rückgabe in °C pro Jahrzehnt. `years` darf Lücken haben.
    """
    x = np.asarray(years, dtype=float)
    y = np.asarray(values, dtype=float)
    order = np.argsort(x)
    x, y = x[order], y[order]
    n = len(x)
    X = sm.add_constant(x)

    fit = sm.OLS(y, X).fit()
    lags = newey_west_lags(n)
    if n >= HAC_MIN_N:
        hac = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
        hac_ci, hac_p = hac.conf_int(ALPHA)[1], hac.pvalues[1]
    else:
        hac_ci, hac_p = (np.nan, np.nan), np.nan

    ci = fit.conf_int(ALPHA)[1]
    resid = fit.resid
    lag1 = float(np.corrcoef(resid[:-1], resid[1:])[0, 1]) if n > 3 else float("nan")

    return {
        "n": n,
        "start": int(x.min()),
        "end": int(x.max()),
        "slope": fit.params[1] * DECADE,
        "ci_low": ci[0] * DECADE,
        "ci_high": ci[1] * DECADE,
        "p": fit.pvalues[1],
        "hac_lags": lags,
        "hac_ci_low": hac_ci[0] * DECADE,
        "hac_ci_high": hac_ci[1] * DECADE,
        "hac_p": hac_p,
        "r2": fit.rsquared,
        "resid_lag1": lag1,
        "durbin_watson": float(durbin_watson(resid)),
    }


def robust_trend(years, values) -> dict:
    """Mann-Kendall (original und Hamed-Rao) und Sen-Steigung mit 95 %-KI."""
    x = np.asarray(years, dtype=float)
    y = np.asarray(values, dtype=float)
    order = np.argsort(x)
    x, y = x[order], y[order]

    mk_orig = mk.original_test(y, alpha=ALPHA)
    mk_hr = mk.hamed_rao_modification_test(y, alpha=ALPHA)
    sen, _, sen_low, sen_high = stats.theilslopes(y, x, alpha=1 - ALPHA)

    return {
        "sen_slope": sen * DECADE,
        "sen_ci_low": sen_low * DECADE,
        "sen_ci_high": sen_high * DECADE,
        "mk_tau": mk_orig.Tau,
        "mk_p": mk_orig.p,
        "mk_hr_p": mk_hr.p,
    }


def trend_summary(years, values) -> dict:
    """Alle Verfahren für eine Reihe in einem Dictionary."""
    return {**ols_trend(years, values), **robust_trend(years, values)}


def matched_years(df: pd.DataFrame, sites: list[str], year_col: str = "year") -> list[int]:
    """Jahre, die für ALLE angegebenen Stationen vorhanden sind (sortiert)."""
    sets = [set(df.loc[df.site_code == s, year_col]) for s in sites]
    return sorted(set.intersection(*sets)) if sets else []


def slope_difference(
    df: pd.DataFrame, site_a: str, site_b: str,
    value_col: str = "t2m_annual_c", year_col: str = "year",
) -> dict:
    """Differenz der Trends site_a − site_b auf gemeinsamen Jahren (H2).

    df braucht die Spalten site_code, year_col, value_col und nur gültige Werte.
    """
    years = matched_years(df, [site_a, site_b], year_col)
    if len(years) < MIN_COMMON_YEARS:
        return {"pair": f"{site_a}−{site_b}", "n_common": len(years)}
    d = df[df.site_code.isin([site_a, site_b]) & df[year_col].isin(years)].copy()
    d["is_a"] = (d.site_code == site_a).astype(int)
    d = d.rename(columns={value_col: "t", year_col: "yr"})

    # 1. Interaktionsmodell wie in LN1
    inter = smf.ols("t ~ yr * is_a", d).fit()
    ci = inter.conf_int(ALPHA).loc["yr:is_a"]

    # 2. Differenzreihe (gepaarte Jahre): klassische OLS und, ab HAC_MIN_N, HAC.
    # Gleiche Steigung wie (1), aber andere Unsicherheit: Das Interaktionsmodell
    # schätzt eine gemeinsame Residuenvarianz aus 2n Werten (2n−4 Freiheits-
    # grade) und ignoriert die Paarung; die Differenzreihe nutzt nur n−2
    # Freiheitsgrade, entfernt aber die gemeinsame Jahr-zu-Jahr-Schwankung.
    wide = d.pivot(index="yr", columns="site_code", values="t").sort_index()
    diff = wide[site_a] - wide[site_b]
    diff_trend = ols_trend(diff.index, diff.values)

    return {
        "pair": f"{site_a}−{site_b}",
        "n_common": len(years),
        "start": min(years) if years else None,
        "end": max(years) if years else None,
        "diff": inter.params["yr:is_a"] * DECADE,
        "ci_low": ci.iloc[0] * DECADE,
        "ci_high": ci.iloc[1] * DECADE,
        "p": inter.pvalues["yr:is_a"],
        "diffseries_ci_low": diff_trend["ci_low"],
        "diffseries_ci_high": diff_trend["ci_high"],
        "diffseries_p": diff_trend["p"],
        "diffseries_hac_ci_low": diff_trend["hac_ci_low"],
        "diffseries_hac_ci_high": diff_trend["hac_ci_high"],
        "diffseries_hac_p": diff_trend["hac_p"],
        "diffseries_resid_lag1": diff_trend["resid_lag1"],
    }


def trends_by_site(df: pd.DataFrame, value_col: str = "t2m_annual_c", year_col: str = "year") -> pd.DataFrame:
    """trend_summary für jede Station einer Tabelle (nur gültige Werte übergeben)."""
    rows = []
    for site, g in df.groupby("site_code"):
        if len(g) < 5:  # unter 5 Jahren ist keine Trendaussage sinnvoll
            continue
        rows.append({"site_code": site, **trend_summary(g[year_col], g[value_col])})
    return pd.DataFrame(rows)


def significance_label(p: float) -> str:
    """Kurzer Text für Tabellen und Dashboard."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "–"
    return "signifikant (p < 0.05)" if p < ALPHA else "nicht signifikant"
