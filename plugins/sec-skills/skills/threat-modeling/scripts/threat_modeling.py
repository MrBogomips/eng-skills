#!/usr/bin/env python3
"""Checks on the threat model: it was read again where the code changed, and every threat is handled.

Part of the sec-skills plugin, skill threat-modeling. The skill copies the files of this folder into the project at
.sec-skills/scripts/, so that the checks run in CI without the plugin installed. Standard library only, Python 3.9 or
later. Nothing here builds or runs the project.

    threat_modeling.py check <model-current|threats-handled>
    threat_modeling.py seen (--file PATH [PATH ...] | --all)     record that the model was read again against these files
    threat_modeling.py config                                    print the tailoring's values
    threat_modeling.py skill-run [--since STAMP] [--outcome ok|failed|not_run]

Exit status: 0 no findings on the rules verified (or the command did its work), 1 findings, 2 not run.
When HARNESS_TRACE_DIR names an absolute folder, every run appends one event to sec-skills.jsonl there.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import sec_common as common
from sec_common import Finding, NotRun, Tailoring, inside, named, paths, word

common.require_version("0.4.0")

SKILL, SCRIPT = "threat-modeling", "skills/threat-modeling/scripts/threat_modeling.py"
TAILORING = ".sec-skills/threat-modeling.md"
MODEL_KEYS = ("boundaries", "threats", "invariants", "finding_classes", "seen")
STATES = ("open", "controlled", "accepted")
RULES = {
    "SEC-T1": ("medium", "Every way outside data gets in is in the model, and the model is read again when the code there changes."),
    "SEC-T2": ("high", "Every threat is stopped by an invariant the code enforces and a test proves, or accepted in a decision."),
    "SEC-T3": ("high", "What an agent read from outside never decides an action alone: code outside the model limits it."),
    "SEC-T4": ("medium", "A class of findings reviewers leave out has a reason, and hides no threat and no rule."),
}
CHECK_RULES = {"model-current": ["SEC-T1"], "threats-handled": ["SEC-T2", "SEC-T4"]}
NOT_COVERED = [
    "threats nobody wrote in the model, and whether what it says is true: people and the reviewer judge that",
    "whether someone read the code before recording a file as seen",
    "outside data that enters in a file with none of the marks in `marks`, outside `source`, or named nowhere in the model",
    "whether an invariant's code and test do what the invariant says, and what an agent may do (SEC-T3): the reviewer reads them",
    "vulnerabilities, which were not searched for, and the running system",
]


# ---------------------------------------------------------------------------- the model

def load_model(root: Path, tail: Tailoring) -> Tailoring:
    label = tail.text("model")
    if not label:
        raise NotRun(f"{tail.at('model')}: model does not say where the file is")
    if not inside(root, label):
        raise NotRun(f"{tail.at('model')}: {label} is not a file of the project")
    model = common.load_tailoring(root, label)
    unknown = sorted(set(model.values) - set(MODEL_KEYS))
    if unknown:
        raise NotRun(f"{model.at(unknown[0])}: {unknown[0]} is not a key of the model (use {', '.join(MODEL_KEYS)})")
    return model


def boundaries(model: Tailoring) -> dict:
    found = named(model, "boundaries", "id", ("boundary", "unverified"))
    if not found:
        raise NotRun(f"{model.label}: the model lists no boundary")
    for name, (entry, where) in found.items():
        if not isinstance(entry.get("agent_reads"), bool):
            raise NotRun(f"{where}: agent_reads of {name} is {entry.get('agent_reads') or 'not set'} (use true or false)")
    return found


def threats(model: Tailoring) -> dict:
    found, known = named(model, "threats", "id", ("threat", "boundary", "severity", "status")), boundaries(model)
    if not found:
        raise NotRun(f"{model.label}: the model lists no threat")
    for name, (entry, where) in found.items():
        for key, options in (("boundary", known), ("severity", common.SEVERITIES), ("status", STATES)):
            value = word(entry[key], where, key)
            if value not in options:
                raise NotRun(f"{where}: {key} of {name} is {value} (use {', '.join(options)})")
    return found


# ---------------------------------------------------------------------------- files the model depends on

def as_pattern(glob: str) -> re.Pattern:
    """A path with *, which stays in one folder, and **, which crosses them."""
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        else:
            out, i = out + {"*": "[^/]*", "?": "[^/]"}.get(glob[i], re.escape(glob[i])), i + 1
    return re.compile(out + r"\Z")


def texts(tail: Tailoring, key: str) -> list[str]:
    return [word(v, tail.at((key, i)), f"an entry of {key}") or "" for i, v in enumerate(tail.items(key))]


def watched(root: Path, tail: Tailoring, model: Tailoring) -> tuple[dict, list[Finding]]:
    """The files the model depends on, each with the reason, and what cannot be watched."""
    source, marks, globs = texts(tail, "source"), texts(tail, "marks"), texts(tail, "watch")
    if not source or not marks or not all(source + marks + globs):
        raise NotRun(f"{tail.at('source')}: source and marks say where outside data enters: neither can be empty, nor hold an empty value")
    folders = []
    for i, folder in enumerate(source):
        path = (root / folder).resolve()
        if not path.is_dir() or (path != root and root not in path.parents):
            raise NotRun(f"{tail.at(('source', i))}: {folder} is not a folder of the project")
        folders.append("" if path == root else path.relative_to(root).as_posix() + "/")
    out, findings, files = {}, [], [name for name, _ in common.walk(root, ("",))]
    for name in files:
        if name != model.label and any(name.startswith(folder) for folder in folders):
            text = common.read_source(root / name)
            mark = next((m for m in marks if m in text), None)
            if mark:
                out[name] = f"it contains {mark}"
    if not out:
        findings.append(Finding("SEC-T1", tail.at("marks"), f"none of the marks is in {', '.join(source)}: a new way in would not be seen",
                                "use the marks of the project's stack", "marks"))
    for i, glob in enumerate(globs):
        matching = [name for name in files if as_pattern(glob).match(name)] or ([glob] if inside(root, glob) else [])
        if not matching:
            findings.append(Finding("SEC-T1", tail.at(("watch", i)), f"watch {glob} matches no file", "correct the path, or remove it", glob))
        out.update({name: f"watch names {glob}" for name in matching if name not in out})
    entries = [(n, "enters", e, w) for n, (e, w) in boundaries(model).items()]
    entries += [(n, "enforced_by", e, w) for n, (e, w) in named(model, "invariants", "id", ("invariant",)).items()]
    for name, key, entry, where in entries:
        for path in paths(entry, key):
            if inside(root, path):
                clean = (root / path).resolve().relative_to(root).as_posix()
                out.setdefault(clean, f"{name} names it")
            elif key == "enters":
                findings.append(Finding("SEC-T1", where, f"{name} enters at {path}, which is not a file of the project", "correct enters", name))
        if key == "enters" and not paths(entry, key):
            findings.append(Finding("SEC-T1", where, f"{name} does not say in which file it enters", "name the file in enters", name))
    return out, findings


def fingerprint(path: Path) -> str:
    """The same on every platform: line ends do not count."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16]


# ---------------------------------------------------------------------------- checks

def check_current(root: Path, tail: Tailoring) -> list[Finding]:
    model = load_model(root, tail)
    files, out = watched(root, tail, model)
    seen, listed = named(model, "seen", "file", ("print",)), model.at("seen")
    for name, reason in sorted(files.items()):
        if name not in seen:
            out.append(Finding("SEC-T1", name, f"the model was never read against {name}: {reason}",
                               "say in the model what enters there, if anything does, then record the file with `seen`", name))
        elif word(seen[name][0]["print"], seen[name][1], "print") != fingerprint(root / name):
            out.append(Finding("SEC-T1", name, f"{name} changed after the model was read against it", "read the change, correct the model where "
                               "it no longer holds, then record the file with `seen`", name))
    out += [Finding("SEC-T1", seen[name][1], f"{name} is recorded, and is gone or no longer enters into the model", "check that nothing "
                    "moved elsewhere, then drop it with `seen`", name) for name in sorted(set(seen) - set(files))]
    with_threat = {word(e["boundary"], w, "boundary") for e, w in threats(model).values()}
    out += [Finding("SEC-T1", where, f"{name} has no threat", "say what could go wrong there", name)
            for name, (_, where) in boundaries(model).items() if name not in with_threat]
    return out if out else [] if seen else [Finding("SEC-T1", listed, "no file was ever recorded as read", "record the files with `seen`", "seen")]


def check_handled(root: Path, tail: Tailoring) -> list[Finding]:
    model, out = load_model(root, tail), []
    invariants = named(model, "invariants", "id", ("invariant",))
    for name, (entry, where) in threats(model).items():
        label = f"{name} ({entry['severity']}, {entry['threat']})"
        if entry["status"] == "open":
            out.append(Finding("SEC-T2", where, f"{label} is open", "enforce an invariant and test it, or have a person accept the "
                               "threat in a decision", name))
        elif entry["status"] == "accepted":
            out.append(accepted(root, tail, name, label, entry, where))
        elif not paths(entry, "invariants"):
            out.append(Finding("SEC-T2", where, f"{label} is controlled by no invariant", "name the invariants that stop it", name))
        for used in paths(entry, "invariants"):
            if used not in invariants:
                raise NotRun(f"{where}: {name} names the invariant {used}, which the model does not list")
            if entry["status"] == "controlled":
                out += [f for f in unproved(root, used, *invariants[used]) if f not in out]
    return out + classes(model)


def accepted(root: Path, tail: Tailoring, name: str, label: str, entry: dict, where: str) -> Finding:
    decision, folder = word(entry.get("decision"), where, "decision"), tail.text("decisions_dir")
    if not decision:
        problem = "names no decision, so nobody accepted it"
    elif not folder or not (root / folder).is_dir():
        raise NotRun(f"{tail.at('decisions_dir')}: {name} names a decision and decisions_dir is not a folder")
    else:
        problem = common.decision_problem(root, folder, decision, "SEC-T2")
    if problem:
        return Finding("SEC-T2", where, f"{label} is accepted without effect: {problem}", "have a person accept the decision, or set the "
                       "threat to open", name)
    return Finding("SEC-T2", where, f"{label} is accepted", "none", name, decision)


def unproved(root: Path, name: str, entry: dict, where: str) -> list[Finding]:
    """What an invariant that stops a threat lacks: the code that enforces it, the test that proves it."""
    out, files = [], {key: paths(entry, key) for key in ("enforced_by", "tested_by")}
    for key, what in (("enforced_by", "code that enforces it"), ("tested_by", "test that proves it")):
        if not files[key]:
            out.append(Finding("SEC-T2", where, f"{name} names no {what}", f"write it and name its file in {key}, or set the threat to open", name))
        out += [Finding("SEC-T2", where, f"{name}: {path} is not a file of the project", f"correct {key}", name)
                for path in files[key] if not inside(root, path)]
    code = {(root / p).resolve() for p in files["enforced_by"]}
    out += [Finding("SEC-T2", where, f"{name}: {path} is named both as the code and as its test", "name the test that runs the code", name)
            for path in files["tested_by"] if inside(root, path) and (root / path).resolve() in code]
    return out


def classes(model: Tailoring) -> list[Finding]:
    out = []
    for name, (entry, where) in named(model, "finding_classes", "class").items():
        if not isinstance(entry.get("report"), bool):
            raise NotRun(f"{where}: report of {name} is {entry.get('report') or 'not set'} (use true or false)")
        if entry["report"] and entry.get("severity") not in common.SEVERITIES:
            raise NotRun(f"{where}: severity of {name} is {entry.get('severity') or 'not set'} (use {', '.join(common.SEVERITIES)})")
        if not entry["report"] and not word(entry.get("why"), where, "why"):
            out.append(Finding("SEC-T4", where, f"reviewers leave out {name}, and the model does not say why", "give the reason in why, or "
                               "set report to true", name))
    return out


CHECKS = {"model-current": check_current, "threats-handled": check_handled}


# ---------------------------------------------------------------------------- recording what was read

def record(root: Path, tail: Tailoring, names: list[str] | None) -> str:
    """Write the fingerprints of the files named, or of all of them, in the model's `seen` list."""
    model = load_model(root, tail)
    files, _ = watched(root, tail, model)
    seen = {} if names is None else {n: word(e["print"], w, "print") for n, (e, w) in named(model, "seen", "file", ("print",)).items()}
    for name in files if names is None else [Path(n).as_posix() for n in names]:
        if name in files:
            seen[name] = fingerprint(root / name)
        elif seen.pop(name, None) is None:
            raise NotRun(f"{name} is neither a file the model depends on nor one it recorded")
    lines = common.read_source(root / model.label).splitlines()
    end = next(i for i, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    start = next((i for i in range(1, end) if re.match(r"seen:", lines[i])), end)
    stop = next((i for i in range(start + 1, end) if re.match(r"[A-Za-z_]", lines[i])), end)
    block = [f"  - {{file: {json.dumps(n, ensure_ascii=False)}, print: {json.dumps(p)}}}" for n, p in sorted(seen.items())]
    lines[start:stop] = ["seen:" if block else "seen: []"] + block
    common.write_text(root / model.label, "\n".join(lines) + "\n")
    return f"{model.label}: {len(seen)} files recorded\n"


# ---------------------------------------------------------------------------- command line

def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    commands = [sub.add_parser("check", help="run one check")]
    commands[0].add_argument("name", choices=sorted(CHECKS))
    commands.append(sub.add_parser("seen", help="record files after reading the model against them"))
    which = commands[1].add_mutually_exclusive_group(required=True)
    which.add_argument("--file", nargs="+", help="files read again, relative to the root")
    which.add_argument("--all", action="store_true", help="every file the model depends on: after reading all of them")
    commands.append(sub.add_parser("config", help="print the tailoring's values, and fail on one it cannot use"))
    for command in commands:
        command.add_argument("--root", default=".", help="project root (default: current folder)")
        command.add_argument("--tailoring", default=TAILORING, help=f"tailoring file, relative to the root (default: {TAILORING})")
    run_ = sub.add_parser("skill-run", help="record the skill's own run: once to open it, once to close it")
    run_.add_argument("--since", help="the stamp the opening call printed")
    run_.add_argument("--outcome", choices=("ok", "failed", "not_run"), default="ok")
    return parser.parse_args(argv)


def config(root: Path, tail: Tailoring) -> str:
    for key in ("source", "marks", "watch"):
        texts(tail, key)
    common.apply_exceptions(root, tail, [], list(RULES))
    missing = [key for key in ("model", "source", "marks", "decisions_dir") if not tail.values.get(key)]
    out = json.dumps(tail.values, indent=2, ensure_ascii=False).replace("##[", "## [") + "\n"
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
    head = common.header(f"Threat model check: {name}", root, shown, "threat_modeling.py")
    sys.stdout.write(common.check_report(name, head, NOT_COVERED, RULES, CHECK_RULES[name], dict(sorted(elsewhere.items())),
                                         findings, reason))
    return common.exit_status(findings)


def run(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.command == "check":
        return _check(args.name, root, args.tailoring)
    try:
        tail = common.load_tailoring(root, args.tailoring)
        sys.stdout.write(config(root, tail) if args.command == "config" else record(root, tail, None if args.all else args.file))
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
