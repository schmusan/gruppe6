# Ergebnisse LN2 (automatisch erzeugt)

Erzeugt von `analysis/run_analysis.py` aus `polar.duckdb` (dbt-Marts). Nicht von Hand bearbeiten.
Trends in °C pro Jahrzehnt, 95 %-Konfidenzintervall (KI) aus OLS. HAC = Newey-West-Standardfehler,
MK = Mann-Kendall. HAC erst ab 30 Jahren (sonst –). Bestätigende Tests: H1–H3 bei 80 % über den vollen Zeitraum. Alles andere ist explorativ.

## Stationen und Datenlage (Schwelle 80 %)

| Station | erster Monat | letzter Monat | Monate | gültige Monate | unter Schwelle | ohne Daten | Anteil gültige Stunden | vollst. Jahre | erstes | letztes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW | 1973-01-01 00:00:00 | 2026-10-01 00:00:00 | 646 | 574 | 34 | 38 | 0.91 | 34 | 1978 | 2025 |
| SUM | 2008-06-01 00:00:00 | 2026-10-01 00:00:00 | 221 | 214 | 7 | 0 | 0.98 | 14 | 2009 | 2024 |
| SPO | 1975-01-01 00:00:00 | 2026-10-01 00:00:00 | 622 | 583 | 10 | 29 | 0.93 | 43 | 1978 | 2025 |

## H1: Trend pro Station (Referenz 80 %, voller Zeitraum)

| Station | n | von | bis | OLS °C/Jz | KI unten | KI oben | p (OLS) | p (HAC) | Sen °C/Jz | p (MK) | p (MK Hamed-Rao) | Lag-1-Autokorr. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW | 34 | 1978 | 2025 | 0.948 | 0.680 | 1.216 | < 0.001 | < 0.001 | 0.926 | < 0.001 | < 0.001 | -0.144 |
| SPO | 43 | 1978 | 2025 | 0.236 | 0.005 | 0.467 | 0.045 | 0.013 | 0.184 | 0.079 | 0.079 | -0.112 |
| SUM | 14 | 2009 | 2024 | 1.126 | -0.461 | 2.713 | 0.148 | – | 1.358 | 0.112 | 0.112 | -0.398 |

## H2: Differenz der Trends auf gemeinsamen Jahren (Referenz 80 %)

| Paar | gem. Jahre | von | bis | Differenz °C/Jz | KI unten | KI oben | p (Interaktion) | p (Differenzreihe, OLS) | p (Differenzreihe, HAC) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW−SPO | 32 | 1978 | 2025 | 0.674 | 0.286 | 1.062 | < 0.001 | < 0.001 | < 0.001 |
| SUM−SPO | 13 | 2009 | 2024 | 0.693 | -1.177 | 2.563 | 0.450 | 0.429 | – |
| BRW−SUM | 10 | 2009 | 2024 | -0.269 | -2.615 | 2.078 | 0.811 | 0.798 | – |

## Sensitivität: Mindestabdeckung pro Station

| Schwelle | Station | gültige Monate | vollst. Jahre | von | bis | OLS °C/Jz | KI unten | KI oben | p (OLS) | p (HAC) | p (MK) | p (MK HR) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.600 | BRW | 592 | 42 | 1977 | 2025 | 0.950 | 0.716 | 1.185 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| 0.600 | SPO | 587 | 44 | 1978 | 2025 | 0.230 | 0.004 | 0.457 | 0.047 | 0.013 | 0.084 | 0.084 |
| 0.600 | SUM | 218 | 16 | 2009 | 2025 | 1.868 | 0.126 | 3.611 | 0.037 | – | 0.058 | 0.058 |
| 0.700 | BRW | 585 | 38 | 1978 | 2025 | 0.957 | 0.704 | 1.211 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| 0.700 | SPO | 584 | 43 | 1978 | 2025 | 0.236 | 0.005 | 0.467 | 0.045 | 0.013 | 0.079 | 0.079 |
| 0.700 | SUM | 216 | 15 | 2009 | 2025 | 1.921 | 0.163 | 3.680 | 0.035 | – | 0.033 | 0.033 |
| 0.800 | BRW | 574 | 34 | 1978 | 2025 | 0.948 | 0.680 | 1.216 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| 0.800 | SPO | 583 | 43 | 1978 | 2025 | 0.236 | 0.005 | 0.467 | 0.045 | 0.013 | 0.079 | 0.079 |
| 0.800 | SUM | 214 | 14 | 2009 | 2024 | 1.126 | -0.461 | 2.712 | 0.148 | – | 0.112 | 0.112 |
| 0.900 | BRW | 560 | 30 | 1978 | 2025 | 0.975 | 0.673 | 1.277 | < 0.001 | < 0.001 | < 0.001 | < 0.001 |
| 0.900 | SPO | 562 | 29 | 1978 | 2025 | 0.231 | 0.0005 | 0.461 | 0.050 | – | 0.021 | 0.021 |
| 0.900 | SUM | 214 | 14 | 2009 | 2024 | 1.126 | -0.461 | 2.712 | 0.148 | – | 0.112 | 0.112 |
| 0.950 | BRW | 529 | 19 | 1978 | 2025 | 1.035 | 0.630 | 1.439 | < 0.001 | – | 0.001 | 0.001 |
| 0.950 | SPO | 533 | 19 | 1979 | 2025 | 0.243 | -0.071 | 0.557 | 0.121 | – | 0.025 | 0.025 |
| 0.950 | SUM | 210 | 10 | 2010 | 2024 | 0.537 | -1.602 | 2.675 | 0.579 | – | 0.419 | 0.419 |

## Sensitivität: Mindestabdeckung pro Stationspaar

| Schwelle | Paar | gem. Jahre | Differenz °C/Jz | KI unten | KI oben | p (Interaktion) | p (HAC) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0.600 | BRW−SPO | 38 | 0.705 | 0.352 | 1.059 | < 0.001 | < 0.001 |
| 0.600 | SUM−SPO | 15 | 1.222 | -0.800 | 3.243 | 0.225 | – |
| 0.600 | BRW−SUM | 13 | -1.371 | -3.591 | 0.848 | 0.213 | – |
| 0.700 | BRW−SPO | 34 | 0.672 | 0.295 | 1.048 | < 0.001 | < 0.001 |
| 0.700 | SUM−SPO | 14 | 1.276 | -0.773 | 3.324 | 0.211 | – |
| 0.700 | BRW−SUM | 11 | -1.417 | -3.761 | 0.927 | 0.220 | – |
| 0.800 | BRW−SPO | 32 | 0.674 | 0.286 | 1.062 | < 0.001 | < 0.001 |
| 0.800 | SUM−SPO | 13 | 0.693 | -1.177 | 2.563 | 0.450 | – |
| 0.800 | BRW−SUM | 10 | -0.269 | -2.615 | 2.078 | 0.811 | – |
| 0.900 | BRW−SPO | 20 | 0.724 | 0.331 | 1.118 | < 0.001 | – |
| 0.900 | SUM−SPO | 13 | 0.693 | -1.177 | 2.563 | 0.450 | – |
| 0.900 | BRW−SUM | 9 | 0.046 | -2.902 | 2.994 | 0.974 | – |
| 0.950 | BRW−SPO | 9 | 0.514 | -0.032 | 1.059 | 0.063 | – |
| 0.950 | SUM−SPO | 9 | -0.018 | -2.583 | 2.547 | 0.988 | – |
| 0.950 | BRW−SUM | 3 | – | – | – | – | – |

## Gemeinsamer Zeitraum aller drei Stationen (80 %)

Gemeinsame vollständige Jahre: 2009 2010 2011 2012 2014 2015 2019 2021 2023 2024

| Station | n | von | bis | OLS °C/Jz | KI unten | KI oben | p (OLS) | p (HAC) | Sen °C/Jz | p (MK) | p (MK Hamed-Rao) | Lag-1-Autokorr. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW | 10 | 2009 | 2024 | 0.769 | -0.845 | 2.382 | 0.304 | – | 0.765 | 0.474 | – | -0.608 |
| SPO | 10 | 2009 | 2024 | -0.011 | -1.148 | 1.126 | 0.983 | – | -0.131 | 1.000 | 1.000 | -0.281 |
| SUM | 10 | 2009 | 2024 | 1.037 | -0.940 | 3.015 | 0.261 | – | 1.111 | 0.178 | 0.178 | -0.530 |

## Zeitfenster (explorativ)

| Fenster | Station | n | von | bis | OLS °C/Jz | KI unten | KI oben | p (OLS) | p (HAC) | Sen °C/Jz | p (MK) | p (MK Hamed-Rao) | Lag-1-Autokorr. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1979–2025 | BRW | 33 | 1979 | 2025 | 0.981 | 0.697 | 1.265 | < 0.001 | < 0.001 | 0.984 | < 0.001 | < 0.001 | -0.206 |
| 1979–2025 | SPO | 42 | 1979 | 2025 | 0.266 | 0.026 | 0.505 | 0.031 | 0.005 | 0.222 | 0.051 | 0.051 | -0.123 |
| 1989–2018 | BRW | 22 | 1992 | 2016 | 1.134 | 0.616 | 1.653 | < 0.001 | – | 1.184 | < 0.001 | < 0.001 | -0.386 |
| 1989–2018 | SPO | 27 | 1989 | 2018 | 0.351 | -0.005 | 0.707 | 0.053 | – | 0.372 | 0.104 | 0.104 | 0.008 |
| 1996–2025 | BRW | 23 | 1996 | 2025 | 0.842 | 0.324 | 1.361 | 0.003 | – | 0.852 | 0.001 | 0.001 | -0.195 |
| 1996–2025 | SPO | 28 | 1996 | 2025 | 0.552 | 0.168 | 0.937 | 0.007 | – | 0.614 | 0.005 | 0.005 | -0.155 |

## H3: Saisontrends (80 %)

| Station | Saison | n | OLS °C/Jz | KI unten | KI oben | p (OLS) | p (HAC) | p (MK) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW | Frühling | 49 | 0.915 | 0.559 | 1.270 | < 0.001 | < 0.001 | < 0.001 |
| BRW | Herbst | 46 | 1.604 | 1.175 | 2.033 | < 0.001 | < 0.001 | < 0.001 |
| BRW | Sommer | 41 | 0.325 | 0.107 | 0.543 | 0.004 | 0.002 | 0.002 |
| BRW | Winter | 41 | 0.813 | 0.381 | 1.246 | < 0.001 | < 0.001 | < 0.001 |
| SPO | Frühling | 48 | 0.334 | 0.018 | 0.649 | 0.039 | 0.035 | 0.093 |
| SPO | Herbst | 47 | 0.127 | -0.161 | 0.415 | 0.379 | 0.413 | 0.350 |
| SPO | Sommer | 47 | -0.104 | -0.404 | 0.196 | 0.489 | 0.414 | 0.267 |
| SPO | Winter | 49 | 0.334 | -0.081 | 0.748 | 0.113 | 0.057 | 0.266 |
| SUM | Frühling | 17 | 2.472 | 0.534 | 4.409 | 0.016 | – | 0.019 |
| SUM | Herbst | 17 | 3.069 | 0.596 | 5.543 | 0.018 | – | 0.044 |
| SUM | Sommer | 17 | 1.741 | 0.278 | 3.205 | 0.023 | – | 0.053 |
| SUM | Winter | 16 | -0.485 | -2.809 | 1.839 | 0.661 | – | 0.620 |

## H3: Winter minus Sommer

Saisonwerte = Zahl der Winter- plus Sommerwerte im Modell; gemeinsame Jahre = Jahre mit gültigem Winter und Sommer (nur LN2). KI und p der ersten Spalten: Interaktionsmodell. Gleiche Steigung, andere Unsicherheit bei der Differenzreihe (gepaarte Jahre, n−2 Freiheitsgrade).

| Station | Methode | Saisonwerte | gem. Jahre | Differenz °C/Jz | KI unten | KI oben | p (Interaktion) | KI unten (Differenzreihe) | KI oben (Differenzreihe) | p (Differenzreihe, OLS) | p (Differenzreihe, HAC) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BRW | LN1: alle Saisons | 82 | – | 0.488 | 0.014 | 0.963 | 0.044 | – | – | – | – |
| SUM | LN1: alle Saisons | 33 | – | -2.226 | -4.872 | 0.420 | 0.096 | – | – | – | – |
| SPO | LN1: alle Saisons | 96 | – | 0.437 | -0.075 | 0.950 | 0.094 | – | – | – | – |
| BRW | LN2: gemeinsame Jahre | 70 | 35 | 0.435 | 0.001 | 0.868 | 0.049 | -0.001 | 0.870 | 0.051 | 0.036 |
| SUM | LN2: gemeinsame Jahre | 30 | 15 | -2.921 | -5.689 | -0.152 | 0.039 | -5.615 | -0.226 | 0.036 | – |
| SPO | LN2: gemeinsame Jahre | 92 | 46 | 0.505 | -0.021 | 1.031 | 0.060 | 0.009 | 1.001 | 0.046 | 0.016 |

## Explorativ: Summit-Einzelwert 5.6.2014, 19 UTC (+25.0 °C)

Rohdaten und Marts unverändert; nur diese Rechnung lässt den Wert weg.

| Variante | Juni 2014 °C | Jahr 2014 °C | n | OLS °C/Jz | KI unten | KI oben | p (OLS) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| mit Einzelwert (Referenz) | -14.3200 | -28.5830 | 14 | 1.1258 | -0.4608 | 2.7125 | 0.1481 |
| ohne Einzelwert (explorativ) | -14.3750 | -28.5880 | 14 | 1.1263 | -0.4603 | 2.7128 | 0.1479 |
