import sys
from collections.abc import Sequence
from typing import TextIO

from .collectors.base import Event


def render_events(events: Sequence[Event]) -> str:
    if not events:
        return "No upcoming gigs found."

    headers = ("DATE", "TIME", "VENUE", "ARTISTS", "URL")
    rows = [
        (
            event.date.strftime("%a %d.%m.%Y"),
            event.start_time.strftime("%H:%M") if event.start_time else "-",
            event.venue,
            ", ".join(event.artists),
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


def display_events(events: Sequence[Event], output: TextIO = sys.stdout) -> None:
    print(render_events(events), file=output)