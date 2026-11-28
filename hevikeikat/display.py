import sys
from collections.abc import Mapping, Sequence
from typing import TextIO

from .collectors.base import Event


def render_events(
    events: Sequence[Event],
    genres_by_artist: Mapping[str, Sequence[str]] | None = None,
) -> str:
    if not events:
        return "No upcoming gigs found."

    genres_by_artist = genres_by_artist or {}
    headers = ("DATE", "TIME", "VENUE", "ARTISTS", "URL")
    rows = [
        (
            event.date.strftime("%a %d.%m.%Y"),
            event.start_time.strftime("%H:%M") if event.start_time else "-",
            event.venue,
            ", ".join(
                f"{artist} ({', '.join(genres)})" if (genres := genres_by_artist.get(artist)) else artist
                for artist in event.artists
            ),
            event.url,
        )
        for event in events
    ]
    widths = [
        max(len(header), *(len(row[index]) for row in rows))
        for index, header in enumerate(headers)
    ]

    lines = ["  ".join(value.ljust(widths[index]) for index, value in enumerate(headers))]
    lines.append("  ".join("-" * width for width in widths))
    lines.extend(
        "  ".join(value.ljust(widths[index]) for index, value in enumerate(row))
        for row in rows
    )
    return "\n".join(lines)


def display_events(
    events: Sequence[Event],
    output: TextIO = sys.stdout,
    genres_by_artist: Mapping[str, Sequence[str]] | None = None,
) -> None:
    print(render_events(events, genres_by_artist), file=output)