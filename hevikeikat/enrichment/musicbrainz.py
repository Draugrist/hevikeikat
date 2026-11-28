import json
from dataclasses import dataclass
from json import JSONDecodeError
from pathlib import Path
from collections.abc import Iterable


DEFAULT_CACHE_PATH = Path(__file__).parent.parent / "data" / "artists.json"
MOCK_GENRES = ("Rock",)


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
    def __init__(self, config: MusicBrainzConfig, cache_path: Path = DEFAULT_CACHE_PATH) -> None:
        self.config = config
        self.cache_path = cache_path
        self._cache = self._load_cache()

    def _load_cache(self) -> dict[str, tuple[str, ...]]:
        try:
            values = json.loads(self.cache_path.read_text(encoding="utf-8"))
        except (OSError, JSONDecodeError):
            return {}
        if not isinstance(values, dict):
            return {}
        return {
            artist: tuple(genres)
            for artist, genres in values.items()
            if isinstance(artist, str)
            and isinstance(genres, list)
            and all(isinstance(genre, str) for genre in genres)
        }

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(
            json.dumps(self._cache, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def _fetch_genres(self, artist: str) -> tuple[str, ...]:
        """Return a placeholder until the MusicBrainz request is implemented."""
        return MOCK_GENRES

    def genres_for(self, artist: str) -> tuple[str, ...]:
        if artist not in self._cache:
            self._cache[artist] = self._fetch_genres(artist)
            self._save_cache()
        return self._cache[artist]

    def enrich_artists(self, artists: Iterable[str]) -> dict[str, tuple[str, ...]]:
        return {artist: self.genres_for(artist) for artist in dict.fromkeys(artists)}