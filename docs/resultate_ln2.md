# Resultate LN2: finale Analyse, Hypothesentests und Einordnung

Data Engineering HS26 · Gruppe 6 · Projektarbeit Teil 2

Alle Zahlen in diesem Dokument stammen aus `docs/results/` und werden von `analysis/run_analysis.py` aus den dbt-Marts erzeugt (`./run_pipeline.sh --skip-ingest`). Trends in °C pro Jahrzehnt (°C/Jz), in Klammern das 95 %-Konfidenzintervall (KI) der linearen Regression (OLS). Datenstand: NOAA-Download vom 23.10.2026.

## 1. Was ist neu gegenüber LN1?

| Thema | LN1 | LN2 |
| --- | --- | --- |
| Statistik | OLS-Steigung und p-Wert, Mann-Kendall | zusätzlich 95 %-KI, Sen-Steigung mit KI, Prüfung der Autokorrelation (Lag-1, Durbin-Watson, Mann-Kendall nach Hamed-Rao), Stationsvergleich zusätzlich über die Differenzreihe |
| Mindestabdeckung | fest 80 % | 60, 70, 80, 90, 95 % in dbt (`mart_annual_temp_sensitivity`), 80 % bleibt Referenz |
| Beobachtungszeitraum | voller Zeitraum je Station | zusätzlich gemeinsame Jahre aller Stationen, Startjahr-Sensitivität, Zeitfenster |
| Datenlücken | nur implizit | lückenloser Monatskalender (`mart_monthly_coverage`), fehlende Monate sichtbar |
| Ausreisser | Plausibilitätsgrenzen | zusätzlich exploratives Screening auf isolierte Sprünge in den Stundenwerten (`analysis/outlier_check.py`) |
| Serving | geplant | Dashboard mit Docker-Deployment (`docs/serving.md`) |

**Bestätigend und explorativ.** Bestätigend getestet werden nur die in LN1 vorab festgelegten Hypothesen H1–H3 bei der Referenzschwelle 80 % über den vollen Zeitraum, Signifikanzniveau 5 %. Alle Varianten (Schwellen, Zeiträume, Startjahre) sind explorativ: Sie prüfen, wie robust das Ergebnis ist, und werden nicht als zusätzliche Hypothesentests gezählt. Wir berichten alle Varianten, auch die ungünstigen.

## 2. Datengrundlage und Datenqualität

| Station | Dateien (Zeitraum) | Monate | gültige Monate (≥ 80 %) | Monate unter Schwelle | Monate ohne gültige Daten | Anteil gültiger Stunden | vollständige Jahre | erstes / letztes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW Utqiaġvik | 01.1973–10.2026 | 646 | 574 | 34 | 38 | 91 % | 34 | 1978 / 2025 |
| SUM Summit | 06.2008–10.2026 | 221 | 214 | 7 | 0 | 98 % | 14 | 2009 / 2024 |
| SPO Südpol | 01.1975–10.2026 | 622 | 583 | 10 | 29 | 93 % | 43 | 1978 / 2025 |

Quelle: `docs/results/station_overview.csv`. Der Oktober 2026 ist unvollständig, weil der Download am 23.10.2026 erfolgte.

**Drei Zeiträume pro Station.** Wir unterscheiden bewusst:

| Station | Dateien bei NOAA | gültige Temperatur (erster/letzter Monat mit Wert) | vollständige Jahre bei 80 % |
| --- | --- | --- | --- |
| BRW | 1973–2026 | 01.1976–10.2026 | 34 (1978–2025, mit Lücken) |
| SUM | 2008–2026 | 06.2008–10.2026 | 14 (2009–2024, mit Lücken) |
| SPO | 1975, 1977–2026 (1976 fehlt) | 01.1977–10.2026 (1975 ohne gültige Temperatur) | 43 (1978–2025, mit Lücken) |

**Datenquelle.** NOAA GML, Meteorology in-situ, Stundenmittel (Stationscodes BRW, SUM, SPO; Variable für die Analyse: 2-m-Temperatur), https://gml.noaa.gov/aftp/data/meteorology/in-situ/, Download 23.10.2026. Der NOAA Data Finder listet 124 Datensätze (BRW 54, SPO 51, SUM 19), genau die Dateien in `data/raw/noaa/_manifest.csv`. Dateiformat, Felder und Fehlcodes beschreibt das NOAA-README (https://gml.noaa.gov/aftp/data/meteorology/in-situ/README, Abschnitte 2, 5.1, 5.2, 5.3 und 5.5). Koordinaten und Höhen: NOAA-GML-Stationsverzeichnis, geprüft am 8.12.2026 (Quellen-URL pro Station im Seed). NOAA stellt die Daten bereit; unsere Auswertungen sind nicht von NOAA geprüft oder bestätigt.

**Bereinigung (aus LN1 übernommen, unverändert):** Fehlcodes werden pro Feld zu NULL. Bei der Windgeschwindigkeit (README Abschnitt 5.3, Feld 7) nennt NOAA −999.9. In den Rohdaten stehen beide Codes: −99.9 (BRW 9'611, SPO 13'984, SUM 2'968 Stunden) und −999.9 (BRW 920, SUM 3'109); andere negative Werte gibt es nicht. Deshalb gilt jeder negative Wind als fehlend, was beide Codes abdeckt. Die Temperatur ist davon nicht betroffen. Dazu kommen Plausibilitätsgrenzen (Temperatur −90 bis +30 °C; die gültigen Werte reichen von −82.5 °C am Südpol bis +25.0 °C in Summit, keiner wird entfernt) und die Deduplizierung pro Station und Stunde. Die Tests `assert_no_error_codes_left` und `assert_unique_site_hour` sichern das ab.

**Neu in LN2: systematisches Screening auf isolierte Temperatursprünge (explorativ).** `analysis/outlier_check.py` vergleicht jeden gültigen Stundenwert der 2-m-Temperatur in `staging.stg_noaa_hourly` mit dem Mittel seiner beiden direkt angrenzenden gültigen Stundenwerte. Ein Wert gilt als isolierter Sprung, wenn er um mindestens 10 °C von diesem Mittel abweicht und die beiden Nachbarn höchstens 5 °C auseinanderliegen. Die zweite Bedingung schliesst Wetterumschwünge aus, bei denen sich auch die Nachbarstunden unterscheiden. Die Kriterien (Schwellen 10, 15 und 20 °C, Nachbarabstand 5 °C) sind im Skript vorab festgelegt.

| Station | gültige Stunden | Sprünge ≥ 10 °C | ≥ 15 °C | ≥ 20 °C |
| --- | ---: | ---: | ---: | ---: |
| BRW | 427'257 | 0 | 0 | 0 |
| SUM | 158'362 | 1 | 1 | 1 |
| SPO | 423'727 | 1 | 0 | 0 |
| Total | 1'009'346 | 2 | 1 | 1 |

Quelle: `docs/results/outlier_spikes_summary.csv`, Einzelwerte in `docs/results/outlier_spikes.csv`. Zwei Stundenwerte sind auffällig:

- **SUM, 5.6.2014, 19 UTC:** +25.0 °C, Nachbarstunden −12.3 und −13.8 °C, Abweichung +38.05 °C. Die Wirkung auf Jahresmittel und Trend ist untersucht (Abschnitt 8, `sensitivity_summit_outlier.csv`).
- **SPO, 30.12.1984, 20 UTC:** −8.0 °C, beide Nachbarstunden −21.3 °C, Abweichung +13.30 °C. Die Wirkung dieses Werts auf Jahresmittel und Trend haben wir nicht untersucht.

Das Screening ist explorativ. Es findet isolierte Sprünge nach den genannten Kriterien und belegt nicht, dass alle übrigen Werte korrekt sind: Fehler über mehrere Stunden, Werte direkt neben Lücken und langsame Drift erfasst es nicht. Rohdaten, Staging, Marts und alle bisherigen Ergebnisse bleiben unverändert, beide Werte bleiben in den Daten.

Reproduktion: nach `./run_pipeline.sh --skip-ingest` den Befehl `uv run python analysis/outlier_check.py` ausführen. Das Skript liest nur und schreibt die beiden CSV-Dateien. Es ist nicht Teil von `run_pipeline.sh`. Stand der Zahlen: 8.12.2026, eingefrorener Datenstand vom 23.10.2026.

**Neu in LN2: der Nenner der Abdeckung.** Abdeckung = gültige Stunden / erwartete Stunden. Erwartet sind Tage des Monats × 24, also 672, 696 (Februar im Schaltjahr), 720 oder 744 Stunden. Duplikate sind vor der Zählung entfernt, eine Stunde zählt höchstens einmal. Fehlende Zeitstempel (Stunde fehlt in der Datei) und Stunden mit Fehlcode zählen beide als «ohne gültigen Wert». Monate ganz ohne Zeilen fehlten in LN1 in `mart_monthly_temp`. Sie erscheinen jetzt im Kalender mit Abdeckung 0 und leerem Monatsmittel (NULL, nie 0 °C), etwa das ganze Jahr 1976 am Südpol (Datei fehlt bei NOAA). Für die Jahresmittel ändert das nichts, weil solche Monate schon vorher als ungültig galten. Test `assert_sensitivity_matches_annual` bestätigt, dass bei 80 % exakt die LN1-Jahreswerte entstehen. Die Toleranz von 0.001 °C deckt die Rundung auf drei Stellen ab: Beide Modelle runden Monats- und Jahresmittel, je nach Rechenweg kann die letzte Stelle bei einzelnen Jahren um 0.001 °C abweichen (aktuell 5 von 155 Stationsjahren). Auf Trends wirkt sich das erst in der vierten Nachkommastelle aus.

## 3. Methoden

| Verfahren | Wozu | Quelle |
| --- | --- | --- |
| OLS-Regression der Jahresmittel auf das Jahr | Trend und 95 %-KI | Standard |
| Mann-Kendall-Test, Sen-Steigung (Theil-Sen) mit KI | robuste Gegenprobe ohne Normalverteilung | Mann (1945), Kendall (1975), Sen (1968) |
| Lag-1-Autokorrelation und Durbin-Watson der Residuen | Prüfung: sind aufeinanderfolgende Jahre abhängig? | Standard |
| Mann-Kendall nach Hamed & Rao | Mann-Kendall mit Korrektur für Autokorrelation | Hamed & Rao (1998) |
| HAC-Standardfehler (Newey-West), nur ab 30 Jahren | Variante der OLS-Unsicherheit bei Autokorrelation und Heteroskedastizität | Newey & West (1987) |
| Interaktionsmodell `t ~ Jahr × Station` auf gemeinsamen Jahren | Differenz der Trends (H2), wie LN1 | Standard |
| Trend der Differenzreihe (A − B bzw. Winter − Sommer), klassisch (OLS) und mit HAC | Gegenprobe zu H2 und H3 auf gepaarten Jahren: gemeinsame Schwankungen fallen heraus | Standard |

Warum HAC erst ab 30 Jahren? Das ist eine **pragmatische Projektentscheidung**, keine allgemein etablierte statistische Schwelle. HAC-Standardfehler beruhen auf grossen Stichproben und können in kurzen Reihen zu klein ausfallen. Für Summit (14 Jahre) ergab HAC p = 0.028, OLS p = 0.148 und Mann-Kendall p = 0.112. Ein kleinerer HAC-p-Wert beweist für sich allein nicht, dass die Schätzung ungültig ist; wir wollten aber keine Signifikanz ausweisen, die nur an dieser Variante hängt, und zeigen HAC deshalb erst ab 30 Jahren.

**Autokorrelation:** Die Diagnosen (Lag-1 der Residuen negativ, Durbin-Watson über 2; Hamed-Rao ändert das Mann-Kendall-p bei SPO und SUM nicht und macht es bei BRW kleiner, Schluss unverändert) zeigen keinen klaren Hinweis auf positive Autokorrelation erster Ordnung. Unabhängigkeit ist damit nicht belegt: Abhängigkeit höherer Ordnung und Heteroskedastizität sind nicht ausgeschlossen. Weil Kalenderjahre fehlen, arbeiten Lag-1, Durbin-Watson und HAC mit der Reihenfolge der vorhandenen Jahre und sind Näherungen.

**p-Werte in den CSV-Dateien:** mit vier signifikanten Stellen gespeichert (z. B. `3.56e-08`), damit sehr kleine p-Werte nie als 0 erscheinen; in Texten steht dafür «< 0.001».

Code: `analysis/trends.py`, Tests: `tests/test_trends.py` (synthetische Reihen mit bekanntem Ergebnis).

## 4. Reproduktion von LN1 (Schwelle 80 %)

| Kennzahl | LN1 | LN2 | übereinstimmend |
| --- | --- | --- | --- |
| BRW Trend | +0.95, p < 0.001 | +0.948, p < 0.001 | ja |
| SPO Trend | +0.24, p = 0.045, MK p = 0.079 | +0.236, p = 0.045, MK p = 0.079 | ja |
| SUM Trend | +1.13, p = 0.148, n = 14 | +1.126, p = 0.148, n = 14 | ja |
| BRW − SPO | +0.67, p = 0.001, 32 Jahre | +0.674, p = 0.00097 (in LN1 auf 0.001 gerundet), 32 Jahre | ja |
| SUM − SPO | +0.69, p = 0.45 | +0.693, p = 0.450 | ja |
| BRW Winter − Sommer | +0.49, p = 0.044 | +0.488, p = 0.04391 (LN1-Methode) | ja |

Eine methodische Präzisierung: Das LN1-Modell für H3 verwendet alle vollständigen Winter (41) und Sommer (41), auch aus Jahren, in denen die andere Saison fehlt. Auf gemeinsamen Jahren (35) ergibt sich +0.434 (0.001 bis 0.868), p = 0.049; die gepaarte Differenzreihe ergibt p = 0.051 (OLS) bzw. 0.036 (HAC). Details und Einordnung in Abschnitt 5, FF3. Quelle: `h3_winter_minus_summer.csv`.

## 5. Antworten auf die Forschungsfragen

### FF1: Wie stark sind die Jahresmittel gestiegen?

**Hypothese H1:** Utqiaġvik zeigt einen signifikant positiven Temperaturtrend.

**Methode:** OLS und Mann-Kendall auf den vollständigen Jahren (Schwelle 80 %), voller Zeitraum je Station.

| Station | Jahre | Zeitraum | OLS °C/Jz (95 %-KI) | p (OLS) | Sen °C/Jz | p (MK) | p (Hamed-Rao) | Lag-1 / Durbin-Watson |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW | 34 | 1978–2025 | +0.95 (+0.68 bis +1.22) | < 0.001 | +0.93 | < 0.001 | < 0.001 | −0.14 / 2.25 |
| SPO | 43 | 1978–2025 | +0.24 (+0.005 bis +0.47) | 0.045 | +0.18 | 0.079 | 0.079 | −0.11 / 2.13 |
| SUM | 14 | 2009–2024 | +1.13 (−0.46 bis +2.71) | 0.148 | +1.36 | 0.112 | 0.112 | −0.40 / 2.75 |

**Statistische Interpretation:** H1 ist **bestätigt**: Beide Tests sind bei Utqiaġvik hoch signifikant, das KI liegt deutlich über null. Die Diagnosen zeigen keinen klaren Hinweis auf positive Autokorrelation erster Ordnung (Lag-1 negativ, Durbin-Watson über 2), und Hamed-Rao ändert die Mann-Kendall-p-Werte bei SPO und SUM nicht; bei Utqiaġvik sinkt p von 2.5 × 10⁻⁷ auf 3.0 × 10⁻¹³, der Schluss (p < 0.001) bleibt gleich. Damit ist die Sorge aus LN1 entschärft, aber nicht ausgeräumt: Abhängigkeit höherer Ordnung und Heteroskedastizität sind nicht ausgeschlossen, und wegen fehlender Kalenderjahre sind die Diagnosen Näherungen (Abschnitt 3). Für den Südpol widersprechen sich die Tests (OLS knapp signifikant, Mann-Kendall nicht), das KI reicht fast bis null. Für Summit ist kein Trend nachweisbar.

**Inhaltliche Interpretation:** +0.95 °C pro Jahrzehnt entsprechen über 1978–2025 rund 4.5 °C. Das ist auch klimatisch bedeutend, nicht nur statistisch. Der Südpol erwärmt sich über den ganzen Zeitraum nur schwach. Summit zeigt eine grosse geschätzte Erwärmung, die Reihe ist aber zu kurz, um sie von natürlichen Schwankungen zu trennen. Ein nicht signifikanter Trend heisst nicht «keine Erwärmung».

**Fazit FF1:** Utqiaġvik: deutliche, robuste Erwärmung. Südpol: schwache, unsichere Erwärmung. Summit: mit den Daten nicht zu entscheiden.

### FF2: Erwärmt sich die Arktis schneller als die Antarktis?

**Hypothese H2:** Der Temperaturtrend in Utqiaġvik ist steiler als am Südpol.

**Methode:** Interaktionsmodell auf gemeinsamen vollständigen Jahren (wie LN1), dazu als Gegenprobe der Trend der Differenzreihe.

| Paar | gemeinsame Jahre | Differenz °C/Jz (95 %-KI) | p (Interaktion) | p (Differenzreihe, OLS) | p (Differenzreihe, HAC) |
| --- | --- | --- | --- | --- | --- |
| BRW − SPO | 32 (1978–2025) | +0.67 (+0.29 bis +1.06) | < 0.001 | < 0.001 | < 0.001 |
| SUM − SPO | 13 (2009–2024) | +0.69 (−1.18 bis +2.56) | 0.450 | 0.429 | – (n < 30) |
| BRW − SUM | 10 (2009–2024) | −0.27 (−2.62 bis +2.08) | 0.811 | 0.798 | – (n < 30) |

**Statistische Interpretation:** H2 ist für Utqiaġvik gegen den Südpol **bestätigt**, mit beiden Verfahren. Für Summit gegen den Südpol ist kein Unterschied nachweisbar: Das KI reicht von −1.2 bis +2.6 °C/Jz.

**Inhaltliche Interpretation:** Die Forschungsfrage spricht von «Arktis» und «Antarktis». Unsere Daten beantworten sie nur für zwei Punkte: Utqiaġvik erwärmt sich schneller als der Südpol. Ob das für die Arktis gegenüber der Antarktis allgemein gilt, kann man aus drei Stationen nicht ableiten (Abschnitt 7). Die Hypothese H2 war schon in LN1 bewusst auf Utqiaġvik gegen Südpol formuliert, weil Summit zu kurz ist; daran halten wir fest und ändern sie nicht nachträglich.

**Fazit FF2:** Ja für Utqiaġvik gegenüber dem Südpol (+0.67 °C/Jz, robust). Für Summit und für die Polarregionen als Ganzes nicht zu belegen.

### FF3: In welcher Jahreszeit ist die Erwärmung am stärksten?

**Hypothese H3:** In Utqiaġvik erwärmt sich der Winter stärker als der Sommer.

**Methode:** Trend pro meteorologischer Jahreszeit (nach Hemisphäre benannt, eine Saison zählt nur mit drei gültigen Monaten). Differenz Winter − Sommer im Interaktionsmodell (LN1) und, auf gemeinsamen Jahren, als Trend der gepaarten Differenzreihe.

| Station | Winter | Frühling | Sommer | Herbst |
| --- | --- | --- | --- | --- |
| BRW | +0.81 (+0.38 bis +1.25) | +0.91 (+0.56 bis +1.27) | +0.33 (+0.11 bis +0.54) | **+1.60** (+1.18 bis +2.03) |
| SPO | +0.33 (−0.08 bis +0.75) | +0.33 (+0.02 bis +0.65) | −0.10 (−0.40 bis +0.20) | +0.13 (−0.16 bis +0.42) |
| SUM (explorativ, 16–17 Saisons) | −0.48 (−2.81 bis +1.84) | +2.47 (+0.53 bis +4.41) | +1.74 (+0.28 bis +3.20) | +3.07 (+0.60 bis +5.54) |

Winter − Sommer in Utqiaġvik (Quelle `h3_winter_minus_summer.csv`):

| Methode | Daten | Differenz °C/Jz | 95 %-KI | p |
| --- | --- | --- | --- | --- |
| Interaktionsmodell (LN1, Referenz) | 82 Saisonwerte (41 Winter, 41 Sommer) | +0.488 | +0.014 bis +0.963 | 0.044 |
| Interaktionsmodell, gemeinsame Jahre | 35 Jahre (70 Saisonwerte) | +0.434 | +0.001 bis +0.868 | 0.049 |
| Differenzreihe Winter − Sommer, OLS | 35 Jahre | +0.434 | −0.001 bis +0.870 | 0.051 |
| Differenzreihe Winter − Sommer, HAC | 35 Jahre | +0.434 | +0.028 bis +0.841 | 0.036 |

**Warum unterschiedliche Unsicherheiten bei gleicher Steigung?** Auf denselben gemeinsamen Jahren schätzen Interaktionsmodell und Differenzreihe exakt dieselbe Differenz der Steigungen. Die Standardfehler entstehen aber verschieden: Das Interaktionsmodell behandelt Winter- und Sommerwerte als unabhängige Beobachtungen mit einer gemeinsamen Residuenvarianz (70 Werte, 66 Freiheitsgrade) und ignoriert, dass Winter und Sommer desselben Jahres gepaart sind. Die Differenzreihe nutzt die Paarung (gemeinsame Jahresschwankungen heben sich auf), hat aber nur 35 Werte und 33 Freiheitsgrade. HAC lässt zusätzlich Autokorrelation und Heteroskedastizität zu und ist eine Näherung (Abschnitt 3). Liegen die p-Werte wie hier um 0.05, entscheidet die Methode über «signifikant» oder nicht. Wir berichten deshalb alle vier Werte.

**Statistische Interpretation:** Die Ergebnisse liefern Hinweise darauf, dass sich der Winter in Utqiaġvik stärker erwärmt als der Sommer. Die statistische Signifikanz hängt jedoch von der gewählten Methode ab, weshalb H3 nur eingeschränkt gestützt wird. Die Richtung ist in allen Varianten gleich (+0.43 bis +0.49 °C/Jz), die p-Werte liegen zwischen 0.036 und 0.051, und die KI-Grenzen liegen nahe bei null. Das Ergebnis ist deutlich weniger robust als H1 und H2. Die LN1-Hypothese und der LN1-Referenzwert bleiben unverändert. Am Südpol ist nur der Frühling (Sep–Nov) in OLS knapp signifikant, nicht aber im Mann-Kendall-Test (p = 0.093). Summit zeigt starke, aber sehr unsichere Saisontrends.

**Inhaltliche Interpretation:** Die stärkste Erwärmung in Utqiaġvik liegt im Herbst, nicht im Winter. Das passt zur Erklärung, dass weniger Meereis im Sommer das Zufrieren im Herbst verzögert und das offene Wasser Wärme an die Luft abgibt (Screen & Simmonds, 2010). Diese Ursache haben wir mit unseren Daten nicht selbst getestet; wir haben keine Meereisdaten.

**Fazit FF3:** In Utqiaġvik erwärmt sich der Herbst am stärksten (+1.60 °C/Jz). Es gibt Hinweise, dass sich der Winter stärker erwärmt als der Sommer; H3 wird nur eingeschränkt gestützt, weil die Signifikanz von der Methode abhängt.

## 6. Sensitivität der Mindestabdeckung (Feedback Kolloquium 1, Frage 2)

Quelle: `sensitivity_coverage_sites.csv`, `sensitivity_coverage_pairs.csv`, `sensitivity_year_composition.csv`, Grafik `docs/figures/fig3_sensitivitaet_schwelle.png`.

| Schwelle | BRW: Jahre, Trend (KI), p | SPO: Jahre, Trend (KI), p / MK-p | SUM: Jahre, Trend (KI), p | BRW − SPO: gem. Jahre, Diff., p |
| --- | --- | --- | --- | --- |
| 60 % | 42, +0.95 (+0.72 bis +1.18), < 0.001 | 44, +0.23 (+0.004 bis +0.46), 0.047 / 0.084 | 16, +1.87 (+0.13 bis +3.61), 0.037 | 38, +0.71, < 0.001 |
| 70 % | 38, +0.96 (+0.70 bis +1.21), < 0.001 | 43, +0.24 (+0.005 bis +0.47), 0.045 / 0.079 | 15, +1.92 (+0.16 bis +3.68), 0.035 | 34, +0.67, < 0.001 |
| **80 %** | **34, +0.95 (+0.68 bis +1.22), < 0.001** | **43, +0.24 (+0.005 bis +0.47), 0.045 / 0.079** | **14, +1.13 (−0.46 bis +2.71), 0.148** | **32, +0.67, < 0.001** |
| 90 % | 30, +0.98 (+0.67 bis +1.28), < 0.001 | 29, +0.23 (+0.0005 bis +0.46), 0.050 / 0.021 | 14, +1.13 (−0.46 bis +2.71), 0.148 | 20, +0.72, < 0.001 |
| 95 % | 19, +1.03 (+0.63 bis +1.44), < 0.001 | 19, +0.24 (−0.07 bis +0.56), 0.121 / 0.025 | 10, +0.54 (−1.60 bis +2.68), 0.579 | 9, +0.51, 0.063 |

Gültige Monate je Schwelle (60 → 95 %): BRW 592 → 529, SPO 587 → 533, SUM 218 → 210.

**Wie die Zusammensetzung der Stichprobe den Trend verändert:**

- **Utqiaġvik ist robust.** Die Schwelle ändert die Zahl der Jahre stark (42 → 19), den Trend kaum (+0.95 bis +1.03). Die wegfallenden Jahre liegen über die ganze Reihe verteilt, sie verschieben die Gerade nicht.
- **Der Südpol bleibt unsicher.** Der Trend ist stabil (+0.23 bis +0.24). Die OLS-p-Werte liegen bei 60–90 % knapp unter 0.05 (0.045–0.050), bei 95 % bei 0.121; OLS und Mann-Kendall sind sich nur bei 90 % einig (beide signifikant). Bei 90 % fallen 14 Jahre weg, die meisten aus 1981–2007.
- **Summit hängt an einzelnen Jahren.** Von 80 % auf 70 % kommt genau ein Jahr hinzu: 2025. Dieses eine Jahr am Ende einer 15-jährigen Reihe hebt den Trend von +1.13 auf +1.92 °C/Jz und macht ihn signifikant (p = 0.035). Bei 95 % fallen 2009, 2015, 2017 und 2023 weg, und der Trend sinkt auf +0.54. Endpunkte haben in kurzen Reihen eine grosse Hebelwirkung. Die Signifikanz bei 60 und 70 % ist deshalb kein belastbarer Befund.
- **BRW − SPO bleibt bei 60–90 % signifikant** (+0.67 bis +0.72 °C/Jz). Bei 95 % bleiben nur 9 gemeinsame Jahre, die Differenz ist dann kleiner (+0.51) und mit p = 0.063 nicht mehr signifikant.

**Entscheid:** 80 % bleibt die Referenz. Lockerere Schwellen nehmen Monate mit bis zu 40 % fehlenden Stunden auf. Liegen die Lücken ungleich über den Monat verteilt (z. B. bei raschem Abkühlen in der Polarnacht), **kann** das Monatsmittel verzerrt werden; ob das in unseren Daten geschieht, haben wir nicht einzeln untersucht. Strengere Schwellen halbieren die Stichprobe. Bei 80 % sind die Kernaussagen (H1, H2) gleich wie bei 70 und 90 %; es gibt also keinen Hinweis, dass die Schwelle das Ergebnis «macht».

## 7. Aussagekraft: Standort, Zeitraum und Literatur (Feedback Kolloquium 1, Frage 3)

### Einfluss des Beobachtungszeitraums

Quelle: `common_period_trends.csv`, `sensitivity_start_year.csv`, `period_windows.csv`, Grafik `fig4_startjahr.png`.

- **Gemeinsamer Zeitraum:** Bei 80 % sind nur 10 Jahre bei allen drei Stationen vollständig (2009–2012, 2014, 2015, 2019, 2021, 2023, 2024). Darauf: BRW +0.77 (−0.84 bis +2.38), SUM +1.04 (−0.94 bis +3.02), SPO −0.01 (−1.15 bis +1.13), alle nicht signifikant. Ein Vergleich auf denselben Jahren ist also **möglich**, hat aber wenig statistische Aussagekraft. Zu unterscheiden sind drei Dinge: (1) **Vergleichbarkeit der Jahre** ist auf diesen 10 Jahren gegeben; (2) die **statistische Unsicherheit** ist bei 10 Werten gross (KI-Breiten über 2 °C/Jz); (3) ob diese 10 Jahre (2009–2024, mit Lücken) für längere Zeiträume **repräsentativ** sind, ist offen.
- **Startjahr:** Der Südpol-Trend hängt stark davon ab, wann die Reihe beginnt. Ab 1984: +0.17 (p = 0.169), ab 1996: +0.55 (p = 0.007), ab 2000: +0.65 (p = 0.014). Utqiaġvik liegt für alle Startjahre bis 2000 zwischen +0.84 und +1.08, also deutlich stabiler.
- **Zeitfenster 1989–2018:** Südpol +0.35 (−0.004 bis +0.71), p = 0.053, 27 Jahre.

Ein Trend gilt also nur für seinen Zeitraum. Der schwache Gesamttrend am Südpol entsteht, weil die ersten Jahrzehnte kaum Erwärmung zeigen und die Erwärmung erst später einsetzt.

### Einfluss des Standorts

| | Utqiaġvik | Summit | Südpol |
| --- | --- | --- | --- |
| Lage | Küste am Nordpolarmeer | Grönländischer Eisschild | Antarktisches Hochplateau |
| Höhe* | 11 m | 3'210 m | 2'810 m |
| Mitteltemperatur | −10.9 °C | −28.5 °C | −48.8 °C |
| Einfluss Meer/Meereis | direkt | gering | sehr gering |

\* Höhen aus dem NOAA-GML-Stationsverzeichnis, geprüft am 8.12.2026 (Summit 3'209.54 m). Aktuelle Stationswerte, keine historisch geprüften Instrumentenstandorte.

Utqiaġvik misst die Luft direkt über einer Küste, an der sich die Meereisbedeckung stark verändert. Summit und der Südpol liegen hoch und weit im Inneren von Eisschilden, wo das Meer wenig Einfluss hat. Der Unterschied zwischen Utqiaġvik und dem Südpol vermischt darum zwei Effekte: Nord gegen Süd und Küste gegen Hochplateau. Mit nur einer Station pro Lagetyp lassen sie sich nicht trennen. Summit wäre der passende Vergleich (Hochlage in der Arktis), ist aber zu kurz.

### Natürliche Variabilität und statistische Unsicherheit

Die Jahresmittel schwanken stark: Am Südpol erklärt der lineare Trend nur 9 % der Varianz (R² = 0.09), in Utqiaġvik 62 %. Polare Regionen gehören zu den variabelsten Klimazonen. Je kürzer die Reihe, desto stärker prägen einzelne warme oder kalte Jahre die Steigung, wie bei Summit (Abschnitt 6).

### Einordnung mit Literatur

> **Prüfung der Quellen:** Die sieben in LN2 neuen Quellen haben wir am 8.12.2026 am Original bzw. beim Verlag geprüft (Angaben und zitierte Aussage). Die Zahlen aus den Studien dienen nur der Einordnung; sie sind mit anderen Daten und Methoden entstanden.

- **Verstärkte Erwärmung der Arktis.** Laut IPCC (2021, Atlas.11.2 «Arctic» und Kapitel 10) hat sich die Arktis in den letzten 50 Jahren sehr wahrscheinlich mehr als doppelt so schnell erwärmt wie das globale Mittel. Rantanen et al. (2022) finden für 1979–2021 eine fast viermal so schnelle Erwärmung wie global. Beide Aussagen betreffen die Region, nicht einzelne Stationen; unsere drei Stationen belegen sie nicht. Serreze & Barry (2011) fassen die Mechanismen zusammen: Meereis-Rückkopplung, atmosphärischer und ozeanischer Wärmetransport sowie Wolken- und Wasserdampf-Rückkopplungen. Wir schreiben unsere Trends keinem dieser Mechanismen zu. **Vergleichbarkeit:** Diese Studien mitteln über das ganze Gebiet nördlich des Polarkreises, verwenden gerasterte Datensätze und vergleichen mit dem globalen Mittel. Wir messen an einem Küstenpunkt und vergleichen mit dem Südpol. Unser Utqiaġvik-Trend ist mit einer starken arktischen Erwärmung **vereinbar**, belegt sie aber nicht. Eine einzelne Küstenstation kann wegen der Meereisnähe stärker oder schwächer sein als das regionale Mittel.
- **Herbst-Erwärmung.** Screen & Simmonds (2010) erklären die Verstärkung in Herbst und Winter mit dem Wärmeverlust des eisfreien Ozeans. Das passt zu unserem stärksten Saisontrend im Herbst. **Vergleichbarkeit:** regionale Analyse über dem Arktischen Ozean, nicht stationsbezogen.
- **Südpol.** Clem et al. (2020; Fassung mit den Verlagskorrekturen von 2021 und 2023) berichten für 1989–2018 eine Erwärmung am Südpol von +0.61 ± 0.34 °C pro Jahrzehnt. Unser Wert für dasselbe Fenster ist +0.35 °C/Jz (95 %-KI −0.004 bis +0.71, p = 0.053, n = 27 vollständige Jahre) und damit nicht signifikant. Die Richtung stimmt überein, auch unsere Startjahr-Analyse zeigt ab den 1990er-Jahren steilere Trends. Mögliche Gründe für die Differenz, die wir **nicht geprüft** haben: Wir verwenden nur Jahre mit 12 gültigen Monaten (27 statt 30 Jahre), mitteln Stundenwerte über Monats- zu Jahresmitteln, nutzen die Stunden-2-m-Temperatur der NOAA-in-situ-Dateien und eine einfache OLS-Regression; die Studie kann eine andere Reihe, Aggregation oder Methode verwenden.
- **Summit.** McGrath et al. (2013) berichten für 1982–2011 eine Erwärmung von 0.09 ± 0.01 °C pro Jahr (= 0.90 ± 0.10 °C/Jz). Unser Wert (+1.13 °C/Jz bei 80 %, 2009–2024, n = 14) hat ein KI, das null einschliesst. **Vergleichbarkeit:** nur teilweise. Die nominalen Zeiträume überschneiden sich nur 2009–2011; Beobachtungszeitraum, Datensätze und Methoden unterscheiden sich. Der Vergleich dient nur der Einordnung, unsere Reihe allein belegt keinen Trend.

**Grenzen der Verallgemeinerung:** Drei Punktstationen sind keine Stichprobe der Polargebiete. Für Aussagen über «die Arktis» oder «die Antarktis» bräuchte es flächige Datensätze (Reanalysen, Stationsnetze, Satellitendaten) oder deutlich mehr Stationen pro Lagetyp. Unsere Ergebnisse sind Aussagen über diese drei Orte und ihre Messzeiträume.

## 8. Limitationen

1. **Räumlich:** drei Stationen, je ein Lagetyp, Nord/Süd und Küste/Hochplateau vermischt.
2. **Zeitlich:** unterschiedliche Messdauer; nur 10 gemeinsame vollständige Jahre aller Stationen; Summit nur 14 Jahre.
3. **Datenlücken:** Utqiaġvik verliert bei 80 % 19 von 53 Jahren (1973–2025 → 34 vollständige Jahre), darunter 1973–1977 und 1987–1991. Am Südpol fehlt 1976 ganz (keine Datei).
4. **Statistik:** lineare Trends über Jahrzehnte vereinfachen; Verläufe mit Phasen (Südpol) werden schlecht abgebildet. Viele explorative Varianten erhöhen die Chance auf Zufallsbefunde; wir werten sie deshalb nicht als Bestätigung.
5. **Messtechnik:** mögliche Instrumenten- oder Standortwechsel sind nicht korrigiert (Homogenisierung fehlt).
6. **Einzelwerte:** Ein unplausibler Summit-Wert (+25.0 °C am 5.6.2014, 19 UTC; Nachbarstunden −12.3 und −13.8 °C) liegt innerhalb der Plausibilitätsgrenzen und bleibt in den Daten. Explorative Sensitivität ohne diesen Wert (`sensitivity_summit_outlier.csv`, gleiche Regeln wie dbt): Juni 2014 −14.320 → −14.375 °C, Jahresmittel 2014 −28.583 → −28.588 °C (−0.005 °C), Summit-Trend +1.1258 → +1.1263 °C/Jz, p 0.1481 → 0.1479. Die Ergebnisse ändern sich praktisch nicht; Rohdaten und Referenz bleiben unverändert. Ein systematisches, exploratives Screening auf isolierte Sprünge (Abschnitt 2, `outlier_spikes_summary.csv`) findet in 1'009'346 gültigen Stundenwerten zwei auffällige Werte: den Summit-Wert und −8.0 °C am Südpol am 30.12.1984, 20 UTC (beide Nachbarstunden −21.3 °C). Die Wirkung des Südpol-Werts auf die Ergebnisse ist nicht untersucht. Das Screening belegt nicht, dass alle übrigen Werte korrekt sind. Die aus LN1 übernommenen Literaturangaben sind nicht erneut geprüft.
7. **Datenstand:** Download vom 23.10.2026 eingefroren, 2026 unvollständig.

## 9. Fazit

Utqiaġvik an der Küste Alaskas erwärmt sich seit 1978 um rund 0.95 °C pro Jahrzehnt, robust über alle Prüfungen und deutlich schneller als der Südpol (+0.67 °C/Jz Unterschied). Der Südpol zeigt über die ganze Reihe nur eine schwache, statistisch unsichere Erwärmung, die seit den 1990er-Jahren stärker ist. Summit ist zu kurz für eine Trendaussage; sein Trend hängt an einzelnen Jahren. Die Ergebnisse sind mit der Literatur zur verstärkten Erwärmung der Arktis vereinbar, gelten aber für drei Orte und ihre Messzeiträume, nicht für ganze Polargebiete.

## Literatur

Status: «übernommen» = in LN1 im README zitiert, in LN2 nicht erneut geprüft; «geprüft 8.12.2026» = in LN2 neu, Angaben und zitierte Aussage am Original bzw. beim Verlag geprüft.

- Clem, K. R., Fogt, R. L., Turner, J., Lintner, B. R., Marshall, G. J., Miller, J. R., & Renwick, J. A. (2020). Record warming at the South Pole during the past three decades. *Nature Climate Change, 10*, 762–770. https://doi.org/10.1038/s41558-020-0815-z (zitiert in der korrigierten Fassung; Verlagskorrekturen https://doi.org/10.1038/s41558-021-01073-y und https://doi.org/10.1038/s41558-023-01882-3) (geprüft 8.12.2026)
- Hamed, K. H., & Rao, A. R. (1998). A modified Mann-Kendall trend test for autocorrelated data. *Journal of Hydrology, 204*, 182–196. https://doi.org/10.1016/S0022-1694(97)00125-X (geprüft 8.12.2026)
- IPCC (2021). *Climate Change 2021: The Physical Science Basis. Contribution of Working Group I to the Sixth Assessment Report of the Intergovernmental Panel on Climate Change*. Cambridge University Press. https://doi.org/10.1017/9781009157896. Zitierte Stellen: Atlas, Abschnitt Atlas.11.2 «Arctic» (https://www.ipcc.ch/report/ar6/wg1/chapter/atlas/) und Kapitel 10 (https://www.ipcc.ch/report/ar6/wg1/chapter/chapter-10/) (geprüft 8.12.2026)
- Kendall, M. G. (1975). *Rank correlation methods* (4. Aufl.). Charles Griffin. (übernommen)
- Mann, H. B. (1945). Nonparametric tests against trend. *Econometrica, 13*(3), 245–259. (übernommen)
- McGrath, D., Colgan, W., Bayou, N., Muto, A., & Steffen, K. (2013). Recent warming at Summit, Greenland: Global context and implications. *Geophysical Research Letters, 40*, 2091–2096. https://doi.org/10.1002/grl.50456 (geprüft 8.12.2026)
- Newey, W. K., & West, K. D. (1987). A simple, positive semi-definite, heteroskedasticity and autocorrelation consistent covariance matrix. *Econometrica, 55*(3), 703–708. https://doi.org/10.2307/1913610 (geprüft 8.12.2026)
- Rantanen, M., Karpechko, A. Y., Lipponen, A., Nordling, K., Hyvärinen, O., Ruosteenoja, K., Vihma, T., & Laaksonen, A. (2022). The Arctic has warmed nearly four times faster than the globe since 1979. *Communications Earth & Environment, 3*, Artikel 168. https://doi.org/10.1038/s43247-022-00498-3 (geprüft 8.12.2026)
- Reis, J., & Housley, M. (2022). *Fundamentals of data engineering*. O'Reilly Media. (übernommen)
- Screen, J. A., & Simmonds, I. (2010). Increasing fall-winter energy loss from the Arctic Ocean and its role in Arctic temperature amplification. *Geophysical Research Letters, 37*(16), L16707. https://doi.org/10.1029/2010GL044136 (übernommen)
- Sen, P. K. (1968). Estimates of the regression coefficient based on Kendall's tau. *Journal of the American Statistical Association, 63*(324), 1379–1389. (übernommen)
- Serreze, M. C., & Barry, R. G. (2011). Processes and impacts of Arctic amplification: A research synthesis. *Global and Planetary Change, 77*, 85–96. https://doi.org/10.1016/j.gloplacha.2011.03.004 (geprüft 8.12.2026)
