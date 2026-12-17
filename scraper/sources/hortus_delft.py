"""Paginated Hortus programme and detail-page Event metadata."""

import json
import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, absolute_url, normalize_event
from scraper.parsing import ParseError

NAME = "TU Delft Hortus Botanicus"
URL = "https://www.tudelft.nl/hortus-botanicus/agenda"


def parse_agenda(html):
    soup = BeautifulSoup(html, "html.parser")
    links = soup.select('main a[href^="/hortus-botanicus/agenda/"]')
    events, pages = [], []
    for link in links:
        url = absolute_url(link["href"], URL)
        target = pages if "/page-" in url else events
        if url not in target:
            target.append(url)
    if not events:
        raise ParseError("Missing Hortus programme links")
    return events, pages


def parse_event(html, url):
    soup = BeautifulSoup(html, "html.parser")
    entries = [data["mainEntity"] for script in soup.select('script[type="application/ld+json"]')
               if isinstance(data := json.loads(script.get_text()), dict)
               and isinstance(data.get("mainEntity"), dict)
               and data["mainEntity"].get("@type") == "Event"]
    if len(entries) != 1:
        raise ParseError(f"Missing Hortus Event metadata: {url}")
    data = entries[0]
    if data.get("eventStatus", "").endswith(("EventCancelled", "EventPostponed")):
        return []
    if "hortus" not in data.get("location", {}).get("name", "").casefold():
        raise ParseError("Hortus event has an unexpected location")
    start = datetime.fromisoformat(data["startDate"]).astimezone(AMSTERDAM)
    end = datetime.fromisoformat(data["endDate"]).astimezone(AMSTERDAM) if data.get("endDate") else None
    text = soup.select_one("main").get_text(" ", strip=True)
    if "plantenruilbeurs" in data["name"].casefold():
        # Header times describe dropping plants off, not the exchange itself.
        exchange = re.search(r"Om\s+(\d{1,2}):(\d{2})\s+kunt u planten", text)
        if not exchange:
            raise ParseError("Plant exchange has no explicit exchange start")
        start = start.replace(hour=int(exchange[1]), minute=int(exchange[2]))
        end = None
    days = [start.date()]
    if end and end.date() > start.date():
        # A range alone does not establish opening times for every day.
        daily = re.search(r"(?:van|Van)\s+(\d{1,2}:\d{2})\s+tot\s+(\d{1,2}:\d{2})", text)
        if not daily or daily[1] != start.strftime("%H:%M") or daily[2] != end.strftime("%H:%M"):
            print(f"{NAME}: skipping multi-day listing without daily hours: {url}")
            return []
        if (end.date() - start.date()).days > 7:
            raise ParseError("Unexpected long Hortus date range")
        days = [start.date() + timedelta(days=i) for i in range((end.date() - start.date()).days + 1)]
    return [normalize_event({"title": data["name"], "date": day.isoformat(),
                             "startTime": start.strftime("%H:%M"),
                             "endTime": end.strftime("%H:%M") if end else None,
                             "venue": NAME, "url": url}, URL) for day in days]


def scrape_events():
    pending, visited, urls = [URL], set(), []
    while pending:
        page = pending.pop(0)
        if page in visited:
            continue
        visited.add(page)
        if len(visited) > 30:
            raise ParseError("Unexpected Hortus pagination")
        links, pages = parse_agenda(fetch_page(page))
        urls.extend(link for link in links if link not in urls)
        pending.extend(link for link in pages if link not in visited)
    events = []
    for url in urls:
        events.extend(parse_event(fetch_page(url), url))
    return events
