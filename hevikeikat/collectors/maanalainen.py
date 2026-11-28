import re
from datetime import date, time
from html.parser import HTMLParser

import httpx

from .base import Event


SOURCE_URL = "https://maanalainen.net/tapahtumat/"
VENUE = "Kulttuurikeskus Maanalainen"

_MONTH_HEADING = re.compile(r"\bKEIKAT\s+(\d{1,2})/(\d{4})\b", re.IGNORECASE)
_EVENT_LINE = re.compile(r"^\[?\[?\s*(\d{1,2})\.(\d{1,2})\.\s*(.*?)\s*\]?\]?$", re.DOTALL)
_TICKET_PRICE = re.compile(r"\s*\(\s*\d+(?:/\d+)?\s*€\s*\)\s*$")


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self.headings: list[tuple[str, int]] = []
        self._active_tag: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h2", "p"} and self._active_tag is None:
            self._active_tag = tag
            self._buffer = []

    def handle_endtag(self, tag: str) -> None:
        if tag != self._active_tag:
            return
        text = " ".join("".join(self._buffer).split())
        if text:
            if tag == "h2":
                self.headings.append((text, len(self.paragraphs)))
            else:
                self.paragraphs.append(text)
        self._active_tag = None
        self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._active_tag is not None:
            self._buffer.append(data)


def _artists(value: str) -> tuple[str, ...]:
    value = _TICKET_PRICE.sub("", value).strip(" \t\r\n[]")
    if ":" in value:
        value = value.split(":", 1)[1].strip()
    return tuple(
        artist.strip(" \t\r\n,")
        for artist in re.split(r",|\s+\+\s*", value)
        if artist.strip(" \t\r\n,")
    )


def _start_time(event_date: date, artist_count: int) -> time | None:
    if event_date.weekday() == 3:
        return time(19, 30)
    if event_date.weekday() in {4, 5, 6}:
        return time(21, 0) if artist_count >= 4 else time(21, 30)
    return None


def parse_events(html: str, *, today: date | None = None) -> list[Event]:
    today = today or date.today()
    parser = _PageParser()
    parser.feed(html)

    section_start: int | None = None
    section_end = len(parser.paragraphs)
    year_month: tuple[int, int] | None = None
    for heading, paragraph_index in parser.headings:
        match = _MONTH_HEADING.search(heading)
        if match:
            month, year = (int(value) for value in match.groups())
            year_month = year, month
            section_start = paragraph_index
        elif section_start is not None:
            section_end = paragraph_index
            break

    if section_start is None or year_month is None:
        return []

    year, month = year_month
    events: list[Event] = []
    for paragraph in parser.paragraphs[section_start:section_end]:
        match = _EVENT_LINE.fullmatch(paragraph)
        if not match:
            continue
        day, event_month, lineup = match.groups()
        if int(event_month) != month:
            continue
        try:
            event_date = date(year, month, int(day))
        except ValueError:
            continue
        artists = _artists(lineup)
        if event_date < today or not artists or artists[0].casefold() == "tba":
            continue
        events.append(
            Event(
                date=event_date,
                venue=VENUE,
                url=SOURCE_URL,
                artists=artists,
                start_time=_start_time(event_date, len(artists)),
            )
        )

    return events


class MaanalainenCollector:
    venue = VENUE

    def collect(self, client: httpx.Client) -> list[Event]:
        response = client.get(SOURCE_URL)
        response.raise_for_status()
        return parse_events(response.text)