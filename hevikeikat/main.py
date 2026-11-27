import logging

from .collectors.base import Collector
from .collectors.kotelo import BarKoteloCollector
from .display import display_events
from .runner import collect_events

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

COLLECTORS: tuple[Collector, ...] = (BarKoteloCollector(),)


def main() -> int:
    events = collect_events(COLLECTORS)
    display_events(events)
    return 0