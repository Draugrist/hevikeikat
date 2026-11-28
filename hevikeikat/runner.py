import logging
from datetime import time
from collections.abc import Sequence

import httpx

from .collectors.base import Collector, Event

logger = logging.getLogger(__name__)


def collect_events(collectors: Sequence[Collector]) -> list[Event]:
    if not collectors:
        return []

    events: list[Event] = []
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        for collector in collectors:
            print(f"Loading events from {collector.venue}...")
            try:
                events.extend(collector.collect(client))
            except Exception:
                logger.exception("Collector failed: %s", collector.venue)

    return sorted(
        events,
        key=lambda event: (
            event.date,
            event.start_time if event.start_time is not None else time.min,
            event.venue,
        ),
    )