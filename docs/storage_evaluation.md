# Storage-Evaluation

**Entscheid:** Die Rohdaten bleiben als Original-Textdateien erhalten und werden zusätzlich nach Parquet konvertiert, partitioniert nach Station. Abgefragt und transformiert wird mit DuckDB, die Modelle baut dbt.

## Gemessen auf unseren Daten

Gemessen mit `ingest/benchmark_storage.py`. Die Abfrage berechnet das Jahresmittel der 2-m-Temperatur pro Station über alle 1.08 Mio. Stundenzeilen, als Median aus 5 Läufen.

| Format | Grösse | Abfragezeit mit DuckDB |
| --- | --- | --- |
| NOAA-Rohtext (124 Dateien) | 75.3 MB | 1'540 ms |
| Parquet, zstd, nach Station partitioniert | 6.7 MB | 16 ms |
| **Faktor** | **11× kleiner** | **96× schneller** |

Die Werte stammen aus dem Lauf vom 23.10.2026 im Cloud-Arbeitsbereich und schwanken je nach Rechner. Das Verhältnis bleibt aber ähnlich.

## Pipeline-Lauf und Speicherbedarf (gemessen am 8.12.2026)

Gemessen auf einem lokalen Windows-Rechner mit dem eingefrorenen Datenstand vom 23.10.2026, ohne NOAA-Download (`./run_pipeline.sh --skip-ingest`).

| Messgrösse | Wert |
| --- | --- |
| Vollständiger Pipeline-Lauf (dbt build, Tests, Auswertung) | 159.697 s (2 min 39.7 s) |
| davon Python-Tests (`pytest`) | 138.36 s; 221 bestanden, 28 Warnungen |
| Rohdaten | rund 73 MiB |
| Parquet | rund 6.4 MiB |
| Speicherreduktion | rund 91.2 % (Verhältnis rund 11.4:1) |
| Docker-Image | nicht gemessen (Docker auf dem Messrechner nicht verfügbar) |

Die Tabelle weiter oben nennt die Summe der Dateigrössen in MB (75.3 MB = 71.8 MiB, 6.7 MB = 6.4 MiB). Das Verhältnis liegt in beiden Messungen bei rund 11:1.

**Was die Messung zeigt und was nicht.** Sie belegt die Effizienz bei der heutigen Datenmenge (1.08 Mio. Stundenzeilen in 124 Dateien). Sie belegt keine Skalierbarkeit: Läufe mit grösseren Datenmengen (weitere Stationen, Minutenwerte) haben wir nicht durchgeführt. Die Aussagen zur Skalierbarkeit in den folgenden Abschnitten sind Erwartungen aus den Eigenschaften der Werkzeuge, keine Messungen. Die Laufzeit hängt vom Rechner ab; rund 87 % entfallen auf die Tests.

## Vergleich der Optionen

| Kriterium | Textdateien | DuckDB + Parquet | PostgreSQL | TimescaleDB | MongoDB |
| --- | --- | --- | --- | --- | --- |
| Abfragetempo für Aggregationen | langsam, jedes Mal parsen | sehr schnell, spaltenbasiert | gut | sehr gut für Zeitreihen | mittel |
| Betriebsaufwand | keiner | keiner, kein Server | Server bzw. Docker | Server bzw. Docker | Server bzw. Docker |
| Passt zur Datenstruktur | ja, aber kein Schema | ja, tabellarisch mit Typen | ja | ja, Zeitreihen | schlecht, die Daten sind streng tabellarisch |
| Skalierbarkeit | schlecht | gut bis in den zweistelligen GB-Bereich auf einem Laptop, Partitionen pro Station | gut | sehr gut | gut |
| Zusammenarbeit im Team | Dateien versionierbar | Parquet-Dateien versionierbar, die DB wird neu gebaut | gemeinsamer Server nötig | gemeinsamer Server nötig | gemeinsamer Server nötig |
| Kosten | keine | keine | keine bei Eigenbetrieb | keine bei Eigenbetrieb | keine bei Eigenbetrieb |

## Begründung

- **Datenmenge:** Rund 1 Mio. Zeilen. Eine Server-Datenbank wäre zusätzlicher Betriebsaufwand ohne Nutzen.
- **Zugriffsmuster:** Wir aggregieren über Stunden zu Monaten und Jahren. Spaltenbasierte Formate lesen dafür nur die benötigten Spalten.
- **Skalierbarkeit:** NOAA bietet auch Minutenwerte, das wären etwa 60-mal mehr Zeilen. Dazu kommen weitere Stationen (AMRDC, Svalbard). Jede neue Station ist eine neue Partition, bestehende Dateien bleiben unverändert. Erst bei einem Vielfachen davon oder bei vielen gleichzeitigen Nutzenden wäre ein Server (TimescaleDB) oder ein Objektspeicher mit Abfrage-Engine sinnvoll.
- **Reproduzierbarkeit:** `polar.duckdb` wird von `dbt build` jederzeit aus den Parquet-Dateien neu erzeugt. Darum wird nur Parquet versioniert, nicht die Datenbank.
