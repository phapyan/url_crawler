# URL Crawler

Collects all URLs of a website and saves them to a CSV file. The list serves as the basis for setting up redirects during a website relaunch.

The crawler respects `robots.txt`, stays on the start domain by default, and pauses briefly between requests to avoid overloading the server.

## Requirements

- Python 3.9 or later
- Google Chrome (only for Selenium mode, see below)
- Python packages:

| Package | Version | Purpose |
|---|---|---|
| `requests` | ≥ 2.31.0 | Load pages |
| `beautifulsoup4` | ≥ 4.12.0 | Extract links from the HTML |
| `selenium` | – | Render pages that use JavaScript |

## Installation

Only needed the first time:

```bash
pip install "requests>=2.31.0" "beautifulsoup4>=4.12.0" selenium
```

## Running the crawler

Open a terminal, change to the `url_crawler` folder, and run the crawler with the start URL:

```bash
cd url_crawler
python simple_crawler.py https://www.example.com --max-pages 2000 --max-depth 7 --delay 0.25 --output result.csv
```

When it finishes, the crawler shows how many pages it loaded and saves the URLs to the specified file.

## Options

| Option | Default | Description |
|---|---|---|
| `start_url` | – | Start URL, e.g. `https://www.example.com/` (required) |
| `--max-pages` | 300 | Maximum number of pages to load |
| `--max-depth` | 3 | Maximum link depth from the start URL |
| `--delay` | 0.5 | Pause between two requests, in seconds |
| `--output` | `urls.csv` | Name of the CSV file |
| `--timeout` | 15.0 | Time limit per request, in seconds |
| `--no-selenium` | off | Turn off Selenium and use only `requests` and BeautifulSoup |

## Selenium mode

By default, the crawler starts an invisible Chrome window (Selenium). This lets it find links that are only created by JavaScript. If Chrome cannot be started, the crawler automatically switches to standard mode. Use `--no-selenium` to select standard mode directly. It is faster.

## Tips

- For sensitive websites, increase `--delay`, e.g. to 2 seconds.
- If not all pages were found, increase `--max-depth`.
- If the website has more than 1000 pages, increase `--max-pages` accordingly.
- If you only need a specific path, start with that sub-URL.

## Output

The CSV file has a single column, `url`. It also contains URLs that could not be loaded (e.g. 404 errors or pages blocked by `robots.txt`). Check these entries before creating the redirects.
