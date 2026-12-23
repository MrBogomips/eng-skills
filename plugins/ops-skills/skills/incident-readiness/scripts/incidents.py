#!/usr/bin/env python3
"""Checks of the incident-readiness skill, run from the project root.

    incidents.py runbooks    every alarm that wakes a person names a runbook that exists (OPS-I1)
    incidents.py actions     the actions of the analyses have an owner and a date (OPS-I3)
    incidents.py due         trials of runbooks and of the paging, and actions, that are late (OPS-I2, OPS-I3, OPS-I4)

The tailoring file, .ops-skills/incident-readiness.md (`--tailoring` for another path), says where the alert rules and
the analyses are. `due` depends on today's date (`--today` for another). Exit status: 0 passed, 1 failed, 2 not run. The
output ends with a findings block a script can read.

Requires Python 3.9 or later and PyYAML. The file is copied into projects alone, so the trace writer is inline and the
plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run
    yaml = None

TAILORING = ".ops-skills/incident-readiness.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.3.0"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "incident-readiness", "skills/incident-readiness/scripts/incidents.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
SEVERITY = {"OPS-I1": "high", "OPS-I2": "medium", "OPS-I3": "medium", "OPS-I4": "high"}
RULES = {"runbooks": ("OPS-I1",), "actions": ("OPS-I3",), "due": ("OPS-I2", "OPS-I3", "OPS-I4")}
LATE = "late."   # begins the names of the findings of `due`
TRY_DAYS, PAGE_DAYS = 180, 31   # used, with a notice, when the project gives no figure
NOBODY = re.compile(r"(?i)[\s\-\u2013\u2014?.*_]*|tbd|todo|none|n/a")
ISO_DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input or dependency."""


@dataclass(frozen=True)
class Finding:
    rule: str
    name: str   # what `known` matches, such as `runbook.<alarm>`
    where: str
    text: str
    waived_by: str | None = None


# ---------------------------------------------------------------- tailoring

def well_written(node, path: str, text: str, above: int = 1) -> None:
    """Refuse what YAML would take in silence: a key given twice, and a text cut at its comma."""
    if isinstance(node, yaml.SequenceNode):
        for item in node.value:
            well_written(item, path, text, above)
    elif isinstance(node, yaml.MappingNode):
        seen = set()
        for key, value in node.value:
            where = f"{path}:{key.start_mark.line + 1 + above}"
            if key.value in seen and isinstance(key.value, str):
                raise NotRun(f"{where}: a key is given twice")
            if node.flow_style and not value.value and ":" not in text[key.end_mark.index:value.end_mark.index]:
                raise NotRun(f"{where}: a text with a comma goes in quotes inside {{ }}")
            if isinstance(key.value, str):
                seen.add(key.value)
            well_written(value, path, text, above)


def tailoring(path: str) -> dict:
    """The front matter, and under the empty key the line of each entry."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise NotRun(f"no tailoring file at {path}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise NotRun(f"{path}: cannot be read as UTF-8 text ({type(exc).__name__})") from exc
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", text, re.DOTALL)
    try:
        tree = yaml.compose(match.group(1)) if match else None
        well_written(tree, path, match.group(1) if match else "")
        data = yaml.safe_load(match.group(1)) if match else None
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: a date that does not exist
        mark = getattr(exc, "problem_mark", None)  # never the parser's message, which can quote a value
        place = f"line {mark.line + 1}" if mark else type(exc).__name__
        raise NotRun(f"{path}: the front matter is not valid YAML ({place} of it)") from exc
    if not isinstance(data, dict):
        raise NotRun(f"{path}: no front matter with the project's values")
    lines = {"": f"{path}:1"}
    for key, value in tree.value:
        lines[key.value] = f"{path}:{key.start_mark.line + 2}"
        for i, node in enumerate(value.value if isinstance(value, yaml.SequenceNode) else []):
            lines[f"{key.value}.{i}"] = f"{path}:{node.start_mark.line + 2}"
    return {**data, "": lines}


def said(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value, least: float = 1e-9) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and least <= value < math.inf


def table(entry: dict, key: str) -> dict:
    return entry[key] if isinstance(entry.get(key), dict) else {}


def as_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def paths(value) -> list[str]:
    return [value] if said(value) else [v for v in value if said(v)] if isinstance(value, list) else []


def date_in(text: str) -> date | None:
    """The first date of a text that exists in the calendar."""
    return next(filter(None, map(as_date, ISO_DATE.findall(text))), None)


def days(section: dict, key: str, usual: int, notices: list[str]) -> int:
    if number(section.get("try_every_days"), 1):
        return int(section["try_every_days"])
    notices.append(f"`{key}.try_every_days` is not a number of days: {usual} was used")
    return usual


# ---------------------------------------------------------------- alarms and runbooks

@dataclass(frozen=True)
class Alarm:
    name: str
    where: str
    runbook: str


def line_of(text: str, name: str) -> int:
    match = re.search(rf"(?m)^[\s\-]*[\"']?alert[\"']?\s*:\s*[\"']?{re.escape(name)}[\"']?\s*(?:#.*)?$", text)
    return text.count("\n", 0, match.start()) + 1 if match else 1


def rules_in(path: str) -> list[tuple[dict, int]]:
    """The alert rules of a file in the format of Prometheus, with their lines."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
        documents = [d for d in yaml.safe_load_all(text) if isinstance(d, dict)]
    except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as exc:
        raise NotRun(f"the alert rules {path} cannot be read as YAML ({type(exc).__name__})") from exc
    groups = [g for d in documents for g in (d.get("groups") or table(d, "spec").get("groups") or []) if isinstance(g, dict)]
    rules = [r for g in groups for r in g.get("rules") or [] if isinstance(r, dict) and said(r.get("alert"))]
    if not rules:
        raise NotRun(f"{path} holds no alert rule in the format of Prometheus: list its alarms in `alarms.others`")
    return [(rule, line_of(text, rule["alert"])) for rule in rules]


def waking(data: dict) -> list[Alarm]:
    """The alarms that wake a person."""
    settings = table(data, "alarms")
    files, others, wakes = paths(settings.get("files")), settings.get("others") or [], table(settings, "wakes")
    if not files and not others:
        raise NotRun("tailoring: `alarms` gives `files`, the alert rules, or `others`, the alarms of another product")
    if files and not (wakes and all(isinstance(v, list) and v for v in wakes.values())):
        raise NotRun("tailoring: `alarms.wakes` gives a label and the list of its values that wake a person")
    if not isinstance(others, list) or not all(isinstance(o, dict) and said(o.get("name")) for o in others):
        raise NotRun("tailoring: every entry of `alarms.others` has a name")
    found = []
    for path in files:
        for rule, line in rules_in(path):
            if any(table(rule, "labels").get(label) in values for label, values in wakes.items()):
                runbook = table(rule, "annotations").get(settings.get("runbook", "runbook"))
                found.append(Alarm(rule["alert"], f"{path}:{line}", runbook.strip() if said(runbook) else ""))
    where = data[""].get("alarms", data[""][""])
    return found + [Alarm(o["name"], where, o["runbook"].strip() if said(o.get("runbook")) else "") for o in others]


def local(alarm: Alarm) -> str:
    """The runbook as a file of the project: empty when there is none, or when it is at a web address."""
    return "" if "://" in alarm.runbook or "{{" in alarm.runbook else alarm.runbook.split("#")[0].lstrip("/")


NOBODY_WOKEN = "no alarm wakes a person: `alarms.wakes` matches no rule"


def check_runbooks(data: dict, today: date) -> tuple[list[Finding], list[str]]:
    findings, notices, alarms = [], [], waking(data)
    for alarm in alarms:
        file = local(alarm)
        if not alarm.runbook:
            findings.append(Finding("OPS-I1", f"runbook.{alarm.name}", alarm.where,
                                    f"{alarm.name} wakes a person and names no runbook"))
        elif not file:
            notices.append(f"{alarm.name}: its runbook is not a file of the project, and nobody checked that it is there")
        elif not os.path.isfile(file):
            findings.append(Finding("OPS-I1", f"runbook.{alarm.name}", alarm.where,
                                    f"{alarm.name} names {file}, which does not exist"))
    return findings, notices if alarms else [NOBODY_WOKEN]


# ---------------------------------------------------------------- actions of the analyses

@dataclass(frozen=True)
class Action:
    text: str
    where: str
    owner: str
    by: str
    closed: bool


def cells(line: str) -> list[str]:
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def actions_in(path: Path, settings: dict) -> list[Action] | None:
    """The rows of the tables that have the columns of the owner and of the date. None when there is no such table."""
    named = {key: str(settings.get(key) or key).casefold() for key in ("owner", "by", "state")}
    closed = [str(c).casefold() for c in settings.get("closed") or ["done"]]
    columns, found = None, None
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            columns = None
        elif columns is None:
            columns = [c.casefold() for c in cells(line)]
            if named["owner"] in columns and named["by"] in columns:
                found = found or []
        elif named["owner"] in columns and named["by"] in columns and not re.fullmatch(r"[\s|:\-]+", line):
            row = dict(zip(columns, cells(line)))
            state = row.get(named["state"], "").casefold()
            found.append(Action(next(iter(row.values())), f"{path.as_posix()}:{i + 1}", row.get(named["owner"], ""),
                                row.get(named["by"], ""), any(state.startswith(c) for c in closed)))
    return found


def analyses(data: dict) -> tuple[list[Action], list[str]]:
    settings = table(data, "actions")
    folder = settings.get("files")
    if not said(folder) or not os.path.exists(folder):
        raise NotRun("tailoring: `actions.files` gives the folder of the analyses, which must exist")
    files = [Path(folder)] if os.path.isfile(folder) else sorted(Path(folder).rglob("*.md"))
    found, notices = [], []
    for file in files:
        actions = actions_in(file, settings)
        if actions is None:
            notices.append(f"{file.as_posix()}: no table of actions with an owner and a date: its actions were not read")
        found += actions or []
    return found, notices


def short(action: Action) -> str:
    words = re.sub(r"[^\w\s-]", "", action.text).split()
    return "-".join(words[:5]).lower() or "unnamed"


def check_actions(data: dict, today: date) -> tuple[list[Finding], list[str]]:
    found, notices = analyses(data)
    findings = []
    for action in found:
        if NOBODY.fullmatch(action.owner):
            findings.append(Finding("OPS-I3", f"owner.{short(action)}", action.where, f"no owner: {action.text}"))
        if not action.closed and not date_in(action.by):
            findings.append(Finding("OPS-I3", f"by.{short(action)}", action.where, f"no date, as YYYY-MM-DD: {action.text}"))
        if "(proposed)" in f"{action.owner} {action.by}".casefold():
            notices.append(f"{action.where}: the owner or the date is only proposed")
    return findings, notices


# ---------------------------------------------------------------- what is late

def check_due(data: dict, today: date) -> tuple[list[Finding], list[str]]:
    findings, notices = [], []
    if data.get("alarms"):
        findings += late_trials(data, today, notices)
        paging = table(data, "paging")
        limit, tried = days(paging, "paging", PAGE_DAYS, notices), as_date(paging.get("tried_on"))
        late = "has never reached a person in a trial" if not tried or tried > today else \
            f"was last tried on {tried}, more than {limit} days ago" if (today - tried).days > limit else ""
        if late:
            findings.append(Finding("OPS-I4", f"{LATE}paging", data[""].get("paging", data[""][""]), f"a page {late}"))
    if data.get("actions"):
        found, unread = analyses(data)
        notices += unread
        findings += [Finding("OPS-I3", f"{LATE}{short(a)}", a.where, f"it was due on {date_in(a.by)}: {a.text}")
                     for a in found if not a.closed and date_in(a.by) and date_in(a.by) < today]
    if not data.get("alarms") and not data.get("actions"):
        raise NotRun("the tailoring has neither `alarms` nor `actions`")
    return findings, notices


def late_trials(data: dict, today: date, notices: list[str]) -> list[Finding]:
    settings, findings = table(data, "runbooks"), []
    mark, limit = str(settings.get("tried") or "Last tried:"), days(settings, "runbooks", TRY_DAYS, notices)
    for file in dict.fromkeys(filter(os.path.isfile, filter(None, map(local, waking(data))))):
        lines = Path(file).read_text(encoding="utf-8-sig", errors="replace").splitlines()
        at = next((i for i, line in enumerate(lines) if mark.casefold() in line.casefold()), None)
        tried = date_in(lines[at][lines[at].casefold().index(mark.casefold()):]) if at is not None else None
        late = "has no date of a trial" if not tried or tried > today else \
            f"was last tried on {tried}, more than {limit} days ago" if (today - tried).days > limit else ""
        if late:
            findings.append(Finding("OPS-I2", f"{LATE}{Path(file).stem}", f"{file}:{(at or 0) + 1}", f"{file} {late}"))
    return findings


CHECKS = {"runbooks": check_runbooks, "actions": check_actions, "due": check_due}


# ---------------------------------------------------------------- report

def clean(text: str) -> str:
    """One line, with no credentials of an address in it."""
    return re.sub(r"://[^/\s@]+@", "://***@", " ".join(str(text).split()))


def apart_known(data: dict, check: str, findings: list[Finding]) -> tuple[list[Finding], int, list[str]]:
    """The findings, with the decision that waives each; how many are not in `known`; what to correct in it."""
    listed = data.get("known") or []
    if not isinstance(listed, list) or not all(
            isinstance(k, dict) and k.get("rule") in SEVERITY and said(k.get("name"))
            and (k.get("decision") is None or said(k["decision"])) for k in listed):
        raise NotRun("tailoring: every entry of `known` has a rule of these checks, a name and, if any, a decision in quotes")
    by_key = {(k["rule"], k["name"]): k for k in listed}
    marked, new, notices = [], 0, []
    for finding in findings:
        entry = by_key.get((finding.rule, finding.name))
        decision = entry.get("decision") if entry else None
        if entry and not decision and (SEVERITY[finding.rule] == "high" or finding.name.startswith(LATE)):
            entry = None
            notices.append(f"`known` does not cover {finding.name}: only an accepted decision does")
        new += entry is None
        marked.append(replace(finding, waived_by=decision) if decision else finding)
    present = {(f.rule, f.name) for f in findings}
    return marked, new, notices + [f"`known` lists {rule} {name}, which is no longer found: take it away"
                                   for rule, name in by_key if rule in RULES[check] and (rule, name) not in present
                                   and name.startswith(LATE) == (check == "due")]


def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where} [{f.name}]: {clean(f.text)}" for f in findings]
    lines += ["", "```yaml", "findings:" if findings else "findings: []"]
    lines += [f"  - {{n: {n}, source: check, severity: {SEVERITY[f.rule]}, rule: {f.rule}, where: {json.dumps(f.where)}, "
              f"waived_by: {json.dumps(f.waived_by)}}}" for n, f in enumerate(findings, 1)]
    verdict = ", ".join(f"{s}: {sum(SEVERITY[f.rule] == s and not f.waived_by for f in findings)}"
                        for s in ("high", "medium", "low"))
    return "\n".join([*lines, f"verdict: {{{verdict}}}", f"not_run: [{check}]" if not_run else "not_run: []", "```"])


def write_trace(started: float, elapsed: float, outcome: str) -> None:
    """Append this run's event in one binary write; a trace that cannot be written is dropped."""
    folder = os.environ.get(TRACE_VARIABLE, "")
    if not folder or not os.path.isabs(folder):
        return
    try:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(started)) + f".{int(started * 1000) % 1000:03d}Z"
        event = {"plugin": PLUGIN, "version": VERSION, "skill": SKILL, "script": SCRIPT, "start": stamp,
                 "duration_ms": int(elapsed * 1000), "outcome": outcome}
        os.makedirs(folder, exist_ok=True)
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0)
        fd = os.open(os.path.join(folder, f"{PLUGIN}.jsonl"), flags, 0o644)
        try:
            os.write(fd, (json.dumps(event, separators=(", ", ": ")) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except Exception:
        pass


def run_command(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("check", choices=CHECKS)
    parser.add_argument("--tailoring", default=TAILORING, help=f"tailoring file (default {TAILORING})")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today(), help="date to count from (YYYY-MM-DD)")
    args = parser.parse_args(argv)
    try:
        if yaml is None:
            raise NotRun("PyYAML is not installed (pip install pyyaml)")
        data = tailoring(args.tailoring)
        findings, notices = CHECKS[args.check](data, args.today)
        findings, new, stale = apart_known(data, args.check, findings)
    except Exception as exc:  # never the text of an unexpected error, which can quote a value
        reason = clean(exc) if isinstance(exc, NotRun) else f"unexpected {type(exc).__name__}"
        print(f"{args.check}: not run: {reason}")
        print(report(args.check, [], reason))
        return NOT_RUN
    kept = f", {len(findings) - new} listed in `known`" if len(findings) > new else ""
    print(f"{args.check}: {'failed' if new else 'passed'}{kept}")
    for line in dict.fromkeys(notices + stale):
        print(f"notice: {clean(line)}")
    print(report(args.check, findings))
    return FAIL if new else PASS


def main(argv: list[str] | None = None) -> int:
    started, clock, outcome = time.time(), time.monotonic(), "failed"
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")  # a console that lacks a character of the project's texts
    try:
        code = run_command(argv)
        outcome = OUTCOMES[code]
        return code
    except SystemExit as exc:
        outcome = "ok" if exc.code == 0 else "not_run"
        raise
    finally:
        write_trace(started, time.monotonic() - clock, outcome)


if __name__ == "__main__":
    sys.exit(main())
