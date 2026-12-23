#!/usr/bin/env python3
"""Checks of the release-rollout skill, run from the project root.

    rollout.py flags       the flags the code reads against their register, and what the register lacks (OPS-L5, OPS-L6)
    rollout.py expired     temporary flags past their date (OPS-L5)
    rollout.py release     strategy, stop signals and tried way back of the releases (OPS-L1 to OPS-L3)

The tailoring file, .ops-skills/release-rollout.md (`--tailoring` for another path), holds the choices and says where
the register is and which calls read a flag. `expired` and `release` depend on today's date (`--today` for another).
Exit status: 0 passed, 1 failed, 2 not run. The output ends with a findings block a script can read.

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

TAILORING = ".ops-skills/release-rollout.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.4.0"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "release-rollout", "skills/release-rollout/scripts/rollout.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
SEVERITY = {"OPS-L1": "high", "OPS-L2": "high", "OPS-L3": "medium", "OPS-L5": "medium", "OPS-L6": "medium"}
RULES = {"flags": ("OPS-L5", "OPS-L6"), "expired": ("OPS-L5",), "release": ("OPS-L1", "OPS-L2", "OPS-L3")}
STRATEGIES = ("direct", "gradual", "canary", "blue-green")  # the options of the shared taxonomy
TRY_DAYS = 180   # used, with a notice, when the project gives no figure
EXPIRED = "expired."  # begins the names of the findings of `expired`
CSHARP, HASH_COMMENTS = {".cs", ".cshtml", ".razor"}, {".py", ".rb", ".php"}
CODE = CSHARP | HASH_COMMENTS | {".java", ".kt", ".scala", ".groovy", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx",
        ".mts", ".cts", ".vue", ".svelte", ".go", ".rs", ".swift", ".dart"}
NOT_READ = re.compile(r"(?i)\A(?:bin|obj|target|build|dist|out|node_modules|\.\w.*|tests?|__tests__|.*[.\-_]tests?)\Z")
TEST_FILE = re.compile(r"(?i)test_.*|.*(?:_test|\.test|\.spec)\.\w+|.*_spec\.(?:rb|[cm]?[jt]sx?)")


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

def register(data: dict, settings: dict) -> tuple[str, dict[str, dict]]:
    """The register's path, and its flags by name: a YAML or JSON file, or the front matter of the tailoring."""
    path, listed = settings.get("register"), settings.get("list")
    if not said(path) or not said(listed):
        raise NotRun("tailoring: `flags` gives `register`, a file, and `list`, the key that holds the flags in it")
    try:
        if Path(path).suffix == ".md":
            path, content = data[""][""].rsplit(":", 1)[0], data
        else:
            text = Path(path).read_text(encoding="utf-8-sig")
            if Path(path).suffix != ".json":
                well_written(yaml.compose(text), path, text, above=0)
            content = json.loads(text) if Path(path).suffix == ".json" else yaml.safe_load(text)
    except (OSError, UnicodeDecodeError, yaml.YAMLError, ValueError) as exc:
        raise NotRun(f"the register {path} cannot be read as YAML or JSON ({type(exc).__name__})") from exc
    for key in listed.split("."):
        content = content.get(key) if isinstance(content, dict) else None
    if isinstance(content, dict):
        flags = list(content.items())
    elif isinstance(content, list):
        key = settings.get("name", "name")
        flags = [(entry.get(key) if isinstance(entry, dict) else None, entry) for entry in content]
    else:
        raise NotRun(f"the register {path} has no `{listed}`")
    if not all(said(name) and isinstance(fields, dict) for name, fields in flags):
        raise NotRun(f"the register {path}: every flag has a name and its fields")
    if len(dict(flags)) != len(flags):
        raise NotRun(f"the register {path} gives a flag twice")
    return path, dict(flags)


def line_of(path: str, name: str) -> str:
    """Where the register names a flag: the first line that holds the name whole."""
    whole = re.compile(rf"(?<![\w.-]){re.escape(name)}(?![\w.-])")
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    return f"{path}:{next((n for n, line in enumerate(lines, 1) if whole.search(line)), 1)}"


def lacks(settings: dict, fields: dict) -> list[tuple[str, str]]:
    """What a declared flag lacks: an owner, a known kind, a date."""
    kind_key, kind = settings.get("kind"), fields.get(settings.get("kind"))
    gaps = [] if said(fields.get(settings.get("owner", "owner"))) else [("owner", "has no owner")]
    if kind_key and kind not in settings["temporary"] + settings["permanent"]:
        gaps.append(("kind", "has a kind that is neither in `temporary` nor in `permanent`"))
    elif temporary(settings, fields) and not as_date(fields.get(settings.get("expires", "expires"))):
        gaps.append(("expires", "does not say until when it is needed, as YYYY-MM-DD"))
    return gaps


def temporary(settings: dict, fields: dict) -> bool:
    if settings.get("kind"):
        return fields.get(settings["kind"]) in settings["temporary"]
    return fields.get(settings.get("expires", "expires")) != "never"


def sources(folders: list[str]) -> dict[str, str]:
    """The text of the code files, tests left out, without the lines that begin with a comment mark."""
    texts = {}
    for folder in folders:
        if not os.path.exists(folder):
            raise NotRun(f"tailoring: `flags.read_in` names {folder}, which does not exist")
        files = [Path(folder)] if os.path.isfile(folder) else []
        for base, inner, names in os.walk(folder):
            inner[:] = sorted(d for d in inner if not NOT_READ.match(d))
            files += [Path(base, n) for n in sorted(names) if Path(n).suffix in CODE and not TEST_FILE.fullmatch(n)]
        for file in files:
            mark = r"//|/\*|\*(?=[\s/]|$)" + ("|#" if file.suffix in HASH_COMMENTS else "")
            text = file.read_text(encoding="utf-8-sig", errors="replace")
            texts[file.as_posix()] = re.sub(rf"(?m)^[ \t]*(?:{mark}).*$", "", text)
    return texts


def constants(texts: dict[str, str]) -> dict[str, str]:
    """The constants that hold a text. One whose definitions differ, or are joined to something, holds an empty one."""
    line = re.compile(r"(?m)^(.*)\b([A-Z]\w*)[ \t]*(?::[ \t]*[\w.]+[ \t]*)?=\s*([\"'`])([^\"'`$\n]+)\3(?=\s*([+%.]?))")
    held = {}
    for text in texts.values():
        for before, name, _, value, joined in line.findall(text):
            fixed = name.isupper() or re.search(r"\b(?:const|final|readonly|val)\b", before)
            value = value if fixed and not joined else ""
            held[name] = value if held.get(name, value) == value else ""
    return held


def reads(calls: list[str], texts: dict[str, str]) -> tuple[dict[str, str], list[str], set[str]]:
    """Each flag the code reads, with its first place; the places whose flag cannot be told; the calls found."""
    call = re.compile(rf"(?<!\w)({'|'.join(map(re.escape, calls))})\s*(?:<[^<>()]*>)?\(\s*([^,)\n]*)(\s*[,)]?)")
    # A definition: `def f(name)`, `f(string name)`, `f(name: string)`; in C# the last form is a named argument.
    named = re.compile(r"(?!(?:await|new|not|return|typeof)\s)(?:(?:@[\w.]+|\[[\w.]+\]|final|ref|out|in|this|params|vararg)\s+"
                       r"(?!(?:as|if|in|is|or|and)\b))*"
                       r"[\w.<>@\[\]]+\??\s+(?!(?:as|if|in|is|or|and)\b)\w+")
    capital = re.compile(r"(?:[A-Z]\w*\.)*[A-Z]\w*|(?:\w+\.)+[A-Z][A-Z0-9_]*")
    typed = re.compile(r"\w+\??\s*:\s*[\w.]+")
    held, found, untold, seen = constants(texts), {}, [], set()
    for path, text in texts.items():
        csharp = Path(path).suffix in CSHARP
        for match in call.finditer(text):
            before = text[text.rfind("\n", 0, match.start()) + 1:match.start()]
            argument, place = match[2].strip(), f"{path}:{text.count(chr(10), 0, match.start()) + 1}"
            if csharp:
                argument = re.sub(r"^\w+:\s*", "", argument)
            if re.search(r"\b(?:def|function|func|fn|fun)\s+$", before) or not argument or named.fullmatch(argument) \
                    or not csharp and typed.fullmatch(argument):
                continue
            literal = re.fullmatch(r"([\"'`])([^\"'`$\n]+)\1", argument)
            name = literal[2] if literal else \
                held.get(argument.split(".")[-1], "") if capital.fullmatch(argument) else ""
            seen.add(match[1])
            if name and match[3].strip():
                found.setdefault(name, place)
            else:
                untold.append(place)
    return found, untold, seen


def flag_settings(data: dict) -> dict:
    settings = data.get("flags")
    if not isinstance(settings, dict):
        raise NotRun("the tailoring has no `flags`")
    if settings.get("kind") and not all(isinstance(settings.get(k), list) for k in ("temporary", "permanent")):
        raise NotRun("tailoring: with `kind`, `flags` gives the lists `temporary` and `permanent`")
    return settings


NO_FLAGS = "the tailoring says that the project has no flags"


def check_flags(data: dict, today: date) -> tuple[list[Finding], list[str], list[str]]:
    if data.get("flags") == "none":
        return [], [NO_FLAGS], []
    settings = flag_settings(data)
    calls, folders = paths(settings.get("calls")), paths(settings.get("read_in"))
    if not calls or not folders:
        raise NotRun("tailoring: `flags` gives `calls`, the functions that read a flag, and `read_in`, the folders")
    path, declared = register(data, settings)
    findings = [Finding("OPS-L5", f"{what}.{name}", line_of(path, name), f"{name} {text}")
                for name, fields in declared.items() for what, text in lacks(settings, fields)]
    found, untold, seen = reads(calls, sources(folders))
    if not seen:
        if not declared:
            return [], ["no flag is declared and none is read: when it stays so, write `flags: none`"], []
        return findings, [], [f"no call of {', '.join(calls)} was found in {', '.join(folders)}: the code was not compared"]
    notices = [f"no call of {name} was found: is it still the name?" for name in calls if name not in seen]
    findings += [Finding("OPS-L6", f"undeclared.{name}", place, f"{name} is read here and is not in {path}")
                 for name, place in found.items() if name not in declared]
    notices += [f"{place}: the flag this call reads cannot be told: check it by hand" for place in untold]
    for name in [n for n in declared if n not in found]:
        if untold:
            notices.append(f"{name} is read by no call whose flag can be told")
        else:
            findings.append(Finding("OPS-L6", f"unread.{name}", line_of(path, name), f"{name} is declared and nothing reads it"))
    return findings, notices, []


def check_expired(data: dict, today: date) -> tuple[list[Finding], list[str], list[str]]:
    if data.get("flags") == "none":
        return [], [NO_FLAGS], []
    settings, findings, notices = flag_settings(data), [], []
    path, declared = register(data, settings)
    for name, fields in declared.items():
        until, owner = as_date(fields.get(settings.get("expires", "expires"))), fields.get(settings.get("owner", "owner"))
        if not temporary(settings, fields):
            if settings.get("kind") and fields.get(settings["kind"]) not in settings["permanent"]:
                notices.append(f"{name} has an unknown kind: its date was not compared")
            continue
        if not until:
            notices.append(f"{name} has no date to compare")
        elif until < today:
            findings.append(Finding("OPS-L5", EXPIRED + name, line_of(path, name),
                                    f"{name} was needed until {until}" + (f"; its owner is {owner}" if said(owner) else "")))
    return findings, notices, []


# ---------------------------------------------------------------- release

def signal_gaps(signal: dict) -> list[str]:
    """What keeps a stop signal from stopping anything."""
    above, below, usual = signal.get("stop_above"), signal.get("stop_below"), signal.get("usual")
    gaps = [] if said(signal.get("measure")) else ["`measure` is not given"]
    if absent(signal.get("read_from")):
        gaps.append(f"`read_from` {absent(signal.get('read_from'))}")
    if (above is None) == (below is None) or not number(below if above is None else above, 0):
        gaps.append("the number that stops the release is one of `stop_above` and `stop_below`")
    if not number(signal.get("over_minutes"), 0):
        gaps.append("`over_minutes` does not say how long it must last")
    if number(usual, 0) and (number(above, 0) and usual > above or number(below, 0) and usual < below):
        gaps.append("its usual value already stops the release")
    return gaps


def way_back_gaps(back: dict, every: float, today: date) -> list[tuple[str, str]]:
    gaps = [("way_back.by", f"what takes a release back {absent(back.get('by'))}")] if absent(back.get("by")) else []
    if not said(back.get("data")):
        gaps.append(("way_back.data", "`data` does not say why the previous version works on the data the new one leaves"))
    on = as_date(back.get("tried_on"))
    if not on:
        gaps.append(("way_back.untried", "nobody has tried the way back yet: `tried_on` holds no date, as YYYY-MM-DD"))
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
    if not strategy and not stop and not back:
        raise NotRun("the tailoring says nothing about releases yet: `strategy`, `stop`, `way_back`")
    if strategy not in STRATEGIES:
        add("OPS-L3", "strategy", "strategy", f"`strategy` is one of {', '.join(STRATEGIES)}")
    elif strategy == "direct":
        if not said(data.get("why")):
            add("OPS-L3", "strategy", "why", "every user gets the version at once and `why` does not say why that is fine")
    else:
        steps = data.get("steps")
        told = [[isinstance(step, dict) and (said(step.get(key)) or number(step.get(key))) for key in ("to", "hold")]
                for step in (steps if isinstance(steps, list) else [])]
        if not told or not all(to for to, _ in told) or not all(hold for _, hold in told[:-1] or told):
            add("OPS-L3", "steps", "steps", "`steps` does not say who gets the version, in order, and how long each step but "
                                            "the last holds")
        if not said(data.get("decides")):
            add("OPS-L1", "strategy", "decides", "`decides` does not say who stops a release")
        if not isinstance(stop, list) or not stop or not all(isinstance(s, dict) and said(s.get("name")) for s in stop):
            add("OPS-L1", "strategy", "stop", "`stop` lists no signal, with a name, that stops a release")
            stop = []
        for i, signal in enumerate(stop):
            gaps = signal_gaps(signal)
            if gaps:
                add("OPS-L1", f"stop.{i}", f"stop.{signal['name']}", f"{signal['name']}: {'; '.join(gaps)}")
            if not number(signal.get("usual"), 0):
                notices.append(f"{signal['name']}: `usual` is not a number: whether it already stops the release was not compared")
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
        notices += [f"the evidence of the trial, {file}, is not in the repository" for file in paths(back.get("evidence"))
                    if "://" not in file and not os.path.exists(file)]
    if paths(data.get("proposed")):
        notices.append(f"proposed, for the owner to confirm: {', '.join(paths(data['proposed']))}")
    return findings, notices, []


CHECKS = {"flags": check_flags, "expired": check_expired, "release": check_release}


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
        if entry and not decision and (SEVERITY[finding.rule] == "high" or finding.name.startswith(EXPIRED)):
            entry = None
            notices.append(f"`known` does not cover {finding.name}: only an accepted decision does")
        new += entry is None
        marked.append(replace(finding, waived_by=decision) if decision else finding)
    present = {(f.rule, f.name) for f in findings}
    return marked, new, notices + [f"`known` lists {rule} {name}, which is no longer found: take it away"
                                   for rule, name in by_key if rule in RULES[check] and (rule, name) not in present
                                   and name.startswith(EXPIRED) == (check == "expired")]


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
