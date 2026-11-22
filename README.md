# Simple Crawler

Sammelt alle URLs einer Website und speichert sie in einer CSV-Datei. Die Liste dient als Grundlage für die Weiterleitungen bei einem Website-Relaunch.

Der Crawler beachtet die `robots.txt`, bleibt standardmässig auf der Start-Domain und wartet zwischen den Anfragen kurz, um den Server nicht zu überlasten.

## Voraussetzungen

- Python 3.9 oder neuer
- Google Chrome (nur für den Selenium-Modus, siehe unten)
- Python-Pakete:

| Paket | Version | Zweck |
|---|---|---|
| `requests` | ≥ 2.31.0 | Seiten laden |
| `beautifulsoup4` | ≥ 4.12.0 | Links aus dem HTML lesen |
| `selenium` | – | Seiten mit JavaScript rendern |

## Installation

Nur beim ersten Mal nötig:

```bash
pip install "requests>=2.31.0" "beautifulsoup4>=4.12.0" selenium
```

## Crawler starten

Terminal öffnen, in den Ordner `crawler` wechseln und den Crawler mit der Start-URL aufrufen:

```bash
cd crawler
python simple_crawler.py https://www.example.com --max-pages 2000 --max-depth 7 --delay 0.25 --output result.csv
```

Nach dem Lauf zeigt der Crawler an, wie viele Seiten er geladen hat, und speichert die URLs in der angegebenen Datei.

## Optionen

| Option | Standard | Bedeutung |
|---|---|---|
| `start_url` | – | Start-URL, z. B. `https://www.example.com/` (Pflicht) |
| `--max-pages` | 300 | Maximale Anzahl geladener Seiten |
| `--max-depth` | 3 | Maximale Linktiefe ab der Start-URL |
| `--delay` | 0.5 | Pause zwischen zwei Anfragen in Sekunden |
| `--output` | `urls.csv` | Name der CSV-Datei |
| `--timeout` | 15.0 | Zeitlimit pro Anfrage in Sekunden |
| `--no-selenium` | aus | Selenium ausschalten, nur `requests` und BeautifulSoup verwenden |

## Selenium-Modus

Standardmässig startet der Crawler ein unsichtbares Chrome-Fenster (Selenium). So findet er auch Links, die erst per JavaScript entstehen. Lässt sich Chrome nicht starten, wechselt der Crawler automatisch in den Standardmodus. Mit `--no-selenium` kann man den Standardmodus direkt wählen. Er ist schneller.

## Tipps

- Bei sensiblen Websites `--delay` erhöhen, z. B. auf 2 Sekunden.
- Wurden nicht alle Seiten gefunden, `--max-depth` erhöhen.
- Hat die Website mehr als 1000 Seiten, `--max-pages` entsprechend erhöhen.
- Wer nur einen bestimmten Pfad braucht, startet mit dieser Unter-URL.

## Ergebnis

Die CSV-Datei hat eine Spalte `url`. Sie enthält auch URLs, die nicht geladen werden konnten (z. B. Fehler 404 oder durch `robots.txt` gesperrt). Diese Einträge vor dem Erstellen der Weiterleitungen prüfen.
