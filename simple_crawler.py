#!/usr/bin/env python3
"""
Simple, polite website crawler to collect all unique URLs from a site.

Features
- Respects robots.txt (using urllib.robotparser)
- Same-domain restriction by default (configurable)
- Max depth and max pages limits
- Polite crawling delay
- Skips non-HTML content by checking Content-Type
- Normalizes/defrags URLs and avoids duplicates
- Writes all found URLs to CSV (one column: url)

Usage
    python simple_crawler.py https://example.com --max-pages 500 --max-depth 3 --delay 0.5 --output urls.csv
"""

import argparse
import csv
import re
import sys
import time
import collections
from urllib.parse import urljoin, urldefrag, urlsplit, urlunsplit
from urllib import robotparser

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ---- Helpers ----

def normalize_url(url: str) -> str:
    """Normalize URL: remove fragment, normalize scheme/host casing, strip default ports."""
    if not url:
        return url
    # Remove fragment
    url, _ = urldefrag(url)
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    # Strip default ports
    if (scheme == "http" and netloc.endswith(":80")) or (scheme == "https" and netloc.endswith(":443")):
        netloc = netloc.rsplit(":", 1)[0]
    # Remove trailing dot in hostname
    if netloc.endswith("."):
        netloc = netloc[:-1]
    # Rebuild path: collapse multiple slashes (keep leading one if present)
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    # Keep query as-is
    return urlunsplit((scheme, netloc, path, parts.query, ""))

def same_domain(u1: str, u2: str) -> bool:
    """Check if two URLs share the same registrable domain (simple heuristic: compare host suffix)."""
    h1 = urlsplit(u1).hostname or ""
    h2 = urlsplit(u2).hostname or ""
    return h1 == h2 or h1.endswith("." + h2) or h2.endswith("." + h1)

def is_probably_binary(content_type: str) -> bool:
    if not content_type:
        return False
    ct = content_type.split(";")[0].strip().lower()
    # Allow only text/html and maybe XHTML
    return ct not in {"text/html", "application/xhtml+xml"}

# ---- Selenium Helpers ----

def get_selenium_driver(user_agent: str) -> webdriver.Chrome:
    """Initialize headless Chrome driver with options."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(f"--user-agent={user_agent}")

    try:
        driver = webdriver.Chrome(options=options)
        driver.set_page_load_timeout(15)
        return driver
    except Exception as e:
        print(f"⚠️  Selenium konnte nicht initialisiert werden: {e}")
        print("   Fallback auf requests-only Modus")
        return None

def get_links_with_selenium(driver, url: str, js_wait: float = 1.0) -> list:
    """Extract all links from page using Selenium (JavaScript-rendered)."""
    try:
        driver.get(url)
        # Wait for page to load and JS to execute (shorter timeout)
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        # Minimal wait for dynamic content
        if js_wait > 0:
            time.sleep(max(0.1, js_wait))

        # Get all links
        link_elements = driver.find_elements(By.TAG_NAME, "a")
        links = []
        for elem in link_elements:
            href = elem.get_attribute("href")
            if href:
                links.append(href)
        return links
    except Exception:
        return []

# ---- Crawler ----

def crawl(start_url: str, max_pages: int, max_depth: int, delay: float, same_domain_only: bool,
          output_path: str, timeout: float = 15.0, user_agent: str = "SimpleCrawler/1.0 (+https://github.com/)",
          use_selenium: bool = True):
    start_url = normalize_url(start_url)
    start_host = urlsplit(start_url).netloc

    # Prepare robots.txt
    robots_url = urlunsplit((urlsplit(start_url).scheme, start_host, "/robots.txt", "", ""))
    rp = robotparser.RobotFileParser()
    try:
        rp.set_url(robots_url)
        rp.read()
    except Exception:
        # If robots fails to load, default to allowing; be polite anyway.
        pass

    session = requests.Session()
    session.headers.update({
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en;q=0.8"
    })

    # Initialize Selenium driver if requested
    driver = None
    if use_selenium:
        driver = get_selenium_driver(user_agent)
        if driver:
            print("🚀 Selenium aktiviert - kann JavaScript-Seiten crawlen")
        else:
            print("📄 Fallback auf Standard-Modus")

    visited = set()
    results = []
    queue = collections.deque()
    queue.append((start_url, 0))  # (url, depth)

    pages_fetched = 0

    while queue and pages_fetched < max_pages:
        url, depth = queue.popleft()
        url = normalize_url(url)

        if url in visited:
            continue
        visited.add(url)

        # Respect robots
        try:
            if not rp.can_fetch(session.headers.get("User-Agent", "*"), url):
                results.append(url)
                continue
        except Exception:
            # If robots parsing failed for this URL, proceed cautiously.
            pass

        # Same-domain restriction
        if same_domain_only and not same_domain(url, start_url):
            continue

        # Politeness
        if pages_fetched > 0 and delay > 0:
            time.sleep(delay)

        try:
            resp = session.get(url, timeout=timeout, allow_redirects=True)
            status = resp.status_code
            content_type = resp.headers.get("Content-Type", "")

            results.append(resp.url)
            pages_fetched += 1

            # Fortschrittsanzeige
            print(f"\r📄 Gecrawlt: {pages_fetched}", end="", flush=True)

            # Follow only HTML pages and only if we can still go deeper
            if status == 200 and not is_probably_binary(content_type) and depth < max_depth:

                # Use Selenium for JavaScript-heavy sites, fallback to BeautifulSoup
                if driver:
                    # Get links with JavaScript rendering
                    selenium_links = get_links_with_selenium(driver, resp.url, delay)
                    for raw_href in selenium_links:
                        if raw_href.startswith(("javascript:", "mailto:", "tel:", "data:")) or raw_href.startswith("#"):
                            continue
                        next_url = normalize_url(raw_href)
                        if same_domain_only and not same_domain(next_url, start_url):
                            continue
                        if next_url not in visited:
                            queue.append((next_url, depth + 1))
                else:
                    # Standard BeautifulSoup parsing
                    soup = BeautifulSoup(resp.text, "html.parser")

                    # Prefer canonical URL if present
                    canonical = soup.find("link", rel=lambda v: v and "canonical" in v.lower())
                    if canonical and canonical.get("href"):
                        canon_url = normalize_url(urljoin(resp.url, canonical["href"]))
                        visited.add(canon_url)  # Mark as visited to reduce duplicates

                    for a in soup.find_all("a", href=True):
                        raw_href = a["href"]
                        # Skip javascript/mailto/tel
                        if raw_href.startswith(("javascript:", "mailto:", "tel:", "data:")) or raw_href.startswith("#"):
                            continue
                        next_url = normalize_url(urljoin(resp.url, raw_href))
                        if same_domain_only and not same_domain(next_url, start_url):
                            continue
                        if next_url not in visited:
                            queue.append((next_url, depth + 1))

        except requests.RequestException:
            results.append(url)

    # Cleanup Selenium driver
    if driver:
        driver.quit()

    # Write CSV with only URLs
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url"])
        for url in results:
            writer.writerow([url])

        # Success message
    unique_urls = len(set(results))
    print("\n✅ Crawl erfolgreich abgeschlossen!")
    print(f"   Seiten geladen:   {pages_fetched}")
    print(f"   Gesamt-URLs:      {len(results)}")
    print(f"   Eindeutige URLs:  {unique_urls}")
    print(f"   Datei gespeichert: {output_path}\n")



def main():
    parser = argparse.ArgumentParser(description="Polite website URL crawler")
    parser.add_argument("start_url", help="Start URL, e.g. https://example.com/")
    parser.add_argument("--max-pages", type=int, default=300, help="Maximum number of pages to fetch (default: 300)")
    parser.add_argument("--max-depth", type=int, default=3, help="Maximum crawl depth from the start URL (default: 3)")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between requests in seconds (default: 0.5)")
    parser.add_argument("--output", default="urls.csv", help="CSV output path (default: urls.csv)")
    parser.add_argument("--allow-offdomain", action="store_true", help="Allow crawling off the start domain")
    parser.add_argument("--timeout", type=float, default=15.0, help="Per-request timeout in seconds (default: 15.0)")
    parser.add_argument("--user-agent", default="SimpleCrawler/1.0 (+https://github.com/)", help="Custom User-Agent string")
    parser.add_argument("--no-selenium", action="store_true", help="Disable Selenium JavaScript rendering")

    args = parser.parse_args()
    crawl(
        start_url=args.start_url,
        max_pages=args.max_pages,
        max_depth=args.max_depth,
        delay=args.delay,
        same_domain_only=not args.allow_offdomain,
        output_path=args.output,
        timeout=args.timeout,
        user_agent=args.user_agent,
        use_selenium=not args.no_selenium,
    )


if __name__ == "__main__":
    main()
