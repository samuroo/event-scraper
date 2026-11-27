"""Toffler, Weena-Zuid 33, Rotterdam: upcoming club nights on /club/.

DOCUMENTED EXCEPTION to "never invent a start time": cards give only
"Friday 27.11". The club page's published house hours, "Doors open at 23:00
till 05:00", are used for every night (agreed 27 November 2026). If the page
stops stating those hours, the source fails rather than keep assuming them.

Years: the printed weekday must match, and the night must be on or after a
week before the scrape date. The ticket shop (Paylogic) disallows crawling,
so it is only linked, never fetched.
"""

from datetime import date, datetime, timedelta
import re
from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, whitespace
from scraper.parsing import ParseError, parse_cards

URL = "https://www.toffler.nl/club/"
NAME = "Toffler"
HOUSE_HOURS = re.compile(r"Doors open at (\d{1,2}:\d{2}) till (\d{1,2}:\d{2})", re.I)
DAY = re.compile(r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+(\d{1,2})\.(\d{1,2})", re.I)
WEEKDAYS = "monday tuesday wednesday thursday friday saturday sunday".split()


def night(text, today):
    match = DAY.fullmatch(whitespace(text))
    if not match:
        raise ParseError(f"Unrecognized date: {text!r}")
    weekday, day, month = WEEKDAYS.index(match[1].lower()), int(match[2]), int(match[3])
    for year in (today.year, today.year + 1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if candidate >= today - timedelta(days=7) and candidate.weekday() == weekday:
            return candidate.isoformat()
    raise ParseError(f"No upcoming year matches the weekday: {text!r}")


def parse_page(html, today=None):
    today = today or datetime.now(AMSTERDAM).date()
    soup = BeautifulSoup(html, "html.parser")
    hours = HOUSE_HOURS.search(soup.get_text(" ", strip=True))
    if not hours:
        raise ParseError("House opening hours are no longer stated; not assuming a start time")
    start, end = hours[1].zfill(5), hours[2].zfill(5)

    def extract(card):
        texts = [whitespace(node.get_text(" ", strip=True))
                 for node in card.select(".elementor-widget-text-editor")]
        if len(texts) < 2:
            raise ParseError("Event card has no date and title")
        ticket = card.select_one(".elementor-widget-button a[href]")
        return {"title": texts[1], "date": night(texts[0], today), "startTime": start, "endTime": end,
                "venue": NAME, "url": ticket["href"] if ticket else URL}

    return parse_cards(soup.select(".e-loop-item.type-event"), extract, source=NAME, base_url=URL)


def scrape_events():
    return parse_page(fetch_page(URL))
