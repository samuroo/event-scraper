"""Oude Kerk only, from the official shared agenda API.

Inactive until a dated upcoming Oude Kerk occurrence can be compared live.
Exhibitions need daily visiting hours; a range is not a daily performance.
"""

import json
from datetime import datetime, timedelta
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, normalize_event
from scraper.parsing import ParseError

NAME = "Oude Kerk"
URL = "https://www.oudeennieuwekerkdelft.nl/actuele-evenementen/"
API = "https://www.oudeennieuwekerkdelft.nl/umbraco/api/filterapi/getinitialitems"


def parse_page(payload):
    data = json.loads(payload)
    if data.get("success") is not True:
        raise ParseError("Church agenda API did not succeed")
    result = data["data"]["result"]
    if not isinstance(result.get("results"), list) or not isinstance(result.get("totalCount"), int):
        raise ParseError("Unrecognized church agenda result")
    events = []
    for item in result["results"]:
        location = (item.get("filterOptions") or {}).get("Locatie", "").casefold()
        if location != "oude kerk":
            print(f"{NAME}: skipping Nieuwe Kerk/unassigned location: {item['url']}")
            continue
        if any(word in item["title"].casefold() for word in ("afgelast", "geannuleerd")):
            continue
        start = datetime.fromisoformat(item["startDateAndTime"])
        end = datetime.fromisoformat(item["endDateAndTime"]) if item.get("endDateAndTime") else None
        if end and end.date() != start.date():
            print(f"{NAME}: skipping exhibition/range without daily visiting hours: {item['url']}")
            continue
        events.append(normalize_event({"title": item["title"], "date": start.date().isoformat(),
                                       "startTime": start.strftime("%H:%M"),
                                       "endTime": end.strftime("%H:%M") if end else None,
                                       "venue": NAME, "url": item["url"]}, URL))
    return events, result["totalCount"], len(result["results"])


def scrape_events():
    soup = BeautifulSoup(fetch_page(URL), "html.parser")
    root = soup.select_one('#filter-system-root[data-node-id][data-viewtype="events"]')
    if root is None:
        raise ParseError("Missing church agenda configuration")
    today = datetime.now(AMSTERDAM).date()
    events, seen, page = [], 0, 1
    while True:
        query = urlencode({"nodeId": root["data-node-id"], "startDateAndTime": today.isoformat(),
                           "endDateAndTime": (today + timedelta(days=366)).isoformat(),
                           "pageNumber": page, "pageSize": 100})
        batch, total, count = parse_page(fetch_page(API + "?" + query))
        events.extend(batch)
        seen += count
        if seen >= total:
            return events
        if not count or page >= 100:
            raise ParseError("Incomplete church agenda pagination")
        page += 1
