# Serving: Dashboard und Deployment (LN2, Option A «Analytik»)

Data Engineering HS26 · Gruppe 6

## 1. Zielgruppe und Zweck (Feedback Kolloquium 1, Frage 1)

**Zielgruppe:** klimainteressierte Nicht-Fachleute mit Grundkenntnissen in Statistik. Dazu gehören Studierende, Datenanalystinnen und -analysten sowie Forschende anderer Disziplinen, die sich für Temperaturtrends in Polargebieten interessieren.

**Typische Fragen der Zielgruppe:**

1. Wie stark hat sich eine Station erwärmt, und wie sicher ist diese Zahl?
2. Kann ich zwei Stationen direkt vergleichen, oder messen sie über verschiedene Zeiträume?
3. Wo fehlen Daten, und ändern die Lücken das Ergebnis?
4. Was sagen drei Stationen über «die Arktis» und «die Antarktis» aus, und was nicht?

**Nicht vorgesehen:** Prognosen, Aussagen für ganze Polargebiete, lokale Entscheide. Das Dashboard sagt das auf der Übersicht (Kernaussagen, Aufklapper «Forschungsfragen, Hypothesen, Zielgruppe») und auf der Seite Interpretation ausdrücklich.

## 2. Welche Informationen die Zielgruppe für einen fairen Vergleich braucht

| Informationsbedarf | Warum | Wo im Dashboard | Datenquelle |
| --- | --- | --- | --- |
| Stationslage (Koordinaten, Küste/Eisschild) | Lage beeinflusst den Trend (Meereis, Höhe) | Übersicht und Seite 2: Polardiagramme; Seite 2: Stationskarten, Text «Warum die Lage zählt» | Seed `stations` → `mart_station_overview` |
| Höhe | Hochlagen reagieren anders als Küsten | Übersicht und Seite 2: Stationskarten | Seed `stations` |
| Messdauer und Beobachtungszeitraum | Trends über verschiedene Zeiträume sind nicht vergleichbar | Übersicht: Kennzahlen; Seite 2: vollständige Jahre je Station und Schwelle; Seite 3: Zeitraum je Trend | `mart_station_overview`, `mart_annual_temp_sensitivity` |
| Datenlücken und Abdeckung | Lücken verkleinern die Stichprobe und können verzerren | Seite 2: Monats-Heatmap mit zweiteiliger Farbskala (orange = unter der Schwelle), «Monate ohne gültige Daten» | `mart_monthly_coverage` |
| Vergleichbarkeit der Zeiträume | Vergleichbare Jahre nur auf gemeinsamen Jahren (bei wenigen Jahren geringe Aussagekraft) | Seitenleiste: «Gemeinsame Jahre»; Seite 3: Vergleich voller Zeitraum gegen gemeinsame Jahre, Stationsvergleich | `analysis.trends.matched_years` |
| Statistische Unsicherheit | Trend ohne Unsicherheit wird überinterpretiert | Übersicht und Seite 3: Stationskarten mit 95 %-KI, p-Werten und Einordnungs-Abzeichen; Trenddiagramme mit KI | `analysis/trends.py` |
| Einfluss methodischer Entscheide | Schwelle und Startjahr ändern Ergebnisse | Seite 4: Trend je Schwelle mit KI-Band, Einordnungs-Matrix Station × Schwelle, Paarvergleich je Schwelle, Startjahr-Kurve; Seite 5: «Warum Datenqualität zählt» | `mart_annual_temp_sensitivity` |
| Grenzen der Aussage | Drei Punkte ≠ ganze Polargebiete | Seite 5: «Robust», «Abhängig von Entscheidungen», «Nicht zu belegen» | live berechnet |

## 3. Aufbau des Dashboards

| Seite | Inhalt |
| --- | --- |
| Übersicht | feste Kennzahlen zum Datenbestand (Rohdateien, Stundenwerte, Messzeitraum) und eine Kennzahl zur Auswahl (vollständige Jahre); Schwelle direkt wählbar mit Vergleich zur Referenz 80 %; drei Stationskarten mit Trend, 95 %-KI, p-Werten und Einordnung; Polardiagramme; Trendvergleich mit KI (bei anderer Schwelle zusätzlich der Referenzwert in Grau); Kernaussagen fest bei 80 %; aufklappbar: Forschungsfragen, Hypothesen, Zielgruppe, Begriffe |
| Stationen und Datenlage | Schwelle direkt wählbar; Kennzahlen zur Auswahl (gültige Stunden, Monate über der Schwelle, vollständige Jahre, jeweils mit Wert bei 80 %); Stationskarten (Lage, Höhe, Dateien, Stunden, Lücken, vollständige Jahre), Monats-Heatmap der Abdeckung, vollständige Jahre je Schwelle, Regeln zur Behandlung von Lücken; Steckbrief und Monatsabdeckung als CSV |
| Temperaturtrends | Schwelle direkt wählbar mit Vergleichstabelle Auswahl gegen 80 % (Trend, Differenz, Jahre, Einordnung), Stationskarten, Jahresmittel oder Anomalie mit Trendlinie, Vergleich voller Zeitraum gegen gemeinsame Jahre, Stationsvergleich A − B auf gemeinsamen Jahren, Saisontrends; Detailtabellen und CSV im Aufklapper |
| Sensitivität | Trend je Schwelle mit KI-Band (80 % hervorgehoben), Einordnungs-Matrix Station × Schwelle, Paarvergleich je Schwelle, Trend je Startjahr; Tabellen und CSV im Aufklapper |
| Interpretation | robuste, entscheidungsabhängige und nicht belegbare Aussagen, Trend je Schwelle für alle Stationen («Warum Datenqualität zählt»), statistische und klimatische Bedeutung, Grenzen; Zahlen live berechnet |

**Navigation und Einstellungen (Seitenleiste):** Menü mit den fünf Seiten; Mindestabdeckung als Knopfleiste 60/70/80★/90/95 % (★ = Referenz LN1); Stationen als Auswahlknöpfe; Zeitraum (voll, gemeinsam, eigen mit Jahresregler); Knopf «Referenz wiederherstellen» (80 %, alle Stationen, voller Zeitraum). Die Seitenleiste passt ab 1366 × 768 ohne Scrollen auf den Bildschirm (bei 125 % Browser-Zoom liegt nur die Quellenangabe unter dem Bildrand).

**Wo welche Einstellung gilt:** Wir zeigen es an drei Stellen.

1. **Seitenleiste:** Jedes Bedienelement trägt ein Etikett: «wirkt hier», «teilweise» oder «hier fest: …». Einstellungen, die auf der aktuellen Seite nichts bewirken, sind gesperrt (grau). Der gewählte Wert bleibt erhalten und gilt wieder, sobald man auf eine Seite wechselt, wo er wirkt. Weicht die Schwelle von 80 % ab, steht am Bedienelement «explorativ».
2. **Leiste «Aktive Filter»** oben auf jeder Seite: aktive Filter mit ihrem Wert (orange, wenn explorativ), daneben gestrichelt, was auf dieser Seite fest ist.
3. **Etiketten an jedem Abschnitt:** welche Filter auf diese Grafik wirken (z. B. «Schwelle 70 %», «fest 80 %», «alle Schwellen»).

**Schwelle vorführen:** Auf Übersicht, Stationen und Temperaturtrends lässt sich die Schwelle auch direkt über den Ergebnissen umstellen («Schwelle hier ändern», mit der Seitenleiste verbunden). Bei einer anderen Schwelle als 80 % erscheint daneben eine kompakte Vergleichstabelle: Trend bei der Auswahl, Trend bei 80 %, Differenz, Anzahl Jahre (Auswahl und Referenz) und Einordnung (mit der Einordnung bei 80 %, falls sie sich ändert). Kennzahlen, Karten und Grafiken ändern sich sofort mit.

**Feste und gefilterte Werte auf der Übersicht:** Kennzahlen zum Datenbestand und die Kernaussagen sind mit «fest» bzw. «Referenz 80 % · bestätigend» markiert und ändern sich nicht. Werte, die der Auswahl folgen, tragen das Etikett «Auswahl» und einen cyanfarbenen Rand.

| Bereich | Schwelle | Stationen | Zeitraum |
| --- | --- | --- | --- |
| Übersicht | ja | fest alle drei | fest voller Zeitraum |
| Stationen und Datenlage | ja | ja | fest voller Zeitraum |
| Temperaturtrends: Stationskarten, Zeitreihe | ja | ja | ja |
| Temperaturtrends: voller Zeitraum gegen gemeinsame Jahre | ja | ja | beide nebeneinander |
| Temperaturtrends: Stationsvergleich A − B | ja | eigene Auswahl A/B, immer paarweise gemeinsame Jahre | nur «Eigener Zeitraum» |
| Temperaturtrends: Jahreszeiten | fest 80 % | ja | fest voller Zeitraum |
| Sensitivität: Schwellen, Matrix, Paarvergleich | bewusst alle Schwellen (Auswahl markiert) | ja | voller Zeitraum |
| Sensitivität: Trend je Startjahr | ja | ja | Startjahr variiert |
| Interpretation | fest 80 % (Spannweiten über alle Schwellen) | fest alle drei | fest voller Zeitraum |

Die Tabelle entspricht `SCOPE` in `dashboard/app.py`; die Tests prüfen für jede Seite, welche Bedienelemente gesperrt sind.

**Gestaltung:** dunkles Polar-Design passend zur Präsentation (`.streamlit/config.toml`, `dashboard/ui.py`); einheitliche Stationsfarben (Utqiaġvik blau, Summit grün, Südpol rot); Einheiten in jeder Achse (°C, °C pro Jahrzehnt), Zahlen mit Vorzeichen und zwei Nachkommastellen, Schweizer Tausendertrennzeichen. Die Einordnung in Worten verwendet feste Regeln: «robust», wenn OLS und Mann-Kendall beide p < 0.05 ergeben; unter 20 Jahren nur «explorativ», auch bei p < 0.05 (dann mit Hinweis «nicht bestätigend»). In Trenddiagrammen sind robuste Trends gefüllt, unsichere offen dargestellt. Tooltips zeigen Trend, KI, Anzahl Jahre und p-Werte.

**Layout für Laptop und Beamer:** Titel und Leiste «Aktive Filter» der Übersicht sind zentriert. Die vier Kennzahlen stehen nebeneinander und wechseln auf 2 × 2, wenn der Platz nicht reicht; alle Karten einer Reihe sind gleich hoch, Zahlen brechen nicht um und die Schriftgrösse passt sich der Kartenbreite an (CSS-Container-Abfragen). Darunter zwei gleich breite Diagrammflächen (links Lage der Stationen, rechts Trend mit 95 %-KI) und vier kompakte Kernaussage-Karten. Diagrammtitel stehen ausserhalb von Plotly und brechen bei schmalen Spalten um, statt abgeschnitten zu werden. Die Plotly-Werkzeugleiste ist ausgeblendet (Tooltips bleiben); nur bei Zeitreihe und Abdeckungs-Heatmap erscheint sie beim Überfahren, zum Zoomen.

**Code:** `dashboard/app.py` (Seiten und Navigation), `dashboard/compute.py` (gecachte Berechnungen über `analysis.data` und `analysis.trends`), `dashboard/ui.py` (Farben, CSS, Diagrammlayout, Bausteine). Keine zusätzlichen Abhängigkeiten.

**Keine hart codierten Ergebnisse:** Alle Zahlen werden beim Laden aus den dbt-Marts berechnet, mit demselben Code (`analysis/trends.py`) wie Bericht und Notebook. Ändert sich die Bereinigung in dbt, ändert sich das Dashboard mit.

**Offline-fähig:** Das Dashboard lädt nichts aus dem Internet (auch keine Schriften oder Kartendaten). Statt einer Weltkarte (Plotly lädt Kartendaten von einem CDN) zeigen zwei Polardiagramme die Lage.

## 4. Deployment-Umgebung

**Docker-Image** (`Dockerfile`):

1. Basis `python:3.12-slim`, uv in derselben Version wie lokal.
2. Abhängigkeiten exakt aus `uv.lock` (`uv sync --frozen --no-dev`).
3. Code und eingefrorene Parquet-Dateien kopieren (keine Rohdaten, keine Datenbank, `.dockerignore`).
4. `dbt build` im Build: erzeugt `polar.duckdb` und führt alle 36 Tests aus. Ein fehlgeschlagener Test bricht den Build ab.
5. Start als Benutzer ohne Root-Rechte, Healthcheck auf `/_stcore/health`, Port 8501.

```bash
docker build -t polar-dashboard .
```

```bash
docker run --rm -p 8501:8501 polar-dashboard
```

Danach http://localhost:8501 öffnen.

**Ohne Docker:**

```bash
uv sync
```

```bash
./run_pipeline.sh --skip-ingest
```

```bash
uv run streamlit run dashboard/app.py
```

**Betrieb im Internet (nicht umgesetzt):** Das Image läuft auf jeder Container-Plattform. Für einen öffentlichen Betrieb wären HTTPS (Reverse Proxy) und ein regelmässiger Neubau mit neuen Daten nötig. Streamlit Community Cloud wäre eine kostenlose Alternative, verlangt aber eine Anmeldung mit dem GitHub-Konto der Repo-Besitzerin oder des Repo-Besitzers.

## 5. Live-Demo (2 Minuten)

1. **Übersicht:** drei Stationen (Polardiagramme), feste Kennzahlen und Kernaussagen (Referenz 80 %), Leiste «Aktive Filter».
2. **Temperaturtrends:** Stationsvergleich Utqiaġvik − Südpol (Standard A/B): Differenz, KI und p-Wert auf den gemeinsamen Jahren.
3. **«Schwelle hier ändern»** (über den Stationskarten): von 80★ auf 70 % stellen. Die Leiste «Aktive Filter» und die Seitenleiste zeigen «explorativ».
4. **Vergleichstabelle und Summit-Karte:** Summit +1.92 statt +1.13 °C pro Jahrzehnt, 15 statt 14 Jahre, p 0.035; das Abzeichen bleibt «kurze Reihe · explorativ» mit dem Hinweis «p < 0.05, aber unter 20 Jahren: nicht bestätigend». Utqiaġvik und Südpol ändern sich kaum.
5. **Interpretation:** Die Seitenleiste ist hier gesperrt («hier fest»), die Aussagen bleiben bei 80 %. «Warum Datenqualität zählt» zeigt, wie stark kurze Reihen (Summit) von der Schwelle abhängen. Danach «Referenz wiederherstellen».

Läuft lokal ohne Internet (nach `uv sync` und Pipeline-Lauf oder im Docker-Container).

## 6. Geprüft

| Prüfung | Ergebnis (8.12.2026, letzte visuelle Korrekturen) |
| --- | --- |
| `tests/test_dashboard.py` (Streamlit AppTest), Seiten und Bedienelemente: alle 5 Seiten bei Referenz; jede Schwelle auf 4 Seiten; keine/eine/zwei Stationen auf allen Seiten; gemeinsame Jahre, eigene Zeiträume inkl. leerer Auswahl; Paar A = B und Paar mit nur 3 gemeinsamen Jahren; Referenz wiederherstellen; abgewählte Knöpfe | bestanden, 0 Exceptions |
| Filter je Seite: gesperrte Bedienelemente und Etiketten «hier fest» entsprechen der Tabelle oben; Leiste «Aktive Filter» auf allen Seiten; Hinweis «explorativ» nur, wo die Schwelle wirkt | bestanden (5 Seiten) |
| Schwelle direkt auf der Seite: mit der Seitenleiste verbunden, Vergleichstabelle erscheint, «Referenz wiederherstellen» setzt beide zurück | bestanden (Übersicht, Stationen, Temperaturtrends) |
| Feste Inhalte: Interpretation und Kernaussagen der Übersicht ändern sich bei keiner Auswahl | bestanden |
| Alle Filterkombinationen: Temperaturtrends 5 Schwellen × 7 Stationsauswahlen × 3 Zeiträume (105); Stationen und Sensitivität 5 × 7 (35); Übersicht 5 Schwellen. Angezeigte Trends, Jahre, Referenzwerte und Kennzahlen werden mit einer unabhängigen Berechnung direkt aus dem Mart verglichen | alle übereinstimmend |
| Zahlen im Dashboard gegen `docs/results/` (H1, H2, Sensitivität je Schwelle und Paar, gemeinsame Jahre, Jahreszeiten, Startjahr, Stationsübersicht) | übereinstimmend |
| H3 im Dashboard: bestätigender Test (LN1, alle Saisons) und alternative Spezifikationen (gemeinsame Jahre) gegen `docs/results/h3_winter_minus_summer.csv` | übereinstimmend |
| Gesamt `uv run pytest` | 221 bestanden (210 Dashboard, 11 `tests/test_trends.py`) |
| Lokaler Start, alle 5 Seiten im Browser (Playwright) bei 1366 × 768, 1920 × 1080, 1280 × 800 (Beamer) sowie 1366 × 768 und 1920 × 1080 mit 125 % Zoom, Seitenleiste ausgeklappt | 0 Python-Exceptions, 0 Konsolenfehler; keine abgeschnittenen oder umbrechenden Kennzahlen, Karten je Reihe gleich hoch, kein horizontales Scrollen; Bildschirmfotos geprüft. Bei 1366 × 768 mit 125 % Zoom scrollt die Seitenleiste um rund 56 px (nur die Quellenangabe) |
| Demo-Ablauf im Browser (Übersicht → «Schwelle hier ändern» 70 % → Interpretation → Referenz wiederherstellen) | funktioniert, nach dem Zurücksetzen wieder 80 % |
| Docker-Build | erfolgreich, `dbt build` im Build PASS=36 |
| Container ohne Netzwerk (internes Docker-Netz), alle 5 Seiten und Demo-Ablauf im Browser | 0 Exceptions, 0 Konsolenfehler, Healthcheck «healthy», läuft als Benutzer `app`, kein Internetzugang |

Hinweis: In unserer Cloud-Arbeitsumgebung musste der Docker-Build über einen Proxy mit eigenem Zertifikat laufen. Dafür wurde eine Kopie des Dockerfile mit diesem Zertifikat gebaut; die Build-Schritte sind sonst identisch. Auf einem normalen Rechner mit Internet wird das Dockerfile unverändert verwendet.
