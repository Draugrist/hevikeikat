import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

from hevikeikat.enrichment.musicbrainz import (
    GenreEnricher,
    MusicBrainzConfig,
    load_musicbrainz_config,
)


class GenreEnricherTests(unittest.TestCase):
    def test_fetches_genres_with_configured_user_agent_and_caches_them(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            enricher = GenreEnricher(MusicBrainzConfig("fan@example.com", "1.2.3"), cache_path)
            response = httpx.Response(
                200,
                json={"artists": [{"genres": [{"name": "Metal"}, {"name": "Rock"}]}]},
                request=httpx.Request("GET", "https://musicbrainz.org/ws/2/artist/"),
            )

            with patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response) as get:
                self.assertEqual(enricher.genres_for("Example Band"), ("Metal", "Rock"))
                self.assertEqual(enricher.genres_for("Example Band"), ("Metal", "Rock"))

            get.assert_called_once_with(
                "https://musicbrainz.org/ws/2/artist/",
                params={"query": "artist:Example Band", "fmt": "json", "limit": 1},
                headers={"User-Agent": "HevikeikatApp/1.2.3 ( fan@example.com )"},
                timeout=10.0,
            )

            self.assertEqual(
                json.loads(cache_path.read_text(encoding="utf-8")),
                {"Example Band": ["Metal", "Rock"]},
            )

    def test_prefers_lastfm_when_api_key_is_configured(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            config = MusicBrainzConfig("fan@example.com", "1.2.3", "lastfm-key")
            enricher = GenreEnricher(config, cache_path)
            response = httpx.Response(
                200,
                json={"toptags": {"tag": [{"name": "indie"}, {"name": "rock"}, {"name": "indie"}]}},
                request=httpx.Request("GET", "https://ws.audioscrobbler.com/2.0/"),
            )

            with patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response) as get:
                self.assertEqual(enricher.genres_for("Example Band"), ("indie", "rock"))
                self.assertEqual(enricher.genres_for("Example Band"), ("indie", "rock"))

            get.assert_called_once_with(
                "https://ws.audioscrobbler.com/2.0/",
                params={
                    "method": "artist.gettoptags",
                    "artist": "Example Band",
                    "api_key": "lastfm-key",
                    "format": "json",
                },
                headers={"User-Agent": "HevikeikatApp/1.2.3 ( fan@example.com )"},
                timeout=10.0,
            )
            self.assertEqual(
                json.loads(cache_path.read_text(encoding="utf-8")),
                {"Example Band": ["indie", "rock"]},
            )

    def test_does_not_cache_lastfm_api_errors(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            enricher = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3", "lastfm-key"),
                cache_path,
            )
            response = httpx.Response(
                200,
                json={"error": 10, "message": "Invalid API key"},
                request=httpx.Request("GET", "https://ws.audioscrobbler.com/2.0/"),
            )

            with patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response):
                self.assertEqual(enricher.genres_for("Example Band"), ())

            self.assertFalse(cache_path.exists())

    def test_caches_lastfm_artist_not_found_across_runs(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            enricher = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3", "lastfm-key"),
                cache_path,
            )
            response = httpx.Response(
                200,
                json={"error": 6, "message": "The artist you supplied could not be found"},
                request=httpx.Request("GET", "https://ws.audioscrobbler.com/2.0/"),
            )

            with patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response) as get:
                self.assertEqual(enricher.genres_for("R4VITY-bingo"), ())
            get.assert_called_once()
            self.assertEqual(
                json.loads(cache_path.read_text(encoding="utf-8")),
                {"R4VITY-bingo": {"status": "not_found", "provider": "lastfm"}},
            )

            next_run = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3", "lastfm-key"),
                cache_path,
            )
            with patch("hevikeikat.enrichment.musicbrainz.httpx.get") as retry:
                self.assertEqual(next_run.genres_for("R4VITY-bingo"), ())
            retry.assert_not_called()

    def test_logs_cache_miss_and_hit_at_debug_level(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            enricher = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3"),
                Path(directory) / "artists.json",
            )
            response = httpx.Response(
                200,
                json={"artists": [{"genres": [{"name": "Metal"}]}]},
                request=httpx.Request("GET", "https://musicbrainz.org/ws/2/artist/"),
            )

            with (
                patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response),
                self.assertLogs("hevikeikat.enrichment.musicbrainz", level="DEBUG") as captured,
            ):
                enricher.genres_for("Example Band")
                enricher.genres_for("Example Band")

        self.assertIn("Genre cache miss for 'Example Band'", captured.output[0])
        self.assertTrue(any("Genre cache hit for 'Example Band'" in message for message in captured.output))

    def test_waits_between_requests(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            enricher = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3"),
                Path(directory) / "artists.json",
            )
            response = httpx.Response(
                200,
                json={"artists": []},
                request=httpx.Request("GET", "https://musicbrainz.org/ws/2/artist/"),
            )

            with (
                patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response) as get,
                patch("hevikeikat.enrichment.musicbrainz.time.monotonic", side_effect=[10.0, 10.25, 11.0]),
                patch("hevikeikat.enrichment.musicbrainz.time.sleep") as sleep,
            ):
                self.assertEqual(enricher.genres_for("First Band"), ())
                self.assertEqual(enricher.genres_for("Second Band"), ())

            sleep.assert_called_once_with(0.95)
            self.assertEqual(get.call_count, 2)

    def test_waits_between_lastfm_requests(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            enricher = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3", "lastfm-key"),
                Path(directory) / "artists.json",
            )
            response = httpx.Response(
                200,
                json={"toptags": {"tag": []}},
                request=httpx.Request("GET", "https://ws.audioscrobbler.com/2.0/"),
            )

            with (
                patch("hevikeikat.enrichment.musicbrainz.httpx.get", return_value=response) as get,
                patch("hevikeikat.enrichment.musicbrainz.time.monotonic", side_effect=[10.0, 10.25, 11.0]),
                patch("hevikeikat.enrichment.musicbrainz.time.sleep") as sleep,
            ):
                self.assertEqual(enricher.genres_for("First Band"), ())
                self.assertEqual(enricher.genres_for("Second Band"), ())

            sleep.assert_called_once_with(0.95)
            self.assertEqual(get.call_count, 2)

    def test_does_not_cache_failed_musicbrainz_request(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            enricher = GenreEnricher(MusicBrainzConfig("fan@example.com", "1.2.3"), cache_path)

            with patch(
                "hevikeikat.enrichment.musicbrainz.httpx.get",
                side_effect=httpx.ConnectError("offline"),
            ):
                self.assertEqual(enricher.genres_for("Example Band"), ())

            self.assertFalse(cache_path.exists())

    def test_stops_lookups_after_service_unavailable_response(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            enricher = GenreEnricher(
                MusicBrainzConfig("fan@example.com", "1.2.3"),
                Path(directory) / "artists.json",
            )
            response = httpx.Response(
                503,
                request=httpx.Request("GET", "https://musicbrainz.org/ws/2/artist/"),
            )

            with patch(
                "hevikeikat.enrichment.musicbrainz.httpx.get",
                return_value=response,
            ) as get:
                self.assertEqual(enricher.genres_for("First Band"), ())
                self.assertEqual(enricher.genres_for("Second Band"), ())

            get.assert_called_once()

    def test_builds_user_agent_from_config_file(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "config.json"
            config_path.write_text(
                '{"contact_email":"fan@example.com","version":"2.0.1","lastfm_api_key":"lastfm-key"}',
                encoding="utf-8",
            )

            config = load_musicbrainz_config(config_path)

        self.assertEqual(config.user_agent, "HevikeikatApp/2.0.1 ( fan@example.com )")
        self.assertEqual(config.lastfm_api_key, "lastfm-key")

    def test_skip_mode_returns_cached_genres_without_network_request(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            cache_path = Path(directory) / "artists.json"
            cache_path.write_text('{"Example Band": ["Rock"]}', encoding="utf-8")
            enricher = GenreEnricher(None, cache_path, search_enabled=False)

            with patch("hevikeikat.enrichment.musicbrainz.httpx.get") as get:
                self.assertEqual(enricher.genres_for("Example Band"), ("Rock",))
                self.assertEqual(enricher.genres_for("Missing Band"), ())

            get.assert_not_called()


if __name__ == "__main__":
    unittest.main()