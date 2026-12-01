import json
from datetime import date, time
from pathlib import Path

import httpx

from .base import Event


DEFAULT_STATIC_PATH = Path(__file__).parent.parent / "data" / "static.json"


class StaticCollector:
    venue = "Static events"

    def __init__(self, path: Path = DEFAULT_STATIC_PATH) -> None:
        self.path = path

    def collect(self, client: httpx.Client) -> list[Event]:
        values = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(values, list):
            raise ValueError(f"Expected a list of events in {self.path}")

        return [
            Event(
                date=date.fromisoformat(value["date"]),
                venue=value["venue"],
                url=value["url"],
                artists=tuple(value["artists"]),
                start_time=time.fromisoformat(value["start_time"])
                if value.get("start_time") is not None
                else None,
                title=value.get("title"),
            )
            for value in values
        ]