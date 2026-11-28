import io
import unittest
from datetime import date, time

from hevikeikat.collectors.base import Event
from hevikeikat.display import display_events, render_events
from hevikeikat.runner import collect_events
from hevikeikat.main import parse_args


class DisplayTests(unittest.TestCase):
    def test_empty_events_have_clear_message(self) -> None:
        self.assertEqual(render_events([]), "No upcoming gigs found.")

    def test_event_fields_are_rendered(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One", "Band Two"),
            start_time=time(20, 30),
        )

        rendered = render_events([event])

        self.assertIn("Wed 12.05.2027", rendered)
        self.assertIn("20:30", rendered)
        self.assertIn("Bar Kotelo", rendered)
        self.assertIn("Band One, Band Two", rendered)
        self.assertIn("https://example.test/event", rendered)

    def test_artist_genres_are_rendered_when_available(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One", "Band Two"),
        )

        rendered = render_events([event], {"Band One": ("Rock", "Punk")})

        self.assertIn("Band One (Rock, Punk), Band Two", rendered)

    def test_artist_genres_omit_broad_tags_covered_by_specific_tags(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One",),
        )

        rendered = render_events(
            [event],
            {"Band One": ("Metal", "Black Metal", "Rock", "Party Rock", "Art")},
        )

        self.assertIn("Band One (Black Metal, Party Rock, Art)", rendered)

    def test_artist_genres_apply_code_defined_suppression_rules(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One",),
        )

        rendered = render_events([event], {"Band One": ("Metal", "METALCORE")})

        self.assertIn("Band One (METALCORE)", rendered)

    def test_artist_genres_deduplicate_punctuation_variants(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One",),
        )

        rendered = render_events(
            [event],
            {"Band One": ("death-doom metal", "death doom metal")},
        )

        self.assertIn("Band One (death-doom metal)", rendered)
        self.assertNotIn("death doom metal", rendered)

    def test_display_writes_to_given_stream(self) -> None:
        output = io.StringIO()
        display_events([], output=output)

        self.assertEqual(output.getvalue(), "No upcoming gigs found.\n")


class RunnerTests(unittest.TestCase):
    def test_sorts_events_and_continues_after_collector_failure(self) -> None:
        early = Event(
            date=date(2027, 5, 11),
            venue="Earlier Venue",
            url="https://example.test/early",
            artists=("Early Band",),
        )
        late = Event(
            date=date(2027, 5, 12),
            venue="Later Venue",
            url="https://example.test/late",
            artists=("Late Band",),
            start_time=time(21, 0),
        )

        class StaticCollector:
            venue = "Static Venue"

            def __init__(self, events: list[Event]) -> None:
                self.events = events
                self.client = None

            def collect(self, client) -> list[Event]:
                self.client = client
                return self.events

        class BrokenCollector:
            venue = "Broken Venue"

            def collect(self, client) -> list[Event]:
                raise RuntimeError("source unavailable")

        first = StaticCollector([late])
        last = StaticCollector([early])
        with self.assertLogs("hevikeikat.runner", level="ERROR"):
            events = collect_events([first, BrokenCollector(), last])

        self.assertEqual(events, [early, late])
        self.assertIs(first.client, last.client)

    def test_no_collectors_returns_without_network_client(self) -> None:
        self.assertEqual(collect_events([]), [])


class ArgumentTests(unittest.TestCase):
    def test_default_arguments_disable_verbose_and_skip(self) -> None:
        args = parse_args([])

        self.assertFalse(args.verbose)
        self.assertFalse(args.skip)

    def test_verbose_and_skip_arguments_are_enabled(self) -> None:
        args = parse_args(["--verbose", "--skip"])

        self.assertTrue(args.verbose)
        self.assertTrue(args.skip)


if __name__ == "__main__":
    unittest.main()