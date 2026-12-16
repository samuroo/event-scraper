"""Check live scraper output without publishing or writing events."""

import argparse
from collections import Counter
from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

if __name__ == "__main__":
    import truststore
    truststore.inject_into_ssl()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.stdout.reconfigure(errors="backslashreplace")

from scraper.normalize import AMSTERDAM, event_key, is_upcoming, normalize_event
from scraper.run import OUTPUT, SOURCES

ACTIVE = {module.__name__.split(".")[-1]: module for module in SOURCES}
VENUE_NAMES = {"bebop": "Jazz Cafe Bebop", "tu_delft": "TU Delft / Studium Generale"}
FIELDS = {"id", "title", "venue", "date", "startTime", "endTime", "url"}


def check_event(event):
    if not isinstance(event, dict):
        raise ValueError("expected an event object")
    missing = FIELDS.difference(event)
    if missing:
        raise ValueError("missing " + ", ".join(sorted(missing)))
    for field in ("id", "title", "venue", "date", "url"):
        if not isinstance(event[field], str) or not event[field].strip():
            raise ValueError(f"empty or invalid {field}")
    url = urlsplit(event["url"])
    if (url.scheme not in ("http", "https") or not url.hostname
            or any(c.isspace() for c in event["url"])):
        raise ValueError("expected an absolute HTTP(S) URL without spaces")
    # Compare against the shared normalizer so a fixable but unnormalized
    # date/time cannot silently pass as ready for the website.
    normalized = normalize_event(event, "")
    for field in ("date", "startTime", "endTime"):
        if event[field] != normalized[field]:
            raise ValueError(f"invalid {field} format")


def inspect_events(events, now, previous=None):
    if not isinstance(events, list):
        raise ValueError("scrape_events() must return a list")
    errors, warnings = [], []
    seen, ids = set(), {}
    upcoming = duplicates = untimed = valid = priced = 0
    for index, event in enumerate(events, 1):
        try:
            check_event(event)
            key = event_key(event)
            if ids.setdefault(event["id"], key) != key:
                raise ValueError("same ID used for different events")
            valid += 1
            untimed += event["startTime"] is None
            priced += event.get("price") not in (None, "", {})
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            upcoming += is_upcoming(event, now)
        except (ValueError, TypeError) as error:
            errors.append(f"entry {index}: {error}")

    if not events:
        warnings.append("scraper returned no events")
    elif valid and not upcoming:
        warnings.append("no upcoming events")
    if duplicates:
        warnings.append(f"{duplicates} duplicate entries")
    if untimed:
        warnings.append(f"{untimed} entries with no listed start time")
    if previous is not None and abs(upcoming - previous) >= max(5, previous * 0.5):
        warnings.append(f"upcoming count changed significantly ({previous} to {upcoming})")
    prices = f"{priced}/{valid}" if any(isinstance(e, dict) and "price" in e for e in events) else "not collected"
    summary = (f"{len(events)} extracted | {valid} valid | {upcoming} unique upcoming | "
               f"{duplicates} duplicates | price coverage: {prices}")
    return summary, errors, warnings


def snapshot_counts(now):
    try:
        events = json.loads(OUTPUT.read_text(encoding="utf-8"))
        return Counter(e["venue"] for e in events if is_upcoming(e, now))
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Snapshot comparison unavailable: {error}")
        return {}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("source", nargs="?", type=str.lower, choices=sorted(ACTIVE))
    group.add_argument("--all", action="store_true", help="check all active sources in sequence")
    args = parser.parse_args(argv)
    now = datetime.now(AMSTERDAM)
    counts = snapshot_counts(now)
    results = Counter()
    for name in ACTIVE if args.all else [args.source]:
        source = ACTIVE[name]
        print(f"\n{source.NAME} ({name}) - {source.URL}", flush=True)
        try:
            log = StringIO()
            try:
                with redirect_stdout(log):
                    events = source.scrape_events()
            finally:
                messages = log.getvalue().splitlines()
                for message in messages[:5]:
                    print(f"  {message}")
                if len(messages) > 5:
                    print(f"  ... {len(messages) - 5} more scraper messages")
            previous = counts.get(VENUE_NAMES.get(name, source.NAME))
            summary, errors, warnings = inspect_events(events, now, previous)
            skipped = sum(": skipping " in line for line in messages)
            if skipped:
                warnings.append(f"scraper skipped {skipped} entries before validation")
            print(summary)
            for error in errors[:5]:
                print(f"  ERROR: {error}")
            if len(errors) > 5:
                print(f"  ... {len(errors) - 5} more errors")
            for warning in warnings:
                print(f"  WARNING: {warning}")
            status = "FAIL" if errors else "WARN" if warnings else "PASS"
        except Exception as error:
            print(f"  ERROR: {type(error).__name__}: {error}")
            status = "FAIL"
        print(status)
        results[status] += 1
    print(f"\n{results['PASS']} passed, {results['WARN']} with warnings, {results['FAIL']} failed")
    return 1 if results["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
