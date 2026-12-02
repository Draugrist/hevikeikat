import re
import sys
from collections.abc import Mapping, Sequence
from io import StringIO
from typing import TextIO

from rich.console import Console
from rich.table import Table
from rich.text import Text

from .collectors.base import Event


# When a listed genre is present, hide the exact genres listed for that artist.
GENRE_SUPPRESSION_RULES = {
    "metalcore": ("metal",),
    "stoner rock": ("stoner metal",),
    "old school death metal": ("osdm",),
    "hardcore punk": ("hardcorepunk",),
    "hip-hop": ("hip hop", "hiphop",),
}
IGNORED_GENRES = {"seen live", "singer-songwriter", "finnish", "finland", "european",
    "nordic", "estonian", "germany", "england", "suomi", "france", "korean", "deutsch",
    "german", "spanish", "spain", "american", "all", "finnish metal", "female vocalists",
    "belgian", "belgium", "swedish", "sweden", "tampere", "australian", "australia",
    "norwegian", "norway", "female fronted metal", "french"}


def _focused_genres(genres: Sequence[str]) -> tuple[str, ...]:
    normalized = {genre: " ".join(genre.casefold().split()) for genre in genres}
    present_genres = set(normalized.values())
    suppressed = {
        genre.casefold()
        for trigger, hidden_genres in GENRE_SUPPRESSION_RULES.items()
        if " ".join(trigger.casefold().split()) in present_genres
        for genre in hidden_genres
    }
    tokenized = [
        (genre, tuple(re.findall(r"\w+", genre.casefold())))
        for genre in genres
    ]
    unique_tokenized = []
    seen_tokens = set()
    for genre, tokens in tokenized:
        if tokens and tokens in seen_tokens:
            continue
        if tokens:
            seen_tokens.add(tokens)
        unique_tokenized.append((genre, tokens))

    return tuple(
        genre
        for genre, tokens in unique_tokenized
        if normalized[genre] not in suppressed | IGNORED_GENRES
        and (
            not tokens
            or not any(
                len(tokens) < len(other_tokens)
                and any(
                    other_tokens[index:index + len(tokens)] == tokens
                    for index in range(len(other_tokens) - len(tokens) + 1)
                )
                for _, other_tokens in unique_tokenized
            )
        )
    )


def _artists_text(
    title: str,
    artists: Sequence[str],
    genres_by_artist: Mapping[str, Sequence[str]],
) -> Text:
    text = Text()
    if title:
        text.append(title, style="bold underline bright_magenta")
        text.append("\n")
    for index, artist in enumerate(artists):
        if index:
            text.append("\n")
        text.append(artist, style="bold")

        genres = genres_by_artist.get(artist)
        if genres:
            focused = _focused_genres(genres)
            if focused:
                text.append("\n  ")
                text.append(" · ".join(focused), style="not bold dim cyan")
    return text


def _event_emphasis_style(
    artists: Sequence[str],
    genres_by_artist: Mapping[str, Sequence[str]],
) -> str | None:
    if is_metal_event(artists, genres_by_artist):
        return "bold bright_yellow"
    return None


def is_metal_event(
    artists: Sequence[str],
    genres_by_artist: Mapping[str, Sequence[str]],
) -> bool:
    return any(
        token.startswith("metal")
        for artist in artists
        for genre in genres_by_artist.get(artist, ())
        for token in re.findall(r"\w+", genre.casefold())
    )


def filter_metal_events(
    events: Sequence[Event],
    genres_by_artist: Mapping[str, Sequence[str]],
) -> list[Event]:
    return [event for event in events if is_metal_event(event.artists, genres_by_artist)]


def _build_table(
    events: Sequence[Event],
    genres_by_artist: Mapping[str, Sequence[str]],
) -> Table:
    table = Table(
        show_header=True,
        header_style="bold magenta",
        border_style="bright_black",
        pad_edge=True,
        expand=True,
    )
    table.add_column("DATE", style="cyan", no_wrap=True)
    table.add_column("TIME", style="yellow", no_wrap=True)
    table.add_column("VENUE", style="bold")
    table.add_column("ARTISTS")
    table.add_column("URL", style="cyan")

    for index, event in enumerate(events):
        table.add_row(
            Text(event.date.strftime("%a %d.%m.%Y")),
            Text(event.start_time.strftime("%H:%M") if event.start_time else "-"),
            Text(event.venue),
            _artists_text(event.title, event.artists, genres_by_artist),
            Text(event.url, style="cyan", no_wrap=False),
            style=_event_emphasis_style(event.artists, genres_by_artist),
            end_section=index < len(events) - 1,
        )
    return table


def render_events(
    events: Sequence[Event],
    genres_by_artist: Mapping[str, Sequence[str]] | None = None,
) -> str:
    output = StringIO()
    console = Console(file=output, width=100, color_system=None)

    console.print(Text("Hevikeikat", style="bold magenta"))
    if not events:
        console.print(Text("No upcoming gigs found.", style="dim"))
        return output.getvalue().rstrip("\n")

    console.print(_build_table(events, genres_by_artist or {}))
    return output.getvalue().rstrip("\n")


def display_events(
    events: Sequence[Event],
    output: TextIO = sys.stdout,
    genres_by_artist: Mapping[str, Sequence[str]] | None = None,
) -> None:
    console = Console(file=output)
    console.print(Text("Hevikeikat", style="bold magenta"))

    if not events:
        console.print(Text("No upcoming gigs found.", style="dim"))
        return

    console.print(_build_table(events, genres_by_artist or {}))