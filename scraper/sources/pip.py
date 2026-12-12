"""PIP Den Haag: upcoming HTML cards only, never the decade-long archive.

Dates omit the year. Resolve within seven days before / one year after today,
validate the advertised weekday and chronological order, including New Year.
Untimed announcements are skipped; 'LATE'/'END' is not assigned an end time.
"""

import re
from datetime import date, datetime, timedelta

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, MONTHS, time_range
from scraper.parsing import ParseError, parse_cards, required_text

URL = "https://pipdenhaag.nl/events/"
NAME = "PIP"
WEEKDAYS = ["ma", "di", "wo", "do", "vr", "za", "zo"]


def event_date(label, today):
    match = re.fullmatch(r"(ma|di|wo|do|vr|za|zo)\s*-\s*(\d{1,2})\s*-\s*([a-z]+)", label.lower())
    if not match or match[3] not in MONTHS:
        raise ParseError(f"Unrecognized PIP date: {label!r}")
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            day = date(year, MONTHS[match[3]], int(match[2]))
        except ValueError:
            continue
        if today - timedelta(days=7) <= day <= today + timedelta(days=366):
            if WEEKDAYS[day.weekday()] == match[1]:
                candidates.append(day)
    if len(candidates) != 1:
        raise ParseError(f"PIP date has no unique upcoming year matching its weekday: {label!r}")
    return candidates[0]


def parse_page(html, today=None):
    today = today or datetime.now(AMSTERDAM).date()
    soup = BeautifulSoup(html, "html.parser")
    upcoming = soup.select_one(".eventWrapper--upcoming")
    if upcoming is None:
        raise ParseError("Missing upcoming PIP programme")
    # The archive reuses event--upcoming inside .eventsPrev, so only direct
    # children of the wrapper belong to the actual upcoming programme.
    cards = upcoming.select(":scope > .event--upcoming")
    if not cards:
        return []
    dates = [event_date(required_text(card.select_one(".event-dayname")), today) for card in cards]
    if dates != sorted(dates):
        raise ParseError("PIP upcoming programme is out of date order")

    def extract(entry):
        card, day = entry
        title = card.select_one(".event-title")
        start, end = time_range(required_text(card.select_one(".event-time")))
        link = title.find_parent("a", href=True) if title else None
        if link is None:
            link = card.select_one(".event-ticket a[href]")
        return {"title": required_text(title), "date": day.isoformat(),
                "startTime": start, "endTime": end, "venue": NAME,
                "url": link["href"] if link else URL}

    return parse_cards(list(zip(cards, dates)), extract, source=NAME, base_url=URL)


def scrape_events():
    return parse_page(fetch_page(URL))
