"""Execution trace of a script run: one JSON line appended to `$HARNESS_TRACE_DIR/<plugin>.jsonl`.

When the variable is unset or empty nothing is written and nothing is created. A trace that cannot be written is
dropped: the script's exit status and output stay the same. An event holds names, times and the outcome only.

Every skill folder with scripts carries the same copy of this file.

Usage, in a script's entry point:

    if __name__ == "__main__":
        from trace_event import traced
        sys.exit(traced("adr", __file__, main))
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

TRACE_VAR = "HARNESS_TRACE_DIR"
PLUGIN_ROOT = Path(__file__).resolve().parents[3]
MANIFEST = Path(".claude-plugin") / "plugin.json"


def outcome_of(code: int | None) -> str:
    """Exit status to outcome: 0 ran and succeeded, 1 ran and found problems, anything else could not run."""
    if code in (0, None):
        return "ok"
    return "failed" if code == 1 else "not_run"


def plugin_identity(root: Path = PLUGIN_ROOT) -> tuple[str, str] | None:
    """(name, version) from the plugin manifest; None when the script runs outside the plugin."""
    try:
        manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
        name, version = manifest["name"], manifest["version"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (name, version) if isinstance(name, str) and isinstance(version, str) and name and version else None


def _utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def write_event(event: dict, environ: dict | None = None) -> bool:
    """Append one event, whole, in a single write; True when it was written."""
    folder = (os.environ if environ is None else environ).get(TRACE_VAR, "")
    if not folder or not os.path.isabs(folder):
        return False
    try:
        Path(folder).mkdir(parents=True, exist_ok=True)
        line = (json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8")
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0)
        descriptor = os.open(os.path.join(folder, f"{event['plugin']}.jsonl"), flags, 0o644)
        try:
            os.write(descriptor, line)
        finally:
            os.close(descriptor)
    except (OSError, TypeError, ValueError):
        return False
    return True


def traced(skill: str, script_file: str, main: Callable[[], int | None],
           outcome: Callable[[int | None], str] = outcome_of, environ: dict | None = None,
           root: Path = PLUGIN_ROOT) -> int | None:
    """Run `main` and record its run; return its exit status unchanged."""
    env = os.environ if environ is None else environ
    if not env.get(TRACE_VAR):
        return main()
    started, clock = datetime.now(timezone.utc), time.monotonic()
    code: int | None = 1
    try:
        code = main()
        return code
    except SystemExit as stop:
        code = stop.code if isinstance(stop.code, int) or stop.code is None else 1
        raise
    finally:
        _record(skill, script_file, root, started, clock, outcome(code), env)


def _record(skill: str, script_file: str, root: Path, started: datetime, clock: float, result: str,
            env: dict) -> None:
    identity = plugin_identity(root)
    if identity is None:
        return
    try:
        script = Path(script_file).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return
    write_event({
        "plugin": identity[0],
        "version": identity[1],
        "skill": skill,
        "script": script,
        "start": _utc(started),
        "duration_ms": int((time.monotonic() - clock) * 1000),
        "outcome": result,
    }, env)
