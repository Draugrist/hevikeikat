import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hevikeikat.enrichment.musicbrainz import (
    GenreEnricher,
    MusicBrainzConfig,
    load_musicbrainz_config,
)


class GenreEnricherTests(unittest.TestCase):
    def test_returns_mock_genre_and_persists_it_without_network_access(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            enricher = GenreEnricher(MusicBrainzConfig("fan@example.com", "1.2.3"), cache_path)

            with patch("httpx.Client", side_effect=AssertionError("network client must not be used")):
                self.assertEqual(enricher.genres_for("Example Band"), ("Rock",))

            self.assertEqual(
                json.loads(cache_path.read_text(encoding="utf-8")),
                {"Example Band": ["Rock"]},
            )
            cached = GenreEnricher(MusicBrainzConfig("fan@example.com", "1.2.3"), cache_path)
            with patch.object(cached, "_fetch_genres", side_effect=AssertionError("cache miss")):
                self.assertEqual(cached.genres_for("Example Band"), ("Rock",))

    def test_builds_user_agent_from_config_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(
                '{"contact_email":"fan@example.com","version":"2.0.1"}',
                encoding="utf-8",
            )

            config = load_musicbrainz_config(config_path)

        self.assertEqual(config.user_agent, "HevikeikatApp/2.0.1 ( fan@example.com )")


if __name__ == "__main__":
    unittest.main()