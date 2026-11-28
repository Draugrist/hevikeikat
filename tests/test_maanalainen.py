from datetime import date, time
from pathlib import Path
import unittest

import httpx

from hevikeikat.collectors.maanalainen import MaanalainenCollector, SOURCE_URL, parse_events


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "maanalainen.html"


class MaanalainenCollectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = FIXTURE_PATH.read_text(encoding="utf-8")

    def test_parses_upcoming_events_and_venue_start_times(self) -> None:
        events = parse_events(self.html, today=date(2026, 11, 1))

        self.assertEqual(
            [event.date for event in events],
            [
                date(2026, 11, 6),
                date(2026, 11, 7),
                date(2026, 11, 12),
                date(2026, 11, 13),
                date(2026, 11, 14),
                date(2026, 11, 19),
                date(2026, 11, 20),
                date(2026, 11, 22),
                date(2026, 11, 26),
                date(2026, 11, 27),
                date(2026, 11, 28),
            ],
        )
        self.assertEqual(
            events[0].artists,
            ("Cause a Riot", "Remissions", "The Regulator"),
        )
        self.assertEqual(events[2].artists, ("Maanalaisen JAMIT",))
        self.assertEqual(events[3].artists, ("Pepita Vanni", "Rääkkäys", "Sairaus", "Sanni Mäntyranta"))
        self.assertEqual(events[0].start_time, time(21, 30))
        self.assertEqual(events[3].start_time, time(21, 0))
        self.assertEqual(events[5].start_time, time(19, 30))
        self.assertEqual(events[7].start_time, time(21, 30))
        self.assertTrue(all(event.venue == "Kulttuurikeskus Maanalainen" for event in events))
        self.assertTrue(all(event.url == SOURCE_URL for event in events))

    def test_excludes_past_events(self) -> None:
        events = parse_events(self.html, today=date(2026, 11, 20))

        self.assertEqual(
            [event.date for event in events],
            [date(2026, 11, 20), date(2026, 11, 22), date(2026, 11, 26), date(2026, 11, 27), date(2026, 11, 28)],
        )

    def test_collect_fetches_source_and_parses_response(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text="<html></html>")

        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            events = MaanalainenCollector().collect(client)

        self.assertEqual(events, [])
        self.assertEqual([request.url for request in requests], [httpx.URL(SOURCE_URL)])


if __name__ == "__main__":
    unittest.main()