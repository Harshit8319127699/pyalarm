"""Domain model for an alarm.

This module is intentionally pure: no file or console I/O, no `datetime.now()`
called internally. The only "hard" logic here -- computing the next time an
alarm should fire -- takes `now` as an argument so it can be unit-tested
deterministically. That injectability is the main design decision in this file.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, time as dtime
import uuid

# Weekday convention matches datetime.weekday(): Monday=0 ... Sunday=6
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass
class Alarm:
    hour: int
    minute: int
    label: str = ""
    # days empty  -> one-off: fires at the next occurrence of this time, then disables
    # days present -> recurring on those weekdays (0=Mon .. 6=Sun)
    days: list[int] = field(default_factory=list)
    enabled: bool = True
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    def __post_init__(self) -> None:
        if not (0 <= self.hour <= 23):
            raise ValueError(f"hour must be 0-23, got {self.hour}")
        if not (0 <= self.minute <= 59):
            raise ValueError(f"minute must be 0-59, got {self.minute}")
        for d in self.days:
            if not (0 <= d <= 6):
                raise ValueError(f"day must be 0-6 (Mon-Sun), got {d}")
        self.days = sorted(set(self.days))

    @property
    def is_recurring(self) -> bool:
        return len(self.days) > 0

    def next_occurrence(self, now: datetime) -> datetime:
        """The next datetime strictly after `now` at which this alarm fires."""
        target = dtime(self.hour, self.minute)
        if not self.is_recurring:
            candidate = datetime.combine(now.date(), target)
            if candidate <= now:
                candidate += timedelta(days=1)
            return candidate
        # Recurring: scan today..+7 days for the soonest matching weekday/time.
        for offset in range(8):
            day = now + timedelta(days=offset)
            if day.weekday() in self.days:
                candidate = datetime.combine(day.date(), target)
                if candidate > now:
                    return candidate
        raise RuntimeError("unreachable: recurring alarm has no next occurrence")

    def human_days(self) -> str:
        if not self.is_recurring:
            return "once"
        if self.days == [0, 1, 2, 3, 4]:
            return "weekdays"
        if self.days == [5, 6]:
            return "weekends"
        if self.days == [0, 1, 2, 3, 4, 5, 6]:
            return "daily"
        return ",".join(WEEKDAY_NAMES[d] for d in self.days)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Alarm":
        return cls(**d)
