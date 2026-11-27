"""Maassilo, Maashaven ZZ 1-3, Rotterdam (also hosts Now&Wow; see now_wow.py).

The dance agenda's own location filter separates the two venues. Agenda cards
give "9 jan" without a year or time; each event page gives "Tijd: 13:00 - 23:00".

Years: the agenda lists only upcoming events, in date order. Resolve each card
to its first occurrence on or after a week before the scrape date and require
the sequence to stay in order, so a stale or reordered page fails loudly rather
than being silently shifted a year.

robots.txt asks for Crawl-delay: 10, which fetch.py honours. To keep a run short,
only events within HORIZON_DAYS get a detail-page request; later ones are omitted.
"""

from datetime import date, datetime, timedelta
from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, MONTHS, time_range, whitespace
from scraper.parsing import ParseError, fetch_entry, parse_cards, required_text

AGENDA = "https://maassilo.com/dance/agenda/"
URL = AGENDA + "?location%5B%5D=maassilo"
NAME = "Maassilo"
HORIZON_DAYS = 42


def card_dates(labels, today):
    """Resolve year-less "9 jan" labels in agenda order."""
    resolved, previous = [], None
    for label in labels:
        parts = whitespace(label).lower().rstrip(".").split()
        if len(parts) != 2 or not parts[0].isdigit() or parts[1] not in MONTHS:
            raise ParseError(f"Unrecognized agenda date: {label!r}")
        day, month = int(parts[0]), MONTHS[parts[1]]
        for year in (today.year, today.year + 1):
            try:
                candidate = date(year, month, day)
            except ValueError:
                continue
            if candidate >= today - timedelta(days=7):
                break
        else:
            raise ParseError(f"Agenda date is not upcoming: {label!r}")
        if previous and candidate < previous:
            raise ParseError(f"Agenda is out of date order at {label!r}; year would be ambiguous")
        resolved.append(candidate)
        previous = candidate
    return resolved


def parse_agenda(html, today):
    """(url, title, date) for each card, in agenda order."""
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select(".pageblock--archive-agenda .x-core-card--agenda")
    if not cards:
        raise ParseError("No recognizable agenda entries; the page may be empty or have changed")
    entries = []
    for card in cards:
        link = card.select_one("a.x-core-card--agenda__link[href]")
        if link is None:
            raise ParseError("Agenda card has no event link")
        entries.append((link["href"], required_text(card.select_one(".x-core-title--title")),
                        required_text(card.select_one(".x-core-title--pre"))))
    dates = card_dates([label for *_, label in entries], today)
    return [(url, title, day) for (url, title, _), day in zip(entries, dates)]


def parse_event(html, url, title, day, venue):
    soup = BeautifulSoup(html, "html.parser")
    for label in soup.select(".x-core-intro__content strong"):
        if whitespace(label.get_text()).rstrip(":").lower() == "tijd":
            value = label.next_sibling
            start, end = time_range(value if isinstance(value, str) else "")
            return {"title": title, "date": day.isoformat(), "startTime": start, "endTime": end,
                    "venue": venue, "url": url}
    raise ParseError("Event page has no 'Tijd' line")


def scrape_location(fetch, url, venue, today=None):
    today = today or datetime.now(AMSTERDAM).date()
    entries = [entry for entry in parse_agenda(fetch(url), today)
               if entry[2] <= today + timedelta(days=HORIZON_DAYS)]
    if not entries:
        return []
    return parse_cards(entries, lambda entry: parse_event(fetch_entry(fetch, entry[0]), *entry, venue),
                       source=venue, base_url=AGENDA)


def scrape_events():
    return scrape_location(fetch_page, URL, NAME)
