"""Jazz Cafe Dizzy, 's-Gravendijkwal 127, Rotterdam: upcoming events on the homepage.

The homepage events block prints "27 November 2026 – 21:30" for each event.
The /events/ archive is NOT used: its dates are post publication dates.
A few listed events are organised by Dizzy at another location; they are kept.
"""

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import parse_date, time_range, whitespace
from scraper.parsing import ParseError, parse_cards, required_text

URL = "https://dizzy.nl/"
NAME = "Jazz Cafe Dizzy"


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")

    def extract(card):
        stamp = whitespace(required_text(card.select_one(".team-position")))
        day, separator, clock = stamp.replace("–", "-").rpartition(" - ")
        if not separator:
            raise ParseError(f"Expected 'date – time': {stamp!r}")
        start, end = time_range(clock)
        link = card.select_one(".team-name a[href]")
        if link is None:
            raise ParseError("Missing event link")
        return {"title": required_text(link), "date": parse_date(day), "startTime": start,
                "endTime": end, "venue": NAME, "url": link["href"]}

    return parse_cards(soup.select(".section-events .team-item"), extract, source=NAME, base_url=URL)


def scrape_events():
    return parse_page(fetch_page(URL))
