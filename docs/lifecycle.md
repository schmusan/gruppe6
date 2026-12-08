# Finaler Data Engineering Lifecycle (LN2)

Data Engineering HS26 · Gruppe 6. Grundlage: Reis & Housley (2022), fünf Phasen und sechs Undercurrents. Dieses Dokument beschreibt, wie jede Phase und jeder Undercurrent **in unserem Projekt** umgesetzt ist, mit Verweis auf die Dateien.

## Architektur

```mermaid
flowchart LR
    subgraph G[Generation]
        NOAA["NOAA GML Observatorien<br/>BRW · SUM · SPO<br/>Stundenwerte, Textdateien"]
    end
    subgraph I[Ingestion]
        ING["ingest/noaa.py<br/>Download pro Station × Jahr<br/>Retry, idempotent, SHA-256-Manifest"]
    end
    subgraph S[Storage]
        RAW[("data/raw/noaa/<br/>124 Rohdateien + _manifest.csv<br/>eingefroren 23.10.2026")]
        PQ[("data/parquet/noaa_hourly/<br/>Parquet, zstd, pro Station")]
        DB[("polar.duckdb<br/>wird von dbt erzeugt")]
    end
    subgraph T[Transformation]
        STG["dbt staging<br/>stg_noaa_hourly<br/>Fehlcodes, Plausibilität, Duplikate"]
        MART["dbt marts<br/>monthly · annual · seasonal<br/>monthly_coverage · annual_sensitivity · station_overview"]
        AN["analysis/trends.py<br/>run_analysis.py"]
    end
    subgraph SV[Serving]
        DASH["Streamlit-Dashboard<br/>dashboard/app.py"]
        DOCK["Docker-Image<br/>Dockerfile"]
        REP["docs/results/*.csv<br/>docs/figures/*.png"]
    end
    NOAA -->|HTTPS| ING --> RAW -->|ingest/to_parquet.py| PQ --> STG --> MART --> DB
    DB --> AN --> REP
    DB --> DASH
    DASH --- DOCK
```

Ablauf mit einem Befehl: `./run_pipeline.sh` (mit Download) oder `./run_pipeline.sh --skip-ingest` (eingefrorener Datenstand, ohne Internet).

## Phasen

| Phase | Umsetzung | Dateien | Entscheide und Begründung |
| --- | --- | --- | --- |
| **Generation** | Die NOAA-Observatorien messen stündlich Wind, Druck, Temperatur (2 m, 10 m, Mastspitze), Feuchte und Niederschlag. Wir verwenden die 2-m-Temperatur. | extern: gml.noaa.gov | Quellsystem ausserhalb unserer Kontrolle: Format, Fehlcodes und Lücken müssen wir so nehmen, wie sie kommen. Darum prüfen wir an der Quelle (Fehlcode beim Wind weicht von der Doku ab). |
| **Ingestion** | Batch-Download pro Station und Jahr aus dem Verzeichnis-Listing, 4 Versuche mit Backoff, atomares Schreiben, Überspringen unveränderter Jahre (Hash-Vergleich), Manifest mit Grösse, Zeilen, SHA-256 und Download-Zeit. | `ingest/noaa.py`, `data/raw/noaa/_manifest.csv` | Batch statt Streaming: Die Quelle liefert Jahresdateien, unsere Fragen betreffen Jahrzehnte. Für LN2 ist der Stand vom 23.10.2026 **eingefroren**, damit alle Zahlen reproduzierbar bleiben (`--skip-ingest`). |
| **Storage** | Drei Schichten: Rohtext unverändert (Nachvollziehbarkeit), Parquet pro Station (11× kleiner, 96× schneller abfragbar), DuckDB als Analyse-Datenbank. | `ingest/to_parquet.py`, `docs/storage_evaluation.md`, `data/parquet/` | Ein Server wäre bei rund 1 Mio. Zeilen Overhead ohne Nutzen. Die Datenbank wird nicht versioniert, sie entsteht jederzeit neu aus Parquet. |
| **Transformation** | dbt-Modelle von der Stunde bis zum Jahr. Staging: Fehlcodes → NULL, Plausibilität, Deduplizierung. Marts: Monats-, Jahres- und Saisonmittel mit Abdeckungsregel. **Neu in LN2:** lückenloser Monatskalender, Jahresmittel für fünf Schwellen, Stationsübersicht für das Serving. Statistik in Python. | `dbt/models/`, `dbt/tests/`, `analysis/` | Monatsmittel vor Jahresmittel, damit Lücken das Jahr nicht verzerren. Schwellen als dbt-Variable, damit dbt die einzige Quelle der Wahrheit bleibt. |
| **Serving** | Streamlit-Dashboard für die definierte Zielgruppe, ausgeliefert als Docker-Image. Dazu Ergebnistabellen und Grafiken für Bericht und Präsentation. | `dashboard/app.py`, `Dockerfile`, `docs/serving.md`, `docs/results/`, `docs/figures/` | Option A (Analytik). Das Dashboard liest nur die Marts und rechnet Trends live mit demselben Code wie der Bericht. |

## Undercurrents

### 1. Security

- **Keine Geheimnisse:** Die NOAA-Daten sind öffentlich, es gibt keine API-Schlüssel, Passwörter oder Tokens im Code, im Image oder in der Konfiguration. `.dockerignore` hält `.git`, Rohdaten und lokale Dateien aus dem Image.
- **Least Privilege:** Der Container läuft als Benutzer `app` ohne Root-Rechte. Das Dashboard öffnet die Datenbank nur lesend (`read_only=True` in `analysis/data.py`), es kann keine Daten verändern.
- **Integrität:** Jede Rohdatei hat einen SHA-256-Hash im Manifest. Eine veränderte Datei wird erkannt und neu geladen.
- **Datenschutz:** keine Personendaten. Streamlit sendet keine Nutzungsstatistik (`.streamlit/config.toml`, `gatherUsageStats = false`).
- **Angriffsfläche:** Das Dashboard hat keine Eingabefelder, die in SQL gelangen. Alle Abfragen sind fest im Code, Filter wirken auf bereits geladene Tabellen.
- **Grenze:** Das Dashboard hat keine Anmeldung. Für öffentliche, frei verfügbare Daten ist das angemessen; vor einem Betrieb im Internet bräuchte es HTTPS über einen Reverse Proxy.

### 2. Data Management

- **Herkunft (Lineage):** Rohdatei → `source_file` in jeder Parquet-Zeile → dbt-Modelle mit `ref()`. `dbt docs generate` zeigt den Graphen.
- **Metadaten:** Manifest (Download-Zeit, Hash), Spaltenbeschreibungen in `_sources.yml`, `_staging.yml`, `_marts.yml`, Stationsstammdaten im Seed `stations.csv` mit `metadata_verified = true`, Prüfdatum (8.12.2026) und Quellen-URL des NOAA-GML-Stationsverzeichnisses pro Station.
- **Datenqualität:** 36 dbt-Tests, darunter Grain-Tests, Fehlcode-Test, Wertebereich der Abdeckung, lückenloser Monatskalender, «fehlender Monat ist nie 0 °C», Monotonie der Schwellen und Übereinstimmung mit LN1.
- **Zitierung und Lizenz:** NOAA verlangt die Angabe von Station, Zeitraum und Download-Datum (README, Abschnitt «Zitierung der Daten»).

### 3. DataOps

- **Automatisierte Tests in jedem Lauf:** `run_pipeline.sh` bricht ab, wenn ein dbt-Test oder ein Python-Test fehlschlägt. Der Docker-Build führt `dbt build` mit allen Tests aus; ein fehlerhafter Datenstand ergibt kein Image.
- **CI:** `.github/workflows/ci.yml` führt bei jedem Push `dbt build`, `pytest` und die Auswertung auf dem eingefrorenen Datenstand aus.
- **Beobachtbarkeit:** Ingestion-Log (`_ingest.log`), dbt-Ausgabe mit Testergebnissen, Healthcheck im Container (`/_stcore/health`).
- **Reproduzierbarkeit:** Die Regressionsprüfung gegen LN1 ist als dbt-Test (`assert_sensitivity_matches_annual`) eingebaut.

### 4. Data Architecture

- **Schichten:** raw (Text) → Parquet → staging → marts → Serving. Jede Schicht hat einen klaren Grain (Station × Stunde, × Monat, × Jahr, × Schwelle × Jahr).
- **Entkopplung:** Das Dashboard kennt nur die Marts, nicht die Rohdaten. Eine Änderung der Bereinigung wirkt automatisch bis ins Dashboard.
- **Single Source of Truth:** Abdeckungsregel und Schwellen sind in dbt definiert (`dbt_project.yml`), die Statistik in `analysis/trends.py`. Notebook, Dashboard und Bericht teilen beides, es gibt keine zweite Implementierung.
- **Skalierbarkeit:** Weitere Stationen = neue Parquet-Partition und eine Zeile im Seed. Minutenwerte (rund 60× mehr Zeilen) wären mit DuckDB und Parquet nach unserer Einschätzung auf einem Laptop noch machbar; getestet haben wir das nicht. Gemessen ist nur die Effizienz bei der heutigen Datenmenge: Pipeline-Lauf 159.7 s unter Windows, Parquet rund 91 % kleiner als der Rohtext (siehe `docs/storage_evaluation.md`).
- **Reversibilität:** Alle Schritte sind deterministisch und wiederholbar. Rohdaten werden nie überschrieben, ohne dass das Manifest es festhält.

### 5. Orchestration

- `run_pipeline.sh` führt die Schritte in fester Reihenfolge aus (Ingestion → Parquet → dbt → pytest → Auswertung) und bricht beim ersten Fehler ab (`set -euo pipefail`).
- Innerhalb der Transformation bestimmt dbt die Reihenfolge aus den Abhängigkeiten (`ref()`).
- Ein Scheduler (z. B. cron, Airflow, Dagster) ist bewusst nicht im Einsatz: Die Quelle ändert sich jährlich, und für LN2 ist der Datenstand eingefroren. Für einen laufenden Betrieb würde ein monatlicher Lauf ohne `--skip-ingest` genügen.

### 6. Software Engineering

- **Versionierung:** Git, Branches pro Abgabe (`abgabe` für LN1 bleibt unverändert).
- **Abhängigkeiten:** `pyproject.toml` und `uv.lock` (exakte Versionen), dieselbe uv-Version im Docker-Image.
- **Wiederverwendung:** ein gemeinsames Modul für Statistik (`analysis/trends.py`) und Datenzugriff (`analysis/data.py`).
- **Tests:** 36 dbt-Tests, 11 pytest-Tests mit synthetischen Reihen (bekanntes Ergebnis).
- **Infrastructure as Code:** `Dockerfile` beschreibt die Laufzeitumgebung vollständig.
- **Dokumentation:** Kommentare erklären das Warum, README als Einstieg, Detaildokumente in `docs/`.
