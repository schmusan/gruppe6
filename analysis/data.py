"""Lesezugriff auf die dbt-Marts in polar.duckdb (Serving-Schicht).

Das Dashboard, das Notebook und analysis/run_analysis.py lesen ausschliesslich
über diese Funktionen. Geschrieben wird nie (read_only=True), die Datenbank
erzeugt allein `dbt build`.

Pfad: Umgebungsvariable POLAR_DB, sonst polar.duckdb im Repo-Root.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SITE_ORDER = ["BRW", "SUM", "SPO"]


def db_path() -> Path:
    return Path(os.environ.get("POLAR_DB", ROOT / "polar.duckdb"))


def connect() -> duckdb.DuckDBPyConnection:
    path = db_path()
    if not path.exists():
        raise FileNotFoundError(
            f"{path} fehlt. Zuerst die Pipeline ausführen: ./run_pipeline.sh --skip-ingest"
        )
    return duckdb.connect(str(path), read_only=True)


def _query(sql: str) -> pd.DataFrame:
    with connect() as con:
        return con.sql(sql).df()


def stations() -> pd.DataFrame:
    """Eine Zeile pro Station: Lage, Höhe, Messdauer, Lücken (mart_station_overview)."""
    return _query("select * from marts.mart_station_overview")


def monthly_coverage() -> pd.DataFrame:
    """Lückenloser Monatskalender mit Abdeckung (mart_monthly_coverage)."""
    return _query("select * from marts.mart_monthly_coverage order by site_code, month_start")


def annual_sensitivity() -> pd.DataFrame:
    """Jahresmittel pro Station × Schwelle × Jahr (mart_annual_temp_sensitivity)."""
    return _query(
        "select * from marts.mart_annual_temp_sensitivity order by site_code, coverage_threshold, year"
    )


def annual(threshold: float | None = None) -> pd.DataFrame:
    """Vollständige Jahre einer Schwelle (Standard: LN1-Referenz aus mart_annual_temp)."""
    if threshold is None:
        return _query(
            "select site_code, year, t2m_annual_c, t2m_anomaly_c from marts.mart_annual_temp "
            "where is_complete order by site_code, year"
        )
    df = annual_sensitivity()
    df = df[(df.coverage_threshold.round(4) == round(threshold, 4)) & df.is_complete]
    return df[["site_code", "year", "t2m_annual_c"]].reset_index(drop=True)


def hourly_month(site: str, year: int, month: int) -> pd.DataFrame:
    """Bereinigte Stundenwerte eines Monats (staging.stg_noaa_hourly), nur lesend."""
    return _query(
        "select site_code, year, month, day, hour, temp_2m_c from staging.stg_noaa_hourly "
        f"where site_code = '{site}' and year = {int(year)} and month = {int(month)} order by day, hour"
    )


def monthly_valid(site: str, year: int) -> pd.DataFrame:
    """Monatsmittel eines Stationsjahres (mart_monthly_temp)."""
    return _query(
        "select month, t2m_mean_c, is_valid from marts.mart_monthly_temp "
        f"where site_code = '{site}' and year = {int(year)} order by month"
    )


def observation_summary() -> pd.DataFrame:
    """Rohdateien, Stundenzeilen und gültige 2-m-Temperaturen je Station (staging.stg_noaa_hourly)."""
    return _query(
        "select site_code, count(distinct source_file) as n_files, count(*) as n_rows, "
        "count(temp_2m_c) as n_valid_temp, min(year) as first_year, max(year) as last_year "
        "from staging.stg_noaa_hourly group by site_code order by site_code"
    )


def seasonal() -> pd.DataFrame:
    """Vollständige Saisons (alle drei Monate gültig, Schwelle 0.8)."""
    return _query(
        "select site_code, season_year, season_code, season_name, t2m_season_c "
        "from marts.mart_seasonal_temp where is_complete order by site_code, season_year"
    )
