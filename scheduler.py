"""The watch loop.

Design note: this is a *foreground* poller, not a background daemon. A real
always-on alarm would be an OS-level service (launchd / systemd timer / Task
Scheduler) or use APScheduler. That's out of scope for a 30-minute build and,
more importantly, is undemonstrable in a screen recording -- a foreground
`run` command that you can watch fire is the right call here.

The "which alarms are due right now" decision is factored into the pure
`due_alarms()` function so it can be unit-tested; the loop around it only owns
timing, dedupe, and the interactive snooze/dismiss.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from .alarm import Alarm
from .ring import ring as default_ring
from .store import AlarmStore


def due_alarms(alarms: list[Alarm], now: datetime) -> list[Alarm]:
    """Pure: the enabled alarms that should fire during `now`'s minute."""
    out = []
    for a in alarms:
        if not a.enabled:
            continue
        if a.hour != now.hour or a.minute != now.minute:
            continue
        if a.is_recurring and now.weekday() not in a.days:
            continue
        out.append(a)
    return out


def _prompt_snooze_or_dismiss(alarm: Alarm, ring_fn, snooze_minutes: int,
                              now_fn) -> Alarm | None:
    """Ring and block for user input. Returns a transient snooze alarm or None."""
    label = alarm.label or "(no label)"
    print(f"\n\u23f0  ALARM  {alarm.hour:02d}:{alarm.minute:02d}  \u2014  {label}")
    ring_fn()
    while True:
        try:
            choice = input(f"   [d]ismiss  |  [s]nooze {snooze_minutes}m  > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return None
        if choice in ("", "d", "dismiss"):
            return None
        if choice in ("s", "snooze"):
            at = now_fn() + timedelta(minutes=snooze_minutes)
            print(f"   snoozed until {at:%H:%M}")
            return Alarm(hour=at.hour, minute=at.minute,
                         label=f"{alarm.label or 'alarm'} (snoozed)")
        ring_fn()


def run_loop(store: AlarmStore, *, poll: float = 1.0, snooze_minutes: int = 5,
             now_fn=datetime.now, ring_fn=default_ring, _max_ticks: int | None = None,
             sleep_fn=None) -> None:
    """Watch the clock and ring due alarms until interrupted.

    `_max_ticks` and `sleep_fn` exist only to make the loop drivable in tests.
    """
    import time
    sleep_fn = sleep_fn or time.sleep

    alarms = store.load()
    transient: list[Alarm] = []
    fired: set[tuple[str, str]] = set()

    active = sum(a.enabled for a in alarms)
    print(f"pyalarm \u2014 watching {active} enabled alarm(s). Ctrl-C to stop.")
    if active:
        nxt = min((a.next_occurrence(now_fn()) for a in alarms if a.enabled))
        print(f"next: {nxt:%a %d %b %H:%M}")

    ticks = 0
    try:
        while _max_ticks is None or ticks < _max_ticks:
            ticks += 1
            now = now_fn().replace(second=0, microsecond=0)
            minute_key = now.strftime("%Y-%m-%dT%H:%M")

            for alarm, is_transient in (
                [(a, False) for a in alarms] + [(a, True) for a in transient]
            ):
                if alarm not in due_alarms([alarm], now):
                    continue
                if (alarm.id, minute_key) in fired:
                    continue
                fired.add((alarm.id, minute_key))

                snooze = _prompt_snooze_or_dismiss(alarm, ring_fn, snooze_minutes, now_fn)
                if snooze is not None:
                    transient.append(snooze)

                if is_transient:
                    alarm.enabled = False           # a snooze fires once
                elif not alarm.is_recurring:
                    alarm.enabled = False            # one-off consumed
                    store.save(alarms)               # persist the state change

            sleep_fn(poll)
    except KeyboardInterrupt:
        print("\nstopped.")
