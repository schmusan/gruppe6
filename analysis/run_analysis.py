"""Finale Auswertung LN2: alle Zahlen und Grafiken für Bericht und Präsentation.

Aufruf (nach `dbt build`):
    uv run python -m analysis.run_analysis

Schreibt
    docs/results/*.csv      Ergebnistabellen (jede Zahl in den Docs stammt von hier)
    docs/results/summary.md lesbare Zusammenfassung der wichtigsten Tabellen
    docs/figures/*.png      Grafiken für Präsentation und Bericht

Bestätigend (wie in LN1 vorab festgelegt) sind nur die Tests von H1–H3 bei der
Referenzschwelle 80 % über den vollen Zeitraum. Alles andere (Schwellen,
gemeinsamer Zeitraum, Startjahre, Zeitfenster) ist explorativ und dient der
Robustheitsprüfung (Feedback Kolloquium 1, Fragen 2 und 3).
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402

from analysis import data, trends  # noqa: E402

RESULTS = data.ROOT / "docs" / "results"
FIGURES = data.ROOT / "docs" / "figures"
REFERENCE_THRESHOLD = 0.8
COLORS = {"BRW": "#1f77b4", "SUM": "#2ca02c", "SPO": "#d62728"}  # wie im Notebook
NAMES = {"BRW": "Utqiaġvik (BRW)", "SUM": "Summit (SUM)", "SPO": "Südpol (SPO)"}
PAIRS = [("BRW", "SPO"), ("SUM", "SPO"), ("BRW", "SUM")]
# Explorative Zeitfenster: ab 1979 (Startjahr von Rantanen et al., 2022),
# 1989–2018 (Zeitraum von Clem et al., 2020, Südpol) und die letzten 30 Jahre.
# Vergleichbarkeit mit den Studien: siehe docs/resultate_ln2.md, Abschnitt 7.
WINDOWS = [(1979, 2025), (1989, 2018), (1996, 2025)]


def _round(df: pd.DataFrame, digits: int = 4) -> pd.DataFrame:
    num = df.select_dtypes("number").columns
    out = df.copy()
    # p-Werte: 4 signifikante Stellen statt 4 Nachkommastellen, damit sehr
    # kleine p-Werte nicht als 0 erscheinen (z. B. 1.234e-08).
    pcols = [c for c in num if c == "p" or c.startswith("p_") or c.endswith("_p")]
    rest = [c for c in num if c not in pcols]
    out[rest] = out[rest].round(digits)
    for c in pcols:
        out[c] = out[c].map(lambda v: float(f"{v:.4g}") if pd.notna(v) else v)
    for col in out.select_dtypes("datetime").columns:
        fmt = "%Y-%m-%d" if col.endswith("_on") else "%Y-%m"
        out[col] = out[col].dt.strftime(fmt)
    return out


def _save(df: pd.DataFrame, name: str) -> pd.DataFrame:
    RESULTS.mkdir(parents=True, exist_ok=True)
    _round(df).to_csv(RESULTS / name, index=False)
    return df


# --------------------------------------------------------------------------
# Tabellen
# --------------------------------------------------------------------------

def baseline(annual: pd.DataFrame) -> pd.DataFrame:
    """H1/FF1: Trends pro Station bei 80 % über den vollen Zeitraum (wie LN1)."""
    return _save(trends.trends_by_site(annual), "h1_trends_reference.csv")


def pairs_reference(annual: pd.DataFrame) -> pd.DataFrame:
    """H2/FF2: Trenddifferenzen auf gemeinsamen Jahren, Schwelle 80 %."""
    rows = [trends.slope_difference(annual, a, b) for a, b in PAIRS]
    return _save(pd.DataFrame(rows), "h2_slope_differences_reference.csv")


def coverage_sensitivity(sens: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Feedback Frage 2: Kennzahlen und Trends je Station und Schwelle."""
    site_rows, pair_rows = [], []
    for thr, g in sens.groupby("coverage_threshold"):
        complete = g[g.is_complete]
        for site, gs in g.groupby("site_code"):
            cs = complete[complete.site_code == site]
            row = {
                "coverage_threshold": thr,
                "site_code": site,
                "n_valid_months": int(gs.n_valid_months.sum()),
                "n_months_in_period": int(gs.n_months_in_period.sum()),
                "n_complete_years": len(cs),
            }
            if len(cs) >= 5:
                row.update(trends.trend_summary(cs.year, cs.t2m_annual_c))
            site_rows.append(row)
        for a, b in PAIRS:
            pair_rows.append({"coverage_threshold": thr, **trends.slope_difference(complete, a, b)})
    sites = _save(pd.DataFrame(site_rows), "sensitivity_coverage_sites.csv")
    pairs = _save(pd.DataFrame(pair_rows), "sensitivity_coverage_pairs.csv")
    return sites, pairs


def year_composition(sens: pd.DataFrame) -> pd.DataFrame:
    """Welche Jahre kommen bei einer Schwelle hinzu oder fallen weg (gegenüber 80 %)?"""
    ref = sens[(sens.coverage_threshold == REFERENCE_THRESHOLD) & sens.is_complete]
    rows = []
    for thr, g in sens[sens.is_complete].groupby("coverage_threshold"):
        if thr == REFERENCE_THRESHOLD:
            continue
        for site in data.SITE_ORDER:
            a = set(g[g.site_code == site].year)
            r = set(ref[ref.site_code == site].year)
            rows.append({
                "coverage_threshold": thr, "site_code": site,
                "years_added": " ".join(map(str, sorted(a - r))),
                "years_removed": " ".join(map(str, sorted(r - a))),
            })
    return _save(pd.DataFrame(rows), "sensitivity_year_composition.csv")


def common_period(annual: pd.DataFrame) -> pd.DataFrame:
    """Feedback Frage 3: alle drei Stationen auf denselben (gemeinsamen) Jahren."""
    years = trends.matched_years(annual, data.SITE_ORDER)
    sub = annual[annual.year.isin(years)]
    out = trends.trends_by_site(sub)
    out.insert(1, "common_years", " ".join(map(str, years)))
    return _save(out, "common_period_trends.csv")


def start_year_sensitivity(annual: pd.DataFrame) -> pd.DataFrame:
    """Trend bis zum letzten vollständigen Jahr für jedes mögliche Startjahr."""
    rows = []
    for site in data.SITE_ORDER:
        g = annual[annual.site_code == site]
        for start in range(int(g.year.min()), int(g.year.max()) - 8):
            gg = g[g.year >= start]
            if len(gg) < 10:  # mindestens 10 vollständige Jahre
                continue
            t = trends.ols_trend(gg.year, gg.t2m_annual_c)
            rows.append({"site_code": site, "start_year": start, **{k: t[k] for k in
                         ["n", "end", "slope", "ci_low", "ci_high", "p", "hac_p"]}})
    return _save(pd.DataFrame(rows), "sensitivity_start_year.csv")


def period_windows(annual: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for start, end in WINDOWS:
        for site in data.SITE_ORDER:
            g = annual[(annual.site_code == site) & annual.year.between(start, end)]
            # Station muss das Fenster abdecken (±3 Jahre), sonst wäre es
            # nur ihre kurze Reihe unter anderem Namen (z. B. Summit ab 2009).
            if len(g) < 10 or g.year.min() > start + 3 or g.year.max() < end - 3:
                continue
            rows.append({"window": f"{start}–{end}", "site_code": site,
                         **trends.trend_summary(g.year, g.t2m_annual_c)})
    return _save(pd.DataFrame(rows), "period_windows.csv")


def seasonal_trends(seasonal: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """H3/FF3: Saisontrends (Schwelle 80 %) und Winter − Sommer in Utqiaġvik."""
    rows = []
    for (site, season), g in seasonal.groupby(["site_code", "season_name"]):
        rows.append({"site_code": site, "season_name": season,
                     **trends.trend_summary(g.season_year, g.t2m_season_c)})
    per_season = _save(pd.DataFrame(rows), "h3_seasonal_trends.csv")

    # Reproduktion LN1: Interaktionsmodell auf ALLEN vollständigen Winter- und
    # Sommersaisons (nicht nur auf gemeinsamen Jahren), wie im LN1-Notebook.
    diffs = []
    for site in data.SITE_ORDER:
        b = seasonal[(seasonal.site_code == site) & seasonal.season_name.isin(["Winter", "Sommer"])]
        b = b.assign(winter=(b.season_name == "Winter").astype(int))
        m = smf.ols("t2m_season_c ~ season_year * winter", b).fit()
        ci = m.conf_int().loc["season_year:winter"]
        diffs.append({"site_code": site, "method": "LN1: alle Saisons",
                      "n_seasons": len(b),  # Anzahl Saisonwerte (Winter + Sommer), keine gemeinsamen Jahre
                      "diff": m.params["season_year:winter"] * 10, "ci_low": ci.iloc[0] * 10,
                      "ci_high": ci.iloc[1] * 10, "p": m.pvalues["season_year:winter"]})

    for site in data.SITE_ORDER:
        s = seasonal[(seasonal.site_code == site) & seasonal.season_name.isin(["Winter", "Sommer"])]
        s = s.assign(site_code=s.season_name)  # slope_difference vergleicht "site_code"
        res = trends.slope_difference(s, "Winter", "Sommer", value_col="t2m_season_c", year_col="season_year")
        diffs.append({"site_code": site, "method": "LN2: gemeinsame Jahre",
                      "n_seasons": 2 * res["n_common"], **res})
    diff = _save(pd.DataFrame(diffs), "h3_winter_minus_summer.csv")
    return per_season, diff


# Verdächtiger Einzelwert Summit 5.6.2014, 19 UTC (+25.0 °C; Nachbarstunden −12 bis −15 °C).
OUTLIER = {"site": "SUM", "year": 2014, "month": 6, "day": 5, "hour": 19}


def outlier_sensitivity(annual: pd.DataFrame) -> pd.DataFrame:
    """Explorativ: Summit-Trend mit und ohne den Einzelwert vom 5.6.2014, 19 UTC.

    Die Rohdaten und die Marts bleiben unverändert. Gleiche Regeln wie dbt:
    Monatsmittel = Mittel der gültigen Stunden (auf 3 Stellen gerundet),
    Monat gültig ab 80 % Abdeckung, Jahresmittel = Mittel der 12 Monatsmittel.
    """
    o = OUTLIER
    h = data.hourly_month(o["site"], o["year"], o["month"])
    hit = (h.day == o["day"]) & (h.hour == o["hour"])
    if hit.sum() != 1:
        raise ValueError("Einzelwert nicht gefunden")
    expected = 30 * 24
    kept = h.loc[~hit, "temp_2m_c"].dropna()
    month_without = round(float(kept.mean()), 3)
    coverage_without = len(kept) / expected

    months = data.monthly_valid(o["site"], o["year"])
    month_with = float(months.loc[months.month == o["month"], "t2m_mean_c"].iloc[0])
    vals = months.set_index("month").t2m_mean_c.copy()
    vals[o["month"]] = month_without
    annual_without = round(float(vals.mean()), 3)

    base = annual[annual.site_code == o["site"]].sort_values("year")
    annual_with = float(base.loc[base.year == o["year"], "t2m_annual_c"].iloc[0])
    alt = base.copy()
    alt.loc[alt.year == o["year"], "t2m_annual_c"] = annual_without
    rows = []
    for label, df, m, a in [("mit Einzelwert (Referenz)", base, month_with, annual_with),
                            ("ohne Einzelwert (explorativ)", alt, month_without, annual_without)]:
        t = trends.ols_trend(df.year, df.t2m_annual_c)
        rows.append({"variant": label, "value_19utc_c": float(h.loc[hit, "temp_2m_c"].iloc[0]) if "mit" in label else None,
                     "june_2014_mean_c": m, "annual_2014_c": a,
                     "june_2014_coverage": round(coverage_without if "ohne" in label else (len(kept) + 1) / expected, 4),
                     "n": t["n"], "slope": t["slope"], "ci_low": t["ci_low"], "ci_high": t["ci_high"], "p": t["p"]})
    return _save(pd.DataFrame(rows), "sensitivity_summit_outlier.csv")


# --------------------------------------------------------------------------
# Grafiken
# --------------------------------------------------------------------------

def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e5e5e5", lw=0.6)


def fig_coverage(cov: pd.DataFrame) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(11, 6.2), sharex=True)
    for ax, site in zip(axes, data.SITE_ORDER):
        g = cov[cov.site_code == site]
        grid = g.pivot(index="month", columns="year", values="coverage")
        grid = grid.reindex(columns=range(1973, 2027))
        im = ax.imshow(grid.values, aspect="auto", cmap="viridis", vmin=0, vmax=1,
                       extent=[1972.5, 2026.5, 12.5, 0.5], interpolation="nearest")
        below = g[g.coverage < REFERENCE_THRESHOLD]
        ax.scatter(below.year, below.month, marker="s", s=14, facecolors="none",
                   edgecolors="#d62728", linewidths=0.8)
        ax.set_yticks([1, 4, 7, 10], ["Jan", "Apr", "Jul", "Okt"])
        ax.set_title(f"{NAMES[site]}: {len(below)} Monate unter 80 % (rot umrandet)", loc="left", fontsize=10)
        ax.set_facecolor("#f0f0f0")
    axes[-1].set_xlabel("Jahr (grau = ausserhalb der Messreihe)")
    cbar = fig.colorbar(im, ax=axes, shrink=0.8, pad=0.01)
    cbar.set_label("Anteil gültiger Stunden")
    fig.suptitle("Datenabdeckung pro Monat (Schwelle für gültige Monate: 80 %)", x=0.01, ha="left")
    fig.savefig(FIGURES / "fig1_datenabdeckung.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig_anomalies(annual: pd.DataFrame) -> None:
    years = trends.matched_years(annual, data.SITE_ORDER)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for site in data.SITE_ORDER:
        g = annual[annual.site_code == site].sort_values("year")
        ref = g[g.year.isin(years)].t2m_annual_c.mean()
        anom = g.t2m_annual_c - ref
        m = smf.ols("a ~ year", pd.DataFrame({"a": anom, "year": g.year})).fit()
        ax.plot(g.year, anom, "o", ms=3.5, color=COLORS[site], alpha=0.55)
        ax.plot(g.year, m.predict(pd.DataFrame({"year": g.year})), color=COLORS[site], lw=2,
                label=f"{NAMES[site]}: {m.params['year'] * 10:+.2f} °C/Jz (n = {len(g)})")
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_ylabel(f"Anomalie (°C) zum Mittel {min(years)}–{max(years)}")
    ax.set_title("Jahresmittel als Anomalie, nur vollständige Jahre (Schwelle 80 %)", loc="left")
    ax.legend(frameon=False, fontsize=9)
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig2_anomalien_trends.png", dpi=150)
    plt.close(fig)


def fig_sensitivity(sites: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4))
    offs = {"BRW": -0.006, "SUM": 0, "SPO": 0.006}
    for site in data.SITE_ORDER:
        g = sites[(sites.site_code == site) & sites.slope.notna()]
        x = g.coverage_threshold + offs[site]
        ax1.errorbar(x, g.slope, yerr=[g.slope - g.ci_low, g.ci_high - g.slope], fmt="o-",
                     color=COLORS[site], capsize=3, label=NAMES[site])
        ax2.plot(g.coverage_threshold, g.n_complete_years, "o-", color=COLORS[site], label=NAMES[site])
    ax1.axhline(0, color="grey", lw=0.8)
    ax1.axvline(0.8, color="grey", ls=":", lw=1)
    ax1.set_xlabel("Mindestabdeckung pro Monat")
    ax1.set_ylabel("Trend (°C pro Jahrzehnt), 95 %-KI (OLS)")
    ax1.set_title("Trend je Schwelle", loc="left")
    ax2.axvline(0.8, color="grey", ls=":", lw=1)
    ax2.set_xlabel("Mindestabdeckung pro Monat")
    ax2.set_ylabel("vollständige Jahre")
    ax2.set_title("Stichprobe je Schwelle", loc="left")
    for ax in (ax1, ax2):
        ax.set_xticks([0.6, 0.7, 0.8, 0.9, 0.95])
        _style(ax)
    ax2.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig3_sensitivitaet_schwelle.png", dpi=150)
    plt.close(fig)


def fig_start_year(start: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 4))
    for site in data.SITE_ORDER:
        g = start[start.site_code == site]
        ax.plot(g.start_year, g.slope, color=COLORS[site], lw=2, label=NAMES[site])
        ax.fill_between(g.start_year, g.ci_low, g.ci_high, color=COLORS[site], alpha=0.12)
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_xlabel("Startjahr (Ende: letztes vollständiges Jahr, mind. 10 Jahre)")
    ax.set_ylabel("Trend (°C pro Jahrzehnt), 95 %-KI")
    ax.set_title("Wie stark hängt der Trend vom Beginn der Reihe ab?", loc="left")
    ax.legend(frameon=False, fontsize=9)
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig4_startjahr.png", dpi=150)
    plt.close(fig)


def fig_seasonal(per_season: pd.DataFrame) -> None:
    order = ["Winter", "Frühling", "Sommer", "Herbst"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    width = 0.27
    for i, site in enumerate(data.SITE_ORDER):
        g = per_season[per_season.site_code == site].set_index("season_name").reindex(order)
        x = np.arange(len(order)) + (i - 1) * width
        ax.bar(x, g.slope, width, color=COLORS[site], label=NAMES[site])
        ax.errorbar(x, g.slope, yerr=[g.slope - g.ci_low, g.ci_high - g.slope],
                    fmt="none", ecolor="#444", capsize=2, lw=0.8)
    ax.set_xticks(range(len(order)), order)
    ax.axhline(0, color="grey", lw=0.8)
    ax.set_ylabel("Trend (°C pro Jahrzehnt), 95 %-KI")
    ax.set_title("Saisontrends (Jahreszeiten nach Hemisphäre benannt)", loc="left")
    ax.legend(frameon=False, fontsize=9)
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig5_saisontrends.png", dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------
# Zusammenfassung
# --------------------------------------------------------------------------

def _fmt_table(df: pd.DataFrame, cols: dict[str, str], digits: int = 2) -> str:
    d = df[list(cols)].rename(columns=cols)
    head = "| " + " | ".join(d.columns) + " |\n| " + " | ".join("---" for _ in d.columns) + " |\n"
    lines = []
    pcol = [k == "p" or k.startswith("p_") or k.endswith("_p") for k in cols]
    ints = {"n", "n_common", "n_seasons", "start", "end", "n_valid_months", "n_complete_years"}
    icol = [k in ints for k in cols]
    for _, r in d.iterrows():
        cells = []
        for v, is_p, is_i in zip(r, pcol, icol):
            if isinstance(v, (float, np.floating)) and np.isnan(v):
                cells.append("–")
            elif is_i:
                cells.append(str(int(v)))
            elif is_p and v < 0.001:
                cells.append("< 0.001")  # sehr kleine p-Werte nie als 0 darstellen
            elif isinstance(v, (float, np.floating)):
                cells.append(f"{v:.{digits}f}" if abs(v) >= 0.001 else f"{v:.4f}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return head + "\n".join(lines) + "\n"


def write_summary(h1, h2, sens_sites, sens_pairs, common, windows, per_season, h3diff, overview, outlier) -> None:
    p = lambda col: {col: col}  # noqa: E731
    trend_cols = {"site_code": "Station", "n": "n", "start": "von", "end": "bis",
                  "slope": "OLS °C/Jz", "ci_low": "KI unten", "ci_high": "KI oben", "p": "p (OLS)",
                  "hac_p": "p (HAC)", "sen_slope": "Sen °C/Jz", "mk_p": "p (MK)", "mk_hr_p": "p (MK Hamed-Rao)",
                  "resid_lag1": "Lag-1-Autokorr."}
    text = [
        "# Ergebnisse LN2 (automatisch erzeugt)\n",
        "Erzeugt von `analysis/run_analysis.py` aus `polar.duckdb` (dbt-Marts). Nicht von Hand bearbeiten.",
        "Trends in °C pro Jahrzehnt, 95 %-Konfidenzintervall (KI) aus OLS. HAC = Newey-West-Standardfehler,",
        "MK = Mann-Kendall. HAC erst ab 30 Jahren (sonst –). Bestätigende Tests: H1–H3 bei 80 % über den vollen Zeitraum. Alles andere ist explorativ.\n",
        "## Stationen und Datenlage (Schwelle 80 %)\n",
        _fmt_table(overview, {"site_code": "Station", "first_month": "erster Monat", "last_month": "letzter Monat",
                              "n_months_in_period": "Monate", "n_valid_months": "gültige Monate",
                              "n_months_below_threshold": "unter Schwelle",
                              "n_months_without_data": "ohne Daten", "share_valid_hours": "Anteil gültige Stunden",
                              "n_complete_years": "vollst. Jahre", "first_complete_year": "erstes",
                              "last_complete_year": "letztes"}),
        "## H1: Trend pro Station (Referenz 80 %, voller Zeitraum)\n",
        _fmt_table(h1, trend_cols, 3),
        "## H2: Differenz der Trends auf gemeinsamen Jahren (Referenz 80 %)\n",
        _fmt_table(h2, {"pair": "Paar", "n_common": "gem. Jahre", "start": "von", "end": "bis",
                        "diff": "Differenz °C/Jz", "ci_low": "KI unten", "ci_high": "KI oben", "p": "p (Interaktion)",
                        "diffseries_p": "p (Differenzreihe, OLS)", "diffseries_hac_p": "p (Differenzreihe, HAC)"}, 3),
        "## Sensitivität: Mindestabdeckung pro Station\n",
        _fmt_table(sens_sites, {"coverage_threshold": "Schwelle", "site_code": "Station",
                                "n_valid_months": "gültige Monate", "n_complete_years": "vollst. Jahre",
                                "start": "von", "end": "bis", "slope": "OLS °C/Jz", "ci_low": "KI unten",
                                "ci_high": "KI oben", "p": "p (OLS)", "hac_p": "p (HAC)", "mk_p": "p (MK)",
                                "mk_hr_p": "p (MK HR)"}, 3),
        "## Sensitivität: Mindestabdeckung pro Stationspaar\n",
        _fmt_table(sens_pairs, {"coverage_threshold": "Schwelle", "pair": "Paar", "n_common": "gem. Jahre",
                                "diff": "Differenz °C/Jz", "ci_low": "KI unten", "ci_high": "KI oben",
                                "p": "p (Interaktion)", "diffseries_hac_p": "p (HAC)"}, 3),
        "## Gemeinsamer Zeitraum aller drei Stationen (80 %)\n",
        f"Gemeinsame vollständige Jahre: {common.common_years.iloc[0]}\n",
        _fmt_table(common, trend_cols, 3),
        "## Zeitfenster (explorativ)\n",
        _fmt_table(windows, {"window": "Fenster", **trend_cols}, 3),
        "## H3: Saisontrends (80 %)\n",
        _fmt_table(per_season, {"site_code": "Station", "season_name": "Saison", "n": "n", "slope": "OLS °C/Jz",
                                "ci_low": "KI unten", "ci_high": "KI oben", "p": "p (OLS)", "hac_p": "p (HAC)",
                                "mk_p": "p (MK)"}, 3),
        "## H3: Winter minus Sommer\n",
        "Saisonwerte = Zahl der Winter- plus Sommerwerte im Modell; gemeinsame Jahre = Jahre mit gültigem "
        "Winter und Sommer (nur LN2). KI und p der ersten Spalten: Interaktionsmodell. Gleiche Steigung, "
        "andere Unsicherheit bei der Differenzreihe (gepaarte Jahre, n−2 Freiheitsgrade).\n",
        _fmt_table(h3diff, {"site_code": "Station", "method": "Methode", "n_seasons": "Saisonwerte",
                            "n_common": "gem. Jahre", "diff": "Differenz °C/Jz",
                            "ci_low": "KI unten", "ci_high": "KI oben", "p": "p (Interaktion)",
                            "diffseries_ci_low": "KI unten (Differenzreihe)",
                            "diffseries_ci_high": "KI oben (Differenzreihe)",
                            "diffseries_p": "p (Differenzreihe, OLS)",
                            "diffseries_hac_p": "p (Differenzreihe, HAC)"}, 3),
        "## Explorativ: Summit-Einzelwert 5.6.2014, 19 UTC (+25.0 °C)\n",
        "Rohdaten und Marts unverändert; nur diese Rechnung lässt den Wert weg.\n",
        _fmt_table(outlier, {"variant": "Variante", "june_2014_mean_c": "Juni 2014 °C",
                             "annual_2014_c": "Jahr 2014 °C", "n": "n", "slope": "OLS °C/Jz",
                             "ci_low": "KI unten", "ci_high": "KI oben", "p": "p (OLS)"}, 4),
    ]
    del p
    (RESULTS / "summary.md").write_text("\n".join(text), encoding="utf-8")


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    annual = data.annual()  # LN1-Referenz (80 %), aus mart_annual_temp
    sens = data.annual_sensitivity()
    cov = data.monthly_coverage()
    overview = data.stations()
    seasonal = data.seasonal()

    h1 = baseline(annual)
    h2 = pairs_reference(annual)
    sens_sites, sens_pairs = coverage_sensitivity(sens)
    year_composition(sens)
    common = common_period(annual)
    start = start_year_sensitivity(annual)
    windows = period_windows(annual)
    per_season, h3diff = seasonal_trends(seasonal)
    outlier = outlier_sensitivity(annual)
    _save(overview, "station_overview.csv")

    fig_coverage(cov)
    fig_anomalies(annual)
    fig_sensitivity(sens_sites)
    fig_start_year(start)
    fig_seasonal(per_season)
    write_summary(h1, h2, sens_sites, sens_pairs, common, windows, per_season, h3diff, overview, outlier)
    print(f"Ergebnisse: {RESULTS.relative_to(data.ROOT)}/, Grafiken: {FIGURES.relative_to(data.ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
