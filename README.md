# Hevikeikat

A command-line music gig scanner. Venue collectors are not implemented yet; the
CLI currently runs offline and reports that there are no upcoming gigs.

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