#!/usr/bin/env bash
# Führt die ganze Pipeline aus: Ingestion -> Parquet -> dbt (Modelle + Tests)
# -> Python-Tests -> Auswertung (Tabellen und Grafiken für Bericht und Präsentation).
#
# Aufruf aus dem Repo-Root:
#   ./run_pipeline.sh                # alles, lädt neue NOAA-Daten (Internet nötig)
#   ./run_pipeline.sh --skip-ingest  # LN2-Standard: eingefrorener Datenstand
#                                    # (Download 23.10.2026, Parquet im Repo),
#                                    # kein Internet nötig
#
# Bricht beim ersten Fehler ab (set -e), damit kein Schritt auf alten Daten läuft.
set -euo pipefail
cd "$(dirname "$0")"

SKIP_INGEST=false
for arg in "$@"; do
  case "$arg" in
    --skip-ingest) SKIP_INGEST=true ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "Unbekannte Option: $arg (erlaubt: --skip-ingest)" >&2; exit 2 ;;
  esac
done

if [ "$SKIP_INGEST" = true ]; then
  echo "== 1-2/5 übersprungen: verwende versionierte Parquet-Dateien (Stand 23.10.2026)"
  ls data/parquet/noaa_hourly/site=*/data.parquet >/dev/null \
    || { echo "Parquet-Dateien fehlen in data/parquet/noaa_hourly/" >&2; exit 1; }
else
  echo "== 1/5 Ingestion: NOAA-Rohdaten laden (idempotent)"
  uv run python ingest/noaa.py

  echo "== 2/5 Storage: Rohtext nach Parquet"
  uv run python ingest/to_parquet.py
fi

echo "== 3/5 Transformation: dbt build (Modelle + Tests)"
uv run --directory dbt dbt build --profiles-dir .

echo "== 4/5 Tests der Statistikfunktionen (pytest)"
uv run pytest -q

echo "== 5/5 Auswertung: Tabellen nach docs/results/, Grafiken nach docs/figures/"
uv run python -m analysis.run_analysis

echo "Fertig. Dashboard: uv run streamlit run dashboard/app.py"
echo "Analyse-Notebook:  uv run marimo edit notebooks/02_trends_hypothesen.py"
