"""WORM, Boomgaardsstraat 71, Rotterdam: agenda plus one production page per event.

The agenda shows dates without times. Each production page states the full date
and "Start → HH:MM" (and usually "End → HH:MM"). Doors-only pages are skipped,
not assigned a made-up start.
"""

import re
from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import normalize_time, parse_date
from scraper.parsing import ParseError, fetch_entry, parse_cards, required_text

URL = "https://worm.org/agenda/"
NAME = "Worm"
TIME = re.compile(r"(\d{1,2}[:.]\d{2})")


def parse_agenda(html):
    """Production URLs in agenda order, each listed once."""
    soup = BeautifulSoup(html, "html.parser")
    urls = []
    for link in soup.select(".agenda-item .agenda-item__title a.agenda-item__link[href]"):
        if link["href"] not in urls:
            urls.append(link["href"])
    if not urls:
        raise ParseError("No recognizable agenda entries; the page may be empty or have changed")
    return urls


def labelled_time(meta, selector):
    node = meta.select_one(selector)
    match = node and TIME.search(node.get_text(" ", strip=True))
    return normalize_time(match[1]) if match else None


def parse_production(html, url):
    soup = BeautifulSoup(html, "html.parser")
    title = required_text(soup.select_one(".single-container__content__title h1"))
    meta = soup.select_one(".agenda-single-meta")
    if meta is None:
        raise ParseError("Production page has no date/time block")
    date_node = meta.select_one(".agenda-single-meta__date")
    if date_node is None:
        raise ParseError("Production page has no date")
    for category in date_node.select("a"):
        category.decompose()
    date_text = date_node.get_text(" ", strip=True).strip(" -")
    start = labelled_time(meta, ".agenda-single-meta__start")
    if start is None:
        raise ParseError("No advertised start time (doors alone are not used)")
    return {"title": title, "date": parse_date(date_text), "startTime": start,
            "endTime": labelled_time(meta, ".agenda-single-meta__end"),
            "venue": NAME, "url": url}


def scrape_events():
    urls = parse_agenda(fetch_page(URL))
    return parse_cards(urls, lambda url: parse_production(fetch_entry(fetch_page, url), url),
                       source=NAME, base_url=URL)
