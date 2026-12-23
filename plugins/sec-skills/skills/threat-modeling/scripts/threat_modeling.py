#!/usr/bin/env python3
"""Checks on the threat model: it was read again where the code changed, and every threat is handled.

Part of the sec-skills plugin, skill threat-modeling. The skill copies the files of this folder into the project at
.sec-skills/scripts/, so that the checks run in CI without the plugin installed. Standard library only, Python 3.9 or
later. Nothing here builds or runs the project: it reads its files and asks git for their list.

    threat_modeling.py check <model-current|threats-handled>
    threat_modeling.py seen (--file PATH [PATH ...] | --all)     record that the model was read against these files
    threat_modeling.py config                                    print the tailoring's values
    threat_modeling.py skill-run [--since STAMP] [--outcome ok|failed|not_run]

Exit status: 0 no findings on the rules verified (or the command did its work), 1 findings, 2 not run.
When HARNESS_TRACE_DIR names an absolute folder, every run appends one event to sec-skills.jsonl there.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import re
import sys
from collections.abc import Iterable
from pathlib import Path

import sec_common as common

common.require_version("0.5.1")       # before the names below, which an older copy may not have

from sec_common import Finding, NotRun, Tailoring, inside, named, paths, word

SKILL, SCRIPT = "threat-modeling", "skills/threat-modeling/scripts/threat_modeling.py"
TAILORING = ".sec-skills/threat-modeling.md"
MODEL_KEYS = {"boundaries": ("id", "boundary", "verified", "unverified", "agent_reads", "enters"),
              "threats": ("id", "boundary", "threat", "severity", "status", "invariants", "decision"),
              "invariants": ("id", "invariant", "enforced_by", "tested_by"),
              "finding_classes": ("class", "report", "why")}
STATES = ("open", "controlled", "accepted")
SEEN_HEADER = "# The files the threat model was read against, by SHA-256. Written by `threat_modeling.py seen`, never by hand."
RULES = {
    "SEC-T1": ("medium", "Every way outside data gets in is in the model, and the model is read again when the code there changes."),
    "SEC-T2": ("high", "Every threat is stopped by an invariant the code enforces and a test proves, or accepted by a person in a decision."),
    "SEC-T3": ("high", "What an agent read from outside never decides an action alone: something outside the language model limits it."),
    "SEC-T4": ("medium", "A class of findings reviewers leave out has a reason, and hides no threat and no rule."),
}
CHECK_RULES = {"model-current": ["SEC-T1"], "threats-handled": ["SEC-T2", "SEC-T4"]}
NOT_COVERED = [
    "threats nobody wrote in the model, and whether what it says is true: people and the reviewer judge that",
    "whether someone read the code before recording a file as seen",
    "outside data that enters in a file neither `watch` nor the model names, when it is outside `source` or holds none of the `marks`",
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
    return common.load_tailoring(root, relative(root, label))


def relative(root: Path, label: str) -> str:
    """The one way to write a path of the project, whatever way a person wrote it."""
    return (root / label).resolve().relative_to(root).as_posix()


def boundaries(model: Tailoring) -> dict:
    found = named(model, "boundaries", "id", ("boundary", "verified", "unverified"))
    if not found:
        raise NotRun(f"{model.label}: the model lists no boundary")
    for name, (entry, where) in found.items():
        if not isinstance(entry.get("agent_reads"), bool):
            raise NotRun(f"{where}: agent_reads of {name} is {entry.get('agent_reads') or 'not set'} (use true or false)")
    return found


def threats(model: Tailoring) -> dict:
    """The threats by identifier, each as (entry, where), with the values that decide something cleaned and verified."""
    found, known, out = named(model, "threats", "id", ("threat", "boundary", "severity", "status")), boundaries(model), {}
    if not found:
        raise NotRun(f"{model.label}: the model lists no threat")
    for name, (entry, where) in found.items():
        clean = {**entry, "threat": word(entry["threat"], where, "threat"), "decision": word(entry.get("decision"), where, "decision")}
        for key, options in (("boundary", known), ("severity", common.SEVERITIES), ("status", STATES)):
            clean[key] = word(entry[key], where, key)
            if clean[key] not in options:
                raise NotRun(f"{where}: {key} of {name} is {clean[key]} (use {', '.join(options)})")
        out[name] = (clean, where)
    return out


def notes(model: Tailoring) -> list[str]:
    """What a reader must see before the outcome: threats nothing stops, and keys no check reads."""
    out = [f"{name} ({e['severity']}) is open, not yet both stopped by code and proved by a test: {e['threat']}" for name, (e, _) in threats(model).items()
           if e["status"] == "open"]
    out += [f"the key {key} of the model, which no check reads" for key in sorted(set(model.values) - set(MODEL_KEYS))]
    return out + [f"the key {key} at {model.at((name, i))}, which no check reads" for name, known in MODEL_KEYS.items()
                  for i, entry in enumerate(model.items(name)) if isinstance(entry, dict) for key in sorted(set(entry) - set(known))]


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


def source_files(root: Path, tail: Tailoring, listed: list[str]) -> list[str]:
    """The files under `source`. A folder that yields none, or a link to something not listed, would hide a way in."""
    out = set()
    for i, folder in enumerate(texts(tail, "source")):
        path = (root / folder).resolve()
        if not path.is_dir() or (path != root and root not in path.parents):
            raise NotRun(f"{tail.at(('source', i))}: {folder} is not a folder of the project")
        prefix = "" if path == root else relative(root, folder) + "/"
        under = [name for name in listed if name.startswith(prefix)]
        if not under:
            raise NotRun(f"{tail.at(('source', i))}: git lists no file of this project in {folder}")
        out.update(under)
    return followed(root, out, listed)


def followed(root: Path, names: Iterable[str], listed: list[str]) -> list[str]:
    """The files the names stand for: a link stands for the listed files it leads to, through other links too."""
    out, todo, done = set(), list(names), set()
    while todo:
        name = todo.pop()
        if name in done:
            continue
        done.add(name)
        if not (root / name).is_symlink():
            out.add(name)
            continue
        target, label = common.link_target(root, name)
        if target is None or (label is None and posixpath.basename(name) in common.TOOL_DIRS):
            continue
        behind = [n for n in listed if label == "." or n == label or n.startswith(f"{label}/")] if label else []
        if not behind:
            raise common.unread_link(name)
        todo += behind
    return sorted(out)


def watched(root: Path, tail: Tailoring, model: Tailoring) -> tuple[dict, list[Finding]]:
    """The files the model depends on, each with the reason, and what cannot be watched."""
    marks, globs, listed = texts(tail, "marks"), texts(tail, "watch"), common.project_files(root)
    if not all(marks + globs) or not (marks or globs):
        raise NotRun(f"{tail.at('marks')}: marks and watch say where outside data enters: one of them is needed, without empty values")
    if marks and not texts(tail, "source"):
        raise NotRun(f"{tail.at('source')}: source names no folder to look for the marks in")
    out, findings = {}, []
    if marks:
        for name in source_files(root, tail, listed):
            text = common.read_source(root / name)
            mark = next((m for m in marks if m in text), None)
            if mark:
                out[name] = f"it contains {mark}"
        if not out:
            findings.append(Finding("SEC-T1", tail.at("marks"), "none of the marks is in the source: a new way in would not be seen",
                                    "use the marks of the project's stack, or an empty list when it has none", "marks"))
    for i, glob in enumerate(globs):
        pattern = as_pattern(glob[2:] if glob.startswith("./") else glob)
        matching = followed(root, [n for n in listed if pattern.match(n)], listed)
        if not matching:
            findings.append(Finding("SEC-T1", tail.at(("watch", i)), f"watch {glob} matches no file", "correct the path, or remove it", glob))
        out.update({name: f"watch names {glob}" for name in matching if name not in out})
    named_by = [(n, "enters", e, w) for n, (e, w) in boundaries(model).items()]
    named_by += [(n, key, e, w) for n, (e, w) in named(model, "invariants", "id", ("invariant",)).items() for key in ("enforced_by", "tested_by")]
    for name, key, entry, where in named_by:
        for path in paths(entry, key):
            if inside(root, path):
                out.setdefault(relative(root, path), f"{name} names it")
            elif key == "enters":
                findings.append(Finding("SEC-T1", where, f"{name} enters at {path}, which is not a file of the project", "correct enters", name))
        if key == "enters" and not paths(entry, key):
            findings.append(Finding("SEC-T1", where, f"{name} does not say in which file it enters", "name the file in enters", name))
        if key == "enters" and entry["agent_reads"] and not globs:
            findings.append(Finding("SEC-T1", where, f"an agent reads what comes in at {name}, and watch names no file: a new tool or a changed "
                                    "prompt would not be seen", "put the folder of its prompts and tools in watch", name))
    own = (model.label, tail.label, seen_label(tail))
    scripts = posixpath.join(posixpath.dirname(tail.label), "scripts/")
    return {name: why for name, why in out.items() if name not in own and not name.startswith(scripts)}, findings


def fingerprint(path: Path) -> str:
    """The same on every platform: line ends do not count."""
    try:
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    except OSError as exc:
        raise NotRun(f"{path}: not readable ({exc.strerror})") from exc


def seen_label(tail: Tailoring) -> str:
    return Path(tail.label).with_suffix(".seen").as_posix()


def read_seen(root: Path, tail: Tailoring, repair: bool = False) -> dict:
    """File to fingerprints. A merge can leave two for one file, or its own marks: `repair` drops the marks, a check stops."""
    out, path = {}, root / seen_label(tail)
    if not path.is_file():
        return out
    for number, line in enumerate(path.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").split("\n"), start=1):
        entry = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if entry:
            out.setdefault(entry.group(2), set()).add(entry.group(1))
        elif line and not line.startswith("#") and not (repair and re.match(r"<{7}|={7}|>{7}|\|{7}", line)):
            raise NotRun(f"{seen_label(tail)}:{number}: line not understood; after a merge, run `seen --file` on the files in conflict")
    return out


# ---------------------------------------------------------------------------- checks

def recorded(name: str) -> str:
    return f"run python3 .sec-skills/scripts/threat_modeling.py seen --file {name}"


def check_current(root: Path, tail: Tailoring, model: Tailoring) -> list[Finding]:
    files, out = watched(root, tail, model)
    seen, label = read_seen(root, tail), seen_label(tail)
    for name, reason in sorted(files.items()):
        if name not in seen:
            out.append(Finding("SEC-T1", name, f"the model was never read against {name}: {reason}",
                               f"say in the model what enters there, if anything does, then {recorded(name)}", name))
        elif seen[name] != {fingerprint(root / name)}:
            out.append(Finding("SEC-T1", name, f"{name} changed after the model was read against it", "read the change, correct the model where "
                               f"it no longer holds, then {recorded(name)}", name))
    out += [Finding("SEC-T1", label, f"{name} is recorded, and is gone or no longer watched", "check that nothing moved elsewhere, "
                    f"then drop it: {recorded(name)}", name) for name in sorted(set(seen) - set(files))]
    with_threat = {e["boundary"] for e, _ in threats(model).values()}
    return out + [Finding("SEC-T1", where, f"{name} has no threat", "say what could go wrong there", name)
                  for name, (_, where) in boundaries(model).items() if name not in with_threat]


def check_handled(root: Path, tail: Tailoring, model: Tailoring) -> list[Finding]:
    """The threats said to be handled. An open one is not a finding here: it is said at the top of the report."""
    out, invariants, known = [], named(model, "invariants", "id", ("invariant",)), threats(model)
    no_hidden_acceptance(tail)
    for name, (entry, where) in known.items():
        label = f"{name} ({entry['severity']}, {entry['threat']})"
        used = paths(entry, "invariants")
        for invariant in used:
            if invariant not in invariants:
                raise NotRun(f"{where}: {name} names the invariant {invariant}, which the model does not list")
        if entry["status"] == "accepted":
            out.append(accepted(root, tail, name, label, entry["decision"], where))
        elif entry["status"] == "controlled":
            if not used:
                out.append(Finding("SEC-T2", where, f"{label} is controlled by no invariant", "name the invariants that stop it", name))
            out += [f for invariant in used for f in unproved(root, invariant, *invariants[invariant]) if f not in out]
    return out + classes(model)


def no_hidden_acceptance(tail: Tailoring) -> None:
    for index, entry in enumerate(tail.items("exceptions")):
        if isinstance(entry, dict) and entry.get("rule") == "SEC-T2":
            raise NotRun(f"{tail.at(('exceptions', index))}: SEC-T2 takes no exception: accept the threat in the model, with status accepted "
                         "and its decision, so that whoever reads the model sees it")


def accepted(root: Path, tail: Tailoring, name: str, label: str, decision: str | None, where: str) -> Finding:
    folder = tail.text("decisions_dir")
    if not decision:
        problem = "names no decision, so nobody accepted it"
    elif not folder or not (root / folder).is_dir():
        raise NotRun(f"{tail.at('decisions_dir')}: {name} names a decision and decisions_dir is not a folder")
    else:
        problem = common.decision_problem(root, folder, decision, "SEC-T2") or unsigned(root / folder, decision, name)
    if problem:
        return Finding("SEC-T2", where, f"{label} is accepted without effect: {problem}", "have a person accept this threat in the "
                       "decision, or set the threat to open", name)
    return Finding("SEC-T2", where, f"{label} is accepted", "none", name, decision)


def unsigned(folder: Path, identifier: str, threat: str) -> str | None:
    """Why an accepted decision does not cover this threat: it is about another one, or nobody signed it."""
    decision = common.find_decision(folder, identifier) or {}
    if threat not in paths(decision, "accepts"):
        return f"decision {identifier} does not list {threat} in accepts"
    who = decision.get("deciders")
    names = [w for w in (who if isinstance(who, list) else [who]) if isinstance(w, str) and re.search(r"\w", w) and not w.startswith("<")]
    if not names or any(isinstance(w, common.Unreadable) for w in names):
        return f"decision {identifier} names nobody in deciders (write deciders: [who takes the risk])"
    return None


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
        if not entry["report"] and not word(entry.get("why"), where, "why"):
            out.append(Finding("SEC-T4", where, f"reviewers leave out {name}, and the model does not say why", "give the reason in why, or "
                               "set report to true", name))
    return out


CHECKS = {"model-current": check_current, "threats-handled": check_handled}


# ---------------------------------------------------------------------------- recording what was read

def record(root: Path, tail: Tailoring, names: list[str] | None) -> str:
    """Write the fingerprints of the files named, or of all of them the first time, beside the tailoring."""
    model = load_model(root, tail)
    (files, _), seen, label = watched(root, tail, model), read_seen(root, tail, repair=True), seen_label(tail)
    if names is None and seen:
        raise NotRun(f"{label} already records files: name with --file the ones you read again")
    for name in files if names is None else [recorded_name(root, n, seen) for n in names]:
        if name in files:
            seen[name] = {fingerprint(root / name)}
        elif seen.pop(name, None) is None:
            raise NotRun(f"{name} is neither a file the model depends on nor one it recorded")
    odd = [name for name in seen if re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", name)]
    if odd:
        raise NotRun(f"{odd[0]!r} has a character in its name that a list cannot hold: rename the file")
    lines = [f"{one}  {name}" for name, prints in sorted(seen.items()) for one in sorted(prints)]
    common.write_text(root / label, "\n".join([SEEN_HEADER, *lines]) + "\n")
    return f"{label}: {len(seen)} files recorded\n"


def recorded_name(root: Path, name: str, seen: dict) -> str:
    return name if name in seen else relative(root, name) if inside(root, name) else posixpath.normpath(name)


# ---------------------------------------------------------------------------- command line

def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    commands = [sub.add_parser("check", help="run one check")]
    commands[0].add_argument("name", choices=sorted(CHECKS))
    commands.append(sub.add_parser("seen", help="record files after reading the model against them"))
    which = commands[1].add_mutually_exclusive_group(required=True)
    which.add_argument("--file", nargs="+", help="files read again, relative to the root")
    which.add_argument("--all", action="store_true", help="every file the model depends on, the first time, after reading them all")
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
    for key in ("model", "decisions_dir"):
        word(tail.values.get(key), tail.at(key), key)
        tail.text(key)
    no_hidden_acceptance(tail)
    ineffective = common.exceptions_without_effect(root, tail, list(RULES))
    needed = ("model", "decisions_dir") if tail.values.get("watch") and not tail.values.get("marks") else ("model", "source", "marks", "decisions_dir")
    missing = [key for key in needed if not tail.values.get(key)]
    out = common.harmless(json.dumps(tail.values, indent=2, ensure_ascii=False)) + "\n"
    return out + ineffective + (f"not chosen yet: {', '.join(missing)}\n" if missing else "")


def _check(name: str, root: Path, label: str) -> int:
    findings, reason, uncovered, shown = None, "", [], label if (root / label).is_file() else "none"
    try:
        tail = common.load_tailoring(root, label)
        model = load_model(root, tail)
        uncovered = notes(model) + [common.files_note(root)]
        findings = common.apply_exceptions(root, tail, CHECKS[name](root, tail, model), CHECK_RULES[name])
    except NotRun as exc:
        reason = str(exc)
    elsewhere = {r: "for the reviewer" for r in RULES if all(r not in rs for rs in CHECK_RULES.values())}
    elsewhere.update({r: f"see the check `{c}`" for c, rs in CHECK_RULES.items() for r in rs if r not in CHECK_RULES[name]})
    head = common.header(f"Threat model check: {name}", root, shown, "threat_modeling.py")
    sys.stdout.write(common.check_report(name, head, uncovered + NOT_COVERED, RULES, CHECK_RULES[name], dict(sorted(elsewhere.items())),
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
