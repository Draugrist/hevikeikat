import json
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

from hevikeikat.collectors.base import Event
from hevikeikat.collectors.static import StaticCollector


class StaticCollectorTests(unittest.TestCase):
    def test_loads_all_event_fields_from_json(self) -> None:
        values = [
            {
                "date": "2027-05-12",
                "venue": "Static Venue",
                "url": "https://example.test/event",
                "artists": ["First Band", "Second Band"],
                "start_time": "20:30",
                "title": "A Special Night",
            }
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "static.json"
            path.write_text(json.dumps(values), encoding="utf-8")

            events = StaticCollector(path).collect(client=None)

        self.assertEqual(
            events,
            [
                Event(
                    date=date(2027, 5, 12),
                    venue="Static Venue",
                    url="https://example.test/event",
                    artists=("First Band", "Second Band"),
                    start_time=time(20, 30),
                    title="A Special Night",
                )
            ],
        )

    def test_optional_fields_default_to_none(self) -> None:
        values = [
            {
                "date": "2027-05-12",
                "venue": "Static Venue",
                "url": "https://example.test/event",
                "artists": ["First Band"],
            }
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "static.json"
            path.write_text(json.dumps(values), encoding="utf-8")

            events = StaticCollector(path).collect(client=None)

        self.assertIsNone(events[0].start_time)
        self.assertIsNone(events[0].title)


if __name__ == "__main__":
    unittest.main()