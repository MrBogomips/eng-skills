#!/usr/bin/env python3
"""Checks on the census of personal data: complete values, complete list, retention enforced.

Part of the sec-skills plugin, skill data-protection. The skill copies the files of this folder into the project at
.sec-skills/scripts/, so that the checks run in CI without the plugin installed. Standard library only, Python 3.9 or
later. Only census-complete builds anything: it runs the project's own test, named in the tailoring.

    data_protection.py check <census-values|census-complete|retention-enforced>
    data_protection.py config                     print the tailoring's values
    data_protection.py skill-run [--since STAMP] [--outcome ok|failed|not_run]

Exit status: 0 no findings on the rules verified (or the command did its work), 1 findings, 2 not run.
When HARNESS_TRACE_DIR names an absolute folder, every run appends one event to sec-skills.jsonl there.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

import sec_common as common
from sec_common import Finding, NotRun, Tailoring

common.require_version("0.4.0")

SKILL, SCRIPT = "data-protection", "skills/data-protection/scripts/data_protection.py"
TAILORING = ".sec-skills/data-protection.md"
TEST_MINUTES = 15
STORED_VARIABLE = "SEC_SKILLS_STORED_FIELDS"     # the file where the census test writes what the model stores
CENSUS_KEYS = ("fields", "not_personal", "other_stores", "destinations")
COMMENT = re.compile(r"/\*.*?\*/|(?<!:)//[^\n]*", re.DOTALL)
MARKED = (".cs", ".java", ".kt")                # languages whose tests carry a marker
TEST_MARKER = re.compile(r"\[\s*(?:Fact|Theory|Test|TestCase|TestMethod)\b|@(?:Test|ParameterizedTest)\b")
SWITCHED_OFF = re.compile(r"@(?:Disabled|Enabled|Ignore)|\bAssum(?:e|ptions?)\b|\bExplicit\b|\bIgnore\b|(?<!\)\.)\bSkip|^\s*#if\b"
                          r"|mark\.skip|(?<!\)\.)\b(?:skip|skipif|xit|xtest)\(", re.MULTILINE)
ENTRY = re.compile(r"""^\s*- (?:\{\s*field:\s*)?"?([\w.$]+)"?\s*(?:[,}#].*)?\r?$""", re.MULTILINE)     # as the census tests read it

RULES = {
    "SEC-D1": ("medium", "Every stored field is in the census: a personal one with its class, purpose and retention."),
    "SEC-D2": ("high", "Every retention time is enforced by code that runs, on every copy."),
    "SEC-D3": ("high", "No personal data in logs, traces, metrics, URLs or error messages."),
    "SEC-D4": ("high", "What leaves the service holds only the fields its receiver needs."),
    "SEC-D5": ("medium", "The most sensitive fields are encrypted, or hashed, before they are stored."),
    "SEC-D6": ("medium", "Access to the most sensitive fields leaves a trace, with who from a verified identity."),
    "SEC-D7": ("low", "Every personal field stored is used by some code, and copied only where the original cannot serve."),
}
CHECK_RULES = {"census-values": ["SEC-D1"], "census-complete": ["SEC-D1"], "retention-enforced": ["SEC-D2"]}
NOT_COVERED = [
    "whether the project complies with any law: these are technical checks, and a legal judgement is for a person",
    "whether a class, a purpose or a retention time is the right one, and who accepted a decision: people do that",
    "what people write in free text, and what is inside documents, images and serialized copies",
    "logs, traffic, destinations, encryption, access and fields nobody uses (SEC-D3 to SEC-D7): they are for the reviewer",
    "backups, and data kept by other services and outside the model the project's test reads",
]


# ---------------------------------------------------------------------------- tailoring and census

def word(value, where: str, key: str) -> str | None:
    """A name written as one value: a list or a map in its place is not something to compare."""
    if isinstance(value, (list, dict, bool)):
        raise NotRun(f"{where}: {key} holds one name or text, not a list, a map or true and false")
    return None if value is None else str(value).strip()


def named(tail: Tailoring, key: str, name: str, needs: tuple = ()) -> dict:
    """The entries of a list of maps, by name, each with where it is written."""
    out = {}
    for index, entry in enumerate(tail.items(key)):
        where = tail.at((key, index))
        if not isinstance(entry, dict) or not all(entry.get(k) for k in (name, *needs)):
            raise NotRun(f"{where}: an entry of {key} needs {', '.join((name, *needs))}")
        label = word(entry[name], where, name)
        if label in out:
            raise NotRun(f"{where}: {label} is written twice in {key}")
        out[label] = (entry, where)
    return out


def inside(root: Path, label: str) -> bool:
    """Whether a path names an existing file of the project."""
    try:
        path = (root / label).resolve()
        return root in path.parents and path.is_file()
    except (OSError, ValueError):       # not something a path can be
        return False


def load_census(root: Path, tail: Tailoring) -> Tailoring:
    label = tail.text("census")
    if not label:
        raise NotRun(f"{tail.at('census')}: census does not say where the file is")
    if not inside(root, label):
        raise NotRun(f"{tail.at('census')}: {label} is not a file of the project")
    census = common.load_tailoring(root, label)
    unknown = sorted(set(census.values) - set(CENSUS_KEYS))
    if unknown:
        raise NotRun(f"{census.at(unknown[0])}: {unknown[0]} is not a key of the census (use {', '.join(CENSUS_KEYS)})")
    for key, name in (("fields", "field"), ("other_stores", "field")):
        for index, entry in enumerate(census.items(key)):
            if not isinstance(entry, dict) or not entry.get(name):
                raise NotRun(f"{census.at((key, index))}: an entry of {key} needs `{name}`")
    stored = stored_names(census)
    if not stored:
        raise NotRun(f"{label}: the census lists no field")
    front = re.split(r"\r?\n---", common.read_source(root / label), maxsplit=1)[0]
    seen_by_test = ENTRY.findall(front)
    if sorted(seen_by_test) != sorted(stored):
        odd = sorted(set(seen_by_test) ^ set(stored)) or sorted(n for n in set(stored) if stored.count(n) != seen_by_test.count(n))
        raise NotRun(f"{label}: the census test would read {', '.join(odd)} differently: write each entry on one line, with "
                     "`field` first in `fields`, `store` first in `other_stores` and the name alone in `not_personal`")
    return census


def stored_names(census: Tailoring) -> list[str]:
    """What the census says the data model stores: the names the census test compares."""
    names = [word(e["field"], census.at(("fields", i)), "field") for i, e in enumerate(census.items("fields"))]
    return names + [word(n, census.at(("not_personal", i)), "an entry of not_personal") or ""
                    for i, n in enumerate(census.items("not_personal"))]


# ---------------------------------------------------------------------------- checks

def check_values(root: Path, tail: Tailoring) -> list[Finding]:
    census = load_census(root, tail)
    return incomplete(census, tail) + destinations(census) + test_in_place(root, tail)


def incomplete(census: Tailoring, tail: Tailoring) -> list[Finding]:
    """Fields without their three values, and names written twice."""
    known = {"class": named(tail, "classes", "class"), "purpose": None, "retention": named(tail, "retention", "name", ("keep",))}
    entries = [(census.at((key, i)), e) for key in ("fields", "other_stores") for i, e in enumerate(census.items(key))]
    out, seen = [], set()
    for where, entry in entries:
        field = word(entry["field"], where, "field")
        problems = ["is listed twice"] if field in seen else []
        seen.add(field)
        for key, options in known.items():
            value = word(entry.get(key), where, key)
            if not value:
                problems.append(f"has no {key}")
            elif options is not None and value not in options:
                problems.append(f"has {key} {value}, which the tailoring does not define")
        out += [Finding("SEC-D1", where, f"{field} {p}", "keep one entry" if p == "is listed twice" else
                        "complete the entry, or have a person decide the value", field) for p in problems]
    for index, name in enumerate(census.items("not_personal")):
        if name in seen:
            out.append(Finding("SEC-D1", census.at(("not_personal", index)), f"{name} is listed twice", "keep one entry", name))
        seen.add(name)
    return out


def destinations(census: Tailoring) -> list[Finding]:
    listed, out = {e["field"] for key in ("fields", "other_stores") for e in census.items(key)}, []
    for index, entry in enumerate(census.items("destinations")):
        where = census.at(("destinations", index))
        if not isinstance(entry, dict) or not entry.get("destination") or not isinstance(entry.get("fields"), list):
            raise NotRun(f"{where}: an entry of destinations needs `destination` and a list `fields`")
        name = word(entry["destination"], where, "destination")
        if not entry.get("purpose"):
            out.append(Finding("SEC-D1", where, f"{name} has no purpose", "say why it gets the data", name))
        out += [Finding("SEC-D1", where, f"{name} gets {f}, which the census does not list as personal", "list the field, or correct "
                        "the name", name) for f in (word(f, where, "an entry of fields") for f in entry["fields"]) if f not in listed]
    return out


def test_in_place(root: Path, tail: Tailoring) -> list[Finding]:
    """The census test is there, reads this census and is not switched off. That CI runs it is for the reviewer."""
    path, census, where = tail.text("census_test_file"), tail.text("census"), tail.at("census_test_file")
    fix = "add the census test, or correct the path"
    if not path:
        problem = "no test compares the census with the data model: census_test_file is not set"
    elif not inside(root, path):
        problem = f"census_test_file {path} is not a file of the project"
    else:
        text = COMMENT.sub("", common.read_source(root / path)) if path.endswith(MARKED) else common.read_source(root / path)
        if census not in text:
            problem, fix = f"{path} does not read {census}", "make the test read the census that `census` names"
        elif SWITCHED_OFF.search(text) or (path.endswith(MARKED) and not TEST_MARKER.search(text)):
            problem, fix = f"{path} is switched off, or can be skipped", "make the test run always"
        else:
            return []
    return [Finding("SEC-D1", where, problem, fix, census)]


def check_retention(root: Path, tail: Tailoring) -> list[Finding]:
    census, times = load_census(root, tail), named(tail, "retention", "name", ("keep",))
    entries = [(e, census.at((key, i))) for key in ("fields", "other_stores") for i, e in enumerate(census.items(key))]
    used = [(word(e["field"], where, "field"), word(e.get("retention"), where, "retention")) for e, where in entries]
    waived = {f.subject for f in common.apply_exceptions(root, tail, incomplete(census, tail), ["SEC-D1"]) if f.waived_by}
    without = [field for field, time in used if time not in times and field not in waived]
    if without:
        raise NotRun(f"no retention time the tailoring defines for {', '.join(without[:5])}{' and others' if len(without) > 5 else ''}: "
                     "see the check `census-values`")
    out = []
    for name, (entry, where) in times.items():
        if name not in {time for _, time in used}:
            continue
        files = {key: paths(entry, key) for key in ("enforced_by", "tested_by")}
        for key, what in (("enforced_by", "code that enforces it"), ("tested_by", "test that proves it")):
            if not files[key]:
                out.append(Finding("SEC-D2", where, f"{name} ({entry['keep']}) names no {what}", f"write it and name its file in {key}", name))
            out += [Finding("SEC-D2", where, f"{name}: {path} is not a file of the project", f"correct {key}", name)
                    for path in files[key] if not inside(root, path)]
        out += [Finding("SEC-D2", where, f"{name}: {path} is named both as the code and as its test", "name the test that runs the code", name)
                for path in files["tested_by"] if (root / path).resolve() in {(root / p).resolve() for p in files["enforced_by"]}
                and inside(root, path)]
    return out


def paths(entry: dict, key: str) -> list[str]:
    value = entry.get(key)
    return [str(p) for p in value] if isinstance(value, list) else [str(value)] if value else []


def check_complete(root: Path, tail: Tailoring) -> list[Finding]:
    """Run the project's census test and compare what it saw in the model with the census.

    The test writes the names of the stored fields in the file the variable names. Without that file it did not run,
    whatever the runner printed: a build error, an empty filter, a skipped test, a result taken from a cache.
    """
    census, command, where = load_census(root, tail), tail.text("census_test"), tail.at("census_test")
    if not command:
        raise NotRun(f"{where}: census_test does not say how to run the test")
    with tempfile.TemporaryDirectory() as folder:
        receipt, output = Path(folder, "stored-fields.txt"), Path(folder, "output.txt")
        try:
            with output.open("wb") as said:     # a file and not a pipe: a build server left running would hold the pipe open
                code = subprocess.run(shlex.split(command), cwd=root, stdin=subprocess.DEVNULL, stdout=said, stderr=said,
                                      timeout=TEST_MINUTES * 60, env={**os.environ, STORED_VARIABLE: str(receipt)}).returncode
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            raise NotRun(f"{command}: {exc}") from exc
        stored = {line.strip() for line in common.read_source(receipt).splitlines() if line.strip()} if receipt.is_file() else set()
        lines = [line.strip() for line in common.read_source(output).splitlines() if line.strip()]
    if not stored:
        last = lines[-1] if lines else "no output"
        raise NotRun(f"{command}: exit status {code}, and the census test did not say what is stored: {last[:200]}")
    listed = set(stored_names(census))
    out = [Finding("SEC-D1", where, f"{name} is stored and not listed", "add it to the census, with its class, purpose and retention when "
                   "it is personal", name) for name in sorted(stored - listed)]
    out += [Finding("SEC-D1", where, f"{name} is listed and not stored", "remove the entry", name) for name in sorted(listed - stored)]
    if code and not out:
        out = [Finding("SEC-D1", where, "the census matches the model and the census test fails", f"run it and read its message: {command}")]
    return out


CHECKS = {"census-values": check_values, "census-complete": check_complete, "retention-enforced": check_retention}


# ---------------------------------------------------------------------------- command line

def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    commands = [sub.add_parser("check", help="run one check")]
    commands[0].add_argument("name", choices=sorted(CHECKS))
    commands.append(sub.add_parser("config", help="print the tailoring's values, and fail on one it cannot use"))
    for command in commands:
        command.add_argument("--root", default=".", help="project root (default: current folder)")
        command.add_argument("--tailoring", default=TAILORING, help=f"tailoring file, relative to the root (default: {TAILORING})")
    run_ = sub.add_parser("skill-run", help="record the skill's own run: once to open it, once to close it")
    run_.add_argument("--since", help="the stamp the opening call printed")
    run_.add_argument("--outcome", choices=("ok", "failed", "not_run"), default="ok")
    return parser.parse_args(argv)


def config(root: Path, tail: Tailoring) -> str:
    """Every value, after the validation the checks make, then what nobody chose yet."""
    for name, (entry, where) in named(tail, "classes", "class").items():
        for key in ("encrypt", "trace_access"):
            if not isinstance(entry.get(key), (bool, type(None))):
                raise NotRun(f"{where}: {key} of {name} is {entry[key]} (use true or false)")
    retention = named(tail, "retention", "name", ("keep",))
    common.apply_exceptions(root, tail, [], list(RULES))
    missing = [key for key in ("census", "census_test", "census_test_file", "classes", "retention") if not tail.values.get(key)]
    missing += [f"{key} of {name}" for name, (entry, _) in retention.items() for key in ("enforced_by", "tested_by") if not paths(entry, key)]
    out = json.dumps(tail.values, indent=2, ensure_ascii=False).replace("##[", "## [") + "\n"
    return out + (f"not chosen yet: {', '.join(map(common.one_line, missing))}\n" if missing else "")


def _check(name: str, root: Path, label: str) -> int:
    findings, reason, shown = None, "", label if (root / label).is_file() else "none"
    try:
        tail = common.load_tailoring(root, label)
        findings = common.apply_exceptions(root, tail, CHECKS[name](root, tail), CHECK_RULES[name])
    except NotRun as exc:
        reason = str(exc)
    elsewhere = {r: "for the reviewer" for r in RULES if all(r not in rs for rs in CHECK_RULES.values())}
    elsewhere.update({r: f"see the check `{c}`" for c, rs in CHECK_RULES.items() for r in rs if r not in CHECK_RULES[name]})
    head = common.header(f"Data protection check: {name}", root, shown, "data_protection.py")
    sys.stdout.write(common.check_report(name, head, NOT_COVERED, RULES, CHECK_RULES[name], dict(sorted(elsewhere.items())),
                                         findings, reason))
    return common.exit_status(findings)


def run(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.command == "check":
        return _check(args.name, root, args.tailoring)
    try:
        sys.stdout.write(config(root, common.load_tailoring(root, args.tailoring)))
    except NotRun as exc:
        print(f"not run: {common.one_line(exc)}", file=sys.stderr)
        return common.EXIT_NOT_RUN
    return common.EXIT_CLEAN


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    if args.command == "skill-run":
        print(common.skill_run(SKILL, args.since, args.outcome))
        return common.EXIT_CLEAN
    return common.traced(SKILL, SCRIPT, args.command, lambda: run(args), getattr(args, "name", ""))


if __name__ == "__main__":
    sys.exit(main())
