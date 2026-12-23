#!/usr/bin/env python3
"""Measurements and checks of the performance-engineering skill, run from the project root.

    performance.py objectives               every objective says what, percentile, limit, load, environment (OPS-P2)
    performance.py measure FILE             times the objectives that have `paths` and writes the samples to FILE
    performance.py limits FILE              the samples of FILE against the limits of the objectives (OPS-P6)
    performance.py compare BEFORE AFTER     whether the samples show a difference, or only noise (OPS-P6)

The tailoring file, .ops-skills/performance-engineering.md (`--tailoring` for another path), holds the objectives. A file
of samples is CSV with the columns `name,run,ms`, one line per request: any tool can write it. A run is one series of
requests; `limits` and `compare` judge runs, not requests. Exit status: 0 passed, 1 failed, 2 not run. The output of a
check ends with a findings block a script can read.

Requires Python 3.9 or later and PyYAML. The file is copied into projects alone, so the trace writer is inline and the
plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import csv
import http.client
import json
import math
import os
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run
    yaml = None

TAILORING = ".ops-skills/performance-engineering.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.4.0"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "performance-engineering", "skills/performance-engineering/scripts/performance.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
SEVERITY = {"OPS-P2": "medium", "OPS-P6": "medium"}
RULES = {"objectives": ("OPS-P2",), "measure": (), "limits": ("OPS-P6",), "compare": ("OPS-P6",)}
FILES = {"objectives": 0, "measure": 1, "limits": 1, "compare": 2}
COLUMNS = ["name", "run", "ms"]
RUNS = 5          # fewer runs on each side cannot tell a difference from noise
CHANCE = 0.01     # a difference is shown when noise alone would give it less often than this
MOST_RUNS = 60    # above this the exact comparison takes minutes
SMALL = 0.05      # a slowdown under this share is told, and does not fail
TIMEOUT = 120     # seconds, for one request
HERE = {"localhost", "127.0.0.1", "::1"}


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input or dependency."""


@dataclass(frozen=True)
class Finding:
    rule: str
    name: str   # what `known` matches, such as `limit.<objective>`
    where: str
    text: str
    waived_by: str | None = None


# ---------------------------------------------------------------- tailoring

def well_written(node, path: str, text: str, above: int = 1) -> None:
    """Refuse what YAML would take in silence: a key given twice, and a text cut at its comma."""
    if isinstance(node, yaml.SequenceNode):
        for item in node.value:
            well_written(item, path, text, above)
    elif isinstance(node, yaml.MappingNode):
        seen = set()
        for key, value in node.value:
            where = f"{path}:{key.start_mark.line + 1 + above}"
            if key.value in seen and isinstance(key.value, str):
                raise NotRun(f"{where}: a key is given twice")
            if node.flow_style and not value.value and ":" not in text[key.end_mark.index:value.end_mark.index]:
                raise NotRun(f"{where}: a text with a comma goes in quotes inside {{ }}")
            if isinstance(key.value, str):
                seen.add(key.value)
            well_written(value, path, text, above)


def tailoring(path: str) -> dict:
    """The front matter, and under the empty key the line of each entry."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise NotRun(f"no tailoring file at {path}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise NotRun(f"{path}: cannot be read as UTF-8 text ({type(exc).__name__})") from exc
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", text, re.DOTALL)
    try:
        tree = yaml.compose(match.group(1)) if match else None
        well_written(tree, path, match.group(1) if match else "")
        data = yaml.safe_load(match.group(1)) if match else None
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: a date that does not exist
        mark = getattr(exc, "problem_mark", None)  # never the parser's message, which can quote a value
        place = f"line {mark.line + 1}" if mark else type(exc).__name__
        raise NotRun(f"{path}: the front matter is not valid YAML ({place} of it)") from exc
    if not isinstance(data, dict):
        raise NotRun(f"{path}: no front matter with the project's values")
    lines = {"": f"{path}:1"}
    for key, value in tree.value:
        lines[key.value] = f"{path}:{key.start_mark.line + 2}"
        for i, node in enumerate(value.value if isinstance(value, yaml.SequenceNode) else []):
            lines[f"{key.value}.{i}"] = f"{path}:{node.start_mark.line + 2}"
    return {**data, "": lines}


def said(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value, least: float = 1e-9) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and least <= value < math.inf


def paths(value) -> list[str]:
    return [value] if said(value) else [v for v in value if said(v)] if isinstance(value, list) else []


# ---------------------------------------------------------------- objectives

def objectives(data: dict) -> dict[str, dict]:
    listed = data.get("objectives") or []
    if not isinstance(listed, list) or not all(isinstance(o, dict) and said(o.get("name")) for o in listed):
        raise NotRun("tailoring: `objectives` is a list, and every entry has a name")
    if len({o["name"] for o in listed}) != len(listed):
        raise NotRun("tailoring: two objectives have the same name")
    for entry in listed:
        urls = entry.get("paths")
        if urls and (len(paths(urls)) != (len(urls) if isinstance(urls, list) else 1)
                     or any(not re.fullmatch(r"[!-~]+", url) for url in paths(urls))):
            raise NotRun(f"tailoring: `paths` of {entry['name']} is a list of texts, percent-encoded, with no spaces")
    return {o["name"]: o for o in listed}


def chosen(data: dict, only: list[str]) -> dict[str, dict]:
    named = objectives(data)
    if set(only) - set(named):
        raise NotRun(f"no objective is called {', '.join(sorted(set(only) - set(named)))}")
    return {name: entry for name, entry in named.items() if not only or name in only}


def lacks(entry: dict) -> list[str]:
    gaps = [key for key in ("what", "load", "environment") if not said(entry.get(key))]
    if not number(entry.get("percentile"), 1) or entry["percentile"] > 100:
        gaps.append("percentile")
    gaps += [key for key in ("at_once", "rounds") if paths(entry.get("paths")) and not number(entry.get(key), 1)]
    return gaps if number(entry.get("limit_ms")) else [*gaps, "limit_ms"]


def check_objectives(data: dict, files: list[str], only: list[str]) -> tuple[list[Finding], list[str]]:
    named = chosen(data, only)
    where = data[""].get("objectives", data[""][""])
    findings = [Finding("OPS-P2", f"objective.{name}", data[""].get(f"objectives.{i}", where),
                        f"{name} does not give {', '.join(lacks(entry))}")
                for i, (name, entry) in enumerate(named.items()) if lacks(entry)]
    if not named:
        findings.append(Finding("OPS-P2", "objectives", where, "no objective says how fast anything has to be"))
    notices = [f"{name} has no `paths`: another tool has to write its samples"
               for name, entry in named.items() if not paths(entry.get("paths"))]
    if paths(data.get("proposed")):
        notices.append(f"proposed, and confirmed by nobody: {', '.join(paths(data['proposed']))}")
    return findings, notices


# ---------------------------------------------------------------- measure

def target(data: dict) -> str:
    """The address to measure: on this machine, or on one the project names."""
    url = data.get("base_url")
    parts = urllib.parse.urlsplit(url if said(url) else "")
    if parts.scheme not in ("http", "https") or not parts.hostname or "?" in url or "#" in url:
        raise NotRun("tailoring: `base_url` is an http or https address, with no `?` and no `#`")
    if parts.hostname not in HERE | {host.lower() for host in paths(data.get("hosts"))}:
        raise NotRun(f"{parts.hostname} is not this machine, and `hosts` does not name it: a load can stop a live system")
    return url.rstrip("/")


class Stay(urllib.request.HTTPRedirectHandler):
    """No redirect is followed: it could lead to another machine."""
    def redirect_request(self, *_):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), Stay)


def timed(url: str, least: int, together: threading.Barrier) -> float:
    together.wait(TIMEOUT)
    start = time.perf_counter()
    try:
        with OPENER.open(url, timeout=TIMEOUT) as answer:
            size = 0
            while piece := answer.read1(1 << 16):
                size += len(piece)
                if time.perf_counter() - start > TIMEOUT:
                    raise NotRun(f"{url} takes more than {TIMEOUT} seconds")
            if answer.length:
                raise NotRun(f"{url} breaks off its answer")
    except urllib.error.HTTPError as exc:
        raise NotRun(f"{url} answers {exc.code}") from exc
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise NotRun(f"{url} does not answer ({type(why if isinstance(why := getattr(exc, 'reason', exc), Exception) else exc).__name__})") from exc
    elapsed = (time.perf_counter() - start) * 1000
    if size < least:
        raise NotRun(f"{url} answers {size} bytes, fewer than `at_least_bytes`: is the data there?")
    return elapsed


def one_run(base: str, entry: dict) -> list[float]:
    """One series of requests, after one round that is not counted."""
    at_once, rounds, least = int(entry["at_once"]), int(entry["rounds"]), int(entry.get("at_least_bytes") or 1)
    urls = [base + "/" + path.lstrip("/") for path in paths(entry["paths"])]
    times = []
    pool = ThreadPoolExecutor(at_once)
    try:
        for i in range(rounds + 1):
            together = threading.Barrier(at_once)
            jobs = [pool.submit(timed, urls[(i * at_once + k) % len(urls)], least, together) for k in range(at_once)]
            answers = [job.result() for job in jobs]
            times += answers if i else []
    finally:
        pool.shutdown(wait=False)  # the message comes at once; the process ends with the last request
    return times


def load_of(name: str, entry: dict) -> str:
    """What is sent, so that a wrong key shows."""
    asked = paths(entry["paths"])
    sent = min(len(asked), int(entry["at_once"]) * (int(entry["rounds"]) + 1))
    return (f"{name}: {int(entry['at_once'])} at once, {int(entry['rounds'])} rounds, {sent} of {len(asked)} paths, "
            f"answers of at least {int(entry.get('at_least_bytes') or 1)} bytes")


def measure(data: dict, file: str, runs: int, only: list[str], add: bool) -> list[str]:
    """Write `runs` runs of each objective to the file, and say what was sent and what was not measured."""
    named, base = chosen(data, only), target(data)
    timed_here = {name: entry for name, entry in named.items() if paths(entry.get("paths"))}
    if not timed_here:
        raise NotRun("no objective has `paths` to measure")
    if not all(number(entry.get("at_once"), 1) and number(entry.get("rounds"), 1)
               and number(entry.get("at_least_bytes") or 1, 1) for entry in timed_here.values()):
        raise NotRun("tailoring: with `paths` go `at_once` and `rounds`, numbers from 1 up like `at_least_bytes`")
    before = {}
    if os.path.exists(file):
        if not add:
            raise NotRun(f"{file} is there already: one file for each version, and `--add` for more runs of the same one")
        before = samples(file)
        text = Path(file).read_bytes()
        if text.splitlines()[0] != ",".join(COLUMNS).encode() or not text.endswith(b"\n"):
            raise NotRun(f"{file} was written by another tool: add nothing to it")
    Path(file).parent.mkdir(parents=True, exist_ok=True)
    for turn in range(1, runs + 1):
        for name, entry in timed_here.items():
            times = one_run(base, entry)
            run = max(before.get(name, {0: []})) + turn
            new = not os.path.exists(file)
            with open(file, "a", newline="", encoding="utf-8") as out:
                rows = csv.writer(out, lineterminator="\n")
                rows.writerows(([COLUMNS] if new else []) + [[name, run, f"{ms:.2f}"] for ms in times])
    return [load_of(name, entry) if name in timed_here else f"{name} was not measured: it has no `paths`"
            for name, entry in named.items()]


# ---------------------------------------------------------------- limits and comparison

def samples(file: str) -> dict[str, dict[int, list[float]]]:
    """The times of a file, by objective and run."""
    found = {}
    try:
        with open(file, newline="", encoding="utf-8-sig") as text:
            rows = csv.DictReader(text)
            if not set(COLUMNS) <= set(rows.fieldnames or []):
                raise NotRun(f"{file} is not CSV with the columns {', '.join(COLUMNS)}")
            for row in rows:
                ms = float(row["ms"])
                if not number(ms, 0) or None in row:  # None: more cells than columns, such as 812,5
                    raise ValueError
                found.setdefault(row["name"], {}).setdefault(int(row["run"]), []).append(ms)
    except (OSError, UnicodeDecodeError) as exc:
        raise NotRun(f"{file} cannot be read ({type(exc).__name__})") from exc
    except (ValueError, TypeError, csv.Error) as exc:
        raise NotRun(f"{file}: every line has a whole number in `run` and a time in `ms`") from exc
    return found


def percentile(times: list[float], share: float) -> float:
    return sorted(times)[max(math.ceil(share * len(times) / 100 - 1e-6), 1) - 1]


def of_runs(runs: dict[int, list[float]], share: float) -> list[float]:
    return [percentile(times, share) for times in runs.values()]


def in_words(values: list[float]) -> str:
    middle, low, high = (f"{v:.0f}" if v >= 10_000 else f"{round(v, 1):g}" if v >= 100 else f"{v:.3g}"
                         for v in (statistics.median(values), min(values), max(values)))
    return f"{middle} ms ({low} to {high}, {len(values)} runs)"


def wins_of(before: list[float], after: list[float]) -> float:
    """In how many pairs of runs the second side is the slower one; a tie is half."""
    return sum((b < a) + (b == a) / 2 for b in before for a in after)


def chance(before: list[float], after: list[float]) -> float:
    """How often runs of one and the same version would differ this much, by their order alone (Mann-Whitney, exact without ties)."""
    n, m = len(before), len(after)
    wins = wins_of(before, after)
    ways = [[1] + [0] * (n * m) for _ in range(n + 1)]   # ways[i][u]: orders of i and j runs that give u
    for j in range(1, m + 1):
        for i in range(1, n + 1):
            ways[i] = [ways[i][u] + (ways[i - 1][u - j] if u >= j else 0) for u in range(n * m + 1)]
    extreme = math.floor(min(wins, n * m - wins) + 0.5)
    return min(1.0, 2 * sum(ways[n][:extreme + 1]) / math.comb(n + m, n))


def share_of(name: str, named: dict[str, dict]) -> float:
    if name in named and not number(named[name].get("percentile"), 1):
        raise NotRun(f"{name} has no percentile")
    return min(named[name]["percentile"], 100) if name in named else 50


def check_limits(data: dict, files: list[str], only: list[str]) -> tuple[list[Finding], list[str]]:
    named, found = chosen(data, only), samples(files[0])
    findings, notices, left = [], [f"{name} is in {files[0]} and is no objective" for name in found if name not in objectives(data)], []
    for name, entry in named.items():
        runs = found.get(name, {})
        if len(runs) < RUNS or not number(entry.get("limit_ms")):
            left.append(f"{name} was not judged: it needs a limit and {RUNS} runs, and has {len(runs)} runs")
            continue
        share, limit = share_of(name, named), entry["limit_ms"]
        values, fewest = of_runs(runs, share), min(map(len, runs.values()))
        text = f"{name}, percentile {share:g}: {in_words(values)}, limit {limit:g} ms"
        if statistics.median(values) > limit:
            findings.append(Finding("OPS-P6", f"limit.{name}", files[0], text))
        else:
            notices.append(text + (": some runs are over it" if max(values) > limit else ""))
        if fewest * (100 - share) < 99.999 and share < 100:
            notices.append(f"{name}: a run of {fewest} request(s) is too short for percentile {share:g}, which is its slowest one")
    if not named or left and not findings:
        raise NotRun("; ".join(left) + ". `--only` judges the others alone" if left else "there is no objective")
    return findings, notices + left


def check_compare(data: dict, files: list[str], only: list[str]) -> tuple[list[Finding], list[str]]:
    named, before, after = chosen(data, only), samples(files[0]), samples(files[1])
    findings, notices, judged = [], [], 0
    for name in dict.fromkeys([*named, *([] if only else [*before, *after])]):
        runs = [len(side.get(name, {})) for side in (before, after)]
        if min(runs) < RUNS or max(runs) > MOST_RUNS:
            notices.append(f"{name} was not compared: {runs[0]} runs before and {runs[1]} after, and it takes {RUNS} to {MOST_RUNS} each")
            continue
        judged += 1
        share = share_of(name, named)
        old, new = of_runs(before[name], share), of_runs(after[name], share)
        text = f"{name}, percentile {share:g}: before {in_words(old)}, after {in_words(new)}"
        if chance(old, new) > CHANCE:
            notices.append(f"{text}: no difference shown; a small one could still be there")
        elif wins_of(old, new) < len(old) * len(new) / 2:
            notices.append(f"{text}: faster")
        elif 0 <= statistics.median(new) / (statistics.median(old) or 1e-9) - 1 < SMALL:
            notices.append(f"{text}: slower, by less than {SMALL:.0%}")
        else:
            findings.append(Finding("OPS-P6", f"slower.{name}", files[1], f"{text}: slower"))
    if not judged:
        raise NotRun("; ".join(notices) or "the files hold no samples")
    return findings, notices


CHECKS = {"objectives": check_objectives, "limits": check_limits, "compare": check_compare}


# ---------------------------------------------------------------- report

def clean(text: str) -> str:
    """One line, with no credentials of an address in it."""
    return re.sub(r"://[^/\s@]+@", "://***@", " ".join(str(text).split()))


def apart_known(data: dict, check: str, findings: list[Finding]) -> tuple[list[Finding], int, list[str]]:
    """The findings, with the decision that waives each; how many are not in `known`; what to correct in it."""
    listed = data.get("known") or []
    if not isinstance(listed, list) or not all(
            isinstance(k, dict) and k.get("rule") in SEVERITY and said(k.get("name"))
            and (k.get("decision") is None or said(k["decision"])) for k in listed):
        raise NotRun("tailoring: every entry of `known` has a rule of these checks, a name and, if any, a decision in quotes")
    by_key = {(k["rule"], k["name"]): k for k in listed}
    marked, new, notices = [], 0, []
    for finding in findings:
        entry = by_key.get((finding.rule, finding.name))
        decision = entry.get("decision") if entry else None
        if entry and not decision and finding.rule == "OPS-P6":  # it would hide every later slowdown
            entry = None
            notices.append(f"`known` does not cover {finding.name}: only an accepted decision does")
        new += entry is None
        marked.append(replace(finding, waived_by=decision) if decision else finding)
    present = {(f.rule, f.name) for f in findings}
    stale = [f"`known` lists {rule} {name}, which is no longer found: take it away"
             for rule, name in by_key if check == "objectives" and rule in RULES[check] and (rule, name) not in present]
    return marked, new, notices + stale


def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where} [{clean(f.name)}]: {clean(f.text)}" for f in findings]
    lines += ["", "```yaml", "findings:" if findings else "findings: []"]
    lines += [f"  - {{n: {n}, source: check, severity: {SEVERITY[f.rule]}, rule: {f.rule}, where: {json.dumps(f.where)}, "
              f"waived_by: {json.dumps(f.waived_by)}}}" for n, f in enumerate(findings, 1)]
    verdict = ", ".join(f"{s}: {sum(SEVERITY[f.rule] == s and not f.waived_by for f in findings)}"
                        for s in ("high", "medium", "low"))
    return "\n".join([*lines, f"verdict: {{{verdict}}}", f"not_run: [{check}]" if not_run else "not_run: []", "```"])


def write_trace(started: float, elapsed: float, outcome: str) -> None:
    """Append this run's event in one binary write; a trace that cannot be written is dropped."""
    folder = os.environ.get(TRACE_VARIABLE, "")
    if not folder or not os.path.isabs(folder):
        return
    try:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(started)) + f".{int(started * 1000) % 1000:03d}Z"
        event = {"plugin": PLUGIN, "version": VERSION, "skill": SKILL, "script": SCRIPT, "start": stamp,
                 "duration_ms": int(elapsed * 1000), "outcome": outcome}
        os.makedirs(folder, exist_ok=True)
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0)
        fd = os.open(os.path.join(folder, f"{PLUGIN}.jsonl"), flags, 0o644)
        try:
            os.write(fd, (json.dumps(event, separators=(", ", ": ")) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except Exception:
        pass


def run_command(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("check", choices=RULES)
    parser.add_argument("files", nargs="*", help="files of samples")
    parser.add_argument("--tailoring", default=TAILORING, help=f"tailoring file (default {TAILORING})")
    parser.add_argument("--runs", type=int, default=RUNS, help=f"measure: runs to add (default {RUNS})")
    parser.add_argument("--only", action="append", default=[], help="the name of one objective; repeat it for more")
    parser.add_argument("--add", action="store_true", help="measure: add runs to a file that is there")
    args = parser.parse_args(argv)
    if len(args.files) != FILES[args.check] or args.runs < 1:
        parser.error(f"{args.check} takes {FILES[args.check]} file(s) of samples, and `--runs` a number from 1 up")
    try:
        if yaml is None:
            raise NotRun("PyYAML is not installed (pip install pyyaml)")
        data = tailoring(args.tailoring)
        if args.check == "measure":
            for line in measure(data, args.files[0], args.runs, args.only, args.add):
                print(f"notice: {clean(line)}")
            print(f"measure: {args.runs} run(s) written to {args.files[0]}")
            return PASS
        findings, notices = CHECKS[args.check](data, args.files, args.only)
        findings, new, stale = apart_known(data, args.check, findings)
    except Exception as exc:  # never the text of an unexpected error, which can quote a value
        reason = clean(exc) if isinstance(exc, NotRun) else f"unexpected {type(exc).__name__}"
        print(f"{args.check}: not run: {reason}")
        print(report(args.check, [], reason))
        return NOT_RUN
    kept = f", {len(findings) - new} listed in `known`" if len(findings) > new else ""
    print(f"{args.check}: {'failed' if new else 'passed'}{kept}")
    for line in dict.fromkeys(notices + stale):
        print(f"notice: {clean(line)}")
    print(report(args.check, findings))
    return FAIL if new else PASS


def main(argv: list[str] | None = None) -> int:
    started, clock, outcome = time.time(), time.monotonic(), "failed"
    stopped = False
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")  # a console that lacks a character of the project's texts
    try:
        code = run_command(argv)
        outcome = OUTCOMES[code]
        return code
    except SystemExit as exc:
        outcome = "ok" if exc.code == 0 else "not_run"
        raise
    except KeyboardInterrupt:
        stopped, outcome = True, "not_run"
        print("stopped: the runs already written are kept", flush=True)
        return NOT_RUN
    finally:
        write_trace(started, time.monotonic() - clock, outcome)
        if stopped:
            os._exit(130)  # the requests that hang would keep the process alive


if __name__ == "__main__":
    sys.exit(main())
