# Rückverfolgbarkeit: Anforderungen LN2 und Feedback

Data Engineering HS26 · Gruppe 6. Status: ✅ umgesetzt und geprüft · ⚠️ umgesetzt, mit offenem Punkt · ❌ offen.

## Anforderungen Projektarbeit Teil 2 (Folie 9 der Aufgabenstellung)

| Anforderung | Umsetzung | Dateien | Nachweis | Status | Offene Punkte |
| --- | --- | --- | --- | --- | --- |
| Berücksichtigung der Feedbacks LN1 | drei Feedback-Fragen, siehe unten | siehe unten | siehe unten | ✅ | schriftliches Feedback nach Kolloquium 2 lag nicht vor |
| Finaler Lifecycle: Generation, Ingestion, Storage, Transformation, Serving | Phasen mit Umsetzung und Begründung, Architekturdiagramm | `docs/lifecycle.md`, README «Lebenszyklus und Code» | Pipeline läuft vollständig (`./run_pipeline.sh --skip-ingest`) | ✅ | – |
| Finaler Lifecycle: Undercurrents | alle sechs Undercurrents projektbezogen | `docs/lifecycle.md` | Nicht-Root-Container, read-only DB, CI, 36 dbt-Tests; GitHub Actions erfolgreich (Läufe 48039520436 und 48044219160, alle Schritte) | ✅ | – |
| Transformation 2: abschliessende Datenanalyse und -bereinigung | Monatskalender mit fehlenden Monaten, Nenner der Abdeckung, Sensitivität der Schwelle, exploratives Screening auf isolierte Sprünge | `dbt/models/marts/mart_monthly_coverage.sql`, `mart_annual_temp_sensitivity.sql`, `analysis/outlier_check.py`, `docs/results/outlier_spikes_summary.csv`, `outlier_spikes.csv` | dbt-Tests `assert_month_spine_complete`, `assert_missing_months_not_zero`, `assert_sensitivity_monotonic` | ✅ | – |
| Transformation 2: Hypothesentest | H1–H3 final mit KI, robusten Tests und Autokorrelationsprüfung | `analysis/trends.py`, `analysis/run_analysis.py`, `docs/resultate_ln2.md` | pytest, LN1-Werte reproduziert (`docs/resultate_ln2.md`, Abschnitt 4); H3 mit vier Methoden berichtet (`h3_winter_minus_summer.csv`); Summit-Einzelwert-Sensitivität (`sensitivity_summit_outlier.csv`) | ✅ | H3 nur eingeschränkt gestützt (methodenabhängig) |
| Transformation 2: abschliessende Transformation für Serving | Stationsübersicht, Kalender, Jahreswerte je Schwelle; Datenzugriff gekapselt | `mart_station_overview.sql`, `analysis/data.py` | Dashboard liest nur Marts | ✅ | – |
| Serving Option A: Deployment-Umgebung | Streamlit-Dashboard als Docker-Image mit dbt-Tests im Build, Healthcheck, ohne Root | `dashboard/app.py`, `Dockerfile`, `.dockerignore`, `docs/serving.md` | Docker-Build mit unverändertem Dockerfile in GitHub Actions erfolgreich; lokaler Container-Test (Playwright, 5 Seiten, 0 Fehler, «healthy») | ✅ | kein öffentlicher Betrieb (nicht verlangt) |
| Beantwortung der Forschungsfragen | FF1–FF3 mit Methode, Zahlen, Interpretation, Limitationen, Fazit | `docs/resultate_ln2.md`, Abschnitt 5; README «Kurz: Ergebnisse LN2» | Zahlen aus `docs/results/` | ✅ | – |
| Präsentation | Unterlagen, Grafiken, Screenshots | `docs/praesentation_ln2.md`, `docs/figures/` | – | ⚠️ | Folien selbst sind von der Gruppe zu erstellen |
| Artefakte (Code, Datenbanken) | Code, Daten, Tests, Dockerfile im Repo; Datenbank reproduzierbar | Repository | CI inkl. Reproduzierbarkeitsprüfung (`git diff` auf `docs/results/`) und Docker-Build | ✅ | Abgabe-Branch `abgabe-ln2` anlegen |

## Feedback Kolloquium 1

| Feedback | Umsetzung | Dateien | Nachweis | Status | Offene Punkte |
| --- | --- | --- | --- | --- | --- |
| 1. Zielgruppe und Serving: Wer arbeitet mit dem Dashboard, welche Infos zu Messdauer, Lücken und Lage braucht sie? | Zielgruppe definiert; Informationsbedarf → Dashboard-Element → Datenquelle; Steckbrief, Heatmap, gemeinsame Jahre, KI | `docs/serving.md` (Abschnitte 1–3), `dashboard/app.py` Seiten 1–2 | Screenshots `docs/figures/dashboard_*.png`; Seed `stations.csv` (`metadata_verified = true`, 8.12.2026, Quellen-URL) | ✅ | Werte sind aktuelle Stationsangaben, keine historischen Instrumentenstandorte |
| 2. Forschungsfragen und Hypothesen: Wie ändern sich vergleichbare Jahre und Trend mit der 80 %-Schwelle? | 5 Schwellen in dbt; Monate, Jahre, gemeinsame Jahre, Trend, KI, p je Station und Paar; Jahreszusammensetzung | `mart_annual_temp_sensitivity.sql`, `docs/results/sensitivity_*.csv`, `docs/resultate_ln2.md` Abschnitt 6, Dashboard Seite 4 | dbt-Test Übereinstimmung bei 80 %, Monotonie-Test | ✅ | – |
| 3. Aussagekraft und Literatur: Was sagen drei Stationen aus, Einfluss von Standort und Zeitraum? | gemeinsamer Zeitraum, Startjahr, Zeitfenster, Lagevergleich, Variabilität, Literatur mit Vergleichbarkeit | `docs/resultate_ln2.md` Abschnitt 7, Dashboard Seiten 4–5 | `common_period_trends.csv`, `sensitivity_start_year.csv`, `period_windows.csv` | ✅ | 7 neue Quellen am 8.12.2026 geprüft, Zahlen nur zur Einordnung; LN1-Quellen nicht erneut geprüft |

## Erhaltene Stärken aus LN1

| Stärke (laut Feedback) | Erhalten durch |
| --- | --- |
| Stündlich → Monat → Jahr, vergleichbare Mittel | Modelle unverändert; Sensitivitätsmodell verwendet dieselbe Regel; Test `assert_sensitivity_matches_annual` |
| Qualitätsprüfungen an der Quelle | `stg_noaa_hourly` unverändert, Test `assert_no_error_codes_left` |
| Fehlcode Windgeschwindigkeit (−99.9 statt −999.9) | unverändert in `stg_noaa_hourly` (jeder negative Wind = NULL); NOAA-README Abschnitt 5.3 nennt −999.9, Rohdaten enthalten beide Codes (Stundenzahlen in README und `docs/resultate_ln2.md` Abschnitt 2) |
| Kurze Reihe von Summit berücksichtigt | vertieft: Summit gilt im Dashboard als «explorativ» (unter 20 Jahren), Einfluss einzelner Jahre gezeigt |
