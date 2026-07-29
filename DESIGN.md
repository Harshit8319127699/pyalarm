# Design notes

This is the thinking that came *before* the code. The brief was deliberately
open ("decide what to build"), so the first job was to define the problem and
draw a scope boundary, not to start typing.

## 1. Problem definition

An alarm clock has one irreducible job: **at a chosen time, make a noise the
user can't ignore.** Everything else (labels, recurrence, snooze, persistence)
is convenience around that core. So the build is organised around that core
rather than around a feature checklist.

### Requirements I chose to hit
- Set an alarm for a time, with an optional label.
- One-off *and* recurring alarms (weekdays / weekends / daily / specific days).
- List, remove, enable/disable (disable-without-delete is the common real need).
- A foreground `run` command that watches the clock and rings.
- Snooze / dismiss when it rings.
- Survive a restart (persistence).

### Explicit non-goals (scope control)
- **No background daemon / OS service.** A truly always-on alarm belongs to
  launchd / systemd timers / Task Scheduler, or a lib like APScheduler. That's
  the right production answer and the wrong answer for a 30-minute build — and
  it's invisible in a screen recording. A foreground `run` loop is honest and
  demonstrable.
- **No timezones.** Local system time only.
- **No packaged audio asset / GUI notifications.** See the ringer trade below.

## 2. Architecture

Deliberate separation so the interesting logic is isolated and testable:

| module | responsibility | I/O? |
|---|---|---|
| `alarm.py` | domain model + next-occurrence math | none (pure) |
| `parsing.py` | human time/day strings → normalized values | none |
| `store.py` | JSON load/save | file |
| `ring.py` | make the sound | side effect |
| `scheduler.py` | pure `due_alarms()` + the watch loop | console |
| `cli.py` | argparse + dispatch | console |

The rule that paid off: **the domain never calls `datetime.now()` itself.**
`next_occurrence(now)` and `due_alarms(alarms, now)` both take the clock as an
argument, which makes the only genuinely tricky logic fully unit-testable with
a frozen clock instead of `sleep()`-based flakiness.

## 3. Key decisions & trade-offs

- **Persistence = a JSON file, not a DB.** Data is tiny and human-readable;
  zero dependencies. Writes go temp-file → `os.replace` so a crash mid-write
  can't corrupt the existing list.
- **Ringing is the honest weak spot.** Portable sound with zero deps is
  awkward, so the ringer *degrades gracefully*: try a native player
  (`afplay` / `winsound` / `paplay`) if present, else fall back to the terminal
  bell. A production build would take an audio dependency and ship a sound; not
  worth it here. It's one swappable function, so tests inject a no-op.
- **Foreground poll loop** over precise sleep-until-next. Polling once a second
  is trivially correct and drift-tolerant; the efficiency of sleeping exactly
  until the next event isn't worth the wake-on-change complexity at this scale.
  A `(alarm_id, minute)` fired-set prevents double-firing within a minute.
- **Snooze** is modelled as a transient in-memory one-off alarm N minutes out —
  never persisted, fires once. Keeps the persisted set clean.
- **argparse (stdlib)** over click/typer to stay at zero runtime dependencies.

## 4. Validation

`pytest` covers the parts where I could actually be wrong: the next-occurrence
edge cases (time already passed, recurring-today-but-passed wrapping to next
week, multi-day nearest-future), time parsing (12h/24h/midnight/noon/invalid),
`due_alarms` filtering, and a store round-trip. The interactive loop was
verified by driving it with a fake clock + scripted input.

## 5. If I had more time
Real audio asset; `snooze`/`edit` as first-class commands; an OS-service
installer for true background operation; timezone-aware alarms; richer recurrence.
