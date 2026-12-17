"""Korzo's public programme feed, limited to its own rooms in Den Haag.

Displayed occurrence dates/times are authoritative: DatumVanaf/DatumTot can
describe the whole production or even another performance. Booking-slot groups
are omitted until individual slots can be collected; untimed installations
retain an explicit null start, never the feed's midnight placeholder.
"""

import json
import re
from datetime import date, datetime
from urllib.parse import urlencode

from bs4 import BeautifulSoup

from scraper.fetch import fetch_page
from scraper.normalize import AMSTERDAM, parse_date, time_range
from scraper.parsing import ParseError, parse_cards

NAME = "Korzo"
URL = "https://korzo.nl/nl/programma/voorstellingen/"
API = "https://korzo.nl/ajax/showsearch/"
ROOMS = {"Korzo", "Korzo Zaal", "Korzo Studio", "Korzo Kerkstudio",
         "Korzo Nobelstudio", "Korzo Foyer", "Club Korzo"}


def parse_config(html):
    soup = BeautifulSoup(html, "html.parser")
    root = soup.select_one('#jsShowsResults[data-id][data-take][data-archive="False"]')
    body = soup.select_one("body[data-culture]")
    if root is None or body is None:
        raise ParseError("Missing Korzo upcoming programme configuration")
    return body["data-culture"], int(root["data-id"]), int(root["data-take"])


def parse_page(payload):
    data = json.loads(payload)
    if data.get("Success") is not True or not isinstance(data.get("Shows"), list):
        raise ParseError("Unrecognized Korzo programme response")
    for field in ("TotalCount", "TotalPages", "CurrentPage"):
        if not isinstance(data.get(field), int) or data[field] < 0:
            raise ParseError(f"Invalid Korzo pagination: {field}")
    return data


def parse_shows(shows):
    cards = []
    for show in shows:
        room = (show.get("ShowZaal") or {}).get("name")
        if room not in ROOMS:
            print(f"{NAME}: skipping external/unknown room {room}: {show.get('Titel')}")
        elif show["Geannuleerd"]:
            print(f"{NAME}: skipping cancelled occurrence: {show['ShowUrl']}")
        elif show["HeleDag"] and show["TijdOverzicht"] != "00.00":
            print(f"{NAME}: skipping grouped booking slots: {show['Titel']} {show['DatumFestival2']}")
        else:
            cards.append(show)

    def extract(show):
        stamp = BeautifulSoup(show["DatumOverzicht"], "html.parser").get_text(" ", strip=True)
        year = str(show["DatumJaar"])
        if not re.fullmatch(r"\d{2}|\d{4}", year):
            raise ParseError("Missing published occurrence year")
        # The agenda explicitly prints a two-digit year, including Jan rollover.
        day = parse_date(f"{stamp} {'20' + year if len(year) == 2 else year}")
        if stamp.split()[0].lower() != ("ma", "di", "wo", "do", "vr", "za", "zo")[date.fromisoformat(day).weekday()]:
            raise ParseError("Korzo occurrence weekday does not match date")
        link = show["ShowUrl"]
        if not link.startswith("/nl/programma/voorstellingen/"):
            raise ParseError("Missing public performance link")
        start, end = (None, None) if show["HeleDag"] else time_range(show["TijdOverzicht"])
        return {"title": show["Titel"], "date": day, "startTime": start,
                "endTime": end, "venue": NAME, "url": link}

    return parse_cards(cards, extract, source=NAME, base_url=URL) if cards else []


def scrape_events():
    culture, node_id, take = parse_config(fetch_page(URL))
    today = datetime.now(AMSTERDAM).date().isoformat()
    shows, page, expected = [], 1, None
    while True:
        query = urlencode({"culture": culture, "nodeId": node_id, "isArchive": "false",
                           "date": today, "page": page, "take": take, "orderBy": "__datum"})
        data = parse_page(fetch_page(API + "?" + query))
        counts = data["TotalCount"], data["TotalPages"]
        if data["CurrentPage"] != page or (expected is not None and counts != expected):
            raise ParseError("Korzo pagination changed during collection")
        expected = counts
        shows.extend(data["Shows"])
        if page >= data["TotalPages"]:
            break
        if not data["Shows"] or page >= 100:
            raise ParseError("Incomplete Korzo pagination")
        page += 1
    if len(shows) != expected[0]:
        raise ParseError("Korzo programme count does not match pagination")
    return parse_shows(shows)
