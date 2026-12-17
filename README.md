# Event Scraper

[Open the calendar](https://samuroo.github.io/event-scraper/) · [Source list](#event-sources) · [Status rules](#venue-status-rules) · [Add a venue](#adding-a-venue)

Find events from **23 active sources** in Delft, Rotterdam and Den Haag.
Choose cities, apply a preset and expand **Sources** to adjust individual venues.
Presets only affect visible sources. Hidden cities keep their selections.

## How it works

![Public listings feed Python scrapers. The validator checks results separately. The runner writes events.json, which React combines with sources.js to display the calendar.](docs/event-flow.svg)

The website uses the event snapshot available at build time. Running the
validator leaves that file alone. Pushing to `main` publishes the committed
snapshot via GitHub Pages. Deployment does not run the scrapers.

## Getting started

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

Install the scraper dependencies with `python -m pip install -r scraper/requirements.txt`.
For a website preview only, use Node.js 22.12+ and the existing snapshot.

```sh
npm ci
npm run dev
```

Open [the local calendar](http://localhost:5173/event-scraper/) or use the URL Vite prints.

## Run the scraper

```sh
python scraper/run.py
git diff -- src/data/events.json
```

This replaces the local snapshot with sorted, deduplicated upcoming events.
Check source counts and failures before committing. A partial run omits failed
sources. If every source fails, the previous snapshot stays intact.

## Validate live sources

After installing the Python dependencies, use the scraper filename without
`.py`. The validator reads the current snapshot for comparison and never
overwrites it. Use `--help` to see the available names.

```sh
python scraper/validate.py pip
python scraper/validate.py --all
```

`--all` runs registered scrapers sequentially with the usual request delays.
It skips the unimplemented Theater de Veste adapter. A full run can take
several minutes. Results refer to the events each scraper returned.

- **PASS** means the returned records passed the structural checks.
- **WARN** flags skipped entries, duplicates, missing start times, empty results
  or no upcoming events. A change of at least five upcoming events and at least
  50% from the same source in the saved snapshot also triggers a warning.
- **FAIL** means a scraper failed or returned invalid data, such as a missing
  field, impossible date, malformed time, conflicting ID or invalid URL.
  Other sources still run. Any failure sets exit code 1. Warnings alone return 0.

Price coverage counts populated price fields, including zero. Sources without
price fields show `not collected`. The validator checks URL structure only.
Compare sample events with the original listings to verify accuracy and coverage.

## Adding a venue

**Using Codex or Claude Code** — give the assistant a venue name and city,
preferably with the official agenda URL. For example, replace the brackets in this request.

> Add [venue] in [city] using [agenda URL]. Follow docs/adding-a-venue.md.
> Compare five live events or all available if fewer, update the source table,
> and report any gaps before publishing.

[Codex](AGENTS.md) and [Claude Code](CLAUDE.md) share the same
[step-by-step guide](docs/adding-a-venue.md). For a manual addition, follow this sequence.

1. **Investigate.** Find the official public agenda and check access through
   `scraper/fetch.py`. Record a proposal as ⚪ Planned while investigating.
2. **Implement.** Reuse a parser where possible. Add `scraper/sources/<id>.py`
   with `NAME`, `URL` and `scrape_events()`. Import it and add it to
   `SOURCES` in [run.py](scraper/run.py) locally so the validator can find it.
3. **Verify.** Run `python scraper/validate.py <id>`. Compare five listings
   (all if fewer) against the original pages, including dates, times, links,
   venue and any supported prices. Check for omissions. Resolve errors and
   explain warnings. Keep unverified additions out of the committed active list.
4. **Connect.** Add a row in [sources.js](src/data/sources.js) with an exact
   match for the event's `venue`, city and category IDs. Add a new city to
   `cities` when needed. Follow the guide to merge verified data without losing
   other venues. Check the calendar, filters and links in the preview.
5. **Document.** Add one row under the city below. Link the official listing,
   use the module filename without `.py` as the ID and apply the status rules.
   Run the [final checks](#test-and-publish).

## Venue status rules

The table is maintained by contributors. Editing a status here does not
change which scrapers run. The runner and validator share `SOURCES` in
`scraper/run.py`. The website uses `src/data/sources.js`.

| Status | When to use it | What to do |
| --- | --- | --- |
| ⚪ Planned | Proposed or awaiting its first verified listing | Record the intended source and next step. Leave it out of both active lists. |
| 🟢 Working | Live samples match the intended public programme with no known missing listings in scope | Include in both lists. Record scope and verification date. |
| 🟡 Partial | Useful events are verified, but a known limit affects coverage or accuracy | Include in both lists. State exactly what is skipped, estimated or missing. |
| 🔴 Broken | A previously implemented scraper has a confirmed, unresolved failure | Document the failure and attempt date. Keep the last successful date. Repair and recheck, or explicitly disable it. |
| ⚫ Disabled | Collection is intentionally off, including blocked sources | Remove from both active lists. Keep the reason, attempt date and any previous verification date. |

**Last verified** uses `YYYY-MM-DD` for the latest successful comparison with
original listings. Use **—** if none exists. Record failed attempts in the
notes. Only change the rows you checked. After a fix, repeat the comparison
before restoring Working or Partial.

**Example.** PIP returned six valid events and skipped two untimed announcements
on 2026-12-12. Its status stays **Partial**. That validator run alone does
not advance the verification date. A genuinely empty agenda can also produce
a warning, so check the original listings before marking a source Broken.

## Event sources

These are historical checks, not a live health dashboard. Earlier dates come
from recorded source inspections. Categories match the website presets.
**Arts** means Arts & Culture, and **Learning** means Workshops & Learning.
Use the ID with `python scraper/validate.py` for any active row.

### Delft

| Source | ID | Categories | Status | Last verified | Method and limits |
| --- | --- | --- | --- | --- | --- |
| [Jazz Cafe Bebop](https://shop.jazzcafebebop.nl/) | `bebop` | Music | 🟢 Working | 2026-09-27 | Dated shop events. Membership packs excluded. |
| [STECK](https://shop.steck.nl/) | `steck` | Music | 🟢 Working | 2026-09-29 | Dated ticket listings at Kromstraat 25. |
| [OJV De Koornbeurs](https://koornbeurs.nl/agenda/) | `koornbeurs` | Music, Arts | 🟡 Partial | 2026-09-29 | Agenda dates use the page update year. Inconsistent weekdays skipped. |
| [HAL015](https://hal015.nl/tickets/) | `hal015` | Music, Arts | 🟢 Working | 2026-09-29 | All public ticket cards. |
| [Cultuurlab](https://cultuurlab.nl/) | `cultuurlab` | Music, Arts | 🟡 Partial | 2026-09-29 | Agenda feed requires explicit starts. Doors-only and untimed entries skipped. |
| [Filmhuis Lumen](https://filmhuis-lumen.nl/weekoverzicht/) | `filmhuis_lumen` | Arts | 🟢 Working | 2026-11-27 | Weekly screenings. No end times published. |
| [Delfts Brouwhuis](https://delftsbrouwhuis.nl/events/) | `delfts_brouwhuis` | Arts | 🟢 Working | 2026-09-27 | Event metadata. Recurrences mentioned only in prose are not expanded. |
| [TU Delft](https://www.tudelft.nl/sg/events) | `tu_delft` | Learning | 🟢 Working | 2026-09-29 | Public Studium Generale cards only. |
| [OPEN Delft](https://www.opendelft.info/agenda) | `open_delft` | Learning | 🟢 Working | 2026-09-27 | Activity calendar. Multi-day listings appear on their first day. |
| [Wolbodo](https://wolpop.nl/agenda/) (Delft) | `wolbodo` | Music, Arts | 🟡 Partial | 2026-12-09 | Wolpop agenda and event JSON-LD. Only public events at Wolbodo. |
| [Gemeente Delft](https://www.delft.nl/evenementen-delft) (Delft) | `gemeente_delft` | Arts | 🟡 Partial | 2026-12-09 | Permit table, including pending applications. Each day of a range appears without a time. |
| [De Kurk](https://www.dekurk.nl/agenda) | `de_kurk` | Music, Arts | 🟡 Partial | 2026-12-17 | Dated agenda cards and explicit detail-page start/end times; both wine tastings compared. Undated Nachtwacht and monthly dinner recurrences not expanded; ticket shop empty. |
| [TU Delft Hortus Botanicus](https://www.tudelft.nl/hortus-botanicus/agenda) | `hortus_delft` | Arts, Learning | 🟡 Partial | 2026-12-17 | Both agenda pages and Event metadata. Plant-exchange start corrected from prose; Plants & Art Fair expanded using explicit daily hours. Pasar Botanica omitted pending a daily timetable. |
| [Oude Kerk](https://www.oudeennieuwekerkdelft.nl/actuele-evenementen/) | `oude_kerk` | Arts, Music | ⚪ Planned | — | Inactive parser for the shared official API, strictly filtered to Oude Kerk. Attempt 2026-12-17: no upcoming one-off occurrences; concert page explicitly empty for Oude Kerk. Golgotha exhibition lacks daily visiting hours; feed ends 16 January but prose says 17 January. Nieuwe Kerk entries excluded. |
| ['t Postkantoor](https://postkantoordelft.nl/) | `postkantoor` | — | ⚫ Disabled | — | No reliable dated public programme on 2026-12-17. Anniversary link `/10-jaar` returns 404; Postkamer/Balie are private-hire pages. Linked Facebook and Instagram disallow fetching. No parser or filter activated. |
| [Theater de Veste](https://www.theaterdeveste.nl/programma) | `theater_de_veste` | — | ⚫ Disabled | — | Access challenge on 2026-09-29. No parser. Excluded from collection and filters. |

### Rotterdam

| Source | ID | Categories | Status | Last verified | Method and limits |
| --- | --- | --- | --- | --- | --- |
| [Worm](https://worm.org/agenda/) (Rotterdam) | `worm` | Music, Arts | 🟡 Partial | 2026-11-27 | Agenda and production pages. Doors-only listings skipped. |
| [Maassilo](https://maassilo.com/dance/agenda/?location%5B%5D=maassilo) (Rotterdam) | `maassilo` | Music | 🟡 Partial | 2026-11-27 | Dance agenda and details for six weeks. Year inferred from agenda order. |
| [Now&Wow](https://maassilo.com/dance/agenda/?location%5B%5D=now-en-wow) (Rotterdam) | `now_wow` | Music | 🟡 Partial | 2026-11-27 | Maassilo location filter, same six-week window. |
| [Jazz Cafe Dizzy](https://dizzy.nl/) (Rotterdam) | `jazzcafe_dizzy` | Music | 🟡 Partial | 2026-11-27 | Homepage cards only, roughly one month ahead. |
| [Mono](https://www.mono.ooo/program) (Rotterdam) | `mono` | Music, Arts | 🟢 Working | 2026-11-27 | Programme and embedded start times. No end times published. |
| [Toffler](https://www.toffler.nl/club/) (Rotterdam) | `toffler` | Music | 🟡 Partial | 2026-11-27 | Club agenda. **23:00–05:00 is the house schedule**, not individual event times. |

### Den Haag

| Source | ID | Categories | Status | Last verified | Method and limits |
| --- | --- | --- | --- | --- | --- |
| [PIP](https://pipdenhaag.nl/events/) (Den Haag) | `pip` | Music, Arts | 🟡 Partial | 2026-12-09 | Upcoming cards. Checks weekday and year rollover. Untimed announcements skipped. |
| [PAARD](https://www.paard.nl/event/) (Den Haag) | `paard` | Music, Arts | 🟡 Partial | 2026-12-17 | On-site halls and café; actual starts from detail pages, not incorrect listing metadata. Repeated dated ticket buttons become separate occurrences. External venues, unspecified festival locations and broken details omitted; end times left unknown unless explicitly labelled. |
| [Flora Filmtheater & Café Restaurant](https://florafilmtheater.nl/agenda) (Den Haag) | `flora` | Arts | 🟡 Partial | 2026-12-17 | Full film agenda and ScreeningEvent metadata, checked against visible times; sold-out shows retained. Three metadata-only screenings excluded. Restaurant and Flora *AiR checked: no dated public events; future prose-only announcements need review. No inferred end times. |
| [Korzo](https://korzo.nl/nl/programma/voorstellingen/) (Den Haag) | `korzo` | Arts, Music, Learning | 🟡 Partial | 2026-12-17 | Paginated official programme feed; displayed occurrence dates/times, not production ranges. Own rooms only; cancellations and external locations excluded. 114 occurrences; six compared, including an untimed installation. Three grouped Songs for a Passerby booking-slot listings omitted. Prices not collected; zero minimum prices do not establish free admission. |

### Source notes

- **Gemeente Delft** covers the public permit calendar. `Aangevraagd` means
  requested and `Verleend` means granted. Withdrawn, refused and cancelled
  listings are excluded. The separate activities portal is outside this feed.
- **Wolbodo** excludes cancelled, postponed and off-site events. A date-only
  end is left untimed.
- **Maassilo and Now&Wow** share a parser and honour a ten-second crawl delay.

## Project structure

```text
src/
  components/           React calendar and event list
  data/events.json      Generated event data
  data/sources.js       Source labels, city and categories for the sidebar
scraper/
  run.py                Collect, filter, sort and write events
  validate.py           Check live scraper results without writing events
  normalize.py          Shared dates, times, venues and stable IDs
  deduplicate.py        Remove matching title/date/time/venue entries
  fetch.py              Respectful HTTP requests and robots checks
  sources/              One scraper per source
  tests/test_core.py    Offline checks for shared scraper behavior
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

## Test and publish

```sh
python -m unittest discover -s scraper/tests -v
npm run build
```

The core suite uses synthetic events, simulated HTTP responses and temporary
files. It checks dates, times, event validation, duplicate removal, fetching
and output handling. It runs offline and leaves `src/data/events.json` untouched.
Verify individual scrapers separately against their live listings.

To publish, commit and push changes to `main` in `samuroo/event-scraper`. The existing GitHub Actions workflow builds
and deploys `dist`. In repository **Settings → Pages**, select **GitHub Actions**.
Wait for the deployment to succeed, then open the live link above.
