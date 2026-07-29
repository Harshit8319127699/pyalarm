"""Persistence layer: a plain JSON file, no database (per the constraints).

JSON was chosen over a DB because the data is tiny, human-readable, trivially
inspectable, and needs zero dependencies. Writes go through a temp file +
os.replace so a crash mid-write can't corrupt the existing alarm list.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .alarm import Alarm


def default_store_path() -> Path:
    """Where alarms live. Overridable via PYALARM_HOME (handy for tests/demos)."""
    if base := os.environ.get("PYALARM_HOME"):
        return Path(base) / "alarms.json"
    if xdg := os.environ.get("XDG_CONFIG_HOME"):
        return Path(xdg) / "pyalarm" / "alarms.json"
    return Path.home() / ".config" / "pyalarm" / "alarms.json"


class AlarmStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else default_store_path()

    def load(self) -> list[Alarm]:
        if not self.path.exists():
            return []
        with self.path.open("r", encoding="utf-8") as f:
            return [Alarm.from_dict(d) for d in json.load(f)]

    def save(self, alarms: list[Alarm]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        with tmp.open("w", encoding="utf-8") as f:
            json.dump([a.to_dict() for a in alarms], f, indent=2)
        os.replace(tmp, self.path)  # atomic on the same filesystem
