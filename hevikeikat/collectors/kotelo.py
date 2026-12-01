import re
from datetime import date, time
from html.parser import HTMLParser

import httpx

from .base import Event


SOURCE_URL = "https://barkotelo.fi/Keikat/"
VENUE = "Bar Kotelo"

_EVENT_DATE = re.compile(r"^(\d{1,2})\.(?:-(\d{1,2})\.)?(\d{1,2})\.(\d{4})$")
_NIGHT_LINEUP = re.compile(r"^(\d{1,2})\.(\d{1,2})\.\s*:\s*(.+)$")
_START_TIME = re.compile(r"\bklo\s*(\d{1,2})(?::(\d{2}))?", re.IGNORECASE)
_NON_ARTIST = re.compile(r"\b(liput|lippu|keikat|keikka|vapaa\s+p\u00e4\u00e4sy|loppuunmyyty)\b", re.IGNORECASE)


class _TextBlockParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[list[str]] = []
        self._block_depth = 0
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "div":
            classes = dict(attrs).get("class", "") or ""
            if not self._block_depth and "wb_text_element" in classes.split():
                self._block_depth = 1
                self._buffer = []
            elif self._block_depth:
                self._block_depth += 1
        elif self._block_depth and tag in {"h4", "p", "br"}:
            self._buffer.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self._block_depth:
            self._block_depth -= 1
            if not self._block_depth:
                lines = [" ".join(line.split()) for line in "".join(self._buffer).splitlines()]
                self.blocks.append([line for line in lines if line])
                self._buffer = []
        elif self._block_depth and tag in {"h4", "p"}:
            self._buffer.append("\n")

    def handle_data(self, data: str) -> None:
        if self._block_depth:
            self._buffer.append(data)


def _event_dates(value: str) -> tuple[date, date] | None:
    match = _EVENT_DATE.fullmatch(value)
    if not match:
        return None
    day, end_day, month, year = match.groups()
    try:
        start = date(int(year), int(month), int(day))
        end = date(int(year), int(month), int(end_day or day))
        return start, end
    except ValueError:
        return None


def _start_time(lines: list[str]) -> time | None:
    for line in lines:
        match = _START_TIME.search(line)
        if match:
            hour, minute = match.groups()
            try:
                return time(int(hour), int(minute or 0))
            except ValueError:
                return None
    return None


def _make_event(event_date: date, artists: tuple[str, ...], start_time: time | None, title: str | None = None) -> Event:
    return Event(
        date=event_date,
        venue=VENUE,
        url=SOURCE_URL,
        artists=artists,
        start_time=start_time,
        title=title,
    )


def parse_events(html: str, *, today: date | None = None) -> list[Event]:
    today = today or date.today()
    parser = _TextBlockParser()
    parser.feed(html)
    events: list[Event] = []

    for lines in parser.blocks:
        event_range = next((parsed for line in lines if (parsed := _event_dates(line))), None)
        if event_range is None:
            continue
        event_date, event_end_date = event_range
        if event_end_date < today:
            continue

        time_value = _start_time(lines)
        nightly_lineups: list[tuple[date, tuple[str, ...]]] = []
        for line in lines:
            match = _NIGHT_LINEUP.fullmatch(line)
            if not match:
                continue
            day, month, lineup = match.groups()
            try:
                lineup_date = date(event_date.year, int(month), int(day))
            except ValueError:
                continue
            artists = tuple(
                artist.strip()
                for artist in lineup.split(",")
                if artist.strip()
            )
            if lineup_date >= today and artists:
                nightly_lineups.append((lineup_date, artists))

        if nightly_lineups:
            events.extend(
                _make_event(lineup_date, artists, time_value)
                for lineup_date, artists in nightly_lineups
            )
            continue

        if event_date < today:
            continue

        artist_lines = tuple(
            line for line in lines
            if not _event_dates(line)
            and not _NIGHT_LINEUP.fullmatch(line)
            and not _NON_ARTIST.search(line)
        )
        title = next(
            (line[:-1].rstrip() for line in artist_lines if line.endswith(":")),
            None,
        )
        artists = tuple(line for line in artist_lines if not line.endswith(":"))
        if artists or title:
            events.append(_make_event(event_date, artists, time_value, title))

    return events


class BarKoteloCollector:
    venue = VENUE

    def collect(self, client: httpx.Client) -> list[Event]:
        response = client.get(SOURCE_URL)
        response.raise_for_status()
        return parse_events(response.text)