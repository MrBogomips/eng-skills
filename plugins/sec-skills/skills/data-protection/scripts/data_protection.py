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
import re
import shlex
import subprocess
import sys
from pathlib import Path

import sec_common as common
from sec_common import Finding, NotRun, Tailoring

common.require_version("0.4.0")

SKILL, SCRIPT = "data-protection", "skills/data-protection/scripts/data_protection.py"
TAILORING = ".sec-skills/data-protection.md"
TEST_MINUTES = 15

RULES = {
    "SEC-D1": ("medium", "Every stored field is in the census: a personal one with its class, purpose and retention."),
    "SEC-D2": ("high", "Every retention time is enforced by code that runs, on every copy."),
    "SEC-D3": ("high", "No personal data in logs, traces, metrics, addresses or error messages."),
    "SEC-D4": ("high", "What leaves the service holds only the fields its receiver needs."),
    "SEC-D5": ("medium", "The fields of a class marked for encryption are encrypted before they are stored."),
    "SEC-D6": ("medium", "Access to the fields of a traced class leaves a trace, with who from a verified identity."),
    "SEC-D7": ("medium", "A field is collected and stored only where its purpose uses it."),
}
CHECK_RULES = {"census-values": ["SEC-D1"], "census-complete": ["SEC-D1"], "retention-enforced": ["SEC-D2"]}
NOT_COVERED = [
    "whether the project complies with any law: these are technical checks, and a legal judgement is for a person",
    "whether a class, a purpose or a retention time is the right one: people decide that",
    "what people write in free text, and what is inside documents, images and serialized copies",
    "logs, traffic, destinations, encryption and access (SEC-D3 to SEC-D7): they are for the reviewer",
    "backups, and data kept by other services and outside the model the project's test reads",
]


# ---------------------------------------------------------------------------- tailoring and census

def named(tail: Tailoring, key: str, name: str, needs: tuple = ()) -> dict:
    """The entries of a list of maps, by name."""
    out = {}
    for index, entry in enumerate(tail.items(key)):
        if not isinstance(entry, dict) or not all(entry.get(k) for k in (name, *needs)):
            raise NotRun(f"{tail.at((key, index))}: an entry of {key} needs {', '.join((name, *needs))}")
        if entry[name] in out:
            raise NotRun(f"{tail.at((key, index))}: {entry[name]} is written twice in {key}")
        out[entry[name]] = (entry, tail.at((key, index)))
    return out


def load_census(root: Path, tail: Tailoring) -> Tailoring:
    label = tail.text("census")
    if not label:
        raise NotRun(f"{tail.at('census')}: census does not say where the file is")
    if not inside(root, label):
        raise NotRun(f"{tail.at('census')}: {label} is not a file of the project")
    census = common.load_tailoring(root, label)
    if not census.items("fields") and not census.items("not_personal"):
        raise NotRun(f"{label}: the census lists no field")
    for index, entry in enumerate(census.items("fields")):
        if not isinstance(entry, dict) or not entry.get("field"):
            raise NotRun(f"{census.at(('fields', index))}: an entry of fields needs `field`")
    return census


def inside(root: Path, label: str) -> bool:
    """Whether a path names an existing file of the project."""
    path = (root / label).resolve()
    return root in path.parents and path.is_file()


# ---------------------------------------------------------------------------- checks

def check_values(root: Path, tail: Tailoring) -> list[Finding]:
    census = load_census(root, tail)
    classes, retention = named(tail, "classes", "class"), named(tail, "retention", "name", ("keep",))
    out, seen = [], set()
    entries = [(e["field"], census.at(("fields", i)), e) for i, e in enumerate(census.items("fields"))]
    entries += [(str(n), census.at(("not_personal", i)), None) for i, n in enumerate(census.items("not_personal"))]
    for field, where, entry in entries:
        problems = ["is listed twice"] if field in seen else []
        seen.add(field)
        if entry is not None:
            for key, known in (("class", classes), ("purpose", None), ("retention", retention)):
                value = entry.get(key)
                if not value:
                    problems.append(f"has no {key}")
                elif known is not None and value not in known:
                    problems.append(f"has {key} {value}, which the tailoring does not define")
        out += [Finding("SEC-D1", where, f"{field} {p}", "complete the entry, or have a person decide the value", field)
                for p in problems]
    for index, entry in enumerate(census.items("destinations")):
        where = census.at(("destinations", index))
        if not isinstance(entry, dict) or not entry.get("destination") or not isinstance(entry.get("fields"), list):
            raise NotRun(f"{where}: an entry of destinations needs `destination` and a list `fields`")
        name = entry["destination"]
        if not entry.get("purpose"):
            out.append(Finding("SEC-D1", where, f"destination {name} has no purpose", "say why it gets the data", name))
        out += [Finding("SEC-D1", where, f"destination {name} gets {f}, which the census does not list", "list the field, or correct the name", name)
                for f in entry["fields"] if f not in seen]
    return out


def check_retention(root: Path, tail: Tailoring) -> list[Finding]:
    used = {e.get("retention") for e in load_census(root, tail).items("fields")}
    out = []
    for name, (entry, where) in named(tail, "retention", "name", ("keep",)).items():
        if name not in used:
            continue
        for key, what in (("enforced_by", "code that enforces it"), ("tested_by", "test that proves it")):
            path = entry.get(key)
            if not path:
                out.append(Finding("SEC-D2", where, f"retention {name} ({entry['keep']}) names no {what}",
                                   f"write it and name its file in {key}", name))
            elif not inside(root, str(path)):
                out.append(Finding("SEC-D2", where, f"retention {name}: {path} is not a file of the project",
                                   f"correct {key}", name))
    return out


def check_complete(root: Path, tail: Tailoring) -> list[Finding]:
    """Run the project's census test. Only a test seen to run counts: a build error or an empty filter is not an outcome."""
    load_census(root, tail)
    command, where = tail.text("census_test"), tail.at("census_test")
    if not command:
        raise NotRun(f"{where}: census_test does not say how to run the test")
    try:
        done = subprocess.run(shlex.split(command), cwd=root, capture_output=True, text=True, errors="replace",
                              timeout=TEST_MINUTES * 60)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        raise NotRun(f"{command}: {exc}") from exc
    text = done.stdout + done.stderr
    if done.returncode == 0:
        if not ran(text):
            raise NotRun(f"{command}: ended well, and no test was seen to run: check its filter")
        return []
    lines = list(dict.fromkeys(m.strip() for m in re.findall(r"\bcensus: ([\w.$]+ is (?:stored and not listed|listed and not stored))", text)))
    if not lines and not re.search(r"PersonalDataCensus\w*[^\r\n]*FAIL|FAIL\w*[^\r\n]*PersonalDataCensus", text, re.IGNORECASE):
        last = next((line.strip() for line in reversed(text.splitlines()) if line.strip()), "no output")
        raise NotRun(f"{command}: exit status {done.returncode} before the comparison: {last[:200]}")
    return [Finding("SEC-D1", where, line, "add it to the census, with its class, purpose and retention when it is personal, or "
                    "remove the entry that is no longer stored", line.split(" ")[0]) for line in lines] or \
           [Finding("SEC-D1", where, "the census test fails", f"run it and read its message: {command}")]


def ran(text: str) -> bool:
    """Whether a test runner says that at least one test ran and succeeded."""
    counts = re.findall(r"\bPassed:\s*(\d+)|\bTests run: (\d+)|\bsucceeded: (\d+)", text)
    if counts:
        return any(int(n) for groups in counts for n in groups if n)
    return "BUILD SUCCESSFUL" in text       # Gradle fails on its own when a filter matches no test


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
    missing = [key for key in ("census", "census_test", "classes", "retention") if not tail.values.get(key)]
    missing += [f"{key} of {name}" for name, (entry, _) in retention.items() for key in ("enforced_by", "tested_by") if not entry.get(key)]
    out = json.dumps(tail.values, indent=2, ensure_ascii=False) + "\n"
    return out + (f"not chosen yet: {', '.join(missing)}\n" if missing else "")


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
        print(f"not run: {exc}", file=sys.stderr)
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
