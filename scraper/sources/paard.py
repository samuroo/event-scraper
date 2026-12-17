"""PAARD's on-site programme. Detail pages override unreliable listing metadata."""

import json
import re
from datetime import date, datetime
from html import unescape

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import normalize_event, parse_date
from scraper.parsing import ParseError, fetch_entry, required_text

NAME = "PAARD"
URL = "https://www.paard.nl/event/"
ROOMS = {"Kleine Zaal", "Grolsch Zaal", "Grote Zaal", "Café", "Cafe", "Paardcafé"}


def on_site(label):
    return bool(label) and all(room.strip() in ROOMS for room in unescape(label).split("+"))


def event_data(html):
    soup = BeautifulSoup(html, "html.parser")
    return [data for script in soup.select('script[type="application/ld+json"]')
            if isinstance(data := json.loads(script.get_text()), dict)
            and data.get("@type") == "Event"]


def cancelled(data):
    return any(word in data.get("name", "").casefold() for word in ("geannuleerd", "afgelast")) or data.get("eventStatus", "").endswith(("EventCancelled", "EventPostponed"))


def parse_agenda(html):
    entries = event_data(html)
    if not entries:
        raise ParseError("PAARD agenda has no Event metadata")
    urls = []
    for data in entries:
        if cancelled(data):
            continue
        location = unescape(data.get("location", {}).get("name", ""))
        if location and location != "Festival" and not on_site(location):
            print(f"{NAME}: skipping off-site/unspecified location: {data['name']}")
            continue
        if data["url"] not in urls:
            urls.append(data["url"])
    return urls


def parse_event(html, url):
    soup = BeautifulSoup(html, "html.parser")
    entries = [data for data in event_data(html) if data.get("url") == url]
    if len(entries) != 1:
        raise ParseError(f"Expected one PAARD event: {url}")
    data = entries[0]
    if cancelled(data):
        return []
    labels = {required_text(li.select_one("label")): required_text(li.select_one("strong"))
              for li in soup.select(".tickets-intro__list-item") if li.select_one("label")}
    if not on_site(labels.get("Locatie", "")):
        print(f"{NAME}: skipping off-site/unspecified detail location: {url}")
        return []
    start = datetime.fromisoformat(data["startDate"])
    end = datetime.fromisoformat(data["endDate"]) if data.get("endDate") else None
    # Multi-day festivals require a daily timetable, not an invented daily start.
    if end and (end.date() - start.date()).days > 1:
        print(f"{NAME}: skipping multi-day event without daily timetable: {url}")
        return []
    days = []
    for button in soup.select(".tickets-intro__primary-btn"):
        label = required_text(button)
        if re.fullmatch(r"(?:maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag) \d{1,2} [a-z]+", label):
            day = date.fromisoformat(parse_date(label, year=start.year))
            weekdays = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")
            if day.month != start.month or not label.startswith(weekdays[day.weekday()]):
                raise ParseError("Repeated PAARD show has an ambiguous year")
            days.append(day)
    return [normalize_event({"title": unescape(data["name"]), "date": day.isoformat(),
                             "startTime": labels.get("Start"), "endTime": labels.get("Einde"),
                             "venue": NAME, "url": url}, URL) for day in dict.fromkeys(days or [start.date()])]


def scrape_events():
    events, parsed = [], 0
    urls = parse_agenda(fetch_page(URL))
    for url in urls:
        try:
            batch = parse_event(fetch_entry(fetch_page, url), url)
            parsed += 1
            events.extend(batch)
        except (ValueError, KeyError, TypeError) as error:
            print(f"{NAME}: skipping {url}: {error}")
    if urls and not parsed:
        raise ParseError("No PAARD details could be parsed")
    return events
