from datetime import date, time
from pathlib import Path
import unittest

import httpx

from hevikeikat.collectors.kotelo import BarKoteloCollector, parse_events


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "bar_kotelo.html"
SOURCE_URL = "https://barkotelo.fi/Keikat/"


class BarKoteloCollectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = FIXTURE_PATH.read_text(encoding="utf-8")

    def test_parses_upcoming_events_from_saved_page(self) -> None:
        events = parse_events(self.html, today=date(2026, 1, 1))

        self.assertEqual(
            [event.date for event in events],
            [
                date(2026, 11, 27),
                date(2026, 11, 28),
                date(2026, 12, 4),
                date(2026, 12, 5),
                date(2026, 12, 11),
                date(2026, 12, 12),
                date(2026, 12, 18),
                date(2026, 12, 19),
            ],
        )
        self.assertEqual(
            events[0].artists,
            ("What Awaits Us", "Traitors Among Us", "Lust For Lily"),
        )
        self.assertEqual(
            events[1].artists,
            ("Die Oberherren", "Dharma Guns", "Rob Coffinshaker"),
        )
        self.assertEqual(
            events[3].artists,
            ("Kuukivi", "Nam (Nahka-Asiamiehet)", "Kaide Luukkonen & Lupaus"),
        )
        self.assertEqual(
            events[4].artists,
            ("Meteor Vortex", "Malamute", "Green King"),
        )
        self.assertEqual(
            events[5].artists,
            ("King Coyote", "Monsternaut", "Craneium", "Orbiter"),
        )
        self.assertEqual(events[0].start_time, time(22, 0))
        self.assertEqual(events[1].start_time, time(21, 30))
        self.assertTrue(all(event.venue == "Bar Kotelo" for event in events))
        self.assertTrue(all(event.url == SOURCE_URL for event in events))
        self.assertNotIn(date(2025, 2, 1), [event.date for event in events])
        self.assertEqual(events[7].title, "SYDÄNYÖN EVANKELIUMI II")
        self.assertEqual(events[7].artists, ("Horna", "Kratti"))

    def test_collect_fetches_source_and_parses_response(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text="<html></html>")

        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            events = BarKoteloCollector().collect(client)

        self.assertEqual(events, [])
        self.assertEqual([request.url for request in requests], [httpx.URL(SOURCE_URL)])

    def test_keeps_remaining_night_when_first_night_has_passed(self) -> None:
        events = parse_events(self.html, today=date(2026, 12, 12))

        self.assertEqual(
            [event.date for event in events],
            [date(2026, 12, 12), date(2026, 12, 18), date(2026, 12, 19)],
        )
        self.assertEqual(
            events[0].artists,
            ("King Coyote", "Monsternaut", "Craneium", "Orbiter"),
        )


if __name__ == "__main__":
    unittest.main()