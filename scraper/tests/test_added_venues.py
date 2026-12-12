import contextlib
from datetime import date, datetime, timezone
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scraper.normalize import AMSTERDAM, is_upcoming, normalize_event
from scraper.parsing import ParseError
from scraper.run import SOURCES, run
from scraper.sources import gemeente_delft, pip, wolbodo

FIXTURES = Path(__file__).parent / 'fixtures'


def fixture(name):
    return (FIXTURES / (name + '.html')).read_text(encoding='utf-8')


class AddedVenueTests(unittest.TestCase):
    def test_wolbodo_upcoming_only_and_json_ld(self):
        urls = wolbodo.parse_agenda(fixture('wolbodo_agenda'))
        self.assertEqual(urls, ['https://wolpop.nl/event/folkpunk-december-2026/'])
        pages = {wolbodo.URL: fixture('wolbodo_agenda'), urls[0]: fixture('wolbodo_event')}
        with patch.object(wolbodo, 'fetch_page', side_effect=pages.__getitem__):
            events = wolbodo.scrape_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['title'], 'Folkpunk')
        self.assertEqual(events[0]['venue'], 'Wolbodo')
        self.assertEqual(events[0]['date'], '2026-12-12')
        self.assertEqual(events[0]['startTime'], '20:00')
        self.assertIsNone(events[0]['endTime'])  # A date-only end is not midnight.

    def test_wolbodo_cancelled_other_location_missing_time_and_timezone(self):
        html = fixture('wolbodo_event')
        self.assertIsNone(wolbodo.parse_event(html.replace('EventScheduled', 'EventCancelled'), 'url'))
        self.assertIsNone(wolbodo.parse_event(html.replace('Wolbodo', 'Other venue'), 'url'))
        with self.assertRaisesRegex(ParseError, 'explicit date and time'):
            wolbodo.parse_event(html.replace('2026-12-12T20:00:00+01:00', '2026-12-12'), 'url')
        raw = wolbodo.parse_event(html.replace('2026-12-12T20:00:00+01:00', '2026-12-12T23:30:00Z'), 'url')
        self.assertEqual((raw['date'], raw['startTime']), ('2026-12-13', '00:30'))

    def test_wolbodo_empty_agenda_and_failed_detail(self):
        self.assertEqual(wolbodo.parse_agenda('<div class="events-upcoming"><div class="event-container"></div></div>'), [])
        with patch.object(wolbodo, 'fetch_page', side_effect=[fixture('wolbodo_agenda'), RuntimeError('timeout')]), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ParseError):
                wolbodo.scrape_events()

    def test_pip_archive_excluded_rollover_and_missing_times(self):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            events = pip.parse_page(fixture('pip'), date(2026, 12, 9))
        self.assertEqual(len(events), 6)
        self.assertEqual(events[0]['title'], 'PIP x TRESOR')
        self.assertEqual(events[0]['url'], 'https://ra.co/events/2402479')
        self.assertEqual((events[0]['startTime'], events[0]['endTime']), ('23:59', '06:00'))
        self.assertEqual(events[-1]['date'], '2027-01-01')
        self.assertEqual(events[-1]['startTime'], '06:00')
        self.assertIsNone(events[-1]['endTime'])
        self.assertIn('skipping entry', log.getvalue())  # Season announcements have no time.
        self.assertFalse(any(e['title'] == 'PARISH' for e in events))

    def test_pip_stale_weekday_invalid_date_order_and_empty(self):
        with self.assertRaisesRegex(ParseError, 'weekday'):
            pip.event_date('ma - 12 - dec', date(2026, 12, 9))
        self.assertEqual(pip.event_date('do - 31 - dec', date(2027, 1, 2)), date(2026, 12, 31))
        with self.assertRaisesRegex(ParseError, 'order'):
            pip.parse_page(fixture('pip').replace('za - 12 - dec', 'za - 19 - dec'), date(2026, 12, 9))
        self.assertEqual(pip.parse_page('<div class="eventWrapper--upcoming"></div>'), [])

    def test_municipality_null_times_locations_pending_permits_and_range(self):
        events = gemeente_delft.parse_page(fixture('gemeente_delft'))
        self.assertEqual(len(events), 12)
        self.assertTrue(all(e['startTime'] is None and e['endTime'] is None for e in events))
        self.assertEqual(events[0]['location'], 'Markt')
        self.assertEqual(events[0]['status'], 'Verleend')
        self.assertEqual([e['date'] for e in events if e['title'] == 'Frozen Foreest'],
                         ['2026-12-21', '2026-12-22', '2026-12-23'])
        self.assertEqual(next(e for e in events if e['title'] == 'Rotary Santa Run')['status'], 'Aangevraagd')
        cancelled = gemeente_delft.parse_page(fixture('gemeente_delft').replace('Aangevraagd', 'Geannuleerd'))
        self.assertFalse(any(e['title'] == 'Frozen Foreest' for e in cancelled))

    def test_municipality_ranges_and_explicit_year_required(self):
        self.assertEqual(gemeente_delft.event_dates('31 december t/m 2 januari', 2026),
                         ['2026-12-31', '2027-01-01', '2027-01-02'])
        with self.assertRaises(ValueError):
            gemeente_delft.event_dates('23 t/m 21 december', 2026)
        with self.assertRaisesRegex(ParseError, 'explicit year'):
            gemeente_delft.parse_page(fixture('gemeente_delft').replace('Datum 2026', 'Datum'))

    def test_missing_markup_is_failure_not_empty_success(self):
        for parser in [wolbodo.parse_agenda, pip.parse_page, gemeente_delft.parse_page]:
            with self.subTest(parser=parser), self.assertRaises(ParseError):
                parser('<html>Site changed</html>')

    def test_untimed_filter_normalization_and_mixed_sort(self):
        untimed = gemeente_delft.parse_page(fixture('gemeente_delft'))[0]
        self.assertTrue(is_upcoming(untimed, datetime(2026, 12, 6, 22, 59, tzinfo=timezone.utc)))
        self.assertFalse(is_upcoming(untimed, datetime(2026, 12, 6, 23, 0, tzinfo=timezone.utc)))
        raw = dict(untimed)
        del raw['startTime']
        with self.assertRaises(ValueError):
            normalize_event(raw, gemeente_delft.URL)
        timed = normalize_event({**untimed, 'startTime': '23:30'}, gemeente_delft.URL)
        source = SimpleNamespace(NAME='mixed', scrape_events=lambda: [untimed, timed])
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            path = Path(folder) / 'events.json'
            self.assertEqual(run([source], path, datetime(2026, 12, 6, 12, tzinfo=AMSTERDAM)), 0)
            self.assertEqual([e['startTime'] for e in json.loads(path.read_text())], ['23:30', None])

    def test_sources_registered_and_fetch_separate(self):
        for source in [wolbodo, pip, gemeente_delft]:
            self.assertIn(source, SOURCES)
        with patch.object(gemeente_delft, 'fetch_page', return_value=fixture('gemeente_delft')) as fetch:
            self.assertEqual(len(gemeente_delft.scrape_events()), 12)
            fetch.assert_called_once_with(gemeente_delft.URL)


if __name__ == '__main__':
    unittest.main()
