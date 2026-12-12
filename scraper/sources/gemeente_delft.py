"""Municipal public-events permit calendar, not council meetings.

The table gives a year, dates, locations and permit status, but no times.
Represent these as explicit null start times; never invent midnight starts.
Expand dated ranges into one entry per day and keep pending permits labelled.
"""

import re
from datetime import date, timedelta

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import normalize_event, parse_date
from scraper.parsing import ParseError, required_text

URL = "https://www.delft.nl/evenementen-delft"
NAME = "Gemeente Delft"


def event_dates(label, year):
    parts = re.split(r"\s+t/m\s+", label.lower())
    if len(parts) == 1:
        return [parse_date(parts[0], year=year)]
    if len(parts) != 2:
        raise ParseError(f"Unrecognized date range: {label!r}")
    start_label, end_label = parts
    if start_label.isdigit():
        start_label += " " + end_label.split()[1]
    start = date.fromisoformat(parse_date(start_label, year=year))
    end = date.fromisoformat(parse_date(end_label, year=year))
    # A December-to-January range belongs to consecutive years.
    if end < start and start.month == 12 and end.month == 1:
        end = end.replace(year=end.year + 1)
    days = (end - start).days
    if not 0 <= days <= 366:
        raise ParseError(f"Invalid municipal event range: {label!r}")
    return [(start + timedelta(days=offset)).isoformat() for offset in range(days + 1)]


def parse_page(html):
    soup = BeautifulSoup(html, "html.parser")
    events, found, entries, parsed = [], False, 0, 0
    for table in soup.select("main table"):
        headings = [required_text(th) for th in table.select("thead th")]
        if len(headings) != 4 or headings[1:] != ["Evenement", "Locatie", "Status"]:
            continue
        match = re.fullmatch(r"Datum\s+(\d{4})", headings[0])
        if not match:
            raise ParseError("Municipal calendar has no explicit year")
        found = True
        for row in table.select("tbody tr"):
            cells = row.find_all("td", recursive=False)
            if cells and cells[0].select_one("h2"):
                continue  # Month section heading, not an event.
            entries += 1
            try:
                if len(cells) != 4:
                    raise ParseError("Expected date, event, location and status")
                label, title, location, status = map(required_text, cells)
                if status.casefold() in {"geannuleerd", "ingetrokken", "geweigerd", "afgelast"}:
                    parsed += 1
                    continue
                for day in event_dates(label, int(match[1])):
                    events.append(normalize_event({"title": title, "date": day,
                        "startTime": None, "endTime": None, "venue": NAME, "url": URL,
                        "location": location, "status": status}, URL))
                parsed += 1
            except (ValueError, KeyError, TypeError, IndexError) as error:
                print(f"{NAME}: skipping entry {entries}: {error}")
    if not found or (entries and not parsed):
        raise ParseError("No recognizable municipal calendar or no valid entries")
    return events


def scrape_events():
    return parse_page(fetch_page(URL))
