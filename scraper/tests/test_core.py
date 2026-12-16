"""Offline checks for shared scraper behavior using synthetic events and mocked HTTP."""

import contextlib
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import requests

from scraper.deduplicate import deduplicate
from scraper.fetch import FetchError, PageFetcher
from scraper.normalize import AMSTERDAM, is_upcoming, normalize_event, parse_date, time_range
from scraper.parsing import ParseError, parse_cards
from scraper.run import run, write_events
from scraper import validate


def sample_event(**updates):
    raw = {'title': ' Live\n Jazz ', 'date': '3 oktober 2026', 'startTime': '9.05 uur',
           'venue': 'Example Hall', 'url': '/event'}
    return normalize_event({**raw, **updates}, 'https://example.com/')


class NormalizationTests(unittest.TestCase):
    def test_dates_and_explicit_years(self):
        for text in ('zaterdag 3 oktober 2026', '3 okt. 2026', '03-10-2026', '2026-10-03'):
            self.assertEqual(parse_date(text), '2026-10-03')
        self.assertEqual(parse_date('1 jan', year=2027), '2027-01-01')
        for text in ('Sat 3 October 2026', '03 October 2026', 'Saturday 3 Oct 2026'):
            self.assertEqual(parse_date(text), '2026-10-03')
        self.assertEqual(parse_date('2026-09-30T23:30:00Z'), '2026-10-01')
        for text in ('3 oktober', '31 februari 2026', '2026-13-01'):
            with self.assertRaises(ValueError):
                parse_date(text)

    def test_times(self):
        self.assertEqual(time_range('van 9.05 tot 10:30'), ('09:05', '10:30'))
        self.assertEqual(time_range('20:00 – 00:30'), ('20:00', '00:30'))
        for text in ('tijd onbekend', '25:00', '20:80'):
            with self.assertRaises(ValueError):
                time_range(text)

    def test_optional_fields_whitespace_urls_and_stable_ids(self):
        event = sample_event()
        self.assertEqual(event['title'], 'Live Jazz')
        self.assertEqual(event['venue'], 'Example Hall')
        self.assertEqual(event['startTime'], '09:05')
        self.assertIsNone(event['endTime'])
        self.assertEqual(event['url'], 'https://example.com/event')
        self.assertEqual(event['id'], sample_event(title='LIVE  JAZZ', venue='example hall', url='/new')['id'])
        with self.assertRaises(ValueError):
            sample_event(url='javascript:alert(1)')

    def test_deduplication_keeps_first_and_different_occurrences(self):
        first = sample_event()
        different_time = sample_event(startTime='10:00')
        unique, count = deduplicate([first, sample_event(title='live jazz', url='/other'), different_time])
        self.assertEqual(unique, [first, different_time])
        self.assertEqual(count, 1)

    def test_filter_uses_amsterdam_including_today_and_dst(self):
        now = datetime(2026, 10, 3, 7, 0, tzinfo=timezone.utc)  # 09:00 Amsterdam
        self.assertTrue(is_upcoming(sample_event(), now))
        self.assertFalse(is_upcoming(sample_event(startTime='08:59'), now))
        self.assertFalse(is_upcoming(sample_event(date='2026-10-02'), now))
        winter = datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc)  # 09:00 Amsterdam
        self.assertTrue(is_upcoming(sample_event(date='2026-12-01'), winter))

    def test_untimed_event_expires_at_amsterdam_midnight(self):
        event = sample_event(date='2026-12-06', startTime=None)
        self.assertTrue(is_upcoming(event, datetime(2026, 12, 6, 22, 59, tzinfo=timezone.utc)))
        self.assertFalse(is_upcoming(event, datetime(2026, 12, 6, 23, tzinfo=timezone.utc)))
        del event['startTime']
        with self.assertRaises(ValueError):
            normalize_event(event, 'https://example.com/')

    def test_invalid_entries_are_skipped_but_total_failure_is_reported(self):
        valid = sample_event()
        invalid = {**valid, 'date': '31 februari 2026'}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(parse_cards([invalid, valid], dict, source='test',
                                         base_url='https://example.com/'), [valid])
            for cards in ([], [invalid]):
                with self.subTest(cards=cards), self.assertRaises(ParseError):
                    parse_cards(cards, dict, source='test', base_url='https://example.com/')


class RunnerTests(unittest.TestCase):
    def test_failure_isolation_dedup_sort_filter_and_json(self):
        events = [sample_event(), sample_event(startTime='10:00'), sample_event(startTime=None)]
        past = sample_event(date='2020-01-01')
        sources = [SimpleNamespace(NAME='broken', scrape_events=Mock(side_effect=requests.Timeout('timeout'))),
                   SimpleNamespace(NAME='working', scrape_events=lambda: [events[2], events[1], past, events[0], events[0]])]
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as log:
            path = Path(folder) / 'events.json'
            self.assertEqual(run(sources, path, datetime(2026, 9, 27, tzinfo=AMSTERDAM)), 0)
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')), events)
        self.assertIn('Partial result', log.getvalue())
        self.assertIn('Duplicates removed: 1', log.getvalue())

    def test_all_failed_preserves_file(self):
        source = SimpleNamespace(NAME='broken', scrape_events=Mock(side_effect=ParseError('changed')))
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            path = Path(folder) / 'events.json'
            path.write_text('["keep"]', encoding='utf-8')
            self.assertEqual(run([source], path), 1)
            self.assertEqual(path.read_text(), '["keep"]')

    def test_successful_empty_run_writes_empty_array(self):
        source = SimpleNamespace(NAME='empty', scrape_events=lambda: [])
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            path = Path(folder) / 'events.json'
            self.assertEqual(run([source], path), 0)
            self.assertEqual(json.loads(path.read_text()), [])

    def test_failed_replace_preserves_file_and_cleans_temporary(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'events.json'
            path.write_text('[]', encoding='utf-8')
            with patch('scraper.run.os.replace', side_effect=OSError('disk failure')):
                with self.assertRaises(OSError):
                    write_events([{}], path)
            self.assertEqual(path.read_text(), '[]')
            self.assertEqual(len(list(Path(folder).iterdir())), 1)


class ValidationTests(unittest.TestCase):
    def test_bad_rows_do_not_hide_valid_events_or_duplicates(self):
        event = {**sample_event(), 'price': 0}
        rows = [event, event, sample_event(startTime=None),
                {**event, 'date': '2026-02-31'}, {**event, 'url': '/relative'},
                {**event, 'startTime': '9:5'}, {**event, 'title': 'Other'}, {}]
        now = datetime(2026, 10, 3, 8, tzinfo=AMSTERDAM)
        summary, errors, warnings = validate.inspect_events(rows, now, previous=20)
        self.assertIn('2 unique upcoming', summary)
        self.assertIn('price coverage: 2/3', summary)
        self.assertEqual(len(errors), 5)
        self.assertIn('1 duplicate entries', warnings)
        self.assertTrue(any('20 to 2' in message for message in warnings))

    def test_all_continues_after_failure_and_preserves_snapshot(self):
        def partial():
            print('Example: skipping entry 2: missing title')
            return [sample_event(date='2099-01-01')]

        sources = {
            'broken': SimpleNamespace(NAME='Broken', URL='https://example.com/',
                                      scrape_events=Mock(side_effect=FetchError('offline'))),
            'empty': SimpleNamespace(NAME='Empty', URL='https://example.com/', scrape_events=list),
            'partial': SimpleNamespace(NAME='Example', URL='https://example.com/', scrape_events=partial),
        }
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as log:
            path = Path(folder) / 'events.json'
            path.write_bytes(b'[]')
            with patch.object(validate, 'ACTIVE', sources), patch.object(validate, 'OUTPUT', path):
                self.assertEqual(validate.main(['--all']), 1)
                self.assertIn('2 with warnings, 1 failed', log.getvalue())
                self.assertEqual(validate.main(['partial']), 0)
            self.assertEqual(path.read_bytes(), b'[]')


class FetchTests(unittest.TestCase):
    def response(self, text, status=200):
        response = requests.Response()
        response.status_code = status
        response._content = text.encode('utf-8')
        response.url = 'https://example.com/'
        return response

    def test_robots_and_caching(self):
        fetcher = PageFetcher()
        self.assertEqual(fetcher.session.headers['Connection'], 'close')
        with patch.object(fetcher.session, 'get', side_effect=[
            self.response('User-agent: *\nCrawl-delay: 15\nDisallow: /private'),
            self.response('<html>café</html>'),
        ]) as get, patch('scraper.fetch.time.sleep') as sleep:
            self.assertEqual(fetcher.fetch_page('https://example.com/'), '<html>café</html>')
            fetcher.fetch_page('https://example.com/')
            self.assertEqual(get.call_count, 2)
            self.assertGreater(sleep.call_args[0][0], 14)
            with self.assertRaises(FetchError):
                fetcher.fetch_page('https://example.com/private')
            self.assertEqual(get.call_count, 2)

    def test_429_is_not_retried(self):
        fetcher = PageFetcher()
        with patch.object(fetcher.session, 'get', return_value=self.response('unavailable', 429)) as get:
            with self.assertRaises(requests.HTTPError):
                fetcher.fetch_page('https://example.com/')
            self.assertEqual(get.call_count, 1)

    def test_bot_challenge_is_not_parsed(self):
        fetcher = PageFetcher()
        with patch.object(fetcher, '_check_robots'), patch.object(fetcher, '_request', return_value=
                self.response('<html>Please wait while your request is being verified</html>')):
            with self.assertRaises(FetchError):
                fetcher.fetch_page('https://example.com/')

    def test_redirect_checks_destination_robots(self):
        fetcher = PageFetcher()
        redirect = self.response('', 302)
        redirect.headers['Location'] = 'https://other.example/private'
        with patch.object(fetcher, '_request', side_effect=[
            self.response('User-agent: *\nDisallow:'), redirect,
            self.response('User-agent: *\nDisallow: /private'),
        ]) as request:
            with self.assertRaises(FetchError):
                fetcher.fetch_page('https://example.com/')
        self.assertEqual(request.call_count, 3)


if __name__ == '__main__':
    unittest.main()
