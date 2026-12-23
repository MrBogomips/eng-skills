#!/usr/bin/env python3
"""Execution trace of a skill's own run, when the harness names a folder for traces.

    record_run.py start --skill NAME
    record_run.py end   --skill NAME --started STAMP --outcome {ok|failed|not_run} [--mode WORD]

`start` prints the time the run began; the skill gives it back to `end`, which appends one event to
`<plugin>.jsonl` in the folder named by the environment variable HARNESS_TRACE_DIR. Without that variable, or when
it is not an absolute path, `start` prints nothing, which tells the skill there is no run to record, and `end`
writes nothing. An event holds names, times and the outcome only.

The exit status is always 0: a trace never changes the run it describes. An event that cannot be written is
dropped, and a wrong argument is reported on standard error.

Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

VARIABLE = "HARNESS_TRACE_DIR"
PLUGIN_ROOT = Path(__file__).resolve().parents[1]
STAMP = "%Y-%m-%dT%H:%M:%SZ"
WORD = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
OUTCOMES = ("ok", "failed", "not_run")


class Dropped(Exception):
    """The event cannot be written; the reason goes to standard error."""


def event_of(args: argparse.Namespace, now: datetime) -> dict:
    """The event of a run that ends now. Raises Dropped on a value that must not reach the trace."""
    if not WORD.fullmatch(args.skill) or not (PLUGIN_ROOT / "skills" / args.skill / "SKILL.md").is_file():
        raise Dropped(f"{args.skill!r} is not a skill of this plugin")
    if args.outcome not in OUTCOMES:
        raise Dropped(f"the outcome is one of {', '.join(OUTCOMES)}")
    if args.mode and not WORD.fullmatch(args.mode):
        raise Dropped("the mode is one lowercase word")
    try:
        started = datetime.strptime(args.started, STAMP).replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise Dropped("--started is the stamp printed by `start`") from exc
    elapsed = (now - started).total_seconds()
    if elapsed < 0:
        raise Dropped("--started is in the future")
    manifest = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    event = {"plugin": manifest["name"], "version": manifest["version"], "skill": args.skill,
             "start": args.started, "duration_ms": int(elapsed * 1000), "outcome": args.outcome}
    if args.mode:
        event["mode"] = args.mode
    return event


def append(folder: str, event: dict) -> None:
    """One binary write on a file opened for appending: parallel runs do not mix their lines."""
    os.makedirs(folder, exist_ok=True)
    flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0)
    fd = os.open(os.path.join(folder, f"{event['plugin']}.jsonl"), flags, 0o644)
    try:
        os.write(fd, (json.dumps(event, separators=(", ", ": ")) + "\n").encode("utf-8"))
    finally:
        os.close(fd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("moment", choices=["start", "end"])
    parser.add_argument("--skill", required=True)
    parser.add_argument("--started", default="")
    parser.add_argument("--outcome", default="")
    parser.add_argument("--mode", default="")
    try:
        args = parser.parse_args(argv)
    except SystemExit:  # argparse has already said why
        return 0
    now = datetime.now(timezone.utc)
    folder = os.environ.get(VARIABLE, "")
    if not folder or not os.path.isabs(folder):
        return 0
    if args.moment == "start":
        print(now.strftime(STAMP))
        return 0
    try:
        append(folder, event_of(args, now))
    except (Dropped, OSError, ValueError, KeyError) as exc:
        print(f"record_run: no trace written: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
