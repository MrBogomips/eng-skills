#!/usr/bin/env python3
"""Plans of the changes in progress, and the removals in new migrations that no plan names (rules MIG-P1 and MIG-P3).

    change_plans.py [--root DIR] [--config FILE] [--base REF] [--today YYYY-MM-DD]      the check `planned-removals`

Reads the plans in the folder `plans` of the tailoring, `.eng-skills/safe-migration.md`, and the migrations that the
branch adds or edits: SQL files, and the `Up` method of EF Core migrations. A migration that drops, renames or retypes a
column or a table must be named in `removes` of a plan. A plan in phases must be older than the branch: what adds the
new form and what removes the old one do not go out together. A plan past its date is listed and fails nothing.

Exit status: 0 passed, 1 failed, 2 not run. Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import NamedTuple

PASSED, FAILED, NOT_RUN = 0, 1, 2
CHECK, DEFAULT_CONFIG = "planned-removals", ".eng-skills/safe-migration.md"
WAYS, PHASES = ("phased", "one-step"), ("add", "move", "remove", "done")

NAME = r'(?:"[^"]+"|`[^`]+`|\[[^\]]+\]|[\w$]+)'
SQL_TOKENS = re.compile(r"--[^\n]*|/\*.*?\*/|'(?:[^']|'')*'|\$(\w*)\$.*?\$\1\$", re.DOTALL)
ALTER_TABLE = re.compile(rf"\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?{NAME}(?:\s*\.\s*{NAME})*\s+"
                         r"(?P<clauses>(?:(?!\balter\s+table\b|^\s*go\s*$)[^;])*)", re.IGNORECASE | re.MULTILINE)
REMOVING_CLAUSE = re.compile(
    r"\s*(?:drop\s+(?!(?:constraint|primary|foreign|index|key|check|default|partition|not)\b)[\w\"`\[]"
    r"|rename\s+(?!(?:constraint|index|key)\b)"
    rf"|alter\s+(?!(?:constraint|index)\b)(?:column\s+)?(?!column\b){NAME}\s+(?!set\s+(?!data\b)|(?:drop|add|reset|restart)\b)\w"
    r"|(?:modify|change)\s)", re.IGNORECASE)
REMOVING_STATEMENT = re.compile(rf"\bdrop\s+(?:table|schema)\b|(?<![\w.])truncate\s+(?:table\s+)?{NAME}|\bsp_rename\b",
                                re.IGNORECASE)
CS_TOKENS = re.compile(r'(?P<comment>//[^\n]*|/\*.*?\*/)|(?P<text>\$*(?P<raw>"{3,}).*?(?P=raw)'
                       r'|(?:\$@|@\$?)"(?:[^"]|"")*"|\$?"(?:\\.|[^"\\\n])*")', re.DOTALL)
CS_REMOVAL = re.compile(r"\.\s*(?:Drop(?:Column|Table|Schema)|Rename(?:Column|Table)|AlterColumn)\b")
WAY_BACK = re.compile(r"U\d.*\.sql|.*[._]down\.sql", re.IGNORECASE)  # Flyway's undo, and pairs of up and down files


class ConfigError(Exception):
    """The tailoring cannot be used."""


class NotRun(Exception):
    """The branch could not be compared."""


class Plan(NamedTuple):
    path: str
    values: dict

    def get(self, key: str) -> str:
        value = self.values.get(key, "")
        return value if isinstance(value, str) else ", ".join(value)

    @property
    def removes(self) -> list[str]:
        value = self.values.get("removes", [])
        return value if isinstance(value, list) else [value] if value else []


# --- front matter ---------------------------------------------------------------------------------

def _scalar(text: str) -> str:
    text = text.strip()
    if text[:1] in ("'", '"') and text.find(text[0], 1) > 0:
        return text[1:text.find(text[0], 1)]
    return re.sub(r"(?:^|\s+)#.*$", "", text).strip()


def front_matter(text: str) -> dict | None:
    """The first-level keys: a text, or a list written on one line or one item a line. None without a front matter."""
    lines = text.lstrip("\ufeff").splitlines()
    if not lines or lines[0].rstrip() != "---" or "---" not in [line.rstrip() for line in lines[1:]]:
        return None
    values: dict = {}
    key = ""
    for line in lines[1:]:
        if line.rstrip() == "---":
            break
        item = re.match(r"\s*-\s+(.*)", line)
        head = re.match(r"([\w-]+):(?:\s+(.*))?$", line)
        if item and key and values[key] in ("", []) or item and key and isinstance(values[key], list):
            values[key] = [*(values[key] or []), _scalar(item[1])]
        elif head:
            key, value = head[1], (head[2] or "").strip()
            inline = re.match(r"\[(.*?)\]", value)
            values[key] = [_scalar(v) for v in inline[1].split(",") if v.strip()] if inline else _scalar(value)
    return values


def settings(root: Path, config: str) -> dict:
    try:
        values = front_matter((root / config).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise ConfigError(f"{config}: {exc}") from exc
    missing = [key for key in ("plans", "migrations", "base_ref") if not (values or {}).get(key)]
    if missing:
        raise ConfigError(f"{config}: missing {', '.join(missing)}")
    folders = values["migrations"] if isinstance(values["migrations"], list) else [values["migrations"]]
    folders = [] if folders == ["none"] else folders
    for folder in folders:
        if not (root / folder).is_dir():
            raise ConfigError(f"{config}: no folder {folder}")
    return {**values, "migrations": folders}


# --- plans ----------------------------------------------------------------------------------------

def read_plans(root: Path, folder: str) -> list[Plan]:
    found = []
    for path in sorted((root / folder).rglob("*.md")):
        values = front_matter(path.read_text(encoding="utf-8", errors="replace"))
        if values and "change" in values:
            found.append(Plan(path.relative_to(root).as_posix(), values))
    return found


def day(text: str) -> date | None:
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def missing_in(plan: Plan) -> list[str]:
    """What the plan does not say and must."""
    if plan.get("way") not in WAYS:
        return [f"way is one of {', '.join(WAYS)}"]
    if plan.get("way") == "one-step":
        return [] if plan.get("why") else ["why one step is enough"]
    if plan.get("phase") not in PHASES:
        return [f"phase is one of {', '.join(PHASES)}"]
    if plan.get("phase") == "done":
        return []
    found = [key for key in ("owner", "condition") if not plan.get(key)]
    return found if day(plan.get("remove_by")) else [*found, "remove_by, as YYYY-MM-DD"]


def overdue(plan: Plan, today: date) -> bool:
    limit = day(plan.get("remove_by"))
    return plan.get("way") == "phased" and plan.get("phase") != "done" and limit is not None and limit < today


# --- removals in migrations -----------------------------------------------------------------------

def blank(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def clauses(text: str) -> list[str]:
    """The clauses between the commas that are in no bracket."""
    found, depth, first = [], 0, 0
    for i, char in enumerate(text):
        depth += (char == "(") - (char == ")")
        if char == "," and depth == 0:
            found.append(text[first:i])
            first = i + 1
    return [*found, text[first:]]


def sql_removals(source: str) -> list[int]:
    """Offsets of the statements that remove, rename or retype a table or a column."""
    def token(match: re.Match) -> str:
        runs = match[0].startswith("$") and re.search(r"\bdo\s*$", source[:match.start()], re.IGNORECASE)
        return match[0] if runs else blank(match[0])
    code = SQL_TOKENS.sub(token, source)
    found = [m.start() for m in REMOVING_STATEMENT.finditer(code)]
    found += [m.start() for m in ALTER_TABLE.finditer(code)
              if any(REMOVING_CLAUSE.match(clause) for clause in clauses(m["clauses"]))]
    return sorted(found)


def ef_removals(source: str) -> list[int] | None:
    """The same in the `Up` of an EF Core migration; None when there is none to read."""
    start = re.search(r"\bvoid\s+Up\s*\(", source)
    if not start:
        return None
    down = re.search(r"\bvoid\s+Down\s*\(", source[start.end():])
    end = start.end() + down.start() if down else len(source)
    texts = [m for m in CS_TOKENS.finditer(source, start.end(), end) if m["text"]]
    code = CS_TOKENS.sub(lambda m: blank(m[0]), source)
    found = [m.start() + offset for m in texts for offset in sql_removals(m[0])]
    for call in CS_REMOVAL.finditer(code, start.end(), end):
        types = re.findall(r'\b(?:type|oldType):\s*"([^"]*)"', source[call.start():code.find(";", call.start())])
        if not (call[0].endswith("AlterColumn") and len(types) == 2 and types[0] == types[1]):
            found.append(call.start())
    return sorted(found)


def removals(path: Path) -> list[int] | None:
    """Lines of the removals in a migration; None when the file is of a kind that is not read."""
    source = path.read_text(encoding="utf-8-sig", errors="replace")
    offsets = {".sql": sql_removals, ".cs": ef_removals}.get(path.suffix.lower(), lambda _: None)(source)
    return None if offsets is None else [source.count("\n", 0, offset) + 1 for offset in offsets]


def is_migration(name: str) -> bool:
    base = name.rsplit("/", 1)[-1]
    return not (base.startswith(".") or base.endswith((".md", ".Designer.cs", "ModelSnapshot.cs")) or WAY_BACK.fullmatch(base))


# --- the branch -----------------------------------------------------------------------------------

def git(root: Path, *args: str) -> str | None:
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout if done.returncode == 0 else None


def fork_of(root: Path, base: str) -> str:
    if shutil.which("git") is None:
        raise NotRun("git not found on PATH")
    fork = (git(root, "merge-base", "HEAD", base) or "").strip()
    if not fork:
        raise NotRun(f"no common commit with {base!r}: fetch it first (in CI, fetch-depth: 0)")
    if fork == (git(root, "rev-parse", "HEAD") or "").strip() and git(root, "status", "--porcelain", "--", ".") == "":
        raise NotRun(f"HEAD is already in {base}: pass --base with an earlier commit or release tag")
    return fork


def new_migrations(root: Path, folders: list[str], fork: str) -> list[str]:
    if not folders:
        return []
    changed = git(root, "diff", "--relative", "--name-only", "-z", "-M100%", "--diff-filter=AM", fork, "--", *folders)
    new = git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", *folders)
    if changed is None or new is None:
        raise NotRun("git could not list the migrations of the branch")
    return sorted({name for name in (changed + new).split("\0") if name and is_migration(name)})


def unplanned(root: Path, name: str, plans: list[Plan], fork: str) -> str | None:
    """Why the removal in this migration cannot go out, or None."""
    naming = [plan for plan in plans if {name, name.rsplit("/", 1)[-1]} & set(plan.removes)]
    if not naming:
        return "it removes or changes what others may use, and no plan names it in `removes`"
    for plan in naming:
        before = front_matter(git(root, "show", f"{fork}:./{plan.path}") or "") or {}
        if plan.get("way") != "one-step" and before.get("way") != "phased":
            return f"{plan.path} is new in the same branch: the removal goes out after the release that adds the new form"
    return None


# --- report ---------------------------------------------------------------------------------------

def report(findings: list[tuple[str, str, str, str]], notes: list[str], reason: str) -> int:
    """findings: (severity, rule, where, text). `reason`: why the branch was not compared, or nothing."""
    outcome = "FAILED" if findings else "NOT RUN" if reason else "PASSED"
    print(f"{outcome} {CHECK}" + (f": {reason}" if reason else ""))
    for severity, rule, where, text in findings:
        print(f"{where}: {rule} {severity}: {text}")
    print("\n".join(notes) + ("\n" if notes else ""))
    print("findings:" if findings else "findings: []")
    for n, (severity, rule, where, _) in enumerate(findings, 1):
        print(f'  - {{n: {n}, source: check, severity: {severity}, rule: {rule}, where: "{where}", waived_by: null}}')
    counts = ", ".join(f"{s}: {sum(f[0] == s for f in findings)}" for s in ("high", "medium", "low"))
    print(f"verdict: {{{counts}}}\nnot_run: [{CHECK if reason else ''}]")
    return FAILED if findings else NOT_RUN if reason else PASSED


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="tailoring file, relative to the root")
    parser.add_argument("--base", help="compare with this commit, instead of the tailoring's base_ref")
    parser.add_argument("--today", type=date.fromisoformat, default=None, help="count from another date")
    args = parser.parse_args(argv)
    root, today = args.root.resolve(), args.today or date.today()
    try:
        config = settings(root, args.config)
    except ConfigError as exc:
        return report([], [], str(exc))
    plans = read_plans(root, config["plans"])
    findings, notes, reason = [], [], ""
    for plan in plans:
        about = [plan.get(key) for key in ("way", "phase", "remove_by", "owner") if plan.get(key)]
        notes.append(f"{'OVERDUE' if overdue(plan, today) else 'plan'} {plan.path}: {', '.join(about)}")
        if missing_in(plan):
            findings.append(("medium", "MIG-P3", f"{plan.path}:1", f"it does not say {'; '.join(missing_in(plan))}"))
    try:
        fork = fork_of(root, args.base or config["base_ref"])
        for name in new_migrations(root, config["migrations"], fork):
            lines = removals(root / name)
            if lines is None:
                notes.append(f"NOT READ {name}: say in the pull request whether it removes anything")
                continue
            why = unplanned(root, name, plans, fork) if lines else None
            findings += [("high", "MIG-P1", f"{name}:{line}", why) for line in lines if why]
    except NotRun as exc:
        reason = str(exc)
    return report(findings, notes, reason)


if __name__ == "__main__":
    try:
        from trace_event import traced
    except ImportError:  # the project's own copy runs alone, untraced
        sys.exit(main())
    sys.exit(traced("safe-migration", __file__, main))
