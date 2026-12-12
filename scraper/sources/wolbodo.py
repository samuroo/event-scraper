"""Wolbodo's public Wolpop programme; dates/times come from event JSON-LD.

wolbodo.nl links to wolpop.nl. Only the upcoming programme and events explicitly
located at Wolbodo are collected, not the members area or undated meal adverts.
"""

import json
from datetime import datetime
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, absolute_url, normalize_event
from scraper.parsing import ParseError, fetch_entry

URL = "https://wolpop.nl/agenda/"
NAME = "Wolbodo"


def parse_agenda(html):
    soup = BeautifulSoup(html, "html.parser")
    upcoming = soup.select_one(".events-upcoming .event-container")
    if upcoming is None:
        raise ParseError("Missing upcoming Wolpop programme")
    urls = []
    for link in upcoming.select(".event-overview-title a.event-link[href]"):
        url = absolute_url(link["href"], URL)
        if urlsplit(url).netloc != "wolpop.nl" or not urlsplit(url).path.startswith("/event/"):
            raise ParseError("Unexpected Wolpop event URL")
        if url not in urls:
            urls.append(url)
    if upcoming.select(".event-overview-event") and not urls:
        raise ParseError("Wolpop cards have no recognizable event links")
    return urls


def moment(value):
    if not isinstance(value, str) or "T" not in value:
        raise ParseError("Event has no explicit date and time")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.astimezone(AMSTERDAM) if parsed.tzinfo else parsed


def parse_event(html, url):
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.select('script[type="application/ld+json"]'):
        data = json.loads(script.get_text())
        if not isinstance(data, dict) or data.get("@type") != "Event":
            continue
        if data.get("eventStatus", "").rsplit("/", 1)[-1] in {"EventCancelled", "EventPostponed"}:
            return None
        if "wolbodo" not in data.get("location", {}).get("name", "").casefold():
            return None
        start = moment(data.get("startDate"))
        end_value = data.get("endDate")
        end = moment(end_value) if end_value and "T" in end_value else None
        return {"title": data["name"], "date": start.date().isoformat(),
                "startTime": start.strftime("%H:%M"),
                "endTime": end.strftime("%H:%M") if end else None,
                "venue": NAME, "url": url}
    raise ParseError("No Event JSON-LD found")


def scrape_events():
    urls = parse_agenda(fetch_page(URL))
    events, parsed = [], 0
    for url in urls:
        try:
            raw = parse_event(fetch_entry(fetch_page, url), url)
            if raw is not None:
                events.append(normalize_event(raw, URL))
            parsed += 1
        except (ValueError, KeyError, TypeError) as error:
            print(f"{NAME}: skipping {url}: {error}")
    if urls and not parsed:
        raise ParseError("None of the Wolpop event pages could be parsed")
    return events
