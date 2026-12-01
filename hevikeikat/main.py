import argparse
import logging

from .collectors.base import Collector
from .collectors.kotelo import BarKoteloCollector
from .collectors.maanalainen import MaanalainenCollector
from .collectors.static import StaticCollector
from .collectors.vastavirta import VastavirtaCollector
from .display import display_events, filter_metal_events
from .enrichment.musicbrainz import GenreEnricher, load_musicbrainz_config
from .runner import collect_events

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

COLLECTORS: tuple[Collector, ...] = (
    BarKoteloCollector(),
    MaanalainenCollector(),
    VastavirtaCollector(),
    StaticCollector(),
)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect upcoming Hevikeikat gigs.")
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="enable debug logging",
    )
    parser.add_argument(
        "--skip",
        action="store_true",
        help="skip MusicBrainz searches and use only cached genre values",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="display all events, not only metal events",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.getLogger().setLevel(logging.DEBUG if args.verbose else logging.WARNING)
    print("Starting Hevikeikat")

    events = collect_events(COLLECTORS)
    artists = dict.fromkeys(artist for event in events for artist in event.artists)

    if args.skip:
        enricher = GenreEnricher(config=None, search_enabled=False)
    else:
        config = load_musicbrainz_config()
        enricher = GenreEnricher(config=config)

    genres_by_artist = enricher.enrich_artists(artists)
    displayed_events = events if args.all else filter_metal_events(events, genres_by_artist)
    display_events(displayed_events, genres_by_artist=genres_by_artist)
    return 0