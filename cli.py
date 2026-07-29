"""Thin CLI layer: parse args, dispatch to the store/scheduler, print results.

Uses argparse from the stdlib rather than click/typer to keep the tool at
zero runtime dependencies. For a bigger tool typer would give nicer DX; for a
six-command utility the trade isn't worth a dependency.
"""
from __future__ import annotations

import argparse
from datetime import datetime

from .alarm import Alarm
from .parsing import parse_days, parse_time
from .scheduler import run_loop
from .store import AlarmStore


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pyalarm", description="A tiny CLI alarm clock.")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("add", help="add an alarm")
    a.add_argument("time", help="e.g. 07:30, 7:30am, 19:05")
    a.add_argument("-l", "--label", default="", help="label / message")
    a.add_argument("-d", "--days", default=None,
                   help="mon,wed,fri | weekdays | weekends | daily  (omit = one-off)")

    sub.add_parser("list", help="list alarms")

    for name, help_ in (("rm", "remove"), ("enable", "enable"), ("disable", "disable")):
        sp = sub.add_parser(name, help=f"{help_} an alarm by id")
        sp.add_argument("id")

    r = sub.add_parser("run", help="watch and ring alarms (foreground)")
    r.add_argument("--snooze", type=int, default=5, help="snooze length in minutes")
    return p


def _find(alarms: list[Alarm], alarm_id: str) -> Alarm:
    for a in alarms:
        if a.id == alarm_id:
            return a
    raise SystemExit(f"no alarm with id {alarm_id!r}")


def cmd_add(store: AlarmStore, args) -> None:
    hour, minute = parse_time(args.time)
    alarm = Alarm(hour=hour, minute=minute, label=args.label, days=parse_days(args.days))
    alarms = store.load()
    alarms.append(alarm)
    store.save(alarms)
    print(f"added {alarm.id}  {hour:02d}:{minute:02d}  {alarm.human_days()}"
          + (f"  \u2014 {alarm.label}" if alarm.label else ""))


def cmd_list(store: AlarmStore, _args, now_fn=datetime.now) -> None:
    alarms = store.load()
    if not alarms:
        print("no alarms yet.  add one:  pyalarm add 07:30 -l 'wake up' -d weekdays")
        return
    now = now_fn()
    alarms.sort(key=lambda a: a.next_occurrence(now))
    print(f"{'ID':<9}{'TIME':<7}{'WHEN':<11}{'NEXT':<18}{'ON':<5}LABEL")
    for a in alarms:
        nxt = a.next_occurrence(now).strftime("%a %d %b %H:%M")
        on = "yes" if a.enabled else "no"
        print(f"{a.id:<9}{a.hour:02d}:{a.minute:02d}  {a.human_days():<11}{nxt:<18}{on:<5}{a.label}")


def _mutate(store: AlarmStore, alarm_id: str, fn, verb: str) -> None:
    alarms = store.load()
    if verb == "removed":
        target = _find(alarms, alarm_id)
        alarms = [a for a in alarms if a.id != alarm_id]
    else:
        target = _find(alarms, alarm_id)
        fn(target)
    store.save(alarms)
    print(f"{verb} {target.id}  {target.hour:02d}:{target.minute:02d}")


def main(argv=None) -> None:
    args = build_parser().parse_args(argv)
    store = AlarmStore()
    if args.command == "add":
        cmd_add(store, args)
    elif args.command == "list":
        cmd_list(store, args)
    elif args.command == "rm":
        _mutate(store, args.id, lambda a: None, "removed")
    elif args.command == "enable":
        _mutate(store, args.id, lambda a: setattr(a, "enabled", True), "enabled")
    elif args.command == "disable":
        _mutate(store, args.id, lambda a: setattr(a, "enabled", False), "disabled")
    elif args.command == "run":
        run_loop(store, snooze_minutes=args.snooze)


if __name__ == "__main__":
    main()
