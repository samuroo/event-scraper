"""Filmhuis Lumen, Doelenplein 5, Delft: every screening on the week overview.

Each day is a heading such as "Vr. 27 november 2026" followed by its screenings,
each with a film link and a time button. Screenings have no published end time.
"""

import re
from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import parse_date
from scraper.parsing import ParseError, parse_cards, required_text

URL = "https://filmhuis-lumen.nl/weekoverzicht/"
NAME = "Filmhuis Lumen"
DAY = re.compile(r"\w{2}\.?\s+\d{1,2}\s+\w+\s+\d{4}")


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")
    screenings = []
    for heading in soup.select(".weekprogramma-grid h2.wp-block-heading"):
        text = heading.get_text(" ", strip=True)
        if not DAY.fullmatch(text):
            continue
        day = parse_date(text)
        block = heading.find_parent(class_="wp-block-query")
        if block is None:
            raise ParseError(f"Day heading {text!r} is outside a programme block")
        screenings.extend((day, item) for item in block.select("li.type-shows"))

    def extract(entry):
        day, item = entry
        link = item.select_one(".wp-block-post-title a[href]")
        time = item.select_one("a.voorstelling-tijd")
        if link is None or time is None:
            raise ParseError("Screening has no film link or time")
        return {"title": required_text(link), "date": day, "startTime": required_text(time),
                "endTime": None, "venue": NAME, "url": link["href"]}

    return parse_cards(screenings, extract, source=NAME, base_url=URL)


def scrape_events():
    return parse_page(fetch_page(URL))
