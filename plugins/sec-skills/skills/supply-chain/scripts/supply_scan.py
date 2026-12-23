"""The vulnerability tool the project chose: runs it, reads the SARIF report it writes, repeats what it says.

The skill has no opinion of its own on vulnerabilities. A tool that is missing, that fails, that writes no report, or
that reports nothing and was never seen to report something, is not run.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote

import sec_common as common
from sec_common import Finding, NotRun, Tailoring

MINUTES = 15
PLACE = "{report}"
TROUBLE = re.compile(r"\b(?:fail(?:ed|ure)?|errors?|skipp(?:ed|ing)|unsupported|could not|cannot)\b", re.IGNORECASE)
FIX = "update the package, or have a person accept the advisory in a decision with a date in `until`"


def command_of(tail: Tailoring) -> str:
    command = tail.text("vulnerability_command")
    if not command:
        raise NotRun("no vulnerability tool chosen: vulnerability_command is not set in the tailoring")
    if PLACE not in command:
        raise NotRun(f"{tail.at('vulnerability_command')}: vulnerability_command does not say where the tool writes its SARIF report (write {PLACE})")
    return command


def reported(root: Path, tail: Tailoring, ecosystems: list[str]) -> tuple[list[Finding], list[str]]:
    """What the tool found, one finding per advisory and place, and what to say about the tool under Coverage."""
    command, where = command_of(tail), tail.at("vulnerability_command")
    with tempfile.TemporaryDirectory() as folder:
        report, output = Path(folder, "report.sarif"), Path(folder, "output.txt")
        code = _launch(root, command, report, output)
        lines = [line.strip() for line in common.read_source(output).splitlines() if line.strip()]
        said = f": {lines[-1][:200]}" if lines else ""
        if not report.is_file():
            raise NotRun(f"{command}: exit status {code}, and no report written{said}")
        tools, findings = _read(root, report, where)
    if not findings and code:
        raise NotRun(f"{command}: exit status {code}, and nothing reported{said}")
    unproven = [e for e in ecosystems if e not in proven(tail, command)]
    if not findings and unproven:
        raise NotRun(f"{', '.join(tools)} reported nothing, and nothing shows that this command reads the {' and '.join(unproven)} packages of "
                     "this project: run it on a copy that declares one with a known vulnerability, and record it in vulnerability_proof")
    unread = [f"no proof that the tool reads the {e} packages: that it reported none there says nothing" for e in unproven]
    note = f"{', '.join(tools)}, with `{command}`: {len(findings)} reported. What it reads and how it rates is the tool's, not this check's."
    return findings, [note] + unread + [f"The tool said: {line[:300]}" for line in lines if TROUBLE.search(line)][:10]


def proven(tail: Tailoring, command: str) -> set[str]:
    """The ecosystems this same command was seen to report a planted package for."""
    out = set()
    for index, entry in enumerate(tail.items("vulnerability_proof")):
        if not isinstance(entry, dict) or not all(entry.get(k) for k in ("ecosystem", "command", "reported")):
            raise NotRun(f"{tail.at(('vulnerability_proof', index))}: an entry of vulnerability_proof needs ecosystem, command and reported")
        if entry["command"] == command:
            out.add(entry["ecosystem"])
    return out


def _launch(root: Path, command: str, report: Path, output: Path) -> int:
    """Without a shell: the command is split in words, and the report's path is put in the word that asks for it."""
    try:
        words = [w.replace(PLACE, str(report)) for w in shlex.split(command)]
        with output.open("wb") as said:
            return subprocess.run(words, cwd=root, stdin=subprocess.DEVNULL, stdout=said, stderr=said, timeout=MINUTES * 60).returncode
    except subprocess.TimeoutExpired as exc:
        raise NotRun(f"{command}: stopped after {MINUTES} minutes") from exc
    except (OSError, ValueError) as exc:
        raise NotRun(f"{command}: {exc}") from exc


def _read(root: Path, report: Path, fallback: str) -> tuple[list[str], list[Finding]]:
    try:
        runs = json.loads(common.read_source(report))["runs"]
        if not runs:
            raise ValueError("no run in it")
        tools, found = [], {}
        for run in runs:
            driver = run["tool"]["driver"]
            tools.append(" ".join(str(driver[k]) for k in ("name", "version") if driver.get(k)))
            if any(i.get("executionSuccessful") is False for i in run.get("invocations") or []):
                raise NotRun(f"{tools[-1]} says in its report that it did not complete")
            rules = {r.get("id") or f"rule {n}": r for n, r in enumerate(driver.get("rules") or [])}
            for result in run.get("results") or []:
                if result.get("kind", "fail") not in ("fail", "review", "open"):
                    continue                # the tool says it looked and found nothing
                finding = _finding(root, result, rules, fallback)
                found[finding] = float(((rules.get(finding.subject) or {}).get("properties") or {}).get("security-severity") or 0)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        raise NotRun(f"the vulnerability tool wrote a report that is not SARIF ({type(exc).__name__}: {exc})") from exc
    return tools, sorted(found, key=lambda f: -found[f])         # the tool's highest scores first


def _advisory(result: dict, rules: dict) -> str:
    """The identifier, written in the result or taken from the rule it points to."""
    rule = result.get("rule") or {}
    index = result.get("ruleIndex", rule.get("index"))
    listed = list(rules)
    pointed = listed[index] if isinstance(index, int) and 0 <= index < len(listed) else None
    return str(result.get("ruleId") or rule.get("id") or pointed or "no identifier")


def _finding(root: Path, result: dict, rules: dict, fallback: str) -> Finding:
    advisory = _advisory(result, rules)
    rule = rules.get(advisory) or {}
    score = (rule.get("properties") or {}).get("security-severity")
    level = result.get("level") or (rule.get("defaultConfiguration") or {}).get("level") or "warning"
    text = " ".join(str(result["message"].get("text") or "").split())
    rated = f"level {level}" + (f", score {score}" if score else "")
    return Finding("SEC-S6", _place(root, result, fallback), f"{advisory} ({rated}): {text[:300]}", FIX, advisory)


def _place(root: Path, result: dict, fallback: str) -> str:
    place = ((result.get("locations") or [{}])[0].get("physicalLocation")) or {}
    uri = (place.get("artifactLocation") or {}).get("uri")
    if not uri:
        return fallback
    line = (place.get("region") or {}).get("startLine") or 1
    path = unquote(re.sub(r"^file://(?:localhost)?", "", str(uri)))
    return f"{path[len(str(root)) + 1:] if path.startswith(f'{root}/') else path}:{line}"
