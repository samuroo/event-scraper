"""Now&Wow, the club inside the Maassilo building, Rotterdam.

nowandwowclub.com redirects to maassilo.com; Now&Wow events are the Maassilo
dance agenda filtered to its own "now-en-wow" location. Parsing lives in maassilo.py.
"""

from scraper.fetch import fetch_page
from scraper.sources.maassilo import AGENDA, scrape_location

URL = AGENDA + "?location%5B%5D=now-en-wow"
NAME = "Now&Wow"


def scrape_events():
    return scrape_location(fetch_page, URL, NAME)
