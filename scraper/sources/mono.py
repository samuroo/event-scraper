"""MONO, Vijverhofstraat 15, Rotterdam: the /program page of mono.ooo.

Cards show "FRI, NOV 27" only. The page's own embedded Next.js data carries each
event's full start, e.g. "_id":"stager-111665606","date":"2026-11-27T22:00:00+01:00",
keyed by the same number as the card link /program/event-111665606.
No end times are published.
"""

from datetime import datetime
import re
from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM
from scraper.parsing import ParseError, parse_cards, required_text

URL = "https://www.mono.ooo/program"
NAME = "Mono"
START = re.compile(r'"_id":"stager-(\d+)","date":"([^"]+)"')


def parse_page(html):
    starts = dict(START.findall(html.replace('\\"', '"')))
    soup = BeautifulSoup(html, "html.parser")

    def extract(link):
        number = re.fullmatch(r"/program/event-(\d+)", link["href"])
        if not number:
            raise ParseError(f"Unexpected event link: {link['href']!r}")
        if number[1] not in starts:
            raise ParseError("Event has no start in the page data")
        moment = datetime.fromisoformat(starts[number[1]])
        if moment.tzinfo is None:
            raise ParseError("Event start has no timezone")
        moment = moment.astimezone(AMSTERDAM)
        return {"title": required_text(link.select_one("h2")), "date": moment.date().isoformat(),
                "startTime": moment.strftime("%H:%M"), "endTime": None,
                "venue": NAME, "url": link["href"]}

    return parse_cards(soup.select("a[href^='/program/event-']"), extract, source=NAME, base_url=URL)


def scrape_events():
    return parse_page(fetch_page(URL))
