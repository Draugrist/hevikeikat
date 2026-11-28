import json
import logging
import time
from dataclasses import dataclass
from json import JSONDecodeError
from pathlib import Path
from collections.abc import Iterable

import httpx


DEFAULT_CACHE_PATH = Path(__file__).parent.parent / "data" / "artists.json"
MUSICBRAINZ_SEARCH_URL = "https://musicbrainz.org/ws/2/artist/"
REQUEST_INTERVAL_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 10.0
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MusicBrainzConfig:
    contact_email: str
    version: str

    @property
    def user_agent(self) -> str:
        return f"HevikeikatApp/{self.version} ( {self.contact_email} )"


def load_musicbrainz_config(path: Path = Path("config.json")) -> MusicBrainzConfig:
    values = json.loads(path.read_text(encoding="utf-8"))
    return MusicBrainzConfig(
        contact_email=values["contact_email"],
        version=values["version"],
    )


class GenreEnricher:
    def __init__(
        self,
        config: MusicBrainzConfig | None,
        cache_path: Path = DEFAULT_CACHE_PATH,
        *,
        search_enabled: bool = True,
    ) -> None:
        self.config = config
        self.cache_path = cache_path
        self.search_enabled = search_enabled
        self._cache = self._load_cache()
        self._last_request_at: float | None = None
        self._rate_limited = False

    def _load_cache(self) -> dict[str, tuple[str, ...]]:
        try:
            values = json.loads(self.cache_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            logger.debug("Genre cache does not exist at %s", self.cache_path)
            return {}
        except (OSError, JSONDecodeError) as error:
            logger.debug("Could not load genre cache at %s: %s", self.cache_path, error)
            return {}
        if not isinstance(values, dict):
            logger.debug("Ignoring genre cache at %s: expected an object, got %s", self.cache_path, type(values).__name__)
            return {}
        cache = {
            artist: tuple(genres)
            for artist, genres in values.items()
            if isinstance(artist, str)
            and isinstance(genres, list)
            and all(isinstance(genre, str) for genre in genres)
        }
        logger.debug("Loaded %d artist entries from genre cache at %s", len(cache), self.cache_path)
        return cache

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(
            json.dumps(self._cache, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        logger.debug("Saved %d artist entries to genre cache at %s", len(self._cache), self.cache_path)

    def _fetch_genres(self, artist: str) -> tuple[str, ...] | None:
        if not self.search_enabled:
            logger.debug("Skipping MusicBrainz lookup for %r because cached-only mode is enabled", artist)
            return None
        if self.config is None:
            logger.debug("Skipping MusicBrainz lookup for %r because no configuration is available", artist)
            return None
        if self._rate_limited:
            logger.debug("Skipping MusicBrainz lookup for %r after a previous 503 response", artist)
            return None

        if self._last_request_at is not None:
            elapsed = time.monotonic() - self._last_request_at
            delay = REQUEST_INTERVAL_SECONDS - elapsed
            if delay > 0:
                logger.debug("Waiting %.3f seconds before MusicBrainz lookup for %r", delay, artist)
                time.sleep(delay)
            self._last_request_at = time.monotonic()
        else:
            self._last_request_at = time.monotonic()

        logger.debug("Requesting MusicBrainz artist genres for %r", artist)
        try:
            response = httpx.get(
                MUSICBRAINZ_SEARCH_URL,
                params={"query": f"artist:{artist}", "fmt": "json", "limit": 1},
                headers={"User-Agent": self.config.user_agent},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()
            logger.debug("MusicBrainz returned HTTP %d for %r", response.status_code, artist)
            payload = response.json()
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 503:
                self._rate_limited = True
                logger.debug("Pausing further MusicBrainz lookups after HTTP 503")
            logger.warning("MusicBrainz lookup failed for %r: %s", artist, error)
            return None
        except (httpx.HTTPError, ValueError) as error:
            logger.debug("MusicBrainz response could not be retrieved or decoded for %r", artist, exc_info=True)
            logger.warning("MusicBrainz lookup failed for %r: %s", artist, error)
            return None

        if not isinstance(payload, dict):
            logger.debug("MusicBrainz response for %r was %s, expected an object", artist, type(payload).__name__)
            return ()
        matches = payload.get("artists")
        if not isinstance(matches, list) or not matches or not isinstance(matches[0], dict):
            logger.debug("MusicBrainz returned no usable artist match for %r", artist)
            return ()

        artist_data = matches[0]
        tags = artist_data.get("genres") or artist_data.get("tags", [])
        if not isinstance(tags, list):
            logger.debug("MusicBrainz returned invalid genre data for %r: %s", artist, type(tags).__name__)
            return ()
        genres = tuple(
            dict.fromkeys(
                tag["name"]
                for tag in tags
                if isinstance(tag, dict) and isinstance(tag.get("name"), str)
            )
        )
        logger.debug("Found %d distinct genres for %r", len(genres), artist)
        return genres

    def genres_for(self, artist: str) -> tuple[str, ...]:
        if artist in self._cache:
            logger.debug("Genre cache hit for %r (%d genres)", artist, len(self._cache[artist]))
            return self._cache[artist]
        logger.debug("Genre cache miss for %r", artist)
        genres = self._fetch_genres(artist)
        if genres is None:
            logger.debug("Leaving %r uncached because the lookup failed or was skipped", artist)
            return ()
        self._cache[artist] = genres
        self._save_cache()
        return self._cache[artist]

    def enrich_artists(self, artists: Iterable[str]) -> dict[str, tuple[str, ...]]:
        unique_artists = dict.fromkeys(artists)
        logger.debug("Enriching %d unique artists", len(unique_artists))
        return {artist: self.genres_for(artist) for artist in unique_artists}