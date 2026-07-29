# pyalarm

A tiny, dependency-free command-line alarm clock. Stdlib only; alarms persist
to a small JSON file between runs.

> Built as a timeboxed engineering exercise. The reasoning behind the design —
> requirements, scope boundaries, and trade-offs — lives in **[DESIGN.md](DESIGN.md)**.

## Install

```bash
git clone <your-repo-url> && cd pyalarm
pip install -e .            # exposes the `pyalarm` command
# or run without installing:  python -m pyalarm ...
```

Requires Python 3.9+. No runtime dependencies. Tests need `pytest`
(`pip install -e ".[dev]"`).

## Usage

```bash
pyalarm add 7:30am -l "wake up" -d weekdays   # recurring on Mon–Fri
pyalarm add 22:00  -l "bedtime"  -d daily
pyalarm add 14:15                              # one-off (next 14:15)
pyalarm list                                   # show alarms + next fire time
pyalarm disable <id>                           # keep it, but silence it
pyalarm enable  <id>
pyalarm rm      <id>
pyalarm run                                    # watch the clock and ring
pyalarm run --snooze 10                        # 10-minute snooze
```

**Time formats:** `07:30`, `7:30am`, `19:05`, `9pm`, `7`.
**Days:** `mon,wed,fri` · `weekdays` · `weekends` · `daily` · omit for one-off.

When an alarm fires during `run`, it rings and prompts `[d]ismiss / [s]nooze`.
One-off alarms disable themselves after firing; recurring ones roll to their
next occurrence.

Alarms are stored at `~/.config/pyalarm/alarms.json` (override with
`PYALARM_HOME` or `XDG_CONFIG_HOME`).

## Layout

```
pyalarm/
  alarm.py       # domain model + next-occurrence math (pure, no I/O)
  parsing.py     # time/day string parsing
  store.py       # JSON persistence (atomic writes)
  ring.py        # the ringer (native player → terminal-bell fallback)
  scheduler.py   # pure due-check + foreground watch loop
  cli.py         # argparse + dispatch
tests/           # pytest suite
```

## Tests

```bash
pytest -q
```

## Known limitations

Foreground-only (no background daemon), local time only, and audio degrades to
the terminal bell where no native player is found. See DESIGN.md §3–§5.
