# Hevikeikat

A command-line music gig scanner. The CLI collects upcoming events from Bar
Kotelo, Kulttuurikeskus Maanalainen, and Vastavirta-Klubi, then annotates
artists with genres. Genre results are cached in
`hevikeikat/data/artists.json`. Uncached artists are looked up through Last.fm
when `lastfm_api_key` is configured, or through MusicBrainz otherwise. The
MusicBrainz requests are limited to one per second.

## Setup

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Copy `example_config.json` to `config.json` and set your contact email. The
contact email and application version are used to construct the User-Agent for
genre lookups. Set `lastfm_api_key` to a Last.fm API key to prefer Last.fm;
when it is empty, uncached artists are looked up through MusicBrainz.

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

## Last.fm

If you have a [Last.fm API key](https://www.last.fm/api), you can use that
instead of the unreliable MusicBrainz API. Set your api key in `config.json`
and Hevikeikat will prefer that for genre queries.

[![Powered by Audioscrobbler](powered-by-audioscrobbler.png)](https://last.fm)

## License

This project is licensed with MIT license. See [LICENSE](LICENSE).
