"""Dated public agenda entries; indefinite recurrence adverts are not expanded."""

import re

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import absolute_url, normalize_event, parse_date, time_range
from scraper.parsing import ParseError, required_text

NAME = "De Kurk"
URL = "https://www.dekurk.nl/agenda"


def parse_agenda(html):
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.select("a.events-blog-list-item")
    if not cards:
        raise ParseError("Missing De Kurk agenda cards")
    entries = []
    for card in cards:
        stamp = card.select_one(".events-blog-list-item__date")
        if stamp is None:
            print(f"{NAME}: skipping undated/recurring advert: {card.get('href')}")
            continue
        spans = stamp.select("span")
        if not spans:
            if card["href"] in {"/agenda/nachtwacht-2", "/agenda/ietstevieren"}:
                print(f"{NAME}: skipping undated/recurring advert: {card['href']}")
                continue
            raise ParseError("Unrecognized De Kurk occurrence date")
        day = parse_date(required_text(spans[-1]))
        if len(spans) > 1:
            first_day = re.search(r"\d+", required_text(spans[0]))
            if not first_day or int(first_day[0]) != int(day[-2:]):
                raise ParseError("De Kurk multi-day entry needs a daily schedule")
        start, end = time_range(required_text(stamp).split(",", 1)[-1])
        entries.append({"title": required_text(card.select_one(".events-blog-list-item__title")),
                        "date": day, "startTime": start, "endTime": end,
                        "venue": NAME, "url": absolute_url(card["href"], URL)})
    return entries


def parse_detail(html, entry):
    text = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    if re.search(r"\b(geannuleerd|afgelast)\b", text, re.I):
        return None
    # Explicit programme times take precedence over a listing's arrival time.
    start = re.search(r"\baanvang\s+(\d{1,2}[.:]\d{2})", text, re.I)
    end = re.search(r"\beinde\s+(\d{1,2}[.:]\d{2})", text, re.I)
    entry = dict(entry)
    if start:
        entry["startTime"] = start[1]
        entry["endTime"] = end[1] if end else None
    return normalize_event(entry, URL)


def scrape_events():
    events = []
    for entry in parse_agenda(fetch_page(URL)):
        event = parse_detail(fetch_page(entry["url"]), entry)
        if event:
            events.append(event)
    return events
