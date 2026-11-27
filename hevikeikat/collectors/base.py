from dataclasses import dataclass
from datetime import date, time
from typing import Protocol

import httpx


@dataclass(frozen=True)
class Event:
    date: date
    venue: str
    url: str
    artists: tuple[str, ...]
    start_time: time | None = None


class Collector(Protocol):
    venue: str

    def collect(self, client: httpx.Client) -> list[Event]:
        """Fetch and parse upcoming events for this venue."""
        ...