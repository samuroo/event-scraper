# Event Scraper

**Live website: [samuroo.github.io/event-scraper](https://samuroo.github.io/event-scraper/)**

A community event web scraper for Delft, Rotterdam and Den Haag, collecting
local events into a simple calendar.

Use the City checkboxes and the Select dropdown (None, All, Music, Arts & Culture,
Workshops & Learning) to filter both the event list and calendar dots. Presets
replace the selection for visible sources only; hidden cities retain their selections.
Expand Sources to adjust individual checkboxes. Each source appears once, and
manual changes show a "Manually adjusted" note below the last chosen preset.
Everything starts selected; on mobile the filters appear above the calendar.
Cities and categories are set per source in `src/data/sources.js`.

## Project structure

```text
src/
  components/           React calendar and event list
  data/events.json      Generated event data
  data/sources.js       Source labels, city and categories for the sidebar
scraper/
  run.py                Collect, filter, sort and write events
  normalize.py          Shared dates, times, venues and stable IDs
  deduplicate.py        Remove matching title/date/time/venue entries
  fetch.py              Respectful HTTP requests and robots checks
  sources/              One scraper per source
  tests/fixtures/       Offline parser tests and saved source samples
.github/workflows/      GitHub Pages build and deployment
vite.config.js          Vite settings, including /event-scraper/ base
```

The Python scraper updates the JSON; React reads it at build time. No backend
or database is needed. Tests live in `scraper/tests/`.

## Event format

`src/data/events.json` contains an array of events:

```json
{
  "id": "example-live-jazz",
  "title": "Live Jazz",
  "date": "2026-10-03",
  "startTime": "20:00",
  "endTime": null,
  "venue": "Jazz Cafe Bebop",
  "url": "https://example.com/event"
}
```

Dates use `YYYY-MM-DD`; times use `HH:MM` in Europe/Amsterdam. `endTime` can be
`null`. An explicit `startTime: null` means the source publishes no start time;
the site shows **Time not listed**, sorts it after timed events and keeps it
through the end of its listed day. A missing start-time field is still an error.
Municipal entries retain optional `location` and `status` fields in the data,
but these are not displayed. `venue` remains the source/filter name.
The URL links to the original event or source page. The scraper creates stable
IDs automatically; the example above is illustrative.

## Run the scraper

Requires Python 3.10+. From the project root, create and activate a virtual environment.

Windows (Command Prompt):

```bat
python -m venv .venv
.venv\Scripts\activate
```

In PowerShell, activate with `.\.venv\Scripts\Activate.ps1`, or use
`.\.venv\Scripts\python.exe` directly if activation is blocked.

macOS/Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
```

Then install dependencies and generate events:

```sh
python -m pip install -r scraper/requirements.txt
python scraper/run.py
```

This overwrites `src/data/events.json` locally with upcoming events. Check the
printed source counts and `git diff -- src/data/events.json`. Failed sources
are skipped; if all sources fail, the existing file is preserved. Running the
scraper does **not** publish the site.

## Event sources

Checked 29 September 2026; Rotterdam sources and Filmhuis Lumen added 27 November 2026.
Wolbodo, PIP and Gemeente Delft added and checked 9 December 2026 on `new_venues`.
“Partial” means some listings are intentionally skipped.

| Source | Parsing method | Coverage | Works? |
| --- | --- | --- | --- |
| [HAL015](https://hal015.nl/tickets/) | HTML event cards | Full tickets listing; accessible again | Yes |
| [Jazz Cafe Bebop](https://shop.jazzcafebebop.nl/) | Dated ticket listings | Published shop events, excluding membership packs | Yes |
| [OPEN Delft](https://www.opendelft.info/agenda) | HTML calendar listings | Published activities; multi-day events appear once at their start | Yes |
| [Delfts Brouwhuis](https://delftsbrouwhuis.nl/events/) | HTML event metadata | Listed events; prose-only recurrences are not expanded | Yes |
| [TU Delft](https://www.tudelft.nl/sg/events) | HTML event cards | Public Studium Generale programme only; not the whole university | Yes |
| [Theater de Veste](https://www.theaterdeveste.nl/programma) | Not implemented: robots request redirects to `/csq/` bot protection | Programme inspection blocked; no bypass attempted | No |
| [OJV De Koornbeurs](https://koornbeurs.nl/agenda/) | HTML agenda + page update date | Public activities; missing years anchored to page update, inconsistent weekdays skipped | Partial |
| [STECK](https://shop.steck.nl/) | Dated ticket listings | Public events at STECK, Kromstraat 25, Delft | Yes |
| [Cultuurlab](https://cultuurlab.nl/) | First-party agenda data loaded by its page script | Entries with explicit start times; doors-only, untimed and cancelled entries skipped | Partial |
| [Filmhuis Lumen](https://filmhuis-lumen.nl/weekoverzicht/) | HTML week overview | Every screening this week; no end times published | Yes |
| [Worm](https://worm.org/agenda/) (Rotterdam) | HTML agenda + one production page per event | Events with an advertised start; doors-only skipped | Yes |
| [Maassilo](https://maassilo.com/dance/agenda/?location%5B%5D=maassilo) (Rotterdam) | HTML agenda + event pages | Next 6 weeks only (robots Crawl-delay 10s); years inferred from agenda order | Partial |
| [Now&Wow](https://maassilo.com/dance/agenda/?location%5B%5D=now-en-wow) (Rotterdam) | Maassilo agenda, Now&Wow location | As Maassilo | Partial |
| [Jazz Cafe Dizzy](https://dizzy.nl/) (Rotterdam) | Homepage event cards | Events shown on the homepage (about a month ahead) | Partial |
| [Mono](https://www.mono.ooo/program) (Rotterdam) | Programme cards + start times from the page's embedded data | Listed programme; no end times published | Yes |
| [Toffler](https://www.toffler.nl/club/) (Rotterdam) | HTML club listing | Upcoming nights; **times are the club's published house hours (23:00–05:00), not per-event times** | Partial |
| [Wolbodo](https://wolpop.nl/agenda/) (Delft) | Upcoming Wolpop agenda plus event JSON-LD | Public Wolpop programme explicitly located at Wolbodo; no members-only activities or undated recurring meals | Partial |
| [PIP](https://pipdenhaag.nl/events/) (Den Haag) | Upcoming HTML cards | Advertised start/end times; year inferred within a bounded window and checked against weekday/order; untimed announcements and archive excluded | Partial |
| [Gemeente Delft](https://www.delft.nl/evenementen-delft) (Delft) | Municipal permit-calendar HTML table | Listed public events, with location and permit status; no times published; date ranges appear on each day | Partial |

### New source coverage

Each new source follows the existing fetch/parse separation in its own module:
`scraper/sources/wolbodo.py`, `pip.py` and `gemeente_delft.py`. All use the shared
robots-aware fetcher and are registered in `scraper/run.py`. Saved live-page
excerpts and offline regression tests are in `scraper/tests/`.

- **Wolbodo:** its homepage links to the Wolpop programme. Event structured data
  supplies the full date and time; cancelled/postponed events and other locations
  are excluded. Date-only end values are not interpreted as midnight.
- **PIP:** only the direct upcoming cards are parsed. The site's archive reuses
  the same card classes, so it is explicitly excluded. December/January rollover
  is supported; an ambiguous weekday or reordered programme fails visibly.
  Unknown end times remain empty. No ticket-shop scraping is required.
- **Gemeente Delft:** this is a citywide event source, not a physical venue or
  council-meeting feed. `Aangevraagd` means a permit has been requested;
  `Verleend` means granted. These statuses are retained only in the data; cancelled,
  withdrawn or refused entries are excluded. The separate activities portal
  (which also includes building works and other notices) is not collected.

Source presets: Wolbodo and PIP are under Music and Arts & Culture; Gemeente
Delft is under Arts & Culture. Den Haag behaves like the other city checkboxes.

No browser automation is needed. Fetching uses a clear User-Agent, robots rules,
timeouts and request spacing. Past starts are excluded, including earlier today.

## Preview, test and publish

With Node.js 22.12+ installed:

```sh
npm ci
npm run dev
```

Open http://localhost:5173/event-scraper/.

```sh
python -m unittest discover -s scraper/tests -v
npm run build
```

Tests use saved fixtures, not live websites. To publish, commit and push changes
to `main` in `samuroo/event-scraper`. The existing GitHub Actions workflow builds
and deploys `dist`. In repository **Settings → Pages**, select **GitHub Actions**.
Wait for the deployment to succeed, then open the live link above.
