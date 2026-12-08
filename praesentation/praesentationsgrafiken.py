"""Grafiken im dunklen Folienstil für die LN2-Präsentation.

Gleicher Inhalt wie docs/figures/fig1, fig2, fig4 und fig5, nur andere
Gestaltung (dunkler Hintergrund, Stationsfarben der Folien). Die Grafiken
lesen ausschliesslich vorhandene Daten: die dbt-Marts in polar.duckdb (nur
lesend) und die Ergebnistabellen in docs/results/. Es wird nichts neu
berechnet ausser der Darstellung; Bericht, Dashboard und docs/figures bleiben
unverändert.

Aufruf aus dem Repo-Root:  uv run python praesentation/praesentationsgrafiken.py
Ausgabe:                   praesentation/abbildungen/*.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.formula.api as smf  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, ListedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from analysis import data, trends  # noqa: E402

OUT = ROOT / "praesentation" / "abbildungen"
RESULTS = ROOT / "docs" / "results"
THRESHOLD = 0.8

# Folienfarben (wie LN2_Praesentation.pptx)
BG = "#0C1F30"        # Kartenhintergrund der Folien
TEXT = "#D9E3EC"
MUTED = "#8FA3B5"
GRID = "#1B3A55"
OUTSIDE = "#3B4652"   # neutrales Dunkelgrau: ausserhalb der Messreihe
COLORS = {"BRW": "#5AA9E6", "SUM": "#5CC46A", "SPO": "#FF6B6B"}
NAMES = {"BRW": "Utqiaġvik (BRW)", "SUM": "Summit (SUM)", "SPO": "Südpol (SPO)"}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
    "axes.edgecolor": GRID, "axes.labelcolor": TEXT, "axes.titlecolor": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "text.color": TEXT,
    "legend.frameon": False, "legend.labelcolor": TEXT,
})


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)


def coverage_cmap() -> ListedColormap:
    """Durchgehende Skala 0–1 mit Bruch bei der Schwelle:
    unter 80 % Orange (dunkel = wenige Stunden), ab 80 % Blau bis Cyan."""
    n = 1000
    k = int(n * THRESHOLD)
    below = LinearSegmentedColormap.from_list("unter", ["#7A2408", "#E0661F", "#FFB25C"])(np.linspace(0, 1, k))
    above = LinearSegmentedColormap.from_list("ueber", ["#1D4F91", "#2F8FD0", "#5FE0FF"])(np.linspace(0, 1, n - k))
    cmap = ListedColormap(np.vstack([below, above]))
    cmap.set_bad(OUTSIDE)
    return cmap


def fig_coverage() -> None:
    cov = data.monthly_coverage()
    cmap = coverage_cmap()
    fig, axes = plt.subplots(3, 1, figsize=(6.3, 4.45), sharex=True)
    for ax, site in zip(axes, data.SITE_ORDER):
        g = cov[cov.site_code == site]
        grid = g.pivot(index="month", columns="year", values="coverage").reindex(columns=range(1973, 2027))
        im = ax.imshow(np.ma.masked_invalid(grid.values), aspect="auto", cmap=cmap, vmin=0, vmax=1,
                       extent=[1972.5, 2026.5, 12.5, 0.5], interpolation="nearest")
        n_below = int((g.coverage < THRESHOLD).sum())
        ax.set_yticks([1, 4, 7, 10], ["Jan", "Apr", "Jul", "Okt"], fontsize=10)
        ax.set_title(f"{NAMES[site]}: {n_below} Monate unter 80 %", loc="left", fontsize=11.5, pad=3, fontweight="bold")
        for side in ax.spines.values():
            side.set_visible(False)
    axes[-1].set_xlabel("Jahr (grau = ausserhalb der Messreihe)", fontsize=10.5)
    axes[-1].tick_params(axis="x", labelsize=10)
    cbar = fig.colorbar(im, ax=axes, shrink=0.9, pad=0.02, ticks=[0, 0.2, 0.4, 0.6, 0.8, 1])
    cbar.ax.set_yticklabels(["0 %", "20 %", "40 %", "60 %", "80 %", "100 %"], fontsize=10, color=TEXT)
    cbar.ax.axhline(THRESHOLD, color=TEXT, lw=1.2)
    cbar.set_label("gültige Stunden pro Monat\n(orange = unter 80 %)", fontsize=10)
    cbar.outline.set_visible(False)
    fig.savefig(OUT / "datenabdeckung_dunkel.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_anomalies() -> None:
    annual = data.annual()
    years = trends.matched_years(annual, data.SITE_ORDER)
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    for site in data.SITE_ORDER:
        g = annual[annual.site_code == site].sort_values("year")
        anom = g.t2m_annual_c - g[g.year.isin(years)].t2m_annual_c.mean()
        m = smf.ols("a ~ year", pd.DataFrame({"a": anom, "year": g.year})).fit()
        ax.plot(g.year, anom, "o", ms=3, color=COLORS[site], alpha=0.6)
        ax.plot(g.year, m.predict(pd.DataFrame({"year": g.year})), color=COLORS[site], lw=2.2,
                label=f"{NAMES[site]}: {m.params['year'] * 10:+.2f} °C/Jz (n = {len(g)})")
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_ylabel(f"Anomalie (°C), Mittel {min(years)}–{max(years)}", fontsize=9)
    ax.legend(fontsize=8.5, loc="upper left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "anomalien_trends_dunkel.png", dpi=220)
    plt.close(fig)


def fig_start_year() -> None:
    start = pd.read_csv(RESULTS / "sensitivity_start_year.csv")
    fig, ax = plt.subplots(figsize=(6.6, 2.8))
    for site in data.SITE_ORDER:
        g = start[start.site_code == site]
        ax.plot(g.start_year, g.slope, color=COLORS[site], lw=2.2, label=NAMES[site])
        ax.fill_between(g.start_year, g.ci_low, g.ci_high, color=COLORS[site], alpha=0.18, lw=0)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_xlabel("Startjahr (Ende: letztes vollständiges Jahr, mind. 10 Jahre)", fontsize=9)
    ax.set_ylabel("Trend (°C/Jz), 95 %-KI", fontsize=9)
    ax.legend(fontsize=8.5, loc="upper left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "startjahr_dunkel.png", dpi=220)
    plt.close(fig)


def fig_seasonal() -> None:
    per = pd.read_csv(RESULTS / "h3_seasonal_trends.csv")
    order = ["Winter", "Frühling", "Sommer", "Herbst"]
    fig, ax = plt.subplots(figsize=(5.6, 2.6))
    width = 0.27
    for i, site in enumerate(data.SITE_ORDER):
        g = per[per.site_code == site].set_index("season_name").reindex(order)
        x = np.arange(len(order)) + (i - 1) * width
        ax.bar(x, g.slope, width, color=COLORS[site], label=NAMES[site])
        ax.errorbar(x, g.slope, yerr=[g.slope - g.ci_low, g.ci_high - g.slope],
                    fmt="none", ecolor=TEXT, capsize=2, lw=0.8)
    ax.set_xticks(range(len(order)), order)
    ax.axhline(0, color=MUTED, lw=0.8)
    ax.set_ylabel("Trend (°C/Jz), 95 %-KI", fontsize=9)
    ax.legend(fontsize=8, loc="upper left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "saisontrends_dunkel.png", dpi=220)
    plt.close(fig)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    fig_coverage()
    fig_anomalies()
    fig_start_year()
    fig_seasonal()
    print(f"Grafiken: {OUT.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
