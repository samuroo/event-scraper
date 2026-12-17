"""Flora screenings and dated public Event metadata on its other official pages."""

import json
from datetime import datetime, timedelta
from html import unescape

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, absolute_url, normalize_event
from scraper.parsing import ParseError

NAME = "Flora Filmtheater & Café Restaurant"
URL = "https://florafilmtheater.nl/agenda"
PUBLIC_PAGES = ("https://florafilmtheater.nl/flora-air", "https://caferestaurantflora.nl/")


def parse_agenda(html):
    soup = BeautifulSoup(html, "html.parser")
    urls = list(dict.fromkeys(absolute_url(a["href"], URL)
                             for a in soup.select('main a[href^="/film/"]')))
    if not urls:
        raise ParseError("No Flora film links in the full agenda")
    return urls


def parse_events(html, url, *, screenings=False):
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("main")
    if screenings and main is None:
        raise ParseError(f"Missing public Flora programme: {url}")
    public_links = {a["href"] for a in main.select('a[href]')} if main else set()
    sold_out = []
    if main:
        for slide in main.select(".slide__item"):
            label = slide.select_one(":scope > span")
            if label:
                for block in slide.select(".cursor-not-allowed"):
                    time = block.select_one("span.opacity-0")
                    if time:
                        sold_out.append((label.get_text(" ", strip=True), time.get_text(strip=True)))
    events, found = [], 0
    for script in soup.select('script[type="application/ld+json"]'):
        data = json.loads(script.get_text())
        if not isinstance(data, dict):
            continue
        for item in data.get("@graph", [data]):
            if item.get("@type") not in {"ScreeningEvent", "Event", "MusicEvent", "ExhibitionEvent"}:
                continue
            found += 1
            if item.get("eventStatus", "").endswith(("EventCancelled", "EventPostponed")):
                continue
            if "flora" not in item.get("location", {}).get("name", "").casefold():
                raise ParseError(f"Unexpected Flora event location: {url}")
            start = datetime.fromisoformat(item["startDate"]).astimezone(AMSTERDAM)
            if screenings and item.get("offers", {}).get("url") not in public_links:
                today = datetime.now(AMSTERDAM).date()
                day = start.date()
                months = ("jan.", "feb.", "mrt.", "apr.", "mei", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "dec.")
                label = ("Vandaag" if day == today else "Morgen" if day == today + timedelta(days=1)
                         else f"{('ma', 'di', 'wo', 'do', 'vr', 'za', 'zo')[day.weekday()]} {day.day:02d} {months[day.month - 1]}")
                if (label, start.strftime("%H:%M")) not in sold_out:
                    print(f"{NAME}: skipping metadata-only screening absent from public times: {item['name']}")
                    continue
            end = datetime.fromisoformat(item["endDate"]).astimezone(AMSTERDAM) if item.get("endDate") else None
            if end and (end.date() - start.date()).days > 1:
                print(f"{NAME}: skipping exhibition range without daily schedule: {url}")
                continue
            events.append(normalize_event({"title": unescape(item.get("workPresented", {}).get("name") or item["name"]),
                                           "date": start.date().isoformat(), "startTime": start.strftime("%H:%M"),
                                           "endTime": end.strftime("%H:%M") if end else None,
                                           "venue": NAME, "url": url}, URL))
    if screenings and not found:
        raise ParseError(f"No ScreeningEvent metadata on agenda-linked film: {url}")
    return events


def scrape_events():
    events = []
    for url in parse_agenda(fetch_page(URL)):
        events.extend(parse_events(fetch_page(url), url, screenings=True))
    for url in PUBLIC_PAGES:
        html = fetch_page(url)
        extra = parse_events(html, url)
        if not extra:
            print(f"{NAME}: no dated public Event metadata at {url}; prose-only announcements need review")
        events.extend(extra)
    return events
