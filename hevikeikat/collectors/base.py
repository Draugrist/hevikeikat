import re
from dataclasses import dataclass
from datetime import date, time
from typing import Protocol

import httpx


_COUNTRY_SUFFIX = re.compile(r"\s+\([A-Z]{2,3}(?:/[A-Z]{2,3})*\)$")


def normalize_artist(value: str) -> str:
    value = _COUNTRY_SUFFIX.sub("", value).strip()
    if value.islower() or value.isupper():
        return value.title()
    return value


@dataclass(frozen=True)
class Event:
    date: date
    venue: str
    url: str
    artists: tuple[str, ...]
    start_time: time | None = None
    title: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "artists",
            tuple(normalize_artist(artist) for artist in self.artists if artist.strip()),
        )


class Collector(Protocol):
    venue: str

    def collect(self, client: httpx.Client) -> list[Event]:
        """Fetch and parse upcoming events for this venue."""
        ...