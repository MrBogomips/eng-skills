#!/usr/bin/env python3
"""Who may call each operation of a service: survey, inventory and checks, read from the source code.

Part of the sec-skills plugin, skill access-control. The skill copies the files of this folder into the project at
.sec-skills/scripts/, so that the checks run in CI without the plugin installed. Reads ASP.NET Core and Spring.
Standard library only, Python 3.9 or later; no build, no network.

    access_control.py survey                      describe operations, permissions and roles, without judging
    access_control.py inventory [--write]         print the inventory, or write it where the tailoring says
    access_control.py check <declared-permissions|inventory-current|refusal-tests|role-map>
    access_control.py config                      print the tailoring's values
    access_control.py skill-run [--since STAMP] [--outcome ok|failed|not_run]

Exit status: 0 no findings on the rules verified (or the command did its work), 1 findings, 2 not run.
When HARNESS_TRACE_DIR names an absolute folder, every run appends one event to sec-skills.jsonl there.
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
from pathlib import Path

import sec_common as common

common.require_version("0.5.0")       # before the names below, which an older copy may not have

from access_dotnet import DotnetReader
from access_java import DENIED, JavaReader
from access_model import NONE, PUBLIC, SIGNED_IN, UNKNOWN, UNREAD_FIX, Operation, Reading, names
from access_units import units
from sec_common import Finding, NotRun, Tailoring, cell, yaml_text
from sec_source import Source

SKILL, SCRIPT = "access-control", "skills/access-control/scripts/access_control.py"
TAILORING = ".sec-skills/access-control.md"
DEFAULT_TAG = "refuses"
PROTOCOLS = ("oidc", "saml", "own-credentials")
PROVIDERS = ("cloud-managed", "self-hosted", "own-implementation")
MODELS = ("role-based", "attribute-based", "relationship-based")
LAYERS = ("endpoint", "application", "persistence", "database")
CALLERS = ("none", "client-credentials", "token-exchange", "mutual-tls")

RULES = {
    "SEC-A1": ("high", "Every exposed operation declares the permission it needs, or is itself marked public."),
    "SEC-A2": ("medium", "The inventory of operations, permissions and roles is committed and matches the code."),
    "SEC-A3": ("high", "A data rule is applied in one layer, the one the tailoring names."),
    "SEC-A4": ("high", "Every permission has a test in which a caller without it is refused."),
    "SEC-A5": ("medium", "Every permission an operation asks for exists and is granted to at least one role."),
    "SEC-A6": ("high", "Identity comes only from a credential validated in full: signature, issuer, audience, lifetime."),
    "SEC-A7": ("high", "Every operation that reaches data under a data rule applies it, with the caller's identity."),
    "SEC-A8": ("medium", "A call from another service authenticates that service; the network grants nothing."),
}
CHECK_RULES = {"declared-permissions": ["SEC-A1"], "inventory-current": ["SEC-A2"], "refusal-tests": ["SEC-A4"],
               "role-map": ["SEC-A5"]}
NOT_COVERED = [
    "whether a permission is the right one for its operation, or a role should hold it: people decide that",
    "data rules (which records a caller may see or change), token validation and calls between services: SEC-A3, "
    "SEC-A6, SEC-A7 and SEC-A8 are for the reviewer",
    "whether the refusal tests run and what they prove: their source is read, they are not executed",
    "operations configured outside the code or added by libraries, gateways and proxies; linked files; message consumers and jobs",
    "vulnerabilities in the code: this is not a penetration test nor a vulnerability scan",
]
OTHER_STACKS = {"package.json": "Node.js", "pyproject.toml": "Python", "requirements.txt": "Python", "go.mod": "Go",
                "Gemfile": "Ruby", "composer.json": "PHP", "Cargo.toml": "Rust"}
TEST_FOLDER = re.compile(r"(^|/)(tests?|[\w.-]*Tests?)/")


# ---------------------------------------------------------------------------- reading

def _under(rel: str, folders: list) -> bool:
    return any(f == "." or rel == f or rel.startswith(f + "/") for f in folders)


def _folders(root: Path, tail: Tailoring, key: str) -> list[str]:
    """The folders a key lists, in one spelling. One that does not exist would leave code unread without a word."""
    out = []
    for index, value in enumerate(tail.items(key)):
        folder = posixpath.normpath(str(value).replace("\\", "/"))
        if folder.startswith(("/", "..")) or not (root / folder).is_dir():
            raise NotRun(f"{tail.at((key, index))}: {key} lists {value}, which is not a folder of the project")
        out.append(folder)
    return out


def sources_of(root: Path, tail: Tailoring) -> tuple[list[Source], list[Source]]:
    """(production sources, test sources), C# and Java."""
    dirs, test_dirs = _folders(root, tail, "source_dirs"), _folders(root, tail, "test_dirs")
    projects = {posixpath.dirname(rel) for rel, _ in common.walk(root, (".csproj",))}
    sources, tests = [], []
    for rel, path in common.walk(root, (".cs", ".java")):
        text = common.read_source(path)
        is_test = _under(rel, test_dirs) if test_dirs else _is_test(rel, text, projects)
        if not is_test and dirs and not _under(rel, dirs):
            continue
        (tests if is_test else sources).append(Source.of(rel, text))
    return sources, tests


def _is_test(rel: str, text: str, projects: set) -> bool:
    """A folder named like tests holds tests, unless it is inside the production code of a project."""
    if not TEST_FOLDER.search(rel) or "src/main/" in rel:
        return False
    owner = posixpath.dirname(rel)
    while owner and owner not in projects:
        owner = posixpath.dirname(owner)
    if not rel.endswith(".cs") or owner not in projects or TEST_FOLDER.search(owner + "/"):
        return True
    return bool(re.search(r"\[\s*(?:Fact|Theory|Test|TestCase|TestMethod|TestFixture|TestClass)\b", text))


def read_project(root: Path, tail: Tailoring) -> tuple[list[Reading], list[str]]:
    """The readings of the services found, and what the reports must say was not read."""
    sources, tests = sources_of(root, tail)
    settings = ([str(m) for m in tail.items("permission_markers")], tail.text("refusal_tag") or DEFAULT_TAG,
                [str(a) for a in tail.items("refusal_assertions")])
    readings = []
    for reader, suffix, sign in ((DotnetReader, ".cs", r"Microsoft\.AspNetCore|\bWebApplication\b|\bIEndpointRouteBuilder\b"),
                                 (JavaReader, ".java", r"org\.springframework\.(web|security|boot)")):
        own_tests = [t for t in tests if t.rel.endswith(suffix)]
        for label, own in units(root, [s for s in sources if s.rel.endswith(suffix)], suffix):
            if any(re.search(sign, s.text) for s in own):
                readings.append(reader(own, own_tests, *settings).read())
                readings[-1].stack += f" ({label})" if label else ""
                readings[-1].operations += [Operation(f"{s.rel} (not read in full)", s.at(s.lost), UNKNOWN, "a comment, a string or "
                                                      "a bracket is not closed here: what follows was not read", UNREAD_FIX)
                                            for s in own if s.lost is not None]
    readings += _kotlin(root)
    others = sorted({f"{name}: `{rel}`" for rel, path in common.walk(root, tuple(OTHER_STACKS), strict=False)
                     for name in [OTHER_STACKS.get(path.name)] if name})
    _merge_tests(readings)
    _tell_apart(readings)
    return readings, [f"operations written in a stack this version does not read, {o}" for o in others] + [common.files_note(root)]


def _kotlin(root: Path) -> list[Reading]:
    """Spring operations written in Kotlin: seen, not read."""
    reading = Reading("Spring in Kotlin")
    for rel, path in common.walk(root, (".kt",)):
        text = common.read_source(path)
        match = re.search(r"@(?:\w+Mapping|RestController|Controller)\b", text)
        if match and "org.springframework" in text and not TEST_FOLDER.search(rel):
            reading.operations.append(Operation(f"{rel} (not read)", f"{rel}:{text.count(chr(10), 0, match.start()) + 1}", UNKNOWN,
                                                "operations written in Kotlin: this version does not read them", UNREAD_FIX))
    return [reading] if reading.operations else []


def _merge_tests(readings: list[Reading]) -> None:
    """Every service reads all the tests: keep one of each, the reading that resolved its permission."""
    merged: dict = {}
    for test in (t for r in readings for t in r.tests):
        known = merged.get(test.where)
        if known is None or (known.permission is None and test.permission is not None) or \
                (known.permission == test.permission and test.asserts_refusal):
            merged[test.where] = test
    for index, reading in enumerate(readings):
        reading.tests = list(merged.values()) if index == 0 else []


def _tell_apart(readings: list[Reading]) -> None:
    """One identifier per operation: a route exposed twice gets its file, then its order in the file."""
    known = set()
    for reading in readings:                # what several services share is read once for each: keep one when they agree
        kept = []
        for operation in reading.operations:
            roles = roles_for(operation.permission, {n: r for n, (r, _) in reading.grants.items()}) if names(operation.permission) else None
            key = (operation.id, operation.where, operation.permission, operation.problem, tuple(roles or ()))
            if key not in known:
                known.add(key)
                kept.append(operation)
        reading.operations = kept
        if not kept:
            reading.notes = []
    operations = [o for r in readings for o in r.operations]
    for name in (lambda o, n: f"{o.id} [{o.where.rpartition(':')[0]}]", lambda o, n: f"{o.id} #{n}"):
        groups: dict[str, list] = {}
        for operation in operations:
            groups.setdefault(operation.id, []).append(operation)
        for group in (g for g in groups.values() if len(g) > 1):
            for number, operation in enumerate(group, start=1):
                operation.id = name(operation, number)


def grants_of(readings: list[Reading], tail: Tailoring) -> dict[str, list | None]:
    """Permission to the roles that hold it: read from the code, completed by the tailoring's `roles`. What an operation
    asks is looked up in its own service; over several services the roles add up."""
    out: dict[str, list | None] = {}
    for name, (roles, _) in (item for r in readings for item in r.grants.items()):
        out[name] = sorted({*(out.get(name) or []), *roles}) if roles is not None else out.get(name)
    for index, entry in enumerate(tail.items("roles")):
        if not isinstance(entry, dict) or not entry.get("role") or not isinstance(entry.get("permissions"), list):
            raise NotRun(f"{tail.at(('roles', index))}: a role needs `role` and a list of `permissions`")
        for permission in entry["permissions"]:
            out[permission] = sorted({*(out.get(permission) or []), entry["role"]})
    return out


def roles_for(permission: str, grants: dict) -> list | None:
    """Roles that satisfy a permission expression; None when it cannot be told."""
    def one(name: str) -> list | None:
        name = name.strip(" ()")
        if name.startswith("roles:"):
            return name[6:].split(",")
        return [] if name == DENIED else grants.get(name)

    either = split_expression(permission, " | ")
    if len(either) > 1:
        options = [roles_for(p, grants) for p in either]
        return None if None in options else ["*"] if ["*"] in options else sorted({r for o in options for r in o})
    both = split_expression(permission, " + ")
    if len(both) > 1:
        options = [roles_for(p, grants) for p in both]
        if None in options:
            return None
        narrowed = [set(o) for o in options if o != ["*"]]
        return sorted(set.intersection(*narrowed)) if narrowed else ["*"]
    if permission.startswith("(") and permission.endswith(")"):
        return roles_for(permission[1:-1], grants)
    return one(permission)


def split_expression(text: str, operator: str) -> list[str]:
    parts, depth, begin = [], 0, 0
    for i, ch in enumerate(text):
        depth += (ch == "(") - (ch == ")")
        if depth == 0 and text.startswith(operator, i):
            parts.append(text[begin:i])
            begin = i + len(operator)
    return parts + [text[begin:]]


# ---------------------------------------------------------------------------- inventory

def rows_of(readings: list[Reading], tail: Tailoring) -> list[dict]:
    rows = []
    for reading in readings:
        grants = grants_of([reading], tail)
        for operation in reading.operations:
            row = {"id": operation.id, "where": operation.where, "permission": operation.permission}
            if names(operation.permission):
                row["roles"] = roles_for(operation.permission, grants)
            rows.append(row)
    return rows


def inventory_text(root: Path, rows: list[dict]) -> str:
    lines = ["---", f"generated_from: {yaml_text(common.git_state(root))}", "operations:" if rows else "operations: []"]
    for row in rows:
        roles = f", roles: {json.dumps(row['roles'], ensure_ascii=False)}" if "roles" in row else ""
        lines.append(f"  - {{id: {yaml_text(row['id'])}, where: {yaml_text(row['where'])}, "
                     f"permission: {yaml_text(row['permission'])}{roles}}}")
    return "\n".join(lines + ["---", "", "# Access inventory", "",
                              "Generated from the code: do not edit. Rewrite it with "
                              "`python3 .sec-skills/scripts/access_control.py inventory --write` and read the difference: "
                              "a changed permission or role is a change of who may do what.", ""])


def _differences(old: list[dict], new: list[dict], label: str, lines: dict) -> list[Finding]:
    fix = "if the change is wanted, run `inventory --write` and commit the file; if not, correct the code"
    before = {row.get("id"): (index, row) for index, row in enumerate(old) if isinstance(row, dict)}
    out = []
    for row in new:
        if row["id"] not in before:
            out.append(Finding("SEC-A2", row["where"], f"{row['id']} is not in the inventory ({row['permission']})", fix, row["id"]))
            continue
        index, known = before.pop(row["id"])
        for key in ("permission", "roles"):
            if known.get(key) != row.get(key):
                out.append(Finding("SEC-A2", row["where"], f"{row['id']}: {key} is {_shown(row.get(key))}, the inventory "
                                   f"says {_shown(known.get(key))}", fix, row["id"]))
    out += [Finding("SEC-A2", f"{label}:{lines.get(('operations', index), 1)}", f"{identifier} is in the inventory and no "
                    "longer in the code", fix, identifier) for identifier, (index, _) in before.items()]
    return out


def _shown(value) -> str:
    return ", ".join(value) if isinstance(value, list) else str(value or "not known")


# ---------------------------------------------------------------------------- checks

def check_declared(readings, _tail, _root) -> list[Finding]:
    return [Finding("SEC-A1", o.where, f"{o.id}: {o.problem}", o.fix, o.id)
            for r in readings for o in r.operations if o.problem]


def check_inventory(readings, tail, root) -> list[Finding]:
    label = tail.text("inventory")
    if not label:
        raise NotRun(f"{tail.at('inventory')}: inventory is not set")
    rows = rows_of(readings, tail)
    if not (root / label).is_file():
        return [Finding("SEC-A2", tail.at("inventory"), f"{label} does not exist", "run `inventory --write` and commit it")]
    values, lines = common.read_front_matter(root / label)
    if not isinstance(values.get("operations"), list):
        raise NotRun(f"{label}: no list of operations")
    return _differences(values["operations"], rows, label, lines)


def check_refusals(readings, tail, _root) -> list[Finding]:
    tag = tail.text("refusal_tag") or DEFAULT_TAG
    asked: dict[str, str] = {}
    for operation in (o for r in readings for o in r.operations):
        for name in names(operation.permission):
            asked.setdefault(name, operation.where)
    asked.pop(DENIED, None)
    out, proven = [], set()
    for test in (t for r in readings for t in r.tests):
        if test.permission is None:
            out.append(Finding("SEC-A4", test.where, "the permission this test names was not resolved", "write it as a "
                               "literal or a constant"))
        elif test.permission not in asked:
            out.append(Finding("SEC-A4", test.where, f"tests the refusal of {test.permission}, which no operation asks for",
                               "correct the name, or remove the test", test.permission))
        elif test.skipped:
            out.append(Finding("SEC-A4", test.where, f"the refusal test of {test.permission} is skipped", "run it", test.permission))
        elif not test.asserts_refusal:
            out.append(Finding("SEC-A4", test.where, f"the test of {test.permission} does not check that the call is refused",
                               "assert the refusal (403), or name the project's own assertion in refusal_assertions", test.permission))
        else:
            proven.add(test.permission)
    out += [Finding("SEC-A4", where, f"{name}: no test refuses a caller without it", f"add a test, tagged {tag} with "
                    f"{name}, that calls the operation as a signed-in user without it", name)
            for name, where in sorted(asked.items()) if name not in proven]
    return out


def check_roles(readings, tail, _root) -> list[Finding]:
    if tail.text("permission_model") not in (None, "role-based"):
        raise NotRun(f"permission_model is {tail.text('permission_model')}: roles do not say who holds a permission")
    out = []
    for reading in readings:
        grants, seen = grants_of([reading], tail), set()
        for operation in reading.operations:
            for name in names(operation.permission):
                if name in seen or name == DENIED or name.startswith("roles:"):
                    continue
                seen.add(name)
                if reading.named_in_code and name not in reading.grants:
                    out.append(Finding("SEC-A5", operation.where, f"{name} is asked for and not registered in the code",
                                       "register it, or correct the name", name))
                elif not grants.get(name):
                    out.append(Finding("SEC-A5", operation.where, f"no role known to hold {name}", "grant it in the code, "
                                       "or list who holds it under `roles` in the tailoring", name))
    return out


CHECKS = {"declared-permissions": check_declared, "inventory-current": check_inventory,
          "refusal-tests": check_refusals, "role-map": check_roles}


def coverage(readings: list[Reading]) -> list[str]:
    out = []
    for r in readings:
        out.append(f"{r.stack}: {r.files} source files and {r.test_files} test files read in full, "
                   f"{len(r.operations)} operations found")
        out += [f"{r.stack}: {note}" for note in r.notes]
    return out


# ---------------------------------------------------------------------------- survey

def survey(root: Path, tail: Tailoring, label: str) -> str:
    readings, unread = read_project(root, tail)
    if not readings:
        raise NotRun("no ASP.NET Core or Spring code found")
    grants = grants_of(readings, tail)
    out = common.header("Access survey", root, label, "access_control.py") + common.not_covered(NOT_COVERED + unread)
    out += ["## Coverage", ""] + [f"- {line}" for line in coverage(readings)] + [""]
    out += ["## Operations", "", "| # | Operation | Where | Who may call | Roles |", "|---|---|---|---|---|"]
    meaning = {PUBLIC: "anyone", SIGNED_IN: "any signed-in user", NONE: "nothing declared", UNKNOWN: "not resolved"}
    rows, through = rows_of(readings, tail), {o.id: o.through for r in readings for o in r.operations if o.through}
    for n, row in enumerate(rows, start=1):
        who = cell(meaning.get(row["permission"], row["permission"]))
        who += f", through `{through[row['id']]}`" if row["id"] in through else ""
        out.append(f"| {n} | {cell(row['id'])} | `{row['where']}` | {who} | "
                   f"{cell(_shown(row['roles'])) if 'roles' in row else '—'} |")
    used = {name for row in rows for name in names(row["permission"])}
    out += ["", "## Permissions", "", "| Permission | Roles | Operations | Refusal tests |", "|---|---|---|---|"]
    tests = [t for r in readings for t in r.tests]
    for name in sorted(used | set(grants)):
        own = [f"`{t.where}`" for t in tests if t.permission == name]
        held = roles_for(name, grants)
        out.append(f"| {cell(name)} | {cell(_shown(held)) if held else 'not known'} | "
                   f"{sum(1 for row in rows if name in names(row['permission']))} | {', '.join(own) or 'none tagged'} |")
    out += ["", "```yaml", f"survey: {{commit: {yaml_text(common.git_state(root))}, operations: {len(rows)}}}",
            "operations:" if rows else "operations: []"]
    out += [line for line in inventory_text(root, rows).splitlines() if line.startswith("  - {id:")]
    return "\n".join(out + ["```", ""])


# ---------------------------------------------------------------------------- command line

def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    commands = [sub.add_parser("survey", help="describe operations, permissions and roles, without judging")]
    commands.append(sub.add_parser("inventory", help="print the inventory, or write it"))
    commands[-1].add_argument("--write", action="store_true", help="write it to the tailoring's `inventory` path")
    commands.append(sub.add_parser("check", help="run one check"))
    commands[-1].add_argument("name", choices=sorted(CHECKS))
    commands.append(sub.add_parser("config", help="print the tailoring's values, and fail on one it cannot use"))
    for command in commands:
        command.add_argument("--root", default=".", help="project root (default: current folder)")
        command.add_argument("--tailoring", default=TAILORING, help=f"tailoring file, relative to the root (default: {TAILORING})")
    run = sub.add_parser("skill-run", help="record the skill's own run: once to open it, once to close it")
    run.add_argument("--since", help="the stamp the opening call printed")
    run.add_argument("--outcome", choices=("ok", "failed", "not_run"), default="ok")
    return parser.parse_args(argv)


def _optional_tailoring(root: Path, label: str) -> tuple[Tailoring, str]:
    if (root / label).is_file():
        return common.load_tailoring(root, label), label
    return Tailoring(label, {}, {}), "none, defaults"


def _config(root: Path, tail: Tailoring) -> str:
    """Every value, after the same validation the checks make. A choice nobody made yet is null, and is listed."""
    options = {"protocol": PROTOCOLS, "identity_provider": PROVIDERS, "permission_model": MODELS,
               "data_rules_layer": LAYERS, "service_calls": CALLERS}
    chosen = {key: tail.choice(key, values) if tail.values.get(key) is not None else None for key, values in options.items()}
    for key in ("source_dirs", "test_dirs"):
        _folders(root, tail, key)
    for key in ("permission_markers", "refusal_assertions"):
        tail.items(key)
    for index, rule in enumerate(tail.items("data_rules")):
        if not isinstance(rule, dict) or not rule.get("name") or not rule.get("resource"):
            raise NotRun(f"{tail.at(('data_rules', index))}: a data rule needs `name` and `resource`")
    grants_of([], tail)
    ineffective = common.exceptions_without_effect(root, tail, list(RULES))
    out = json.dumps({**tail.values, **chosen}, indent=2, ensure_ascii=False) + "\n"
    missing = [key for key, value in chosen.items() if value is None]
    return common.harmless(out) + ineffective + (f"not chosen yet: {', '.join(missing)}\n" if missing else "")


def _check(name: str, root: Path, label: str) -> int:
    findings, reason, unread, covered, shown = None, "", [], [], label if (root / label).is_file() else "none"
    try:
        tail = common.load_tailoring(root, label)
        readings, unread = read_project(root, tail)
        if not readings:
            raise NotRun("no ASP.NET Core or Spring code found")
        if not any(r.operations for r in readings):
            raise NotRun("no operation found in the code read: check source_dirs and test_dirs in the tailoring")
        covered = coverage(readings)
        findings = common.apply_exceptions(root, tail, CHECKS[name](readings, tail, root), CHECK_RULES[name])
    except NotRun as exc:
        reason = str(exc)
    elsewhere = {r: f"see the check `{c}`" for c, rs in CHECK_RULES.items() if c != name for r in rs}
    elsewhere.update({r: "for the reviewer" for r in RULES if all(r not in rs for rs in CHECK_RULES.values())})
    head = common.header(f"Access control check: {name}", root, shown, "access_control.py")
    sys.stdout.write(common.check_report(name, head, NOT_COVERED + unread, RULES, CHECK_RULES[name],
                                         dict(sorted(elsewhere.items())), findings, reason, covered))
    return common.exit_status(findings)


def run(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.command == "check":
        return _check(args.name, root, args.tailoring)
    try:
        if args.command == "config":
            sys.stdout.write(_config(root, common.load_tailoring(root, args.tailoring)))
        elif args.command == "survey":
            sys.stdout.write(survey(root, *_optional_tailoring(root, args.tailoring)))
        else:
            tail, _ = _optional_tailoring(root, args.tailoring)
            readings, _ = read_project(root, tail)
            if not readings:
                raise NotRun("no ASP.NET Core or Spring code found")
            text = inventory_text(root, rows_of(readings, tail))
            if not args.write:
                sys.stdout.write(text)
                return common.EXIT_CLEAN
            if not tail.text("inventory"):
                raise NotRun("the tailoring does not say where the inventory goes (key inventory)")
            target = (root / tail.text("inventory")).resolve()
            if root not in target.parents:
                raise NotRun(f"{tail.at('inventory')}: the inventory must stay inside the project")
            common.write_text(target, text)
            print(f"written: {tail.text('inventory')}")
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
