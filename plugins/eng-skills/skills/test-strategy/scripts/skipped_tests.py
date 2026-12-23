#!/usr/bin/env python3
"""Skipped tests of a C# or Java project: each one has a reason and a date that is not past (rule TST-S7).

    skipped_tests.py [--root DIR] [--today YYYY-MM-DD]            the check `skipped-tests`
    skipped_tests.py --count [--root DIR]                         tests and skipped tests per file, nothing judged

Reads the attributes that skip a test for good: `Skip = "..."` and `[Ignore]` in C#, `@Disabled` and `@Ignore` in
Java. The date is written YYYY-MM-DD in the reason, or in NUnit's `Until`, and is the last day the skip is good for.
A skip under a condition (`@DisabledOnOs`, `SkipWhen`) and one decided while the test runs are not read.

Exit status: 0 passed, 1 failed, 2 not run. Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import Iterator, NamedTuple

PASSED, FAILED, NOT_RUN = 0, 1, 2
CHECK, RULE, SEVERITY = "skipped-tests", "TST-S7", "low"
BUILD_OUTPUT = {"bin", "obj", "target", "build", "out", "node_modules"}

DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
ORDINARY = r'\$?"(?:\\.|[^"\\\n])*"'
# Comments and texts, tried in this order at each place. A C# directive line, such as #if, is read as a comment.
TOKENS = {
    ".cs": re.compile(r"(?P<comment>//[^\n]*|/\*.*?\*/|^[ \t]*\#[^\n]*)"
                      r'|(?P<text>\$*(?P<raw>"{3,}).*?(?P=raw)|(?:\$@|@\$?)"(?:[^"]|"")*"|' + ORDINARY + r")"
                      r"|'(?:\\.[^'\n]*|[^'\\\n])'", re.DOTALL | re.MULTILINE),
    ".java": re.compile(r"(?P<comment>//[^\n]*|/\*.*?\*/)"
                        r'|(?P<text>"""(?:\\.|[^\\])*?"""|' + ORDINARY + r")"
                        r"|'(?:\\.[^'\n]*|[^'\\\n])'", re.DOTALL),
}
TEST = {
    ".cs": re.compile(r"\w*(?:Fact|Theory|TestMethod)|Test|TestCase|TestCaseSource|Property"),
    ".java": re.compile(r"Test|ParameterizedTest|RepeatedTest|TestFactory|TestTemplate|Theory|Property"),
}
SKIP_NAMES = {".cs": {"Ignore"}, ".java": {"Disabled", "Ignore"}}
UNDER_A_CONDITION = {"SkipWhen", "SkipUnless"}
CLASS_NEXT = re.compile(r"\s*(?:(?:public|internal|protected|private|abstract|final|sealed|static|partial|file|unsafe|new|readonly)\s+)*"
                        r"(?:class|record|interface)\b")
# A method, not a property, a field or an enum value: a tuple type also opens a bracket.
METHOD_NEXT = {".cs": re.compile(r"[^(){};=]*[\w>]\("), ".java": re.compile(r"[^(){};=]*\bvoid\s+\w+\s*\(")}
ANNOTATION = re.compile(r"@(?!interface\b)[\w.]+(?=\s*(\(?))")
ARGUMENT = re.compile(r"\s*(?:(\w+)\s*=(?!=))?")


class Skip(NamedTuple):
    line: int
    reason: str | None  # None: not a text, so not readable here
    whole_class: bool


class TestFile(NamedTuple):
    path: str
    tests: int
    skips: list[Skip]


class Attribute(NamedTuple):
    start: int
    name: str
    arguments: list[tuple[str, int, int]]  # name, or "" when it has none, and where the value is


def blank(text: str, filler: str = " ") -> str:
    """The filler in place of every character, line breaks kept: offsets and line numbers stay the same."""
    return re.sub(r"[^\n]", filler, text)


def closing(code: str, start: int) -> int:
    """Offset of the bracket that closes the one before `start`."""
    depth = 0
    for i in range(start, len(code)):
        if code[i] in "([{":
            depth += 1
        elif code[i] in ")]}":
            if depth == 0:
                return i
            depth -= 1
    return len(code)


def parts(code: str, start: int, end: int) -> list[tuple[int, int]]:
    """The stretches between the commas that are in no inner bracket."""
    found, depth, first = [], 0, start
    for i in range(start, end):
        if code[i] in "([{":
            depth += 1
        elif code[i] in ")]}":
            depth -= 1
        elif code[i] == "," and depth == 0:
            found.append((first, i))
            first = i + 1
    return [*found, (first, end)]


def arguments(code: str, start: int, end: int) -> list[tuple[str, int, int]]:
    found = []
    for first, last in parts(code, start, end):
        head = ARGUMENT.match(code, first, last)
        found.append((head[1] or "", head.end(), last))
    return [] if not code[start:end].strip() and len(found) == 1 else found


def groups(code: str, extension: str) -> Iterator[tuple[list[Attribute], int]]:
    """The attributes written on one declaration, and where they end."""
    group: list[Attribute] = []
    end = 0
    if extension == ".java":
        for match in ANNOTATION.finditer(code):
            if match.start() < end:  # inside the arguments of another one
                continue
            if group and code[end:match.start()].strip():
                yield group, end
                group = []
            end = match.end()
            found: list[tuple[str, int, int]] = []
            if match[1]:
                opening = match.end(1)
                end = closing(code, opening) + 1
                found = arguments(code, opening, end - 1)
            group.append(Attribute(match.start(), match[0].lstrip("@").rsplit(".", 1)[-1], found))
    else:
        position = code.find("[")
        before = 0
        while position >= 0:
            previous = code[before:position].rstrip()[-1:]
            starts = previous in ("{", "}", ";") or (not previous and (bool(group) or before == 0))
            if group and previous:
                yield group, end
                group = []
            before = position + 1
            if starts:
                end = closing(code, position + 1) + 1
                group += [attribute(code, *part) for part in parts(code, position + 1, end - 1)]
                before = end
            position = code.find("[", before)
    if group:
        yield group, end


def attribute(code: str, start: int, end: int) -> Attribute:
    """One C# attribute of a list."""
    head = re.compile(r"\s*(?:\w+\s*:(?!:))?\s*([\w.:]*)(?:<[^()]*>)?\s*(\(?)").match(code, start, end)
    name = re.split(r"[.:]", head[1])[-1].removesuffix("Attribute") if head else ""
    inner = arguments(code, head.end(), closing(code, head.end())) if head and head[2] else []
    return Attribute(head.start(1) if head else start, name, inner)


def text_of(readable: str, extension: str, start: int, end: int) -> str | None:
    """The text written there, joined when it is in pieces; None when it is a constant or an expression."""
    argument = readable[start:end]
    texts = [m for m in TOKENS[extension].finditer(argument) if m["text"]]
    rest = argument
    for m in reversed(texts):
        rest = rest[:m.start()] + rest[m.end():]
    return None if re.sub(r"[\s+]", "", rest) else "".join(m[0].lstrip("$@").strip('"') for m in texts)


def reason_of(item: Attribute, on_a_test: bool, readable: str, extension: str) -> tuple[bool, str | None]:
    """(whether the attribute skips for good, the reason given)."""
    named = {name: (first, last) for name, first, last in item.arguments if name}
    if extension == ".cs" and not UNDER_A_CONDITION & named.keys():
        if "Skip" in named:
            return True, text_of(readable, extension, *named["Skip"])
    given = [named[name] for name in ("Ignore", "IgnoreReason")
             if name in named and item.name.startswith(("TestCase", "TestFixture"))]
    if not given:
        if item.name not in SKIP_NAMES[extension] or not on_a_test:
            return False, None
        given = [(first, last) for name, first, last in item.arguments if name in ("", "value")][:1]
    given += [named["Until"]] if "Until" in named else []
    texts = [text_of(readable, extension, *place) for place in given]
    return True, None if None in texts else " ".join(texts)


def read(path: Path, name: str) -> TestFile:
    source = path.read_text(encoding="utf-8-sig", errors="replace")
    extension = path.suffix
    readable = TOKENS[extension].sub(lambda m: blank(m[0]) if m["comment"] else m[0], source)
    code = TOKENS[extension].sub(lambda m: blank(m[0], " " if m["comment"] else '"'), source)
    tests, skips, line, counted = 0, [], 1, 0
    for group, end in groups(code, extension):
        on_class = bool(CLASS_NEXT.match(code, end))
        is_test = not (on_class and extension == ".cs") and any(TEST[extension].fullmatch(item.name) for item in group)
        on_method = bool(METHOD_NEXT[extension].match(code, end))
        tests += is_test
        for item in group:
            skipped, reason = reason_of(item, is_test or on_class or on_method or item.name == "Disabled", readable,
                                        extension)
            if skipped:
                line, counted = line + code.count("\n", counted, item.start), item.start
                skips.append(Skip(line, reason, on_class and item.name in SKIP_NAMES[extension]))
    return TestFile(name, tests, skips)


def problem(reason: str, today: date) -> str | None:
    """What is wrong with a reason, or None."""
    days = []
    for text in DATE.findall(reason):
        try:
            days.append(date.fromisoformat(text))
        except ValueError:
            pass
    words = re.sub(r"(?i)\b(?:until|till|by|expires?)\b|[\W\d_]", "", DATE.sub("", reason))
    missing = [name for name, there in (("no reason", words), ("no date", days)) if not there]
    if missing:
        return " and ".join(missing)
    return f"past its date, {max(days)}" if max(days) < today else None


def collect(root: Path) -> list[TestFile]:
    files = []
    for folder, folders, names in os.walk(root):
        folders[:] = sorted(f for f in folders if f not in BUILD_OUTPUT and not f.startswith("."))
        for name in sorted(names):
            path = Path(folder) / name
            if path.suffix in TOKENS:
                files.append(read(path, path.relative_to(root).as_posix()))
    return sorted(f for f in files if f.tests or f.skips)


def notices(files: list[TestFile]) -> list[str]:
    lines = []
    for file in files:
        for skip in file.skips:
            if skip.reason is None:
                lines.append(f"notice: {file.path}:{skip.line}: the reason is not a text here: not verified")
            if skip.whole_class:
                lines.append(f"notice: {file.path}:{skip.line}: a whole class is skipped and counts as one")
    return lines


def block(findings: list[str], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with the findings of this check."""
    rows = [f'  - {{n: {n}, source: check, severity: {SEVERITY}, rule: {RULE}, where: "{where}", waived_by: null}}'
            for n, where in enumerate(findings, 1)]
    head = ["findings:", *rows] if rows else ["findings: []"]
    return "\n".join([*head, f"verdict: {{high: 0, medium: 0, low: {len(rows)}}}", f"not_run: [{not_run}]"])


def show_count(files: list[TestFile]) -> None:
    print("| File | Tests | Skips |\n|---|---|---|")
    for file in files:
        print(f"| {file.path} | {file.tests} | {len(file.skips)} |")
    print(f"| Total | {sum(f.tests for f in files)} | {sum(len(f.skips) for f in files)} |\n")
    for file in files:
        for skip in file.skips:
            print(f"{file.path}:{skip.line}: " + ("not a text" if skip.reason is None else f'"{skip.reason}"'))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--today", type=date.fromisoformat, default=None, help="count from another date")
    parser.add_argument("--count", action="store_true", help="tests and skipped tests per file, with no judgement")
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        print(f"not run: {args.root} is not a folder\n\n{block([], CHECK)}")
        return NOT_RUN
    files = collect(args.root)
    if not files:
        print(f"not run: no test in C# or Java found (folders not read: {', '.join(sorted(BUILD_OUTPUT))}, and those "
              f"that start with a dot)\n\n{block([], CHECK)}")
        return NOT_RUN
    if args.count:
        show_count(files)
        print("\n".join(notices(files)))
        return PASSED
    found = [(f"{file.path}:{skip.line}", wrong) for file in files for skip in file.skips if skip.reason is not None
             for wrong in [problem(skip.reason, args.today or date.today())] if wrong]
    print(f"{CHECK}: {'failed' if found else 'passed'}, {sum(f.tests for f in files)} tests, "
          f"{sum(len(f.skips) for f in files)} skips")
    for where, wrong in found:
        print(f"{where}: {RULE} {SEVERITY}: {wrong}")
    for line in notices(files):
        print(line)
    print("\n" + block([where for where, _ in found]))
    return FAILED if found else PASSED


if __name__ == "__main__":
    try:
        from trace_event import traced
    except ImportError:  # the project's own copy runs alone, untraced
        sys.exit(main())
    sys.exit(traced("test-strategy", __file__, main))
