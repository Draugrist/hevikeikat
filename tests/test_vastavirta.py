from datetime import date, time
from pathlib import Path
import unittest

import httpx

from hevikeikat.collectors.vastavirta import SOURCE_URL, VastavirtaCollector, parse_events


FIXTURE_PATH = Path(__file__).parent / "fixtures" / "vastavirta.html"


class VastavirtaCollectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = FIXTURE_PATH.read_text(encoding="utf-8")

    def test_parses_upcoming_events_and_discards_event_labels(self) -> None:
        events = parse_events(self.html, today=date(2026, 11, 28))

        self.assertEqual(len(events), 20)
        self.assertEqual(events[0].date, date(2026, 11, 28))
        self.assertEqual(events[0].start_time, time(20, 30))
        self.assertEqual(events[0].artists, ("Wyatt E", "Fife the Hierophant", "Radien"))
        self.assertEqual(
            next(event.artists for event in events if event.date == date(2026, 12, 4) and event.start_time == time(18, 30)),
            ("Hulda Huima duo", "Ingrid Yö", "Unta"),
        )
        self.assertEqual(
            next(event.artists for event in events if event.date == date(2026, 12, 5) and event.start_time == time(17, 30)),
            ("Hautaustoimisto", "Loppuromahdus", "’Áháchí"),
        )
        self.assertEqual(
            next(event.title for event in events if event.date == date(2026, 12, 4) and event.start_time == time(18, 30)),
            "TALVIPUUTARHA",
        )
        self.assertEqual(
            next(event.title for event in events if event.date == date(2026, 12, 5) and event.start_time == time(17, 30)),
            "BACK TO PLAN A : A Solidarity show",
        )
        self.assertTrue(all(event.venue == "Vastavirta-Klubi" for event in events))
        self.assertTrue(all(event.url == SOURCE_URL for event in events))
        self.assertNotIn(("Tietovisa",), [event.artists for event in events])
        self.assertNotIn(("Musavisa",), [event.artists for event in events])

    def test_excludes_past_events(self) -> None:
        events = parse_events(self.html, today=date(2026, 12, 12))

        self.assertTrue(all(event.date >= date(2026, 12, 12) for event in events))
        self.assertEqual(events[0].date, date(2026, 12, 12))

    def test_collect_fetches_source_and_parses_response(self) -> None:
        requests: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return httpx.Response(200, text="<html></html>")

        with httpx.Client(transport=httpx.MockTransport(handler)) as client:
            events = VastavirtaCollector().collect(client)

        self.assertEqual(events, [])
        self.assertEqual([request.url for request in requests], [httpx.URL(SOURCE_URL)])


if __name__ == "__main__":
    unittest.main()