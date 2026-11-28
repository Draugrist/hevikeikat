# Hevikeikat

A command-line music gig scanner. The CLI collects upcoming events from Bar
Kotelo, Kulttuurikeskus Maanalainen, and Vastavirta-Klubi, then annotates
artists with genres. Genre results are cached in
`hevikeikat/data/artists.json`; uncached artists are looked up through
MusicBrainz, with requests limited to one per second.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Copy `example_config.json` to `config.json` and set your contact email.
The contact email and application version are used to construct the required
User-Agent for MusicBrainz lookups.

## Run

```sh
.venv/bin/python -m hevikeikat
```

Use `--verbose` / `-v` to enable debug logging. Use `--skip` to avoid
MusicBrainz searches and return genre information only from the local cache.

```sh
.venv/bin/python -m hevikeikat --verbose --skip
```

## Test

```sh
.venv/bin/python -m unittest discover -s tests
```

Collector tests use saved HTML pages in `tests/fixtures` and do not require a
live network connection.

## Output

The CLI displays a styled Hevikeikat table that adapts to the terminal width.
Each band appears on its own row in the Artists column, with focused genres
shown below the band name. When output is redirected or piped, Rich omits ANSI
color codes automatically.

## License

This project is licensed with MIT license. See [LICENSE](LICENSE).