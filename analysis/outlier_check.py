"""Systematische Ausreisserprüfung der bereinigten Stundenwerte (explorativ).

Sucht Einzelwert-Sprünge in staging.stg_noaa_hourly: Ein Stundenwert gilt als
Sprung, wenn er vom Mittel seiner beiden direkten Nachbarstunden um mindestens
eine Schwelle abweicht, während die beiden Nachbarn untereinander nahe beieinander
liegen (höchstens NEIGHBOUR_MAX_DIFF °C). So werden echte Wetterumschwünge, bei
denen sich auch die Nachbarn unterscheiden, nicht mitgezählt.

Die Prüfung liest nur (read_only), ändert weder Rohdaten noch Marts und ersetzt
keinen bestätigenden Test.

Aufruf im Repo-Root:
    uv run python analysis/outlier_check.py

Ausgabe:
    docs/results/outlier_spikes_summary.csv   Anzahl Sprünge je Station und Schwelle
    docs/results/outlier_spikes.csv           alle Sprünge ab der kleinsten Schwelle

Hinweis: Skript mit KI-Unterstützung (Claude) erstellt; gemäss ZHAW-Zitierleitfaden deklarieren.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis import data  # noqa: E402

THRESHOLDS_C = (10.0, 15.0, 20.0)   # Abweichung vom Mittel der Nachbarstunden
NEIGHBOUR_MAX_DIFF = 5.0            # Nachbarn dürfen höchstens so weit auseinanderliegen
OUT_DIR = ROOT / "docs" / "results"

SPIKES_SQL = f"""
with hourly as (
    select
        site_code,
        make_timestamp(year::bigint, month::bigint, day::bigint, hour::bigint, 0, 0.0) as ts,
        temp_2m_c
    from staging.stg_noaa_hourly
    where temp_2m_c is not null
),
neighbours as (
    select
        site_code,
        ts,
        temp_2m_c,
        lag(temp_2m_c)  over w as prev_c,
        lead(temp_2m_c) over w as next_c,
        lag(ts)  over w as prev_ts,
        lead(ts) over w as next_ts
    from hourly
    window w as (partition by site_code order by ts)
)
select
    site_code,
    ts,
    temp_2m_c,
    prev_c,
    next_c,
    round(temp_2m_c - (prev_c + next_c) / 2, 2) as deviation_c
from neighbours
where prev_ts = ts - interval 1 hour
  and next_ts = ts + interval 1 hour
  and abs(prev_c - next_c) <= {NEIGHBOUR_MAX_DIFF}
  and abs(temp_2m_c - (prev_c + next_c) / 2) >= {min(THRESHOLDS_C)}
order by site_code, ts
"""

COUNT_SQL = """
select site_code, count(*) as n_valid
from staging.stg_noaa_hourly
where temp_2m_c is not null
group by site_code
"""


def main() -> None:
    with data.connect() as con:
        spikes = con.sql(SPIKES_SQL).df()
        valid = con.sql(COUNT_SQL).df().set_index("site_code")["n_valid"]

    rows = []
    for site in data.SITE_ORDER:
        dev = spikes.loc[spikes.site_code == site, "deviation_c"].abs()
        row = {"site_code": site, "n_valid_hours": int(valid.get(site, 0))}
        for thr in THRESHOLDS_C:
            row[f"spikes_ge_{int(thr)}c"] = int((dev >= thr).sum())
        rows.append(row)

    import pandas as pd

    summary = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUT_DIR / "outlier_spikes_summary.csv", index=False)
    spikes.to_csv(OUT_DIR / "outlier_spikes.csv", index=False)

    print("Einzelwert-Sprünge gegenüber dem Mittel der Nachbarstunden")
    print(f"(Nachbarn höchstens {NEIGHBOUR_MAX_DIFF} °C auseinander, beide direkt angrenzend)\n")
    print(summary.to_string(index=False))
    top = spikes.reindex(spikes.deviation_c.abs().sort_values(ascending=False).index).head(15)
    print("\nGrösste Sprünge:")
    print(top.to_string(index=False) if len(top) else "keine")
    print(f"\nGeschrieben: {OUT_DIR / 'outlier_spikes_summary.csv'}, {OUT_DIR / 'outlier_spikes.csv'}")


if __name__ == "__main__":
    main()
