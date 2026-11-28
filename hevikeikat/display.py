import re
import sys
from collections.abc import Mapping, Sequence
from typing import TextIO

from .collectors.base import Event


# When a listed genre is present, hide the exact genres listed for that artist.
GENRE_SUPPRESSION_RULES = {
    "metalcore": ("metal",),
    "stoner rock": ("stoner metal",),
}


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
        if normalized[genre] not in suppressed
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
                f"{artist} ({', '.join(_focused_genres(genres))})" if (genres := genres_by_artist.get(artist)) else artist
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