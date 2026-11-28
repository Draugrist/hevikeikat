# Hevikeikat - a music gig scanner

The purpose of the Hevikeikat app is to generate a list of potential music gigs. \
It is a CLI program which is ran manually by the user. There is no scheduling or automatic updates.

## Program flow

* Read gigs from multiple sites, specified below
* Parse data
* Get artist genres
    * Search local JSON collection first
    * Fetch from MusicBrainz if there's no local genre info
* Output upcoming gigs in a terminal UI

## Venues and their sources

|Venue|URL|
|-|-|
|Maanalainen|https://maanalainen.net/tapahtumat/|
|Vastavirta-klubi|https://vastavirta.net/|
|Bar Kotelo|https://barkotelo.fi/Keikat/|
|F54|https://f54.fi/ohjelma/|
|Tullikamari|https://tullikamari.fi/en/events/|
|Tavara-asema|https://tavara-asema.fi/ohjelma/|

Possible source for future https://www.gigtown.fi/tampere

## Technologies

Python programming language, version 3+.

### Libraries

- `httpx` for HTTP requests.
- `BeautifulSoup4` for HTML parsing, if the built-in HTMLParser is not enough.
- `dateparser` for Finnish and English date formats.
- `extruct` for extracting JSON-LD and other structured metadata, if needed.
- `Rich` for attractive terminal output.

## Planned program structure

```
hevikeikat/
├── collectors/
│   ├── base.py
│   ├── maanalainen.py
│   ├── kotelo.py
│   ├── f54.py
│   ├── tullikamari.py
│   ├── tavara_asema.py
│   └── vastavirta.py
│
├── enrichment/
│   └── musicbrainz.py
│
├── data/
│   └── artists.json
│
├── display.py
├── config.yaml
├── main.py
└── requirements.txt
```

## Collector interface

Each venue collector implements the same interface and returns normalized
`Event` objects. A collector owns the venue-specific URL and parsing logic;
the runner owns the shared HTTP client and isolates failures between collectors.

```python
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
```

The runner creates one `httpx.Client`, passes it to each collector, and
continues after logging a collector's exception. Collectors should return an
empty list when the source has no upcoming events, and should not perform
genre enrichment or terminal rendering. The `Event` model is the common
boundary for collectors, enrichment, and display; add fields there only when
they are needed across those parts of the program.

Collectors should be independently testable by checking their parsed output
from saved HTML fixtures, without making live network requests.

## MusicBrainz

Genre query: https://musicbrainz.org/ws/2/artist/?query=artist:ARTIST_NAME&fmt=json

Query MUST include User-Agent header: `HevikeikatApp/<version> ( contact-email )`.
The contact email and version should be read from configuration.

Example User-Agent: `HevikeikatApp/1.0.0 ( musicfan@example.com )`

Queries are rate-limited, only request one per second.

## Output

Non-interactive terminal output with table of date, venue, link to event, bands and their genres.

## Implementation steps

### Step 1, MVP

- One collector: Bar Kotelo
- Parse data and display simple results: venue name, data, bands, link to event, optional start time

### Step 2, genres

- Local data/artists.json file for caching genres
- Read email from config file to create User-Agent
- Check cache first, then fetch from MusicBrainz and store to cache
- Display genres in output

### Step 3, improve output

- Use `Rich` library for prettier output
- Add a styled Hevikeikat title and compact, terminal-width-aware table
- Show each band on its own row in the Artists column
- Show that band's focused genres directly beneath the band name on the same row
- Use restrained colors for headings and secondary genre text
- Keep output readable and free of ANSI codes when redirected to a file or pipe

### Step 4, more venues

- Add more collectors

## Error handling

- If one collector fails, the run should log it but continue.
- If MusicBrainz fails, it should be ignored for that run.

## Last.fm instead of MusicBrainz

Because MusicBrainz is a rate limited, we can use Last.fm API for gettings genres.
Prefer Last.fm for genre search if the API key has been set in config.

URL http://ws.audioscrobbler.com/2.0/?method=artist.gettoptags&artist=ARTIST_NAME&api_key=YOUR_API_KEY&format=json
Use the same User-Agent header as with MusicBrainz.

Example response:
```json
{"toptags":{"tag":[{"count":100,"name":"spanish","url":"https://www.last.fm/tag/spanish"},{"count":100,"name":"indie","url":"https://www.last.fm/tag/indie"},{"count":66,"name":"powerpop","url":"https://www.last.fm/tag/powerpop"},{"count":17,"name":"spain","url":"https://www.last.fm/tag/spain"},{"count":8,"name":"tontipop","url":"https://www.last.fm/tag/tontipop"}],"@attr":{"artist":"Malamute"}}}
```

