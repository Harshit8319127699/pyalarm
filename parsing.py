"""Parsing of human time/day input into normalized values.

Kept separate from the domain model so the model stays free of string handling.
"""
from __future__ import annotations

import re

_TIME_RE = re.compile(r"(\d{1,2})(?::(\d{2}))?(am|pm)?$")

_DAY_ALIASES = {
    "mon": 0, "monday": 0,
    "tue": 1, "tues": 1, "tuesday": 1,
    "wed": 2, "weds": 2, "wednesday": 2,
    "thu": 3, "thur": 3, "thurs": 3, "thursday": 3,
    "fri": 4, "friday": 4,
    "sat": 5, "saturday": 5,
    "sun": 6, "sunday": 6,
}


def parse_time(s: str) -> tuple[int, int]:
    """Accepts '07:30', '7:30', '7:30am', '19:05', '9pm', '7'. Returns (hour, minute)."""
    raw = s
    m = _TIME_RE.match(s.strip().lower().replace(" ", ""))
    if not m:
        raise ValueError(f"could not parse time {raw!r} (try 07:30, 7:30am, 19:05)")
    hour = int(m.group(1))
    minute = int(m.group(2) or 0)
    ampm = m.group(3)
    if ampm:
        if not (1 <= hour <= 12):
            raise ValueError(f"12-hour time needs hour 1-12, got {hour}")
        if ampm == "am":
            hour = 0 if hour == 12 else hour
        else:
            hour = 12 if hour == 12 else hour + 12
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"invalid time {raw!r}")
    return hour, minute


def parse_days(s: str | None) -> list[int]:
    """Accepts None/'' (one-off), 'weekdays', 'weekends', 'daily', or 'mon,wed,fri'."""
    if not s:
        return []
    s = s.strip().lower()
    if s in ("daily", "everyday", "all"):
        return [0, 1, 2, 3, 4, 5, 6]
    if s == "weekdays":
        return [0, 1, 2, 3, 4]
    if s == "weekends":
        return [5, 6]
    days: list[int] = []
    for part in s.split(","):
        part = part.strip()
        if part not in _DAY_ALIASES:
            raise ValueError(f"unknown day {part!r}")
        days.append(_DAY_ALIASES[part])
    return sorted(set(days))
