import re
from datetime import date, time
from html.parser import HTMLParser

import httpx

from .base import Event


SOURCE_URL = "https://vastavirta.net/"
VENUE = "Vastavirta-Klubi"

_HEADING = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})\s+(\d{1,2}):(\d{2})\s*-\s*(.+)$")
_SET_TIME = re.compile(r"\s+\(\d{1,2}[.,]\d{2}\)\s*$")
_COUNTRY_CODE = re.compile(r"\s+\([a-z]{2,3}\)$", re.IGNORECASE)
_IGNORED_EVENTS = {"tietovisa", "musavisa", "voimailta", "pikkujoulut", "kikkerikisat", "pikkuäcidjoulut", "r4vity-bingo"}


class _EventsParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.events: list[str] = []
        self._event_depth = 0
        self._heading: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "div":
            classes = (attributes.get("class") or "").split()
            if not self._event_depth and "vv-custom-events" in classes:
                self._event_depth = 1
                self._heading = None
            elif self._event_depth:
                self._event_depth += 1
        elif self._event_depth and tag == "h3" and "vv-events-heading" in (attributes.get("class") or "").split():
            self._heading = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "h3" and self._heading is not None:
            heading = " ".join("".join(self._heading).split())
            self.events.append(heading)
            self._heading = None
        elif tag == "div" and self._event_depth:
            self._event_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._heading is not None:
            self._heading.append(data)


def _split_artists(value: str) -> tuple[str, ...]:
    artists: list[str] = []
    start = 0
    parentheses = 0
    for index, character in enumerate(value):
        if character == "(":
            parentheses += 1
        elif character == ")":
            parentheses = max(0, parentheses - 1)
        elif character == "," and parentheses == 0:
            artists.append(value[start:index].strip())
            start = index + 1
    artists.append(value[start:].strip())
    return tuple(artist for artist in artists if artist)


def parse_events(html: str, *, today: date | None = None) -> list[Event]:
    today = today or date.today()
    parser = _EventsParser()
    parser.feed(html)
    events: list[Event] = []

    for heading in parser.events:
        match = _HEADING.fullmatch(heading)
        if not match:
            continue
        day, month, year, hour, minute, lineup = match.groups()
        try:
            event_date = date(int(year), int(month), int(day))
            start_time = time(int(hour), int(minute))
        except ValueError:
            continue
        if event_date < today:
            continue

        title = None
        if ":" in lineup:
            title, lineup = (part.strip() for part in lineup.rsplit(":", 1))
        if lineup.casefold() in _IGNORED_EVENTS:
            continue
        artists = tuple(
            artist
            for value in _split_artists(lineup)
            if (artist := _COUNTRY_CODE.sub("", _SET_TIME.sub("", value)).strip())
        )
        if artists:
            events.append(
                Event(
                    date=event_date,
                    venue=VENUE,
                    url=SOURCE_URL,
                    artists=artists,
                    start_time=start_time,
                    title=title,
                )
            )

    return events


class VastavirtaCollector:
    venue = VENUE

    def collect(self, client: httpx.Client) -> list[Event]:
        response = client.get(SOURCE_URL)
        response.raise_for_status()
        return parse_events(response.text)