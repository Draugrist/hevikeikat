import logging

from .collectors.base import Collector
from .collectors.kotelo import BarKoteloCollector
from .display import display_events
from .enrichment.musicbrainz import GenreEnricher, load_musicbrainz_config
from .runner import collect_events

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

COLLECTORS: tuple[Collector, ...] = (BarKoteloCollector(),)


def main() -> int:
    events = collect_events(COLLECTORS)
    config = load_musicbrainz_config()
    artists = dict.fromkeys(artist for event in events for artist in event.artists)
    genres_by_artist = GenreEnricher(config).enrich_artists(artists)
    display_events(events, genres_by_artist=genres_by_artist)
    return 0