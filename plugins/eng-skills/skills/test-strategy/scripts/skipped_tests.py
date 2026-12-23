#!/usr/bin/env python3
"""Skipped tests of a C# or Java project: each one has a reason and a date that is not past (rule TST-S7).

    skipped_tests.py [--root DIR] [--today YYYY-MM-DD]            the check `skipped-tests`
    skipped_tests.py --count [--root DIR]                         tests and skipped tests per file, nothing judged

Reads the attributes that skip a test for good: `Skip = "..."` and `[Ignore]` in C#, `@Disabled` and `@Ignore` in
Java. The date is written YYYY-MM-DD in the reason and is the last day the skip is good for. A skip under a condition
(`@DisabledOnOs`, `SkipWhen`) and one decided while the test runs are not read.

Exit status: 0 passed, 1 failed, 2 not run. Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path
from typing import NamedTuple

PASSED, FAILED, NOT_RUN = 0, 1, 2
CHECK, RULE, SEVERITY = "skipped-tests", "TST-S7", "low"
BUILD_OUTPUT = {"bin", "obj", "target", "build", "out", "node_modules"}

TEXT = r'"""(?:.|\n)*?"""|\$?@\$?"(?:[^"]|"")*"|\$?"(?:\\.|[^"\\\n])*"'
TOKEN = re.compile(rf"(?P<comment>//[^\n]*|/\*(?:.|\n)*?\*/)|(?P<text>{TEXT})|'(?:\\.[^'\n]*|[^'\\\n])'")
TEXTS = re.compile(TEXT)
DATE = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
CLASS_NEXT = re.compile(r"\s*(?:(?:\[[^\]]*\]|@\w+(?:\([^)]*\))?|public|internal|abstract|final|sealed|static|partial)\s*)*class\b")

# In the code with its texts blanked. `skip` matches the name; the reason is in what follows.
LANGUAGES = {
    ".cs": (re.compile(r"(?<=[\[,\s.])(?:Fact|Theory|Test|TestMethod|DataTestMethod)(?:Attribute)?\s*(?=[\],(])"),
            re.compile(r"(?<=[(,\s])Skip\s*=(?!=)|(?<=[\[,\s.])Ignore(?:Attribute)?\s*(?=[\],(])")),
    ".java": (re.compile(r"@(?:[\w.]+\.)?(?:Test|ParameterizedTest|RepeatedTest|TestFactory|TestTemplate)\b"),
              re.compile(r"@(?:[\w.]+\.)?(?:Disabled|Ignore)\b")),
}


class Skip(NamedTuple):
    line: int
    reason: str | None  # None: not a text, so not readable here
    whole_class: bool


class TestFile(NamedTuple):
    path: str
    tests: int
    skips: list[Skip]


def blank(text: str) -> str:
    """Spaces in place of every character, line breaks kept: offsets and line numbers stay the same."""
    return re.sub(r"[^\n]", " ", text)


def without(source: str) -> tuple[str, str]:
    """(source without comments, source without comments and without the content of texts)."""
    readable = TOKEN.sub(lambda m: blank(m[0]) if m["comment"] else m[0], source)
    return readable, TOKEN.sub(lambda m: blank(m[0]), source)


def closing(code: str, start: int) -> int:
    """Offset of the bracket that ends the attribute the offset is in."""
    depth = 0
    for i in range(start, len(code)):
        if code[i] in "([{":
            depth += 1
        elif code[i] in ")]}":
            if depth == 0:
                return i
            depth -= 1
    return len(code)


def reason_at(readable: str, code: str, start: int, named: bool) -> str | None:
    """The text given as the reason, from the offset after the attribute's name or after `Skip =`."""
    if named:
        end = min(closing(code, start), *(i for i in [code.find(",", start)] if i >= 0), len(code))
    else:
        opening = re.compile(r"\s*\(").match(code, start)
        if not opening:
            return ""
        start, end = opening.end(), closing(code, opening.end())
    argument = readable[start:end]
    if re.sub(r"\bvalue\s*=|[\s+]", "", TEXTS.sub("", argument)):
        return None  # a constant or an expression
    return "".join(text.lstrip("$@").strip('"') for text in TEXTS.findall(argument))


def attribute_end(code: str, start: int, extension: str) -> int:
    """Where the attribute and the ones written with it end."""
    if extension == ".cs":
        while start < len(code) and code[start] != "]":  # leaves the parentheses, then the brackets
            start = closing(code, start)
            if start < len(code) and code[start] == "]":
                break
            start += 1
        return start + 1
    opening = re.compile(r"\s*\(").match(code, start)
    return closing(code, opening.end()) + 1 if opening else start


def read(path: Path, name: str) -> TestFile:
    readable, code = without(path.read_text(encoding="utf-8-sig", errors="replace"))
    tests, skipped = LANGUAGES[path.suffix]
    skips = []
    for match in skipped.finditer(code):
        if path.suffix == ".cs" and not in_attribute(code, match.start()):
            continue
        named = match[0].endswith("=")
        end = attribute_end(code, match.end(), path.suffix)
        skips.append(Skip(code.count("\n", 0, match.start()) + 1, reason_at(readable, code, match.end(), named),
                          not named and bool(CLASS_NEXT.match(code, end))))
    count = sum(1 for m in tests.finditer(code) if path.suffix == ".java" or in_attribute(code, m.start()))
    return TestFile(name, count, skips if count else [])


def in_attribute(code: str, start: int) -> bool:
    """Whether the C# name at the offset is written in an attribute list that starts a line or follows another one."""
    depth = 0
    for i in range(start - 1, -1, -1):
        if code[i] in ")]}":
            depth += 1
        elif code[i] in "([{":
            if depth == 0:
                if code[i] == "(":  # an argument: the attribute's own name comes before
                    name = re.search(r"[\w.]+\s*$", code[:i])
                    return bool(name) and code[start:start + 4] == "Skip" and in_attribute(code, name.start())
                return code[i] == "[" and bool(re.search(r"(?:^|[\n;{}\]])[ \t]*$", code[:i]))
            depth -= 1
        elif code[i] == ";":
            return False
    return False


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
            if path.suffix in LANGUAGES:
                files.append(read(path, path.relative_to(root).as_posix()))
    return sorted(f for f in files if f.tests)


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
    print("| File | Tests | Skipped |\n|---|---|---|")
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
          f"{sum(len(f.skips) for f in files)} skipped")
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
