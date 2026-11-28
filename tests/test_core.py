import io
import unittest
from datetime import date, time

from hevikeikat.collectors.base import Event
from hevikeikat.display import _build_table, display_events, filter_metal_events, render_events
from hevikeikat.runner import collect_events
from hevikeikat.main import parse_args


class DisplayTests(unittest.TestCase):
    def test_filter_metal_events_keeps_events_with_metal_genres(self) -> None:
        metal_event = Event(
            date=date(2027, 5, 12),
            venue="Metal Venue",
            url="https://example.test/metal",
            artists=("Metal Band",),
        )
        other_event = Event(
            date=date(2027, 5, 13),
            venue="Rock Venue",
            url="https://example.test/rock",
            artists=("Rock Band",),
        )

        filtered = filter_metal_events(
            [metal_event, other_event],
            {"Metal Band": ("metalcore",), "Rock Band": ("post-rock",)},
        )

        self.assertEqual(filtered, [metal_event])

    def test_empty_events_have_clear_message(self) -> None:
        rendered = render_events([])

        self.assertIn("Hevikeikat", rendered)
        self.assertIn("No upcoming gigs found.", rendered)

    def test_event_fields_are_rendered(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One", "Band Two"),
            start_time=time(20, 30),
        )

        rendered = render_events([event])

        self.assertIn("Hevikeikat", rendered)
        self.assertIn("Wed 12.05.2027", rendered)
        self.assertIn("20:30", rendered)
        self.assertIn("Bar Kotelo", rendered)
        self.assertIn("Band One", rendered)
        self.assertIn("Band Two", rendered)
        self.assertIn("https://example.test/event", rendered)

    def test_different_gigs_have_a_separator(self) -> None:
        events = (
            Event(
                date=date(2027, 5, 12),
                venue="First Venue",
                url="https://example.test/first",
                artists=("First Band",),
            ),
            Event(
                date=date(2027, 5, 13),
                venue="Second Venue",
                url="https://example.test/second",
                artists=("Second Band",),
            ),
        )

        rendered = render_events(events)

        self.assertIn("First Venue", rendered)
        self.assertIn("Second Venue", rendered)
        self.assertIn("├", rendered)

    def test_artist_genres_are_rendered_on_separate_rows(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One", "Band Two"),
        )

        rendered = render_events([event], {"Band One": ("Rock", "Punk")})

        self.assertIn("Band One", rendered)
        self.assertIn("Rock · Punk", rendered)
        self.assertIn("Band Two", rendered)
        self.assertNotIn("Band One (Rock, Punk), Band Two", rendered)

    def test_only_metal_genres_emphasize_events(self) -> None:
        events = (
            Event(
                date=date(2027, 5, 12),
                venue="Metal Venue",
                url="https://example.test/metal",
                artists=("Metal Band",),
            ),
            Event(
                date=date(2027, 5, 13),
                venue="Rock Venue",
                url="https://example.test/rock",
                artists=("Rock Band",),
            ),
            Event(
                date=date(2027, 5, 14),
                venue="Punk Venue",
                url="https://example.test/punk",
                artists=("Punk Band",),
            ),
            Event(
                date=date(2027, 5, 15),
                venue="Other Venue",
                url="https://example.test/other",
                artists=("Other Band",),
            ),
        )

        table = _build_table(
            events,
            {
                "Metal Band": ("Metalcore", "rock", "punk"),
                "Rock Band": ("post-rock", "punk"),
                "Punk Band": ("hardcore punk",),
                "Other Band": ("jazz",),
            },
        )

        self.assertEqual(table.rows[0].style, "bold bright_yellow")
        self.assertIsNone(table.rows[1].style)
        self.assertIsNone(table.rows[2].style)
        self.assertIsNone(table.rows[3].style)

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

        self.assertIn("Black Metal", rendered)
        self.assertIn("Party Rock", rendered)
        self.assertIn("Art", rendered)

    def test_artist_genres_apply_code_defined_suppression_rules(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One",),
        )

        rendered = render_events([event], {"Band One": ("Metal", "METALCORE")})

        self.assertIn("METALCORE", rendered)
        self.assertNotIn("Metal · METALCORE", rendered)

    def test_artist_genres_omit_ignored_genres(self) -> None:
        event = Event(
            date=date(2027, 5, 12),
            venue="Bar Kotelo",
            url="https://example.test/event",
            artists=("Band One",),
        )

        rendered = render_events(
            [event],
            {"Band One": ("  Seen Live ", "singer-songwriter", "Doom Metal")},
        )

        self.assertIn("Doom Metal", rendered)
        self.assertNotIn("Seen Live", rendered)
        self.assertNotIn("singer-songwriter", rendered)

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

        self.assertIn("death-doom metal", rendered)
        self.assertNotIn("death doom metal", rendered)

    def test_display_writes_to_given_stream(self) -> None:
        output = io.StringIO()
        display_events([], output=output)

        value = output.getvalue()
        self.assertIn("Hevikeikat", value)
        self.assertIn("No upcoming gigs found.", value)
        self.assertNotIn("\x1b[", value)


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
        self.assertFalse(args.all)

    def test_verbose_and_skip_arguments_are_enabled(self) -> None:
        args = parse_args(["--verbose", "--skip"])

        self.assertTrue(args.verbose)
        self.assertTrue(args.skip)

    def test_all_argument_is_enabled(self) -> None:
        args = parse_args(["--all"])

        self.assertTrue(args.all)


if __name__ == "__main__":
    unittest.main()