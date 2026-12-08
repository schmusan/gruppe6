# Präsentation LN2: Inhalte, Zahlen und Grafiken

Data Engineering HS26 · Gruppe 6. Grundlage für die Folien. Alle Zahlen stammen aus `docs/results/` (Schwelle 80 %, falls nicht anders angegeben). Umgesetzt in `praesentation/LN2_Praesentation.pptx` (Gestaltung wie LN1; Sprechernotizen in der PowerPoint).

## Ablauf (ca. 14 Minuten inklusive Demo)

| Nr. | Folie | Kernaussage | Material |
| --- | --- | --- | --- |
| 1 | Titel | Leitfrage; LN1 → LN2 in einem Satz | Karte aus LN1 |
| 2 | Ausgangslage | gleiche Daten, neue Frage: Wie belastbar sind die Ergebnisse? | Manifest |
| 3 | Forschungsfragen und Hypothesen | Wortlaut aus LN1, ohne Ergebnisse | `docs/konzept.md` |
| 4 | Methodik und Studiendesign | bestätigend (80 %, voller Zeitraum) vs. explorativ (Varianten) | `docs/resultate_ln2.md` Abschnitte 2–3 |
| 5 | Weiterentwicklung in LN2 | Zielgruppe und Serving, methodische Robustheit, wissenschaftliche Aussagekraft | `docs/traceability.md` |
| 6 | Lifecycle | fünf Phasen, sechs Undercurrents | `docs/lifecycle.md` |
| 7 | Architektur | ein Datenfluss, eine Implementierung der Trends; gemessene Laufzeit und Speicherreduktion, Skalierbarkeit bei grösseren Datenmengen nicht getestet | `docs/lifecycle.md`, `docs/storage_evaluation.md` |
| 8 | Datenqualität | Monatskalender; fehlende Monate nie 0 °C; exploratives Screening auf isolierte Sprünge | `praesentation/abbildungen/datenabdeckung_dunkel.png`, `docs/results/outlier_spikes_summary.csv` |
| 9 | Deployment und Tests | Docker, CI mit Reproduzierbarkeitsprüfung, 36/11/30 Tests | `docs/serving.md` Abschnitte 4–5 |
| 10 | Hypothesentests | H1, H2 bestätigt; H3 nur eingeschränkt gestützt | `praesentation/abbildungen/anomalien_trends_dunkel.png`, Tabelle «H3 nach Methode» |
| 11 | Robustheit: Mindestabdeckung | Utqiaġvik stabil, Summit springt durch ein Jahr | native Diagramme aus `sensitivity_coverage_sites.csv` |
| 12 | Robustheit: Beobachtungszeitraum | Startjahr prägt den Südpol-Trend; 10 gemeinsame Jahre mit geringer Aussagekraft | `praesentation/abbildungen/startjahr_dunkel.png` |
| 13 | Einordnung in die Literatur | vereinbar, aber nur für diese Orte; räumliche Grenzen | `docs/resultate_ln2.md` Abschnitt 7 |
| 14 | Serving mit Live-Demo | Zielgruppe, Informationsbedarf, Dashboard (Demo max. 2 Minuten) | `docs/serving.md` |
| 15 | Antworten und Fazit | drei Antworten, Fazit, Grenzen, Ausblick | unten |

Die Präsentationsgrafiken in `praesentation/abbildungen/` zeigen denselben Inhalt wie `docs/figures/fig1`, `fig2`, `fig4` und `fig5`, nur im dunklen Folienstil (`praesentation/praesentationsgrafiken.py`).

Live-Demo statt Screenshots ist möglich: `docker run --rm -p 8501:8501 polar-dashboard` vor der Präsentation starten. Die Screenshots dienen als Rückfallebene.

## Rückmeldung zu Kolloquium 1 und Umsetzung (Folie 5)

Die drei Zeilen sind die drei Fragen der schriftlichen Rückmeldung nach Kolloquium 1. Auf den Folien erscheinen sie als Themen (Zielgruppe und Serving, methodische Robustheit, wissenschaftliche Aussagekraft), nicht als nummerierte Feedbackpunkte.

| Frage der Rückmeldung | Was wir gemacht haben | Ergebnis |
| --- | --- | --- |
| Zielgruppe und Serving | Zielgruppe definiert (klimainteressierte Nicht-Fachleute mit Statistik-Grundwissen), Dashboard zeigt Lage, Höhe, Messdauer, Lücken, gemeinsame Jahre und Unsicherheit | 5 Seiten, Docker |
| Schwelle 80 % | Schwellen 60–95 % in dbt, Trends mit KI je Schwelle | BRW robust, SUM hängt an einzelnen Jahren |
| Aussagekraft und Literatur | gemeinsamer Zeitraum, Startjahr, Lage, Literatur mit Vergleichbarkeit | nur Aussagen über drei Orte |

## Wichtigste Zahlen

| Aussage | Zahl | Quelle |
| --- | --- | --- |
| Utqiaġvik-Trend | +0.95 °C/Jz (KI +0.68 bis +1.22), p < 0.001, 34 Jahre 1978–2025 | `h1_trends_reference.csv` |
| Utqiaġvik über alle Schwellen | +0.95 bis +1.03 °C/Jz (19–42 Jahre) | `sensitivity_coverage_sites.csv` |
| Südpol-Trend | +0.24 °C/Jz (KI +0.005 bis +0.47), p = 0.045, Mann-Kendall p = 0.079 | `h1_trends_reference.csv` |
| Summit-Trend | +1.13 °C/Jz (KI −0.46 bis +2.71), p = 0.148, 14 Jahre | `h1_trends_reference.csv` |
| Summit bei 70 % | 15 Jahre (+2025), +1.92 °C/Jz, p = 0.035 | `sensitivity_coverage_sites.csv`, `sensitivity_year_composition.csv` |
| Unterschied BRW − SPO | +0.67 °C/Jz (KI +0.29 bis +1.06), p < 0.001, 32 gemeinsame Jahre | `h2_slope_differences_reference.csv` |
| Gemeinsame Jahre aller Stationen | 10 (2009–2012, 2014, 2015, 2019, 2021, 2023, 2024), kein Trend signifikant | `common_period_trends.csv` |
| Südpol je Startjahr | ab 1984: +0.17; ab 1996: +0.55 (p = 0.007); ab 2000: +0.65 | `sensitivity_start_year.csv` |
| Südpol 1989–2018 | +0.35 °C/Jz (KI −0.004 bis +0.71), p = 0.053, 27 Jahre | `period_windows.csv` |
| Herbst Utqiaġvik | +1.60 °C/Jz (KI +1.18 bis +2.03) | `h3_seasonal_trends.csv` |
| Winter − Sommer Utqiaġvik | +0.49 °C/Jz, p = 0.044 (LN1-Modell); gemeinsame Jahre +0.43: p = 0.049 (Interaktion), 0.051 (Differenzreihe OLS), 0.036 (Differenzreihe HAC) | `h3_winter_minus_summer.csv` |
| Autokorrelation | Lag-1 der Residuen: BRW −0.14, SPO −0.11 → kein klarer Hinweis auf positive Autokorrelation erster Ordnung (höhere Ordnung nicht ausgeschlossen) | `h1_trends_reference.csv` |
| Summit ohne Einzelwert 5.6.2014 (+25 °C) | Trend +1.1263 statt +1.1258 °C/Jz, p 0.148; Jahr 2014 −0.005 °C (explorativ) | `sensitivity_summit_outlier.csv` |
| Datenqualität | 36 dbt-Tests, pytest, Reproduzierbarkeitsprüfung und Docker-Build in GitHub Actions bestanden | Pipeline-Lauf, CI |

## H3 nach Methode (Folie 10)

| Methode | Daten | Winter − Sommer °C/Jz | 95 %-KI | p |
| --- | --- | --- | --- | --- |
| Interaktionsmodell (LN1, Referenz) | 82 Saisonwerte | +0.49 | +0.01 bis +0.96 | 0.044 |
| Interaktionsmodell, gemeinsame Jahre | 35 Jahre | +0.43 | +0.001 bis +0.87 | 0.049 |
| Differenzreihe, OLS | 35 Jahre | +0.43 | −0.001 bis +0.87 | 0.051 |
| Differenzreihe, HAC | 35 Jahre | +0.43 | +0.03 bis +0.84 | 0.036 |

Gleiche Steigung auf gemeinsamen Jahren, andere Unsicherheit: Das Interaktionsmodell behandelt Winter und Sommer als unabhängige Werte, die Differenzreihe nutzt die Paarung pro Jahr, hat aber weniger Freiheitsgrade.

## Grafiken und Screenshots

Präsentationsgrafiken: `docs/figures/fig1_datenabdeckung.png`, `fig2_anomalien_trends.png`, `fig3_sensitivitaet_schwelle.png`, `fig4_startjahr.png`, `fig5_saisontrends.png`. Dashboard: `docs/figures/dashboard_1_uebersicht.png` bis `dashboard_5_interpretation.png` (Stand 8.12.2026, aktuelle Fassung des Dashboards).

## Antworten auf die Forschungsfragen (Folie 15)

- **FF1:** Utqiaġvik erwärmt sich um +0.95 °C pro Jahrzehnt (H1 bestätigt, robust). Der Südpol erwärmt sich nur schwach und unsicher (+0.24). Summit zeigt einen positiven, aber statistisch unsicheren und methodisch sensitiven Trend.
- **FF2:** Utqiaġvik erwärmt sich um +0.67 °C pro Jahrzehnt schneller als der Südpol (H2 bestätigt). Für «die Arktis» gegenüber «der Antarktis» allgemein lässt sich das aus drei Stationen nicht ableiten.
- **FF3:** In Utqiaġvik erwärmt sich der Herbst am stärksten (+1.60). Die Ergebnisse liefern Hinweise darauf, dass sich der Winter stärker erwärmt als der Sommer. Die Signifikanz hängt jedoch von der Methode ab (p = 0.036 bis 0.051), deshalb wird H3 nur eingeschränkt gestützt.

## Limitationen und Ausblick (Folien 13 und 15)

- Drei Punktstationen, Lage (Küste/Hochplateau) und Region (Nord/Süd) vermischt.
- Unterschiedliche, teils kurze Messreihen; Vergleich auf den 10 gemeinsamen Jahren möglich, aber mit geringer Aussagekraft.
- Keine Homogenisierung. Ein exploratives Screening findet zwei isolierte Einzelwerte (Summit +25.0 °C am 5.6.2014, Südpol −8.0 °C am 30.12.1984); beide bleiben in den Daten. Die Wirkung des Südpol-Werts ist nicht untersucht.
- Literatur nur zur Einordnung: Südpol 1989–2018 bei Clem et al. (2020) +0.61 ± 0.34 °C/Jz, bei uns +0.35 (p = 0.053); Summit 1982–2011 bei McGrath et al. (2013) +0.90 ± 0.10 °C/Jz, bei uns +1.13 (2009–2024, KI schliesst 0 ein; Überschneidung nur 2009–2011, nur teilweise vergleichbar).
- Ausblick: weitere Stationen pro Lagetyp (z. B. antarktische Küstenstationen, Svalbard), Reanalysedaten als Vergleich, automatischer monatlicher Lauf.

## Mögliche Fragen in der Diskussion

| Frage | Antwort in Kürze |
| --- | --- |
| Warum bleibt ihr bei 80 %? | Kernergebnisse (H1, H2) sind bei 70–90 % gleich; lockerer kann Monatsmittel verzerren (nicht einzeln geprüft), strenger halbiert die Stichprobe. |
| Warum ist Summit bei 70 % signifikant? | Ein zusätzliches Jahr (2025) am Ende einer kurzen Reihe. Endpunkte haben grosse Hebelwirkung; kein belastbarer Befund. |
| Sind die p-Werte wegen Autokorrelation zu optimistisch? | Kein klarer Hinweis auf positive Autokorrelation erster Ordnung (Lag-1 negativ, Durbin-Watson > 2; Hamed-Rao: p bei SPO und SUM unverändert, bei BRW kleiner, Schluss gleich). Höhere Ordnung und Heteroskedastizität sind nicht ausgeschlossen; bei fehlenden Jahren sind die Diagnosen Näherungen. |
| Warum HAC nicht für Summit? | Pragmatische Projektentscheidung: HAC beruht auf grossen Stichproben; wir weisen es erst ab 30 Jahren aus. Das kleinere HAC-p für Summit (0.028) ist für sich kein Beweis, dass die Schätzung falsch ist. |
| Warum ist H3 nur eingeschränkt gestützt? | Die Richtung ist in allen Varianten gleich, aber p liegt je nach Methode zwischen 0.036 und 0.051. Wir berichten alle Varianten und nicht nur die signifikanten. |
| Beeinflusst der Summit-Ausreisser (+25 °C) das Ergebnis? | Praktisch nicht: ohne ihn +1.1263 statt +1.1258 °C/Jz, p 0.148; die Rohdaten bleiben unverändert. |
| Habt ihr systematisch nach Ausreissern gesucht? | Ja, explorativ nach vorab festgelegten Kriterien: Abweichung ≥ 10 °C vom Mittel der beiden direkten Nachbarstunden, Nachbarn höchstens 5 °C auseinander. In 1'009'346 gültigen Stunden sind zwei Werte auffällig (Summit 5.6.2014, Südpol 30.12.1984). Das ist ein Screening auf isolierte Sprünge, kein Beleg, dass alle übrigen Werte stimmen. Die Wirkung des Südpol-Werts haben wir nicht untersucht. |
| Wie schnell läuft die Pipeline, und skaliert sie? | Gemessen: 159.7 s unter Windows (davon 138.4 s für 221 Tests), Parquet rund 91 % kleiner als der Rohtext. Grössere Datenmengen haben wir nicht getestet; die Image-Grösse ist nicht gemessen. |
| Warum keine Weltkarte im Dashboard? | Kartendaten kämen aus dem Internet; das Dashboard soll offline im Container laufen. |
| Was passiert, wenn ein dbt-Test fehlschlägt? | Pipeline und Docker-Build brechen ab; es entsteht kein Dashboard mit ungeprüften Daten. |
