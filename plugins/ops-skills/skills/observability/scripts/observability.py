#!/usr/bin/env python3
"""Checks of the observability skill, run from the project root.

    observability.py source                 log and metric calls in the source (OPS-O3, OPS-O4)
    observability.py trail --logs DIR       captured logs, one DIR/<service>.log each (OPS-O1, OPS-O2, OPS-O3)
    observability.py objectives             the service objectives file (OPS-O7, OPS-O8, OPS-O9)

The choices come from the tailoring file, .ops-skills/observability.md (`--tailoring` for another path).
Exit status: 0 passed, 1 failed, 2 not run. The output ends with a findings block a script can read. A value that
must not be logged is never printed either.

Requires Python 3.9 or later and PyYAML. The file is copied alone into projects, so the trace writer is inline and
the plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run by main()
    yaml = None

TAILORING = ".ops-skills/observability.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.2.1"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "observability", "skills/observability/scripts/observability.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
CHECKS = {"source": "log-source", "trail": "log-trail", "objectives": "objectives"}
SEVERITY = {"OPS-O1": "medium", "OPS-O2": "medium", "OPS-O3": "high", "OPS-O4": "low", "OPS-O7": "medium",
            "OPS-O8": "medium", "OPS-O9": "medium"}
SUFFIXES = {"dotnet": ".cs", "java": ".java"}
SKIPPED_DIRS = {"bin", "obj", "target", "build", "node_modules", ".git", ".gradle", "test", "tests"}
LISTS = ("sensitive", "canaries", "redactors", "fields", "levels")
REQUIRED = ("id", "service", "good", "valid", "source", "target", "window_days", "basis", "state")
LEVELS = {"information": "info", "warning": "warn", "critical": "fatal", "verbose": "trace"}
UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?(Z|\+00:?00)")
BASES, STATES = ("measured", "agreed", "provisional"), ("live", "pending")


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input, dependency or covered stack."""


@dataclass(frozen=True)
class Finding:
    rule: str
    where: str
    text: str


@dataclass(frozen=True)
class Call:
    kind: str       # log, context, metric, span
    name: str       # the method called
    path: str
    line: int
    literals: tuple  # the string literals of the arguments
    code: str       # the arguments with the literals blanked

    @property
    def where(self) -> str:
        return f"{self.path}:{self.line}"


# ---------------------------------------------------------------- reading

def front_matter(path: str) -> dict | None:
    """The YAML front matter of a file, or None when the file has none."""
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", Path(path).read_text(encoding="utf-8"),
                     re.DOTALL)
    if not match:
        return None
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise NotRun(f"{path}: the front matter is not valid YAML ({str(exc).splitlines()[0]})") from exc
    if not isinstance(data, dict):
        raise NotRun(f"{path}: the front matter is not a mapping")
    return data


def tailoring(path: str) -> dict:
    if not os.path.isfile(path):
        raise NotRun(f"no tailoring file at {path}")
    data = front_matter(path) or {}
    if not all(isinstance(s, dict) and isinstance(s.get("fields") or {}, dict) for s in data.get("services") or []):
        raise NotRun("tailoring: `services` is a list of mappings, and `fields` of a service is a mapping")
    for key in LISTS:  # a bare word would be read letter by letter
        if not isinstance(data.get(key) or [], list):
            raise NotRun(f"tailoring: `{key}` is a list")
    return data


def entries(data: dict, key: str, required: tuple) -> list[dict]:
    """The list under `key`, each entry a mapping with the required keys."""
    value = data.get(key) or []
    if not isinstance(value, list) or not all(isinstance(e, dict) and all(e.get(r) for r in required) for e in value):
        raise NotRun(f"tailoring: `{key}` is a list of entries with {', '.join(required)}")
    return value


def words(name: str) -> list[str]:
    """`cardNumber`, `card_number` and `CARD-NUMBER` are the same words."""
    return [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


def sensitive_names(data: dict) -> list[list[str]]:
    return [w for w in (words(str(n)) for n in data.get("sensitive") or []) if w]


def names_sensitive(name: str, sensitive: list[list[str]]) -> bool:
    have = words(name)
    return any(have[i:i + len(s)] == s for s in sensitive for i in range(len(have) - len(s) + 1))


# ---------------------------------------------------------------- source

CALLS = {
    "dotnet": re.compile(
        r"(?P<log>\.Log(?:Trace|Debug|Information|Warning|Error|Critical)?|\[LoggerMessage"
        r"|\b(?:Log|_?[lL]og(?:ger)?)\.(?:Verbose|Trace|Debug|Info(?:rmation)?|Warn(?:ing)?|Error|Fatal)|\bConsole\.Write(?:Line)?)\s*\("
        r"|(?P<context>\.BeginScope|\bLogContext\.PushProperty|\.ForContext)\s*\("
        r"|(?P<metric>\bKeyValuePair<string,\s*object\??>|\bnew TagList|\.Create(?:Counter|Histogram|UpDownCounter"
        r"|Gauge|ObservableGauge|ObservableCounter)(?:<\w+>)?)\s*[({]"
        r"|(?P<span>\.SetTag|\.AddTag|\.SetBaggage|\.AddBaggage)\s*\("),
    "java": re.compile(
        r"(?P<log>\b(?:log|logger|LOG|LOGGER)\.(?:trace|debug|info|warn|error)|\bSystem\.(?:out|err)\.print(?:ln|f)?)\s*\("
        r"|(?P<context>\bMDC\.put(?:Closeable)?|\.addKeyValue)\s*\("
        r"|(?P<metric>\b(?:meters|meterRegistry|registry|metrics)\.(?:counter|timer|summary|gauge)|\.tags?|\bTags?\.of"
        r"|\b(?:Counter|Timer|Gauge|DistributionSummary)\.builder|\.lowCardinalityKeyValue)\s*\("
        r"|(?P<span>\.setAttribute|\.highCardinalityKeyValue)\s*\("),
}
CLOSING = {"(": ")", "{": "}"}


def mask(text: str) -> tuple[str, dict[int, str]]:
    """Source with comments and string contents blanked, same length; and the literals by the offset of their quote."""
    out, literals, i = list(text), {}, 0

    def blank(start: int, end: int) -> None:
        for k in range(start, min(end, len(text))):
            if text[k] != "\n":
                out[k] = " "

    while i < len(text):
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = len(text) if end < 0 else end
            blank(i, end)
            i = end
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = len(text) if end < 0 else end + 2
            blank(i, end)
            i = end
        elif text.startswith('"""', i):
            end = text.find('"""', i + 3)
            end = len(text) if end < 0 else end
            literals[i] = text[i + 3:end]
            blank(i + 1, end + 2)
            i = end + 3
        elif text[i] == '"':
            verbatim, end = "@" in text[max(0, i - 2):i], i + 1
            while end < len(text) and (verbatim or text[end] != "\n"):
                if text[end] == '"':
                    if verbatim and text.startswith('""', end):
                        end += 2
                        continue
                    break
                end += 2 if text[end] == "\\" and not verbatim else 1
            literals[i] = text[i + 1:end]
            blank(i + 1, end)
            i = end + 1
        elif text[i] == "'":
            match = re.compile(r"'(?:\\.[^']*|[^'\\])'").match(text, i)
            if match:
                blank(i + 1, match.end() - 1)
            i = match.end() if match else i + 1
        else:
            i += 1
    return "".join(out), literals


def closing(masked: str, opening: int) -> int:
    pair, depth = (masked[opening], CLOSING[masked[opening]]), 0
    for i in range(opening, len(masked)):
        depth += (masked[i] == pair[0]) - (masked[i] == pair[1])
        if depth == 0:
            return i
    return len(masked)


def calls_of(text: str, stack: str, path: str) -> list[Call]:
    masked, literals = mask(text)
    found = []
    for match in CALLS[stack].finditer(masked):
        opening = match.end() - 1
        end = closing(masked, opening)
        found.append(Call(match.lastgroup, match.group(match.lastgroup).strip(".["), path,
                          masked.count("\n", 0, match.start()) + 1,
                          tuple(v for k, v in sorted(literals.items()) if opening < k < end),
                          masked[opening + 1:end]))
    return found


def source_files(service: dict) -> list[Path]:
    root = Path(str(service["path"]))
    if not root.is_dir():
        raise NotRun(f"service {service['name']}: no folder {service['path']}")
    files = []
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS)
        files += [Path(folder) / n for n in sorted(names) if n.endswith(SUFFIXES[service["stack"]])]
    return files


def service_calls(services: list[dict]) -> tuple[list[Call], list[str]]:
    """The calls of the covered services, and a notice for whatever was not read."""
    covered = [s for s in services if s["stack"] in SUFFIXES]
    notices = [f"service {s['name']}: stack {s['stack']} is not covered, its source was not read"
               for s in services if s["stack"] not in SUFFIXES]
    if not covered:
        raise NotRun("; ".join(notices) or "the tailoring declares no services")
    found = []
    for service in covered:
        files = source_files(service)
        if not files:
            raise NotRun(f"service {service['name']}: no {SUFFIXES[service['stack']]} file under {service['path']}")
        calls = [c for f in files for c in calls_of(f.read_text(encoding="utf-8", errors="replace"), service["stack"],
                                                    f.as_posix())]
        if not any(c.kind == "log" for c in calls):
            notices.append(f"service {service['name']}: no log call recognised, so nothing was verified in it")
        found += calls
    return found, notices


def names_in(call: Call, redactors: list[str]) -> list[str]:
    """The names a call sends out. What goes through a redactor, or `nameof`, does not go out."""
    code, cleared = call.code, False
    pattern = re.compile(rf"\b(?:{'|'.join(map(re.escape, ['nameof', *redactors]))})\s*\(")
    while match := pattern.search(code):
        code = code[:match.start()] + code[closing(code, match.end() - 1) + 1:]
        cleared = True
    # Words of a message are prose; placeholders, and the keys of a label or a context, are names.
    keys = [] if cleared else [p for v in call.literals for p in re.findall(r"\{@?(\w+)", v)]
    if call.kind != "log" and not cleared:
        keys += [v for v in call.literals if re.fullmatch(r"[\w.\-]+", v)]
    return re.findall(r"[A-Za-z_]\w*", code) + keys


def built_message(call: Call) -> bool:
    """True when a value is built into the text of the message instead of being passed as a field."""
    code = call.code
    if call.name == "LoggerMessage" or call.name.startswith(("Console", "System")):
        return False
    if re.search(r'\$@?"|@\$"', code) or re.search(r"\b[Ss]tring\.[Ff]ormat\s*\(|\.formatted\s*\(", code):
        return True
    return bool(re.search(r'"\s*\+\s*[A-Za-z_(]|[\w)]\s*\+\s*"', code))


PLACES = {"log": "a log", "context": "the logging context", "metric": "a metric label", "span": "a span attribute"}


def check_source(data: dict) -> tuple[list[Finding], list[str]]:
    sensitive, redactors = sensitive_names(data), [str(r) for r in data.get("redactors") or []]
    calls, notices = service_calls(entries(data, "services", ("name", "path", "stack")))
    if not sensitive:
        notices.append("the tailoring names no `sensitive` field: OPS-O3 was not verified")
    findings = []
    for call in calls:
        hits = {" ".join(words(n)): n for n in names_in(call, redactors) if names_sensitive(n, sensitive)}
        if hits:
            names = ", ".join(f"`{n}`" for n in hits.values())
            findings.append(Finding("OPS-O3", call.where, f"{names} in {PLACES[call.kind]} ({call.name})"))
        if call.kind == "log" and built_message(call):
            findings.append(Finding("OPS-O4", call.where, f"{call.name}: a value is built into the message"))
    return findings, notices


# ---------------------------------------------------------------- captured logs

def values_at(record, path: str) -> list:
    """The values at a dotted path; `*` stands for every element of a list or every value of a mapping."""
    found = [record]
    if isinstance(record, dict) and path in record:  # a key with dots in its name
        return [record[path]]
    for part in path.split("."):
        step = []
        for item in found:
            if part == "*" and isinstance(item, (list, dict)):
                step += item if isinstance(item, list) else list(item.values())
            elif isinstance(item, dict) and part in item:
                step.append(item[part])
        found = step
    return [v for v in found if v not in (None, "")]


def keys_in(value) -> list[str]:
    if isinstance(value, dict):
        return [str(k) for k in value] + [k for v in value.values() for k in keys_in(v)]
    return [k for v in value for k in keys_in(v)] if isinstance(value, list) else []


def read_logs(folder: str, name: str) -> list[tuple[int, str]]:
    path = Path(folder) / f"{name}.log"
    if not path.is_file():
        raise NotRun(f"no captured log {path.as_posix()}")
    lines = [(n, t) for n, t in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1)
             if t.strip()]
    if not lines:
        raise NotRun(f"{path.as_posix()} is empty")
    return lines


def contract_findings(where: str, lines: list, fields: dict, data: dict) -> tuple[list, list]:
    """Findings on one service's lines, and its records as (line, record)."""
    findings, records, seen = [], [], set()
    sensitive, canaries = sensitive_names(data), [str(c).lower() for c in data.get("canaries") or []]
    levels = {LEVELS.get(str(v).lower(), str(v).lower()) for v in data.get("levels") or []}

    def once(key: str, rule: str, number: int, text: str) -> None:
        if key not in seen:  # one finding per defect, at the first line that shows it
            seen.add(key)
            findings.append(Finding(rule, f"{where}:{number}", text))

    for number, text in lines:
        for i, canary in enumerate(canaries, 1):
            if canary in text.lower():
                once(f"canary {i}", "OPS-O3", number, f"the test value `canaries[{i}]` is in the log")
        try:
            record = json.loads(text)
        except ValueError:
            record = None
        if not isinstance(record, dict):
            once("text", "OPS-O2", number, "a line that is not a JSON object")
            continue
        records.append((number, record))
        for field, path in fields.items():
            if field != "trace_id" and not values_at(record, path):
                once(f"field {field}", "OPS-O2", number, f"no `{field}` (at `{path}`)")
        for value in values_at(record, fields["timestamp"]) if "timestamp" in fields else []:
            if not UTC.fullmatch(str(value)):
                once("utc", "OPS-O2", number, "the timestamp is not ISO 8601 in UTC")
        for value in values_at(record, fields["level"]) if levels and "level" in fields else []:
            if LEVELS.get(str(value).lower(), str(value).lower()) not in levels:
                once(f"level {value}", "OPS-O2", number, f"level `{value}` is not one of the declared `levels`")
        for key in keys_in(record):
            if names_sensitive(key, sensitive):
                once(f"key {key}", "OPS-O3", number, f"the field `{key}` is in the log")
    return findings, records


def flow_findings(flow: dict, services: dict, records: dict, logs: str) -> list[Finding]:
    """Every request of the first step reaches every later step with its identifier; the first loss is the finding."""
    started: dict[str, str] = {}
    for step in flow["steps"]:
        name, paths = step["service"], services[step["service"]]
        where, label = f"{logs}/{name}.log", f"flow {flow['name']}: \"{step['message']}\""
        matching = [(n, r) for n, r in records[name]
                    if any(str(step["message"]) in str(v) for v in values_at(r, paths["message"]))]
        if not matching:
            return [Finding("OPS-O1", f"{where}:1", f"{label} is in no line")]
        arrived: dict[str, str] = {}
        for line, record in matching:
            found = [str(v) for v in values_at(record, paths["trace_id"]) if str(v).strip("0-")]
            if not found:
                return [Finding("OPS-O1", f"{where}:{line}", f"{label} has no trace_id")]
            if started and not started.keys() & set(found):
                return [Finding("OPS-O1", f"{where}:{line}", f"{label} has a trace_id the first step never had")]
            arrived.update({v: f"{where}:{line}" for v in found})
        if not started:
            started = arrived
        lost = [at for v, at in started.items() if v not in arrived]
        if lost:
            return [Finding("OPS-O1", lost[0], f"{label} never logs the trace_id of this line")]
    return []


def check_trail(data: dict, logs: str | None) -> tuple[list[Finding], list[str]]:
    if not logs:
        raise NotRun("--logs names the folder of the captured logs")
    if data.get("log_format") != "structured":
        raise NotRun("log_format is not `structured`: only structured logs have fields to read")
    flows = entries(data, "flows", ("name", "steps"))
    if not flows:
        raise NotRun("the tailoring declares no flows")
    required = [str(f) for f in data.get("fields") or []]
    wanted = list(dict.fromkeys(required + ["message", "trace_id"]))
    declared = {s["name"]: {f: str((s.get("fields") or {}).get(f, f)) for f in wanted}
                for s in entries(data, "services", ("name",))}
    for flow in flows:
        if not isinstance(flow["steps"], list) or not all(isinstance(s, dict) and s.get("message") and s.get("service") in declared for s in flow["steps"]):
            raise NotRun(f"tailoring: every step of flow {flow['name']} has a message and a declared service")
    logs = logs.rstrip("/")
    findings, records = [], {}
    for name in declared:
        found, records[name] = contract_findings(f"{logs}/{name}.log", read_logs(logs, name), declared[name], data)
        findings += found
    for flow in flows:
        findings += flow_findings(flow, declared, records, logs)
    notices = [] if data.get("canaries") else ["no `canaries` declared: values that leak under another name are not seen"]
    return findings, notices


# ---------------------------------------------------------------- objectives

def number(value) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def percent(value: float) -> str:
    return f"{value:.4g}%"


def place_exists(place: str) -> bool:
    """True when `path:line` is a line with something on it."""
    path, _, line = str(place).rpartition(":")
    if not path or not line.isdigit() or not os.path.isfile(path):
        return False
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    return 0 < int(line) <= len(lines) and bool(lines[int(line) - 1].strip())


def objective_findings(entry: dict, telemetry: str, where: str) -> list[Finding]:
    name = entry.get("id", "without id")
    missing = [k for k in REQUIRED if entry.get(k) in (None, "")]
    if missing:
        return [Finding("OPS-O8", where, f"objective {name}: no {', '.join(missing)}")]
    findings, target, window = [], number(entry["target"]), number(entry["window_days"])
    if target is None or not 1 < target < 100:
        findings.append(Finding("OPS-O8", where, f"objective {name}: the target is a percentage between 1 and 100"))
    if window is None or window <= 0:
        findings.append(Finding("OPS-O8", where, f"objective {name}: window_days is a number of days"))
    if entry["basis"] not in BASES:
        findings.append(Finding("OPS-O8", where, f"objective {name}: basis is one of {', '.join(BASES)}"))
    elif entry["basis"] == "measured" and not entry.get("measured_on"):
        findings.append(Finding("OPS-O8", where, f"objective {name}: a measured target has its date, measured_on"))
    if entry["state"] not in STATES:
        findings.append(Finding("OPS-O8", where, f"objective {name}: state is one of {', '.join(STATES)}"))
    elif entry["state"] == "live" and telemetry == "none":
        findings.append(Finding("OPS-O7", where, f"objective {name}: live, but the tailoring declares no telemetry"))
    elif entry["state"] == "live" and not (place_exists(entry.get("emitted_at", "")) and entry.get("emitted_commit")):
        findings.append(Finding("OPS-O7", where, f"objective {name}: a live indicator names the path:line that emits "
                                                 "it, emitted_at, and the commit it was read at, emitted_commit"))
    return findings


def alert_findings(entry: dict, alerts: list, where: str) -> tuple[list[Finding], list[str]]:
    findings, rows, budget = [], [], 100 - float(entry["target"])
    for alert in alerts:
        values = [number(alert.get(k)) if isinstance(alert, dict) else None
                  for k in ("burn", "long_hours", "short_minutes")]
        if None in values or not alert.get("id") or alert.get("severity") not in ("page", "ticket"):
            return [Finding("OPS-O9", where, f"objective {entry['id']}: an alert has id, burn, long_hours, "
                                             "short_minutes and severity page or ticket")], []
        burn, long_hours, short = values
        if burn <= 0 or not 0 < short < long_hours * 60:
            findings.append(Finding("OPS-O9", where, f"objective {entry['id']}, alert {alert['id']}: the burn is above "
                                                     "zero and the short window is shorter than the long one"))
            continue
        threshold = burn * budget
        spent = burn * long_hours / (float(entry["window_days"]) * 24) * 100
        if threshold >= 100:
            findings.append(Finding("OPS-O9", where, f"objective {entry['id']}: burn {burn:g} needs {percent(threshold)} "
                                                     "of bad events: the alert can never fire"))
        rows.append(f"| {entry['id']} | {entry['state']} | {alert['id']} | {alert['severity']} | {long_hours:g} h / {short:g} min "
                    f"| {burn:g} | {percent(threshold)} | {percent(spent)} |")
    return findings, rows


def check_objectives(data: dict) -> tuple[list[Finding], list[str]]:
    path = str(data.get("objectives_file") or "")
    if not path:
        raise NotRun("the tailoring declares no `objectives_file`")
    if not os.path.isfile(path):
        raise NotRun(f"no objectives file at {path}")
    where = f"{path}:1"
    try:
        content = front_matter(path)
    except NotRun as exc:
        return [Finding("OPS-O8", where, str(exc))], []
    listed = (content or {}).get("objectives")
    if not isinstance(listed, list) or not listed or not all(isinstance(e, dict) for e in listed):
        return [Finding("OPS-O8", where, "no `objectives` list in the front matter")], []
    text = Path(path).read_text(encoding="utf-8").splitlines()
    findings, rows = [], []
    if not content.get("budget_policy"):
        findings.append(Finding("OPS-O8", where, "no `budget_policy`: nothing says what happens when a budget is spent"))
    ids = [str(e.get("id")) for e in listed]
    if len(ids) != len(set(ids)):
        findings.append(Finding("OPS-O8", where, "two objectives have the same id"))
    for entry in listed:
        pattern = re.compile(rf"\bid:\s*['\"]?{re.escape(str(entry.get('id')))}\b")
        at = f"{path}:{next((n for n, t in enumerate(text, 1) if pattern.search(t)), 1)}"
        found = objective_findings(entry, str(data.get("telemetry")), at)
        alerts = entry.get("alerts") or content.get("alerts") or []
        if not any(f.rule == "OPS-O8" for f in found):
            if not isinstance(alerts, list) or not alerts:
                found.append(Finding("OPS-O9", at, f"objective {entry['id']}: no alert on its budget"))
            else:
                more, lines = alert_findings(entry, alerts, at)
                found, rows = found + more, rows + lines
        findings += found
    if rows:
        rows = ["| Objective | Indicator | Alert | Severity | Windows | Burn | Fires above | Budget spent |",
                "|---|---|---|---|---|---|---|---|", *rows]
    return findings, rows


# ---------------------------------------------------------------- report, trace, main

def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where}: {f.text}" for f in findings]
    lines += ["", "```yaml", "findings:" if findings else "findings: []"]
    lines += [f"  - {{n: {n}, source: check, severity: {SEVERITY[f.rule]}, rule: {f.rule}, where: {json.dumps(f.where)}, "
              "waived_by: null}" for n, f in enumerate(findings, 1)]
    verdict = ", ".join(f"{s}: {sum(SEVERITY[f.rule] == s for f in findings)}" for s in ("high", "medium", "low"))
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


def run_checks(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=list(CHECKS))
    parser.add_argument("--tailoring", default=TAILORING, help=f"tailoring file (default {TAILORING})")
    parser.add_argument("--logs", help="trail: folder with one <service>.log per service")
    args = parser.parse_args(argv)
    check = CHECKS[args.command]
    try:
        if yaml is None:
            raise NotRun("PyYAML is not installed (pip install pyyaml)")
        data = tailoring(args.tailoring)
        findings, notices = (check_source(data) if args.command == "source" else
                             check_trail(data, args.logs) if args.command == "trail" else check_objectives(data))
    except NotRun as exc:
        print(f"{check}: not run: {exc}")
        print(report(check, [], str(exc)))
        return NOT_RUN
    print(f"{check}: {'failed' if findings else 'passed'}")
    for line in notices:
        print(line if line.startswith("|") else f"notice: {line}")
    print(report(check, findings))
    return FAIL if findings else PASS


def main(argv: list[str] | None = None) -> int:
    started, clock, outcome = time.time(), time.monotonic(), "failed"
    try:
        code = run_checks(argv)
        outcome = OUTCOMES[code]
        return code
    except SystemExit:
        outcome = "not_run"
        raise
    finally:
        write_trace(started, time.monotonic() - clock, outcome)


if __name__ == "__main__":
    sys.exit(main())
