# Source fixtures

Tests never fetch live websites. HTML excerpts retain parsing fields and their
containers; images, descriptions, and irrelevant styling were removed where practical.

Captured 9 December 2026 using the shared robots-aware fetcher:

- `wolbodo_agenda.html`: upcoming container and one past item from
  https://wolpop.nl/agenda/. https://wolbodo.nl/ links directly to this organiser's
  events. `wolbodo_event.html` retains Event JSON-LD from
  https://wolpop.nl/event/folkpunk-december-2026/, including the explicit Wolbodo
  location, timezone-aware start and date-only end (not an end time).
- `pip.html`: eight upcoming cards, the archive boundary and one past card from
  https://pipdenhaag.nl/events/. Both upcoming and past cards use
  `event--upcoming`; only direct children of the wrapper are upcoming. Past
  events sit inside `.eventsPrev`. Includes December/January rollover, unknown
  ends and two season announcements without times.
- `gemeente_delft.html`: the full permit-calendar table from
  https://www.delft.nl/evenementen-delft. The header supplies year 2026; rows have
  dates/ranges, locations and permit status but no start times. Times are stored
  as null (user-approved), and ranges expand to each advertised day. Synthetic
  mutations in the tests exercise cancellation, missing years and malformed dates.

Captured 27 September 2026:

- `bebop.html`: two `.event-summary` entries from https://shop.jazzcafebebop.nl/.
- `open_delft.html`: first, multi-day, and last entries from https://www.opendelft.info/agenda.
- `delfts_brouwhuis.html`: two entries from https://delftsbrouwhuis.nl/events/.
- `hal015_unavailable.html`: actual unavailable response, retained for failure tests.

Captured 29 September 2026 using the descriptive scraper User-Agent:

- `hal015.html`: real `article.hal-event-card` entries from https://hal015.nl/tickets/.
  Both homepage and tickets page now work without rendering. This replaces the
  old reconstructed contract fixture. Programme cards include the full year,
  time and original product URL; no ticket-system workaround is needed.
- `tu_delft.html`: two cards from https://www.tudelft.nl/sg/events. The official
  https://www.tudelft.nl/sg/about-us confirms activities are open to all visitors.
  The broader https://www.tudelft.nl/over-tu-delft/agenda was inspected but is not
  collected because it also contains internal/staff/student activities.
- `steck.html`: two dated listings from https://shop.steck.nl/, linked by the
  official https://www.steck.nl/ at Kromstraat 25, Delft.
- `koornbeurs.html`: real agenda metadata and three entries from
  https://koornbeurs.nl/agenda/. The canonical site redirects away from `www`.
  Its introduction explicitly welcomes non-members. Dates omit years: resolve
  within 31 days before / 183 days after the page's dateModified and validate
  the weekday. Never anchor stale pages to today's year. The first captured
  entry says Tuesday 26 September, inconsistent with 2026; it is skipped.
- `cultuurlab.json`: four rows with just the fields needed by the parser from
  https://cultuurlab.nl/interactive/agenda.php?active=1, the exact public URL used
  by `fillagenda(1)` in https://cultuurlab.nl/js/script.js. The script confirms
  Brabantse Turfmarkt 9, Delft. This is the page's own data, not an external API.
  `timeofday` is a day-part hint, NOT an event start. Only Aanvang/Vanaf gives a
  usable start; ticketshop links are kept when present, otherwise the agenda URL.

Captured 27 November 2026 using the descriptive scraper User-Agent:

- `filmhuis_lumen.html`: two days with two screenings each from
  https://filmhuis-lumen.nl/weekoverzicht/. Day headings carry the full date
  ("Vr. 27 november 2026"); the time button links to the film page.
- `worm_agenda.html` / `worm_production.html`: two items from
  https://worm.org/agenda/ (dates without times) and the date/time block of one
  production page, which gives "Start →" and "End →" times.
- `maassilo_agenda.html` / `maassilo_event.html`: three cards across the year
  change from https://maassilo.com/dance/agenda/ and the "Info evenement" card of
  one event page ("Tijd: 19:00 - 22:00"). Cards print "9 jan" without a year;
  descriptions only sometimes mention one, so years come from agenda order.
  nowandwowclub.com redirects to maassilo.com; Now&Wow is the agenda's own
  `now-en-wow` location filter. robots.txt sets Crawl-delay: 10.
- `jazzcafe_dizzy.html`: two items from the homepage events block of
  https://dizzy.nl/. The /events/ archive shows publication dates, not event dates.

- `mono.html`: two programme cards from https://www.mono.ooo/program plus their
  two records from the page's own embedded Next.js data, which hold the full
  start ("date":"2026-11-27T22:00:00+01:00"). The site has no robots.txt (404).
- `toffler.html`: two event cards and the house-hours sentence from
  https://www.toffler.nl/club/. Cards give only "Friday 27.11". By agreement
  (27 November 2026) the published "Doors open at 23:00 till 05:00" is used for
  every night; the parser fails if that sentence disappears. The Paylogic ticket
  shop disallows all crawling in robots.txt and is only linked.

Not added: Shunter (Rotterdam) has no website that could be found (searched 27
November 2026; listings exist only on third-party ticket sites and Instagram).
Export is pending a URL.

Theater de Veste: https://www.theaterdeveste.nl/robots.txt returns HTTP 307 to
`https://www.theaterdeveste.nl/csq/`, with `x-redirect-reason: no-token` and a
challenge-target cookie. No browser challenge was attempted. Its module is an
explicit failure adapter, not an implemented parser. There is no fabricated
success fixture or claim of working coverage.
