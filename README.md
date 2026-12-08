# Polar-Wetter: Erwärmt sich die Arktis schneller als die Antarktis?

Projektarbeit Data Engineering HS26, ZHAW SML, **Gruppe 6**: Basil Härri, Sandro Schmuki, Kanita Willner.

Wir vergleichen die Temperaturentwicklung an drei Observatorien der NOAA. Utqiaġvik (Alaska) und Summit (Grönland) liegen in der Arktis, der Südpol in der Antarktis. Grundlage sind stündliche Messwerte seit den 1970er-Jahren. LN2 untersucht zusätzlich, wie Datenabdeckung, Beobachtungszeitraum und statistische Methoden die Ergebnisse beeinflussen.

## Abgabe Projektarbeit Teil 2 (LN2)

**Abgabestand:** [`abgabe-ln2`](https://github.com/schmusan/gruppe6/tree/abgabe-ln2) · **Abgabefrist:** 8.12.2026, 23:59 Uhr · **Datenstand:** 23.10.2026.

Der LN1-Stand bleibt unverändert auf [`abgabe`](https://github.com/schmusan/gruppe6/tree/abgabe).

**Direkteinstieg:** [Präsentation (PDF)](praesentation/LN2_Praesentation.pdf) · [PowerPoint](praesentation/LN2_Praesentation.pptx) · [Resultate](docs/resultate_ln2.md) · [Dashboard-Anleitung](docs/serving.md) · [Schnellstart](#schnellstart)

Die drei Bereiche von LN2 sind Lifecycle, Transformation und Serving. Für Serving wurde **Option A – Analytik** gewählt.

| Bestandteil | Ort |
| --- | --- |
| Finaler Lifecycle mit allen sechs Undercurrents und Architekturdiagramm | [`docs/lifecycle.md`](docs/lifecycle.md) |
| Transformation Teil 2: finale Bereinigung, Sensitivität, Hypothesentests | [`dbt/models/marts/`](dbt/models/marts/) (3 neue Modelle), [`analysis/`](analysis/), [`docs/resultate_ln2.md`](docs/resultate_ln2.md) |
| Serving: Dashboard und Deployment-Umgebung (Option A, Analytik) | [`dashboard/app.py`](dashboard/app.py), [`Dockerfile`](Dockerfile), [`docs/serving.md`](docs/serving.md) |
| Beantwortung der Forschungsfragen | [`docs/resultate_ln2.md`](docs/resultate_ln2.md), Abschnitt 5 |
| Ergebnistabellen und Grafiken (automatisch erzeugt) | `docs/results/` ([Zusammenfassung](docs/results/summary.md)), `docs/figures/` |
| Umsetzung des Feedbacks und Abdeckung der Anforderungen | [`docs/traceability.md`](docs/traceability.md) |
| Präsentation | [PDF](praesentation/LN2_Praesentation.pdf), [PPTX](praesentation/LN2_Praesentation.pptx), [Dokumentation](docs/praesentation_ln2.md) |

### Kurz: Ergebnisse LN2

| Forschungsfrage / Hypothese | Ergebnis (Schwelle 80 %, voller Zeitraum) | Robustheit |
| --- | --- | --- |
| FF1 / H1: Utqiaġvik erwärmt sich signifikant | **gestützt:** +0.95 °C/Jz (95 %-KI +0.68 bis +1.22), p < 0.001 | robust über alle Schwellen 60–95 % und Tests |
| FF2 / H2: Utqiaġvik erwärmt sich schneller als der Südpol | **gestützt:** +0.67 °C/Jz Differenz (+0.29 bis +1.06), p < 0.001, 32 gemeinsame Jahre | robust bei 60–90 %, bei 95 % (9 Jahre) p = 0.063 |
| FF3 / H3: Winter erwärmt sich stärker als Sommer (Utqiaġvik) | **nur eingeschränkt gestützt:** +0.49 °C/Jz, p = 0.044 (LN1-Modell); auf gemeinsamen Jahren +0.43, p = 0.049 (Interaktion), 0.051 (Differenzreihe OLS), 0.036 (Differenzreihe HAC); höchster geschätzter Trend im Herbst (+1.60); Unterschiede zu anderen Jahreszeiten nicht getestet | Formal signifikant bei 5 %, methodenabhängig; bei Bonferroni für drei Hypothesen (α = 0.0167) nicht signifikant |
| Südpol | +0.24 °C/Jz, p = 0.045, Mann-Kendall p = 0.079 | schwach und unsicher, stark vom Startjahr abhängig |
| Summit | +1.13 °C/Jz, p = 0.148, 14 Jahre | positiver, statistisch unsicherer Trend; bei 70 % Abdeckung kommt 2025 hinzu (+1.92 °C/Jz) |

Gilt für drei Orte und ihre Messzeiträume, nicht für ganze Polargebiete. Details und Limitationen: [`docs/resultate_ln2.md`](docs/resultate_ln2.md).

## Abgabe Projektarbeit Teil 1 (LN1)

Abgegeben wird der Branch [`abgabe`](https://github.com/schmusan/gruppe6/tree/abgabe). Dieser Stand vom 27.10.2026 bleibt unverändert.

| Bestandteil | Ort |
| --- | --- |
| Kommentierter Code | `ingest/` (Ingestion, Parquet, Benchmark), `dbt/` (Transformation und Tests), `notebooks/02_trends_hypothesen.py` (Analyse) |
| Daten | `data/raw/noaa/` (124 NOAA-Rohdateien, 73 MB, mit Manifest), `data/parquet/` (Parquet pro Station) |
| Präsentation | `praesentation/` (Folien als PDF und PPTX) |
| Konzept und Resultate in Textform | `docs/konzept.md` (Basil Härri), `docs/resultate.md` (Kanita Willner) |
| Storage-Evaluation | `docs/storage_evaluation.md` |

Die Rohdaten sind öffentlich: NOAA Global Monitoring Laboratory, Meteorologie-Messungen der Observatorien Utqiaġvik (BRW), Summit (SUM) und Südpol (SPO), heruntergeladen am 23.10.2026 von https://gml.noaa.gov/aftp/data/meteorology/in-situ/.

## Einsatz von KI

Für Inhalt und Gestaltung haben wir Claude Opus 5.5 (Anthropic) verwendet. In LN2 diente Claude zusätzlich als Programmier- und Analyse-Assistenz (dbt-Modelle und Tests, Statistikmodul, Dashboard, Docker, CI) sowie für Entwürfe der Dokumentation und Präsentation. ChatGPT (OpenAI) wurde ergänzend für die Prüfung von Literaturangaben und die Qualitätsdurchsicht eingesetzt. Die wissenschaftlichen Zahlen stammen aus den datenbasierten Berechnungen, einschliesslich der separaten Ausreisserprüfung; die technischen Messwerte aus dem lokalen Lauf. Die fachlichen Entscheide und die Prüfung der Ergebnisse liegen bei der Gruppe.

## Schnellstart

Alle Befehle aus dem Hauptverzeichnis des Repositories ausführen. Voraussetzung für die lokale Ausführung: [uv](https://docs.astral.sh/uv/) ist installiert. Für den ersten Bezug der Abhängigkeiten ist Internetzugang erforderlich.

### macOS, Linux oder Git Bash unter Windows

```bash
uv sync --frozen                  # Abhängigkeiten gemäss uv.lock installieren
./run_pipeline.sh --skip-ingest    # eingefrorener Datenstand: dbt build, pytest, Auswertung
uv run streamlit run dashboard/app.py                  # Dashboard öffnen (http://localhost:8501)
```

### Windows (PowerShell)

Die folgenden Befehle entsprechen den Verarbeitungsschritten des Bash-Skripts mit eingefrorenen Parquet-Daten:

```powershell
uv sync --frozen
uv run --directory dbt dbt build --profiles-dir .
uv run pytest -q
uv run python -m analysis.run_analysis
uv run streamlit run dashboard/app.py
```

Dashboard im Browser: http://localhost:8501. Das Analyse-Notebook kann bei Bedarf in einem separaten Terminal geöffnet werden:

```bash
uv run marimo edit notebooks/02_trends_hypothesen.py
```

`./run_pipeline.sh` ohne Option lädt zusätzlich neue NOAA-Daten (Internet nötig) und ändert damit den Datenstand. Für die Abgabe LN2 gilt der eingefrorene Stand vom 23.10.2026.

### Dashboard mit Docker (Option A – Analytik)

Voraussetzung: Docker ist installiert und läuft (unter Windows z. B. Docker Desktop). Eine lokale Python-Installation ist nicht erforderlich.

```bash
docker build -t polar-dashboard .
docker run --rm -p 8501:8501 polar-dashboard
```

Im Browser http://localhost:8501 öffnen. Das Image erstellt beim Build die DuckDB-Datenbank inklusive dbt-Tests aus den eingefrorenen Parquet-Daten.

### Tests einzeln

```bash
uv run --directory dbt dbt build --profiles-dir .   # 36 dbt-Tests (Datenqualität)
uv run pytest                                       # 221 Tests (11 Statistik, 210 Dashboard)
```

### Ausreisserprüfung (explorativ)

Nach dem Aufbau der Datenbank separat ausführen:

```bash
uv run python analysis/outlier_check.py
```

Das Skript schreibt `docs/results/outlier_spikes_summary.csv` und `docs/results/outlier_spikes.csv`, ohne Rohdaten oder Marts zu ändern. Es ist nicht Teil der Standardpipeline. Methodik und Grenzen: [Resultate LN2](docs/resultate_ln2.md).

**Gemessene Effizienz (Windows, 8.12.2026):** Pipeline mit `--skip-ingest` 159.7 s, davon 138.36 s für 221 bestandene Python-Tests (28 Warnungen). Rohdaten rund 73 MiB, Parquet rund 6.4 MiB (rund 91 % weniger Speicher). Keine Messung der Docker-Image-Grösse oder Skalierung auf grössere Datenmengen. Details: [Storage-Evaluation](docs/storage_evaluation.md).

Falls eine ältere `polar.duckdb` aus LN1 vorhanden ist: Die Seeds werden mit `full_refresh` neu angelegt, ein normaler `dbt build` genügt.

## Serving – Option A: Analytik

Das interaktive Streamlit-Dashboard richtet sich an klimainteressierte Nicht-Fachleute mit statistischen Grundkenntnissen. Es macht Datenlage, Temperaturtrends, Unsicherheit und den Einfluss methodischer Entscheidungen nachvollziehbar.

Die fünf Seiten sind Einführung, Stationen und Datenlage, Temperaturtrends, Sensitivität und Interpretation. Die Deployment-Umgebung wird über das [Dockerfile](Dockerfile) bereitgestellt; Details zur Bedienung und Zielgruppe stehen in der [Serving-Dokumentation](docs/serving.md).

## Lebenszyklus und Code

| Phase | Was | Wo |
| --- | --- | --- |
| Generation | Stündliche Messungen der NOAA-Observatorien BRW, SUM, SPO | NOAA GML |
| Ingestion | Download pro Station und Jahr, idempotent, Retry, Manifest mit SHA-256 und Download-Datum | `ingest/noaa.py` |
| Storage | Rohtext unverändert, dazu Parquet (zstd, partitioniert nach Station), Analyse in DuckDB | `ingest/to_parquet.py`, `docs/storage_evaluation.md` |
| Transformation | Fehlcodes → NULL, Plausibilität, Duplikate, Datenabdeckung, Monats-, Jahres- und Saisonmittel, Anomalien; LN2: lückenloser Monatskalender, Jahresmittel für 5 Schwellen, Stationsübersicht; 36 dbt-Tests | `dbt/models/` |
| Analyse | Trends, Konfidenzintervalle, Autokorrelation, Sensitivität, Hypothesentests H1–H3 | `analysis/trends.py`, `analysis/run_analysis.py`, `notebooks/02_trends_hypothesen.py` |
| Serving | Streamlit-Dashboard für die Zielgruppe, als Docker-Image ausgeliefert | `dashboard/app.py`, `Dockerfile`, `docs/serving.md` |

Undercurrents (Security, Data Management, DataOps, Data Architecture, Orchestration, Software Engineering) und Architekturdiagramm: [`docs/lifecycle.md`](docs/lifecycle.md).

```
data/raw/noaa/{site}/      NOAA-Rohtext (versioniert, ca. 73 MB), Manifest in data/raw/noaa/_manifest.csv
data/parquet/noaa_hourly/  Parquet pro Station (versioniert, ca. 7 MB)
polar.duckdb               DuckDB-Datenbank, wird von dbt erzeugt (nicht versioniert)
  raw.stations             Seed: Stammdaten der Stationen
  staging.stg_noaa_hourly  bereinigte Stundenwerte, Grain Station × Stunde
  marts.mart_monthly_temp  Monatsmittel + Datenabdeckung
  marts.mart_annual_temp   Jahresmittel + Anomalie
  marts.mart_seasonal_temp Saisonmittel, nach Hemisphäre benannt
  marts.mart_monthly_coverage          LN2: lückenloser Monatskalender mit Abdeckung
  marts.mart_annual_temp_sensitivity   LN2: Jahresmittel je Schwelle (60–95 %)
  marts.mart_station_overview          LN2: Lage, Höhe, Messdauer, Lücken pro Station
analysis/                  Statistik (trends.py), Datenzugriff (data.py), Auswertung (run_analysis.py), Ausreisserprüfung (outlier_check.py)
dashboard/                 Streamlit-Dashboard (app.py, compute.py, ui.py)
tests/                     pytest-Tests der Statistikfunktionen und des Dashboards
docs/results/, docs/figures/  erzeugte Ergebnistabellen und Grafiken
```

## Datenentscheidungen

- **Fehlcodes:** Jedes NOAA-Feld hat einen eigenen Code für fehlende Werte (-999, -999.9, -9, -999.90, -99). Das NOAA-README (https://gml.noaa.gov/aftp/data/meteorology/in-situ/README, Abschnitte 5.1–5.3 und 5.5) nennt für die Windgeschwindigkeit (Feld 7) -999.9. In den Rohdaten steht zusätzlich -99.9 (BRW 9'611, SPO 13'984, SUM 2'968 Stunden; -999.9: BRW 920, SUM 3'109). Andere negative Windwerte kommen nicht vor. Wir behandeln darum jeden negativen Wind als fehlend; beide Codes sind damit abgedeckt.
- **Plausibilität:** Temperaturen ausserhalb von -90 bis +30 °C, Feuchte ausserhalb 0–100 % und Windrichtungen ausserhalb 0–360° werden NULL. In den aktuellen Daten betraf das keine Temperatur (gültiger Bereich −82.5 °C am Südpol bis +25.0 °C in Summit). Der Summit-Wert von +25.0 °C am 5.6.2014, 19 UTC, ist unplausibel, liegt aber innerhalb der Grenzen und bleibt drin; ohne ihn wäre das Jahresmittel 2014 um 0.005 °C tiefer und der Summit-Trend +1.1263 statt +1.1258 °C/Jz (explorative Sensitivität, `docs/results/sensitivity_summit_outlier.csv`). Ein exploratives Screening auf isolierte Sprünge (`analysis/outlier_check.py`, Kriterien in `docs/resultate_ln2.md`, Abschnitt 2) findet in 1'009'346 gültigen Stundenwerten zwei auffällige Werte: diesen Summit-Wert und −8.0 °C am Südpol am 30.12.1984, 20 UTC. Beide bleiben in den Daten; die Wirkung des Südpol-Werts ist nicht untersucht.
- **Datenabdeckung:** Ein Monat zählt nur mit mindestens 80 % gültigen Stunden, ein Jahr nur mit 12 gültigen Monaten. So sollen lückenhafte Monate die Mittelwerte möglichst wenig beeinflussen. Die Schwelle ist in `dbt/dbt_project.yml` einstellbar (`min_month_coverage`). Nenner: Tage des Monats × 24 (Schaltjahre berücksichtigt); Duplikate sind vorher entfernt, fehlende Zeitstempel und Fehlcodes zählen als ungültig.
- **Fehlende Monate (LN2):** Monate ganz ohne Daten erscheinen im Kalender `mart_monthly_coverage` mit Abdeckung 0 und leerem Mittelwert (nie 0 °C). Beispiel: Südpol 1976 (Datei fehlt bei NOAA).
- **Sensitivität (LN2):** Dieselben Regeln für die Schwellen 60, 70, 80, 90, 95 % (`coverage_thresholds`). 80 % bleibt die Referenz; Begründung in `docs/resultate_ln2.md`, Abschnitt 6.
- **Stationsmetadaten (LN2):** Koordinaten und Höhen im Seed `stations.csv` stammen aus dem NOAA-GML-Stationsverzeichnis, am 8.12.2026 geprüft (`metadata_verified = true`, Quelle pro Station in `metadata_source`). Es sind aktuelle Stationswerte, keine historisch geprüften Instrumentenstandorte.
- **Datenumfang (LN2):** Laut NOAA Data Finder 124 Datensätze (BRW 54, SPO 51, SUM 19), deckungsgleich mit `data/raw/noaa/_manifest.csv`. Wir unterscheiden Dateizeitraum (BRW 1973–2026, SPO 1975 und 1977–2026, SUM 2008–2026), Zeitraum gültiger Temperaturen (BRW 01.1976, SPO 01.1977, SUM 06.2008 bis 10.2026) und vollständige Jahre (je nach Schwelle, `docs/resultate_ln2.md`).
- **Jahresmittel:** Mittel der 12 Monatsmittel, damit jeder Monat gleich zählt.
- **Referenzperiode für Anomalien:** 2009–2025, der gemeinsame Zeitraum aller drei Stationen.
- **Jahreszeiten:** meteorologisch (Dez–Feb, Mär–Mai, Jun–Aug, Sep–Nov). Am Südpol ist Dez–Feb Sommer, das Modell benennt die Saisons nach Hemisphäre.
- **Zeit:** alle Zeitstempel in UTC, wie geliefert.

## Abdeckung (Stand Download 23.10.2026)

| Station | Dateien | vollständige Jahre | erstes / letztes vollständiges Jahr | Mittel |
| --- | --- | --- | --- | --- |
| BRW Utqiaġvik | 1973–2026 | 34 | 1978 / 2025 | -10.9 °C |
| SPO Südpol | 1975–2026 (1976 fehlt) | 43 | 1978 / 2025 | -48.8 °C |
| SUM Summit | 2008–2026 | 14 | 2009 / 2024 | -28.5 °C |

## Erste Ergebnisse (Transformation Teil 1, Stand LN1)

Die finalen Ergebnisse stehen oben unter «Kurz: Ergebnisse LN2» und in `docs/resultate_ln2.md`. Die LN1-Werte werden in LN2 exakt reproduziert.

| Hypothese | Ergebnis |
| --- | --- |
| H1: positiver Trend in Utqiaġvik | bestätigt: +0.95 °C pro Jahrzehnt, p < 0.001 (Mann-Kendall p < 0.001) |
| H2: Arktis erwärmt sich schneller als der Südpol | bestätigt für BRW: Steigung um 0.67 °C pro Jahrzehnt höher, p = 0.001. Für SUM noch nicht signifikant, die Reihe ist zu kurz. |
| H3: Winter in Utqiaġvik erwärmt sich stärker als der Sommer | bestätigt: +0.49 °C pro Jahrzehnt Differenz, p = 0.044. Den höchsten geschätzten Trend weist der Herbst mit +1.60 °C pro Jahrzehnt auf; Unterschiede zwischen Herbst und anderen Jahreszeiten wurden nicht getestet. *(LN2: nur eingeschränkt gestützt, siehe «Kurz: Ergebnisse LN2».)* |

Der Südpol zeigt +0.24 °C pro Jahrzehnt (OLS p = 0.045). Der robuste Mann-Kendall-Test ist mit p = 0.079 aber nicht signifikant.

**Limitationen (LN1):** drei Punktstationen, unterschiedliche Lagen (Küste gegenüber Eisschild), Lücken in Utqiaġvik, Autokorrelation der Jahre (die OLS-p-Werte sind eher zu optimistisch), keine Korrektur möglicher Instrumentenwechsel. *LN2: Die Diagnosen (Lag-1 der Residuen negativ, Durbin-Watson über 2, Hamed-Rao unverändert) zeigen keinen klaren Hinweis auf positive Autokorrelation erster Ordnung. Unabhängigkeit ist damit nicht belegt: Abhängigkeit höherer Ordnung und Heteroskedastizität sind nicht ausgeschlossen. Weil Kalenderjahre fehlen, arbeiten Lag-1, Durbin-Watson und HAC mit der Reihenfolge der vorhandenen Jahre und sind Näherungen.*

## Quellen

- NOAA Global Monitoring Laboratory. (2026). *Meteorology in-situ data, hourly averages: Utqiaġvik/Barrow (BRW), Summit (SUM), South Pole (SPO)* [Datensatz]. Abgerufen am 23.10.2026 von https://gml.noaa.gov/aftp/data/meteorology/in-situ/
- Reis, J., & Housley, M. (2022). *Fundamentals of data engineering: Plan and build robust data systems*. O’Reilly Media.
- Screen, J. A., & Simmonds, I. (2010). Increasing fall-winter energy loss from the Arctic Ocean and its role in Arctic temperature amplification. *Geophysical Research Letters, 37*(16), L16707. https://doi.org/10.1029/2010GL044136
- Mann, H. B. (1945). Nonparametric tests against trend. *Econometrica, 13*(3), 245–259.
- Kendall, M. G. (1975). *Rank correlation methods* (4. Aufl.). Charles Griffin.
- Sen, P. K. (1968). Estimates of the regression coefficient based on Kendall’s tau. *Journal of the American Statistical Association, 63*(324), 1379–1389.

In LN2 neu hinzugekommen sind Clem et al. (2020), Hamed & Rao (1998), IPCC (2021), McGrath et al. (2013), Newey & West (1987), Rantanen et al. (2022) und Serreze & Barry (2011). Vollständige Angaben: [`docs/resultate_ln2.md`](docs/resultate_ln2.md#literatur). Diese sieben Quellen haben wir am 8.12.2026 am Original bzw. beim Verlag geprüft (Autorinnen und Autoren, Jahr, Band, Seiten, DOI, zitierte Aussage). Die aus LN1 übernommenen Quellen sind nicht erneut geprüft. NOAA ist Datenlieferant; unsere Auswertungen sind nicht von NOAA geprüft oder bestätigt.

Karten und Grafiken in der Präsentation: eigene Darstellung.

## Zitierung der Daten

> This research utilizes 2 m temperature meteorological data collected by NOAA GML at the observatories in Utqiaġvik/Barrow (BRW), Summit (SUM) and South Pole (SPO), covering the period from 1973-01-01 to 2026-10, downloaded on 2026-10-23. Source: NOAA GML Meteorology Data, https://gml.noaa.gov/aftp/data/meteorology/in-situ/

Das genaue Download-Datum jeder Datei steht in `data/raw/noaa/_manifest.csv`.

## Zusammenarbeit

- Die Entwicklung erfolgt auf Arbeits-Branches. Der finale LN2-Stand liegt auf `abgabe-ln2`; der LN1-Abgabestand bleibt unverändert.
- Vor der Abgabe wird die Pipeline mit eingefrorenen Daten geprüft. Die [CI](.github/workflows/ci.yml) führt bei Push und Pull Request die Pipeline, den Reproduzierbarkeitsvergleich der Ergebnistabellen und den Docker-Build aus.
- Abgabe: Der geprüfte Stand wird in einen Abgabe-Branch übernommen (LN1: `abgabe`, 27.10.2026; LN2: `abgabe-ln2`, 8.12.2026). Nach der definitiven Einreichung werden die Abgabe-Branches nicht mehr verändert.
