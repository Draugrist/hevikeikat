# Hevikeikat

A command-line music gig scanner. The CLI currently collects upcoming events
from Bar Kotelo and annotates artists with genres. Genre results are cached in
`hevikeikat/data/artists.json`; uncached artists currently receive a mock
`Rock` genre, with no MusicBrainz request made.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Copy `example_config.json` to `config.json` and set your contact email.
The value is used to construct the required User-Agent when doing a live
lookup to MusicBrainz.

## Run

```sh
.venv/bin/python -m hevikeikat
```

## Test

```sh
.venv/bin/python -m unittest discover -s tests
```

Collector tests use saved HTML pages in `tests/fixtures` and do not require a
live network connection.