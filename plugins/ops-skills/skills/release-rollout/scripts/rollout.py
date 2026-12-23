#!/usr/bin/env python3
"""Checks of the release-rollout skill, run from the project root.

    rollout.py flags       the flags the code reads against their register (OPS-L5, OPS-L6)
    rollout.py release     strategy, stop signals and tried way back of the releases (OPS-L1 to OPS-L3)

The tailoring file, .ops-skills/release-rollout.md (`--tailoring` for another path), holds the choices and says where
the register is and which calls read a flag. Both checks depend on today's date (`--today` for another). Exit status:
0 passed, 1 failed, 2 not run. The output ends with a findings block a script can read.

Requires Python 3.9 or later and PyYAML. The file is copied into projects alone, so the trace writer is inline and the
plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import json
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

TAILORING = ".ops-skills/release-rollout.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.3.0"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "release-rollout", "skills/release-rollout/scripts/rollout.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
SEVERITY = {"OPS-L1": "high", "OPS-L2": "high", "OPS-L3": "medium", "OPS-L5": "medium", "OPS-L6": "medium"}
RULES = {"flags": ("OPS-L5", "OPS-L6"), "release": ("OPS-L1", "OPS-L2", "OPS-L3")}
STRATEGIES = ("direct", "gradual", "canary", "blue-green")  # the options of the shared taxonomy
TRY_DAYS = 180   # used, with a notice, when the project gives no figure
# Findings that come with the passing of time: `known` covers them only with an accepted decision.
TIMED = ("expired.", "way_back.untried")
CODE = {".cs", ".cshtml", ".razor", ".java", ".kt", ".scala", ".groovy", ".js", ".jsx", ".mjs", ".ts", ".tsx", ".vue",
        ".svelte", ".py", ".go", ".rb", ".php", ".rs", ".swift", ".dart"}
NOT_READ = re.compile(r"(?i)\A(?:bin|obj|target|build|dist|out|node_modules|\.\w.*|tests?|__tests__|.*[.\-_]tests?)\Z")


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input or dependency."""


@dataclass(frozen=True)
class Finding:
    rule: str
    name: str   # what `known` matches, such as `expired.<flag>`
    where: str
    text: str
    waived_by: str | None = None


# ---------------------------------------------------------------- tailoring

def well_written(node, path: str, text: str) -> None:
    """Refuse what YAML would take in silence: a key given twice, and a text cut at its comma."""
    if isinstance(node, yaml.SequenceNode):
        for item in node.value:
            well_written(item, path, text)
    elif isinstance(node, yaml.MappingNode):
        seen = set()
        for key, value in node.value:
            where = f"{path}:{key.start_mark.line + 2}"
            if key.value in seen and isinstance(key.value, str):
                raise NotRun(f"{where}: a key is given twice")
            if node.flow_style and not value.value and ":" not in text[key.end_mark.index:value.end_mark.index]:
                raise NotRun(f"{where}: a text with a comma goes in quotes inside {{ }}")
            if isinstance(key.value, str):
                seen.add(key.value)
            well_written(value, path, text)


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
    return isinstance(value, (int, float)) and not isinstance(value, bool) and least <= value < 1e9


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


def outside(value) -> str:
    """What a `{outside: ...}` names: something real that the repository does not hold."""
    return value["outside"] if isinstance(value, dict) and said(value.get("outside")) else ""


def absent(value) -> str:
    """What is wrong with a file, or list of files, that must exist: empty when nothing is."""
    named = paths(value)
    missing = [p for p in named if not os.path.exists(p)]
    return "" if outside(value) else "is not given" if not named else \
        f"names {missing[0]}, which does not exist" if missing else ""


# ---------------------------------------------------------------- flags

def register(data: dict, settings: dict) -> dict[str, dict]:
    """The declared flags by name, from a YAML or JSON file, or from the front matter of the tailoring."""
    path, listed = settings.get("register"), settings.get("list")
    if not said(path) or not said(listed):
        raise NotRun("tailoring: `flags` gives `register`, a file, and `list`, the key that holds the flags in it")
    if Path(path).suffix == ".md":
        content = data
    else:
        try:
            content = yaml.safe_load(Path(path).read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as exc:
            raise NotRun(f"the register {path} cannot be read as YAML or JSON ({type(exc).__name__})") from exc
    for key in listed.split("."):
        content = content.get(key) if isinstance(content, dict) else None
    if isinstance(content, dict):
        flags = [(name, fields) for name, fields in content.items()]
    elif isinstance(content, list):
        key = settings.get("name", "name")
        flags = [(entry.get(key) if isinstance(entry, dict) else None, entry) for entry in content]
    else:
        raise NotRun(f"the register {path} has no `{listed}`")
    if not all(said(name) and isinstance(fields, dict) for name, fields in flags):
        raise NotRun(f"the register {path}: every flag has a name and its fields")
    if len(dict(flags)) != len(flags):
        raise NotRun(f"the register {path} gives a flag twice")
    return dict(flags)


def line_of(path: str, name: str) -> str:
    """Where the register names a flag: the first line that holds the name whole."""
    whole = re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w.-])")
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    return f"{path}:{next((n for n, line in enumerate(lines, 1) if whole.search(line)), 1)}"


def kept_in_order(settings: dict, name: str, fields: dict, today: date) -> list[tuple[str, str]]:
    """What a declared flag lacks: an owner, a known kind, a date, or time left."""
    gaps, kind_key = [], settings.get("kind")
    expires = fields.get(settings.get("expires", "expires"))
    if not said(fields.get(settings.get("owner", "owner"))):
        gaps.append(("owner", "has no owner"))
    if kind_key:
        kind = fields.get(kind_key)
        if kind in settings["permanent"]:
            return gaps
        if kind not in settings["temporary"]:
            return gaps + [("kind", "has a kind that is neither in `temporary` nor in `permanent`")]
    elif expires == "never":
        return gaps
    until = as_date(expires)
    if not until:
        gaps.append(("expires", "does not say until when it is needed, as YYYY-MM-DD"))
    elif until < today:
        owner = fields.get(settings.get("owner", "owner"))
        gaps.append(("expired", f"was needed until {until}" + (f"; its owner is {owner}" if said(owner) else "")))
    return gaps


def sources(folders: list[str]) -> dict[str, str]:
    """The text of the code files, without the lines that are only a comment."""
    texts = {}
    for folder in folders:
        if not os.path.exists(folder):
            raise NotRun(f"tailoring: `flags.read_in` names {folder}, which does not exist")
        files = [Path(folder)] if os.path.isfile(folder) else []
        for base, inner, names in os.walk(folder):
            inner[:] = sorted(d for d in inner if not NOT_READ.match(d))
            files += [Path(base, n) for n in sorted(names) if Path(n).suffix in CODE]
        for file in files:
            text = file.read_text(encoding="utf-8-sig", errors="replace")
            texts[file.as_posix()] = re.sub(r"(?m)^[ \t]*(?://|#|/?\*).*$", "", text)
    return texts


def constant(name: str, texts: dict[str, str]) -> str:
    """The text a constant holds, when every definition of that name in the code agrees; empty otherwise."""
    line = re.compile(rf"(?m)^(.*)\b{re.escape(name)}\b\s*(?::\s*[\w.]+\s*)?=\s*([\"'`])([^\"'`$\n]+)\2")
    values = {m.group(3) if name.isupper() or re.search(r"\b(?:const|final|readonly|val)\b", m.group(1)) else ""
              for text in texts.values() for m in line.finditer(text)}
    return values.pop() if len(values) == 1 else ""


def reads(calls: list[str], texts: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    """Each flag the code reads, with its first place, and the places whose flag cannot be told."""
    call = re.compile(rf"(?<!\w)(?:{'|'.join(map(re.escape, calls))})\s*(?:<[^<>()]*>)?\(\s*(?P<argument>[^,)\n]*)")
    found, untold = {}, []
    for path, text in texts.items():
        for match in call.finditer(text):
            argument, place = match["argument"].strip(), f"{path}:{text.count(chr(10), 0, match.start()) + 1}"
            literal = re.fullmatch(r"([\"'`])([^\"'`$\n]+)\1", argument)
            if literal:
                found.setdefault(literal.group(2), place)
            elif re.fullmatch(r"[\w.]+", argument) and constant(argument.split(".")[-1], texts):
                found.setdefault(constant(argument.split(".")[-1], texts), place)
            elif not re.fullmatch(r"(?:[\w.<>@\[\]]+\??\s+)+\w+|\w+\??\s*:\s*[\w.]+|", argument):  # not a declaration
                untold.append(place)
    return found, untold


def check_flags(data: dict, today: date) -> tuple[list[Finding], list[str], list[str]]:
    settings = data.get("flags")
    if settings == "none":
        return [], ["the tailoring says that the project has no flags"], []
    if not isinstance(settings, dict):
        raise NotRun("the tailoring has no `flags`")
    calls, folders = paths(settings.get("calls")), paths(settings.get("read_in"))
    if not calls or not folders:
        raise NotRun("tailoring: `flags` gives `calls`, the functions that read a flag, and `read_in`, the folders")
    if settings.get("kind") and not all(isinstance(settings.get(k), list) for k in ("temporary", "permanent")):
        raise NotRun("tailoring: with `kind`, `flags` gives the lists `temporary` and `permanent`")
    declared, path = register(data, settings), settings["register"]
    findings = [Finding("OPS-L5", f"{what}.{name}", line_of(path, name), f"{name} {text}")
                for name, fields in declared.items() for what, text in kept_in_order(settings, name, fields, today)]
    found, untold = reads(calls, sources(folders))
    if not found and not untold:
        return findings, [], [f"no call of {', '.join(calls)} was found in {', '.join(folders)}"]
    findings += [Finding("OPS-L6", f"undeclared.{name}", place, f"{name} is read here and is not in {path}")
                 for name, place in found.items() if name not in declared]
    notices = [f"{place}: the flag this call reads cannot be told: check it by hand" for place in untold]
    for name in [n for n in declared if n not in found]:
        if untold:
            notices.append(f"{name} is read by no call whose flag can be told")
        else:
            findings.append(Finding("OPS-L6", f"unread.{name}", line_of(path, name), f"{name} is declared and nothing reads it"))
    return findings, notices, []


# ---------------------------------------------------------------- release

def signal_gaps(signal: dict) -> list[str]:
    """What keeps a stop signal from stopping anything."""
    above, below, usual = signal.get("stop_above"), signal.get("stop_below"), signal.get("usual")
    gaps = [] if said(signal.get("measure")) else ["`measure` is not given"]
    if absent(signal.get("read_from")):
        gaps.append(f"`read_from` {absent(signal.get('read_from'))}")
    if number(above, 0) == number(below, 0):
        gaps.append("it has no number that stops the release: one of `stop_above` and `stop_below`")
    if not said(signal.get("unit")) or not number(signal.get("over_minutes"), 0):
        gaps.append("`unit` and `over_minutes` say what the number is")
    if number(usual, 0) and (number(above, 0) and usual > above or number(below, 0) and usual < below):
        gaps.append("its usual value already stops the release")
    return gaps


def way_back_gaps(back: dict, every: float, today: date) -> list[tuple[str, str]]:
    gaps = [("way_back.by", f"what takes a release back {absent(back.get('by'))}")] if absent(back.get("by")) else []
    if not said(back.get("data")):
        gaps.append(("way_back.data", "`data` does not say why the previous version works on the data the new one leaves"))
    if not number(back.get("minutes")):
        gaps.append(("way_back.minutes", "`minutes` does not say how long it takes"))
    on = as_date(back.get("tried_on"))
    if not on:
        gaps.append(("way_back.untried", "nobody has tried the way back yet"))
    elif on > today or not said(back.get("tried_with")) or not (paths(back.get("evidence")) or outside(back.get("evidence"))):
        gaps.append(("way_back.untried", "the trial does not count: it needs a past date, `tried_with` and `evidence`"))
    elif (today - on).days > every:
        gaps.append(("way_back.untried", f"the way back was last tried on {on}, more than {every:g} days ago"))
    return gaps


def check_release(data: dict, today: date) -> tuple[list[Finding], list[str], list[str]]:
    lines, notices, findings = data[""], [], []

    def add(rule: str, key: str, name: str, text: str) -> None:
        findings.append(Finding(rule, name, lines.get(key, lines[""]), text))

    strategy, stop, back = data.get("strategy"), data.get("stop"), data.get("way_back")
    if strategy not in STRATEGIES:
        add("OPS-L3", "strategy", "strategy", f"`strategy` is one of {', '.join(STRATEGIES)}")
    elif strategy == "direct":
        if not said(data.get("why")):
            add("OPS-L3", "strategy", "why", "every user gets the version at once and `why` does not say why that is fine")
    else:
        if not isinstance(data.get("steps"), list) or not data["steps"]:
            add("OPS-L3", "strategy", "steps", "`steps` does not say who gets the version first, and for how long")
        if not said(data.get("decides")):
            add("OPS-L1", "strategy", "decides", "`decides` does not say who stops a release")
        if not isinstance(stop, list) or not stop or not all(isinstance(s, dict) and said(s.get("name")) for s in stop):
            add("OPS-L1", "strategy", "stop", "`stop` lists no signal, with a name, that stops a release")
            stop = []
        for i, signal in enumerate(stop):
            gaps = signal_gaps(signal)
            if gaps:
                add("OPS-L1", f"stop.{i}", f"stop.{signal['name']}", f"{signal['name']}: {'; '.join(gaps)}")
            if outside(signal.get("read_from")):
                notices.append(f"{signal['name']} is read outside the repository: {outside(signal['read_from'])}")
    every = data.get("try_every_days", TRY_DAYS)
    if not number(every):
        raise NotRun("tailoring: `try_every_days` is a number of days")
    if "try_every_days" not in data:
        notices.append(f"`try_every_days` is not given: {TRY_DAYS} was used")
    if not isinstance(back, dict):
        add("OPS-L2", "way_back", "way_back", "`way_back` does not say how a release is taken back")
    else:
        for name, text in way_back_gaps(back, every, today):
            add("OPS-L2", "way_back", name, text)
        if outside(back.get("by")):
            notices.append(f"the way back is outside the repository: {outside(back['by'])}")
    if paths(data.get("proposed")):
        notices.append(f"proposed, for the owner to confirm: {', '.join(paths(data['proposed']))}")
    return findings, notices, []


CHECKS = {"flags": check_flags, "release": check_release}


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
        if entry and not decision and finding.name.startswith(TIMED):
            entry = None
            notices.append(f"`known` does not cover {finding.name}, which comes with time: only an accepted decision does")
        new += entry is None
        marked.append(replace(finding, waived_by=decision) if decision else finding)
    present = {(f.rule, f.name) for f in findings}
    return marked, new, notices + [f"`known` lists {rule} {name}, which is no longer found: take it away"
                                   for rule, name in by_key if rule in RULES[check] and (rule, name) not in present]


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
        findings, notices, blind = CHECKS[args.check](data, args.today)
        findings, new, stale = apart_known(data, args.check, findings)
        if blind and not new:
            raise NotRun(blind[0])
    except Exception as exc:  # never the text of an unexpected error, which can quote a value
        reason = clean(exc) if isinstance(exc, NotRun) else f"unexpected {type(exc).__name__}"
        print(f"{args.check}: not run: {reason}")
        print(report(args.check, [], reason))
        return NOT_RUN
    kept = f", {len(findings) - new} listed in `known`" if len(findings) > new else ""
    print(f"{args.check}: {'failed' if new else 'passed'}{kept}")
    for line in dict.fromkeys(notices + blind + stale):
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
