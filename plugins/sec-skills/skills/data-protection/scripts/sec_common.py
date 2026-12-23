"""What the scripts of the sec-skills plugin share: tailoring, findings, exceptions, reports, execution traces.

Every skill folder with scripts carries the same copy of this file. In a project the copies of all the skills sit in
one folder, .sec-skills/scripts/, so there is one copy there too: require_version() stops a script that finds the
copy of another release. Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import codecs
import datetime as dt
import json
import os
import posixpath
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator

SCRIPT_VERSION = "0.5.1"
PLUGIN_NAME, PLUGIN_VERSION = "sec-skills", "0.3.1"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
EXIT_CLEAN, EXIT_FINDINGS, EXIT_NOT_RUN = 0, 1, 2
SEVERITIES = ("high", "medium", "low")
TOOL_DIRS = {"node_modules", "__pycache__", "venv"}
OUTPUT_DIRS = {"bin": (".csproj",), "obj": (".csproj",), "target": ("pom.xml",), "build": ("build.gradle", "build.gradle.kts"),
               "out": ("build.gradle", "build.gradle.kts")}     # build output only beside the file of the build that writes it
NO_FINDINGS = "no findings on the rules verified"


class NotRun(Exception):
    """The check cannot give an outcome: reported as not run, never as clean."""


def require_version(expected: str) -> None:
    """Stop when this copy comes from another release than the script that imports it."""
    if SCRIPT_VERSION != expected:
        print(f"not run: scripts of different releases in one folder ({expected} and {SCRIPT_VERSION}); "
              "copy again the scripts of every sec-skills skill the project uses", file=sys.stderr)
        raise SystemExit(EXIT_NOT_RUN)


# ---------------------------------------------------------------------------- tailoring

def _scalar(raw: str):
    raw = raw.strip()
    if raw in ("", "null", "Null", "NULL", "~"):
        return None
    if raw in ("true", "false"):
        return raw == "true"
    if len(raw) >= 2 and raw[0] == raw[-1] == '"' and "\\" in raw:
        try:
            return json.loads(raw)
        except ValueError:
            return raw[1:-1]
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"":
        return raw[1:-1].replace("''", "'") if raw[0] == "'" else raw[1:-1]
    return raw


def _characters(text: str) -> Iterator[tuple[int, str, bool]]:
    """Every character with whether it is inside quotes. A quote opens only where a value starts, not inside a word."""
    quote, skip = None, False
    for i, ch in enumerate(text):
        inside = quote is not None
        if skip:
            skip = False
        elif quote:
            if (ch == "\\" and quote == '"') or (ch == quote == "'" and text[i + 1:i + 2] == "'"):
                skip = True             # the next character is part of the text
            elif ch == quote:
                quote = None
        elif ch in "'\"" and (text[:i].strip() in ("", "-") or text[:i].rstrip()[-1] in "[{,:"):
            quote, inside = ch, True
        yield i, ch, inside
    if quote:
        yield len(text), "", True       # a quote nobody closed


def _split_flow(body: str) -> list[str]:
    parts, depth, start = [], 0, 0
    for i, ch, quoted in _characters(body):
        if quoted:
            if not ch:
                raise ValueError(f"a quote is not closed in {body.strip()!r}")
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(body[start:i])
            start = i + 1
    if depth:
        raise ValueError(f"brackets that do not match in {body.strip()!r}: put the text between double quotes")
    return parts + ([body[start:]] if body[start:].strip() else [])


def _key_and_value(part: str) -> tuple[str, str]:
    match = re.match(r"""\s*(?:"([^"]*)"|'([^']*)'|([^:]*)):(.*)$""", part, re.DOTALL)
    if not match:
        raise ValueError(f"no key in {part.strip()!r}: put a value with a comma between double quotes")
    key = next(g for g in match.groups()[:3] if g is not None).strip()
    if match.group(3) is not None and not re.fullmatch(r"[\w.-]+", key):
        raise ValueError(f"{key!r} is not a key: put a value with a comma between double quotes")
    return key, match.group(4)


def _value(raw: str):
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        return [_value(p) for p in _split_flow(raw[1:-1])]
    if raw.startswith("{") and raw.endswith("}"):
        out = {}
        for key, val in map(_key_and_value, _split_flow(raw[1:-1])):
            if key in out:
                raise ValueError(f"{key} is written twice in {raw}")
            out[key] = _value(val)
        return out
    return _scalar(raw)


class Unreadable(str):
    """A value outside the subset, kept as the reason: it stops only the script that needs it."""


def _read(raw: str, path: Path, number: int):
    try:
        return _value(raw)
    except ValueError as exc:
        return Unreadable(f"{path}:{number}: {exc}")


def _strip_comment(line: str) -> str:
    for i, ch, quoted in _characters(line):
        if ch == "#" and not quoted and (i == 0 or line[i - 1].isspace()):
            return line[:i].rstrip()
    return line.rstrip()


def read_front_matter(path: Path) -> tuple[dict, dict]:
    """Read the YAML subset the skills write: scalars, flow lists and maps, and one-line list items.

    Returns (values, line of each top-level key and of each list item). A line outside the subset stops the reading;
    under a key, it stops only the script that reads that key.
    """
    try:
        lines = path.read_bytes().decode("utf-8-sig")
        lines = re.split(r"\r\n|\r|\n", lines)
    except (OSError, UnicodeDecodeError) as exc:
        raise NotRun(f"{path}: not readable ({exc})") from exc
    if lines[0].rstrip() != "---":
        raise NotRun(f"{path}: no front matter")
    values, where, current, inline, last = {}, {}, None, "", None
    for number, raw in enumerate(lines[1:], start=2):
        if raw.rstrip() == "---":
            return values, where
        line = _strip_comment(raw)
        if not line.strip():
            continue
        if inline and line.lstrip().startswith("- "):
            raise NotRun(f"{path}:{number}: {inline} has a value on its line and items below it")
        item = re.match(r"^\s*- (.*)$", line)
        if item and current and isinstance(values.get(current), list):
            values[current].append(_read(item.group(1), path, number))
            where[(current, len(values[current]) - 1)] = number
            continue
        if line.startswith((" ", "\t")):
            if last is None:
                raise NotRun(f"{path}:{number}: line not understood: {raw.strip()}")
            reason = Unreadable(f"{path}:{number}: line not understood: {raw.strip()}")
            values[last] = [*values[last], reason] if current else reason
            continue
        match = re.match(r"^([A-Za-z_][\w-]*):(.*)$", line)
        if not match:
            raise NotRun(f"{path}:{number}: line not understood: {raw.strip()}")
        key, rest = match.group(1), match.group(2)
        if key in values:
            raise NotRun(f"{path}:{number}: key {key} written twice")
        where[key] = number
        values[key], current = (_read(rest, path, number), None) if rest.strip() else ([], key)
        inline, last = key if rest.strip() else "", key
    raise NotRun(f"{path}: front matter not closed")


@dataclass
class Tailoring:
    label: str              # path as reports cite it
    values: dict
    lines: dict

    def at(self, key) -> str:
        line = self.lines.get(key) or (self.lines.get(key[0]) if isinstance(key, tuple) else None)
        return f"{self.label}:{line or 1}"

    def text(self, key: str) -> str | None:
        value = self._read(key)
        return value if isinstance(value, str) and value else None

    def _read(self, key: str):
        value = self.values.get(key)
        for part in value if isinstance(value, list) else [value]:
            if isinstance(part, Unreadable):
                raise NotRun(part)
        return value

    def items(self, key: str) -> list:
        value = self._read(key)
        if value is None:
            return []
        if not isinstance(value, list):
            raise NotRun(f"{self.at(key)}: {key} is not a list")
        return value

    def choice(self, key: str, options: tuple) -> str:
        value = self._read(key)
        if value not in options:
            raise NotRun(f"{self.at(key)}: {key} is {value or 'not set'} (use {', '.join(options)})")
        return value


def load_tailoring(root: Path, label: str) -> Tailoring:
    path = root / label
    if not path.is_file():
        raise NotRun(f"tailoring file {label} not found")
    values, lines = read_front_matter(path)
    return Tailoring(label, values, lines)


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


def paths(entry: dict, key: str) -> list[str]:
    value = entry.get(key)
    return [str(p) for p in (value if isinstance(value, list) else [value]) if p]


def inside(root: Path, label: str) -> bool:
    """Whether a path names an existing file of the project."""
    try:
        path = (root / label).resolve()
        return root in path.parents and path.is_file()
    except (OSError, RuntimeError, ValueError):       # not something a path can be
        return False


# ---------------------------------------------------------------------------- findings and exceptions

@dataclass(frozen=True)
class Finding:
    rule: str
    where: str
    text: str
    fix: str
    subject: str = ""       # what an exception names: an operation, a permission, a field, a package
    waived_by: str | None = None


def find_decision(folder: Path, identifier: str) -> dict | None:
    """The front matter of the decision with this id, in the folder or below it."""
    found = []
    for path in sorted(folder.glob("**/*.md")):
        try:
            values, _ = read_front_matter(path)
        except NotRun:
            continue
        if str(values.get("id")) == identifier:
            found.append((path, values))
    if len(found) > 1:
        raise NotRun(f"decision {identifier} is in {len(found)} files: "
                     f"{', '.join(p.relative_to(folder).as_posix() for p, _ in found)}")
    return found[0][1] if found else None


def decision_problem(root: Path, folder: str, identifier: str, rule: str) -> str | None:
    """Why a decision waives nothing for a rule, or None when a person accepted it, it lists the rule and it still holds."""
    decision = find_decision(root / folder, identifier)
    if decision is None:
        return f"decision {identifier} not found in {folder}{_unreadable_decision(root / folder, identifier)}"
    if str(decision.get("status")).lower() != "accepted":
        return f"decision {identifier} is {decision.get('status')}, not accepted"
    if not isinstance(decision.get("realizes"), list):
        return f"realizes of decision {identifier} is not a list (write realizes: [{rule}])"
    if rule not in decision["realizes"]:
        return f"decision {identifier} does not list {rule} in realizes"
    return _past(identifier, decision["until"]) if decision.get("until") is not None else None


def _past(identifier: str, until) -> str | None:
    """Why a decision with an `until` no longer holds."""
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(until)):
            raise ValueError
        return f"decision {identifier} held until {until}" if dt.date.fromisoformat(until) < dt.date.today() else None
    except ValueError:
        return f"until of decision {identifier} is {until or 'empty'}, not a date such as 2030-01-31"


def _unreadable_decision(folder: Path, identifier: str) -> str:
    """The first file that names the decision and could not be read, with the reason."""
    for path in sorted(folder.glob("**/*.md")):
        try:
            read_front_matter(path)
        except NotRun as exc:
            if path.is_file() and identifier in read_source(path):
                return f"; not readable: {exc}"
    return ""


def apply_exceptions(root: Path, tail: Tailoring, findings: list[Finding], rules: list[str]) -> list[Finding]:
    """Mark the findings an accepted decision waives. An exception whose decision does not hold is a finding of its rule.

    The tailoring only points: `exceptions` names the rule, the subject and the decision. What waives is the
    decision file, when its status is accepted and its `realizes` lists the rule.
    """
    out, wanted = list(findings), []
    for index, entry in enumerate(tail.items("exceptions")):
        if not isinstance(entry, dict) or not all(entry.get(k) for k in ("rule", "subject", "decision")):
            raise NotRun(f"{tail.at(('exceptions', index))}: an exception needs rule, subject and decision")
        if entry["rule"] in rules:
            wanted.append((index, entry))
    if not wanted:
        return out
    folder = tail.text("decisions_dir")
    if not folder or not (root / folder).is_dir():
        raise NotRun(f"{tail.at('decisions_dir')}: exceptions are listed but decisions_dir is not a folder")
    for index, entry in wanted:
        problem = decision_problem(root, folder, str(entry["decision"]), entry["rule"])
        if problem:
            out.append(Finding(entry["rule"], tail.at(("exceptions", index)), f"exception without effect: {problem}",
                               "have a person accept the decision, or fix what the rule asks and drop the exception"))
            continue
        out = [Finding(f.rule, f.where, f.text, f.fix, f.subject, str(entry["decision"]))
               if f.rule == entry["rule"] and f.subject == entry["subject"] else f for f in out]
    return out


def exceptions_without_effect(root: Path, tail: Tailoring, rules: list[str]) -> str:
    """For `config`: the exceptions that waive nothing, one per line. A rule the skill does not have stops it."""
    for index, entry in enumerate(tail.items("exceptions")):
        if isinstance(entry, dict) and entry.get("rule") not in rules:
            raise NotRun(f"{tail.at(('exceptions', index))}: {entry.get('rule')} is not a rule of this skill (use {', '.join(rules)})")
    return "".join(f"{one_line(f.where)}: {one_line(f.text)}\n" for f in apply_exceptions(root, tail, [], rules))


# ---------------------------------------------------------------------------- reading the project

def _skipped(folder: Path, siblings: list) -> bool:
    """Tool folders, build output and other checkouts of the repository (worktrees)."""
    name, git = folder.name, folder / ".git"
    if name == ".git" or name in TOOL_DIRS or git.is_dir():
        return True
    if git.is_file() and "/worktrees/" in read_source(git).replace("\\", "/"):
        return True
    return any(s.endswith(OUTPUT_DIRS[name]) for s in siblings) if name in OUTPUT_DIRS else False


def git_files(root: Path) -> list[str] | None:
    """Every file git tracks or would add, submodules included, relative to the root. None where git lists nothing."""
    try:
        done = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True)
        problem = done.stderr.decode("utf-8", "replace") if done.returncode else ""
    except OSError as exc:
        problem = str(exc)
    if problem:
        if any((folder / ".git").exists() for folder in (root, *root.parents)):
            raise NotRun(f"git cannot list the files of this checkout: {problem.strip()}")
        return None
    out = []
    for name in {n for n in os.fsdecode(done.stdout).split("\0") if n and not n.endswith("/")}:     # a slash ends another checkout
        path = root / name
        if path.is_symlink() or path.is_file():
            out.append(name)
        elif (path / ".git").exists():
            out += [f"{name}/{inner}" for inner in git_files(path) or []]
    return out or None


def _found_by_walking(root: Path) -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        links = [d for d in dirnames if (Path(dirpath) / d).is_symlink()]
        dirnames[:] = [d for d in dirnames if d not in links and not _skipped(Path(dirpath) / d, filenames)]
        out += [(Path(dirpath) / name).relative_to(root).as_posix() for name in filenames + links]
    return out


def project_files(root: Path) -> list[str]:
    """The files of the project, links included, those of a folder before its subfolders.

    In a git checkout no folder is skipped for its name: a build reads it all.
    """
    return sorted(git_files(root) or _found_by_walking(root), key=lambda n: [(1, d) for d in n.split("/")[:-1]] + [(0, n)])


def files_note(root: Path) -> str:
    """What `project_files` leaves out here, for "Not covered"."""
    return ("files git ignores, and other repositories inside this one that are not submodules" if git_files(root) else
            "tool folders and build output, left out by their name because git lists no file here")


def link_target(root: Path, name: str) -> tuple[Path | None, str | None]:
    """Where a link leads, and the same as a path of the project when it is inside it. (None, None) when it leads nowhere."""
    try:
        target = (root / name).resolve(strict=True)
    except (OSError, RuntimeError):
        return None, None
    return target, target.relative_to(root).as_posix() if target == root or root in target.parents else None


def unread_link(name: str) -> NotRun:
    return NotRun(f"{name} is a symbolic link to something this check does not read: put the files themselves in the project")


def walk(root: Path, suffixes: tuple, strict: bool = True) -> Iterator[tuple[str, Path]]:
    """Files with one of the suffixes, as (path relative to the root, path), in a stable order, hidden folders left out.

    A link to a file of the project is read as that file. When `strict`, a link stops the reading if files with these
    suffixes are behind it and are not read on their own: a build would follow it.
    """
    root = root.resolve()
    names = [n for n in project_files(root) if not any(part.startswith(".") for part in n.split("/")[:-1])]
    read = {n for n in names if n.endswith(suffixes) and not (root / n).is_symlink()}
    for name in names:
        if name in read:
            yield name, root / name
        elif (root / name).is_symlink():
            target, label = link_target(root, name)
            if target is None or posixpath.basename(name).startswith(".") or posixpath.basename(name) in TOOL_DIRS:
                continue
            if target.is_file():
                if name.endswith(suffixes) and label not in read:
                    if label is not None:
                        yield name, root / name
                    elif strict:
                        raise unread_link(name)
            elif strict and _hides(target, label, suffixes, read):
                raise unread_link(name)


def _hides(folder: Path, label: str | None, suffixes: tuple, read: set) -> bool:
    """Whether a linked folder holds files with these suffixes, and none of them is read."""
    if label is not None and any(label == "." or name.startswith(label + "/") for name in read):
        return False
    return any(name.endswith(suffixes) for _, _, names in os.walk(folder) for name in names)


ENCODINGS = ((codecs.BOM_UTF8, "utf-8-sig"), (codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"),
             (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16"))


def read_source(path: Path) -> str:
    """The text of a file as a compiler reads it: in the encoding its first bytes declare, UTF-8 otherwise."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise NotRun(f"{path}: not readable ({exc.strerror})") from exc
    encoding = next((name for mark, name in ENCODINGS if data.startswith(mark)), None)
    if encoding is None:
        data, encoding = data.replace(b"\0", b""), "utf-8"       # UTF-16 without a mark, read well enough to find words
    return data.decode(encoding, errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def git_state(root: Path) -> str:
    """Short commit read, with a note when the working tree differs from it."""
    try:
        sha = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True,
                             text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain"], capture_output=True,
                               text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "not a git checkout"
    return f"{sha} (uncommitted changes)" if dirty else sha


# ---------------------------------------------------------------------------- reports

def one_line(text) -> str:
    """Text of the project on one line of a report, so that it cannot write lines of its own."""
    return harmless(re.sub(r"[\x00-\x1f\x7f-\x9f\u00ad\u061c\u180e\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff\ufff9-\ufffb\U000e0001-\U000e007f]+", " ", str(text))).encode("utf-8", "replace").decode("utf-8")


def harmless(text: str) -> str:
    """Without the forms a CI server obeys when it finds them anywhere in a line of the log: ##[...] and ##vso[...]."""
    return re.sub(r"##(?=[\w.]*\[)", "# # ", text)


def cell(text) -> str:
    return one_line(text).replace("|", "\\|")


def write_text(path: Path, text: str) -> None:
    """Write UTF-8 with line feeds on every platform."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def yaml_text(value) -> str:
    return "null" if value is None else harmless(json.dumps(value))


def header(title: str, root: Path, tailoring: str, script: str) -> list[str]:
    return [f"# {title}", "", f"- Commit: {git_state(root)}", f"- Date: {dt.date.today().isoformat()}",
            f"- Tailoring: {tailoring}", f"- Script: {script} {SCRIPT_VERSION}", ""]


def not_covered(lines: list[str]) -> list[str]:
    return ["## Not covered", ""] + [f"- {one_line(line)}" for line in lines] + [""]


def check_report(name: str, head: list[str], uncovered: list[str], rules: dict, verified: list[str],
                 elsewhere: dict, findings: list[Finding] | None, reason: str = "", coverage: list[str] = ()) -> str:
    """The report of one check. `rules`: id to (severity, text). `elsewhere`: rule id to where it is verified."""
    out = head + not_covered(uncovered) + ["## Rules", "", "Verified by this check:"]
    out += [f"- {r} ({rules[r][0]}): {rules[r][1]}" for r in verified]
    out += ["", "Not verified by this check:"] + [f"- {r}: {place}" for r, place in elsewhere.items()] + [""]
    open_findings = [f for f in findings or [] if not f.waived_by]
    waived = [f for f in findings or [] if f.waived_by]
    outcome = f"not run: {one_line(reason)}" if findings is None else ("failed" if open_findings else NO_FINDINGS)
    out += [f"Outcome: {outcome}", ""]
    if open_findings:
        out += ["## Findings", "", "| # | Severity | Rule | Where | Finding | Correction |", "|---|---|---|---|---|---|"]
        out += [f"| {n} | {rules[f.rule][0]} | {f.rule} | `{cell(f.where)}` | {cell(f.text)} | {cell(f.fix)} |"
                for n, f in enumerate(open_findings, start=1)] + [""]
    if waived:
        out += ["## Project exceptions", "", "| Rule | Decision | Where | Finding waived |", "|---|---|---|---|"]
        out += [f"| {f.rule} | {cell(f.waived_by)} | `{cell(f.where)}` | {cell(f.text)} |" for f in waived] + [""]
    if coverage:
        out += ["## Coverage", ""] + [f"- {one_line(line)}" for line in coverage] + [""]
    rows = open_findings + waived
    out += ["```yaml", "findings:" if rows else "findings: []"]
    out += [f"  - {{n: {n}, source: check, severity: {rules[f.rule][0]}, rule: {f.rule}, "
            f"where: {yaml_text(f.where)}, waived_by: {yaml_text(f.waived_by)}}}" for n, f in enumerate(rows, start=1)]
    counts = ", ".join(f"{s}: {sum(1 for f in open_findings if rules[f.rule][0] == s)}" for s in SEVERITIES)
    out += [f"verdict: {{{counts}}}", f"not_run: [{name}]" if findings is None else "not_run: []", "```", ""]
    return "\n".join(out)


def exit_status(findings: list[Finding] | None) -> int:
    if findings is None:
        return EXIT_NOT_RUN
    return EXIT_FINDINGS if any(not f.waived_by for f in findings) else EXIT_CLEAN


# ---------------------------------------------------------------------------- execution traces

def _stamp(moment: dt.datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def write_event(skill: str, start: dt.datetime, elapsed_ms: int, outcome: str, extra: dict) -> None:
    """Append one event to $HARNESS_TRACE_DIR/sec-skills.jsonl. A trace that cannot be written is dropped."""
    folder = os.environ.get(TRACE_VARIABLE, "")
    if not folder or not os.path.isabs(folder):
        return
    event = {"plugin": PLUGIN_NAME, "version": PLUGIN_VERSION, "skill": skill, **extra, "start": _stamp(start),
             "duration_ms": max(0, elapsed_ms), "outcome": outcome}
    try:
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"{PLUGIN_NAME}.jsonl"), "ab", buffering=0) as trace:
            trace.write(json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n")
    except Exception:  # noqa: BLE001 - the trace never changes what the script does
        return


def traced(skill: str, script: str, command: str, body: Callable[[], int], check: str = "") -> int:
    """Run a script's command and record its run; the exit status is unchanged."""
    start, clock, code = dt.datetime.now(dt.timezone.utc), time.monotonic(), EXIT_NOT_RUN
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")        # a console that cannot write a name must not stop a check
    try:
        code = body()
        return code
    finally:
        outcome = {EXIT_CLEAN: "ok", EXIT_FINDINGS: "failed"}.get(code, "not_run")
        write_event(skill, start, int((time.monotonic() - clock) * 1000), outcome,
                    {"script": script, "command": command, **({"check": check} if check else {})})


def skill_run(skill: str, stamp: str | None, outcome: str) -> str:
    """The event of the skill's own run. Without a stamp, returns the one to give back at the end of the run."""
    now = dt.datetime.now(dt.timezone.utc)
    if not os.path.isabs(os.environ.get(TRACE_VARIABLE, "")):
        return "no trace folder: skip the closing call"
    if stamp is None:
        return _stamp(now)
    try:
        start = dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return f"run not recorded: {stamp} is not a stamp of the opening call"
    write_event(skill, start, int((now - start).total_seconds() * 1000), outcome, {})
    return "run recorded"
