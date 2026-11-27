# Hevikeikat

A command-line music gig scanner. The CLI currently collects upcoming events
from Bar Kotelo.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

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