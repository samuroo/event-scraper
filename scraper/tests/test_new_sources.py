import contextlib
from datetime import date, datetime
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from scraper.normalize import AMSTERDAM, is_upcoming
from scraper.parsing import ParseError
from scraper.run import run
from scraper.sources import cultuurlab, hal015, koornbeurs, steck, theater_de_veste, tu_delft
from scraper.sources import filmhuis_lumen, jazzcafe_dizzy, maassilo, mono, now_wow, toffler, worm

FIXTURES = Path(__file__).parent / 'fixtures'


def fixture(name):
    return (FIXTURES / name).read_text(encoding='utf-8')


class NewSourceTests(unittest.TestCase):
    def assert_fields(self, event, **expected):
        for field, value in expected.items():
            self.assertEqual(event[field], value, field)

    def test_tu_delft_public_programme(self):
        events = tu_delft.parse_page(fixture('tu_delft.html'))
        self.assertEqual(len(events), 2)
        self.assert_fields(events[0], title='Twilight Safari', date='2026-10-01',
                           startTime='18:30', endTime='20:30', venue='TU Delft / Studium Generale',
                           url='https://www.tudelft.nl/evenementen/2026/sg/10-oct/twilight-safari')
        self.assertEqual(events[1]['date'], '2026-10-06')

    def test_steck_dated_occurrences(self):
        events = steck.parse_page(fixture('steck.html'))
        self.assertEqual(len(events), 2)
        self.assert_fields(events[0], title='VROEG PIEKEN | 30 oktober', date='2026-10-30',
                           startTime='20:00', endTime='00:00', venue='STECK',
                           url='https://shop.steck.nl/home/vroeg-pieken-3/date/208/2026-10-30')
        self.assertIn("Let's Mingle", events[1]['title'])

    def test_koornbeurs_agenda_and_inconsistent_weekday(self):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            events = koornbeurs.parse_page(fixture('koornbeurs.html'))
        self.assertEqual(len(events), 2)
        self.assert_fields(events[0], title='Board Game Basement', date='2026-10-05',
                           startTime='20:00', endTime='00:00', venue='OJV De Koornbeurs',
                           url='https://koornbeurs.nl/agenda/')
        self.assertEqual(events[1]['date'], '2026-10-09')
        self.assertIn('inconsistent weekday', log.getvalue())

    def test_koornbeurs_year_rollover_uses_page_date_not_today(self):
        stamp = koornbeurs.DATE.fullmatch('Friday the 1st of January')
        self.assertEqual(koornbeurs.event_date(stamp, date(2026, 12, 20)), '2027-01-01')
        with self.assertRaises(ParseError):
            koornbeurs.event_date(stamp, date(2025, 12, 20))

    def test_cultuurlab_start_not_doors(self):
        with contextlib.redirect_stdout(io.StringIO()) as log:
            events = cultuurlab.parse_page(fixture('cultuurlab.json'))
        self.assertEqual(len(events), 3)  # Doors-only entry is not assigned a made-up start.
        self.assert_fields(events[0], title='Roel C. Verburg - Try out', date='2026-10-08',
                           startTime='20:30', endTime=None, venue='Cultuurlab',
                           url='https://www.ticketkantoor.nl/shop/IQaNrvofDQ')
        self.assert_fields(events[2], title='Latin in the City', date='2026-10-16',
                           startTime='20:00', endTime='00:00')
        self.assertIn('doors alone', log.getvalue())

    def test_cultuurlab_cancellations_and_empty_agenda(self):
        data = json.loads(fixture('cultuurlab.json'))
        data['rows'] = [dict(data['rows'][0], cancelled=1)]
        self.assertEqual(cultuurlab.parse_page(json.dumps(data)), [])
        self.assertEqual(cultuurlab.parse_page('{"rows": []}'), [])
        with self.assertRaises(ParseError):
            cultuurlab.parse_page('{"error": "unavailable"}')

    def test_worm_agenda_then_production_times(self):
        urls = worm.parse_agenda(fixture('worm_agenda.html'))
        self.assertEqual(urls[0], 'https://worm.org/production/circuitbending-the-trigger-edition/')
        self.assertEqual(len(urls), 2)
        pages = {URL: fixture('worm_production.html') for URL in urls}
        pages[worm.URL] = fixture('worm_agenda.html')
        with patch.object(worm, 'fetch_page', side_effect=pages.__getitem__):
            events = worm.scrape_events()
        self.assertEqual(len(events), 2)
        self.assert_fields(events[0], title='Sounds of Earth (Horse): A Live Radio Performance',
                           date='2026-12-01', startTime='19:00', endTime='21:00', venue='Worm',
                           url=urls[0])

    def test_worm_doors_only_and_failed_detail_are_skipped(self):
        doors_only = fixture('worm_production.html').replace('agenda-single-meta__start', 'agenda-single-meta__other')
        with self.assertRaisesRegex(ParseError, 'doors alone'):
            worm.parse_production(doors_only, 'https://worm.org/production/x/')
        urls = worm.parse_agenda(fixture('worm_agenda.html'))

        def fetch(url):
            if url == worm.URL:
                return fixture('worm_agenda.html')
            if url == urls[1]:
                raise RuntimeError('timed out')
            return fixture('worm_production.html')

        with contextlib.redirect_stdout(io.StringIO()) as log, patch.object(worm, 'fetch_page', side_effect=fetch):
            self.assertEqual(len(worm.scrape_events()), 1)
        self.assertIn('Could not fetch', log.getvalue())

    def test_maassilo_years_follow_agenda_order(self):
        entries = maassilo.parse_agenda(fixture('maassilo_agenda.html'), date(2026, 11, 27))
        self.assertEqual([day.isoformat() for *_, day in entries], ['2026-12-31', '2026-12-31', '2027-01-09'])
        self.assertEqual(entries[2][1], 'Unresolved: Bloodline – Warbound Protocol')
        self.assertEqual(maassilo.card_dates(['30 nov'], date(2026, 12, 3)), [date(2026, 11, 30)])
        with self.assertRaisesRegex(ParseError, 'out of date order'):
            maassilo.card_dates(['9 jan', '31 dec'], date(2026, 11, 27))

    def test_maassilo_and_now_wow_details_and_horizon(self):
        pages = {maassilo.URL: fixture('maassilo_agenda.html'), now_wow.URL: fixture('maassilo_agenda.html')}
        fetch = lambda url: pages.get(url, fixture('maassilo_event.html'))
        today = date(2026, 12, 1)
        events = maassilo.scrape_location(fetch, maassilo.URL, maassilo.NAME, today)
        self.assertEqual(len(events), 3)
        self.assert_fields(events[0], date='2026-12-31', startTime='19:00', endTime='22:00', venue='Maassilo',
                           url='https://maassilo.com/dance/agenda/moon-x-buiten-gewoon-nye/')
        # Beyond HORIZON_DAYS no detail page is requested and the event is omitted.
        events = maassilo.scrape_location(fetch, now_wow.URL, now_wow.NAME, date(2026, 11, 20))
        self.assertEqual([event['date'] for event in events], ['2026-12-31', '2026-12-31'])
        self.assertEqual(events[0]['venue'], 'Now&Wow')
        with self.assertRaisesRegex(ParseError, 'Tijd'):
            maassilo.parse_event('<html></html>', 'u', 't', today, 'Maassilo')

    def test_dizzy_homepage_dates_and_times(self):
        events = jazzcafe_dizzy.parse_page(fixture('jazzcafe_dizzy.html'))
        self.assertEqual(len(events), 2)
        self.assert_fields(events[0], title='Fool the blues', date='2026-11-27', startTime='21:30',
                           endTime=None, venue='Jazz Cafe Dizzy',
                           url='https://dizzy.nl/events/fool-the-blues/')
        self.assertEqual(events[1]['date'], '2026-11-28')

    def test_lumen_week_overview_screenings(self):
        events = filmhuis_lumen.parse_page(fixture('filmhuis_lumen.html'))
        self.assertEqual([(event['date'], event['startTime']) for event in events],
                         [('2026-11-27', '15:35'), ('2026-11-27', '16:00'),
                          ('2026-11-28', '13:45'), ('2026-11-28', '14:00')])
        self.assert_fields(events[0], title='Minotaur', endTime=None, venue='Filmhuis Lumen',
                           url='https://filmhuis-lumen.nl/films/minotaur/')

    def test_mono_start_from_embedded_page_data(self):
        events = mono.parse_page(fixture('mono.html'))
        self.assertEqual(len(events), 2)
        self.assert_fields(events[0], title='Fugazii x Rinse', date='2026-11-27', startTime='22:00',
                           endTime=None, venue='Mono', url='https://www.mono.ooo/program/event-111665606')
        self.assertEqual(events[1]['startTime'], '12:00')
        # A card whose start is missing from the page data is skipped, not guessed.
        with contextlib.redirect_stdout(io.StringIO()) as log:
            events = mono.parse_page(fixture('mono.html').replace('stager-111665606', 'stager-0'))
        self.assertEqual(len(events), 1)
        self.assertIn('no start in the page data', log.getvalue())

    def test_toffler_house_hours_and_weekday_checked_year(self):
        events = toffler.parse_page(fixture('toffler.html'), date(2026, 11, 27))
        self.assert_fields(events[0], title='Afrovision', date='2026-11-27', startTime='23:00',
                           endTime='05:00', venue='Toffler', url='https://www.afrovision.nl/shop')
        self.assertEqual(events[1]['date'], '2026-11-28')
        self.assertEqual(toffler.night('Friday 01.01', date(2026, 12, 20)), '2027-01-01')
        with self.assertRaisesRegex(ParseError, 'weekday'):
            toffler.night('Monday 01.01', date(2026, 12, 20))
        without_hours = fixture('toffler.html').replace('Doors open at 23:00 till 05:00', 'See event page')
        with self.assertRaisesRegex(ParseError, 'not assuming'):
            toffler.parse_page(without_hours, date(2026, 11, 27))

    def test_theater_is_explicitly_unimplemented_not_false_empty_success(self):
        with self.assertRaisesRegex(ParseError, 'bot protection'):
            theater_de_veste.parse_page('<html>challenge</html>')

    def test_new_sources_use_separate_fetch_and_same_schema(self):
        cases = [(hal015, 'hal015.html'), (tu_delft, 'tu_delft.html'),
                 (steck, 'steck.html'), (koornbeurs, 'koornbeurs.html'),
                 (cultuurlab, 'cultuurlab.json'), (jazzcafe_dizzy, 'jazzcafe_dizzy.html'),
                 (filmhuis_lumen, 'filmhuis_lumen.html')]
        for source, filename in cases:
            with self.subTest(source=source.NAME), contextlib.redirect_stdout(io.StringIO()), \
                    patch.object(source, 'fetch_page', return_value=fixture(filename)):
                events = source.scrape_events()
                self.assertTrue(events)
                for event in events:
                    self.assertEqual(set(event), {'id', 'title', 'date', 'startTime', 'endTime', 'venue', 'url'})
                    self.assertFalse(is_upcoming(event, datetime(2030, 1, 1, tzinfo=AMSTERDAM)))

    def test_blocked_source_does_not_stop_new_sources(self):
        good = SimpleNamespace(NAME='STECK', scrape_events=lambda: steck.parse_page(fixture('steck.html')))
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()), \
                patch.object(theater_de_veste, 'fetch_page', return_value='challenge'):
            path = Path(folder) / 'events.json'
            code = run([theater_de_veste, good], path, datetime(2026, 10, 31, tzinfo=AMSTERDAM))
            self.assertEqual(code, 0)
            written = json.loads(path.read_text())
            self.assertEqual(len(written), 1)
            self.assertEqual(written[0]['date'], '2026-11-07')


if __name__ == '__main__':
    unittest.main()
