#!/usr/bin/env python3
"""Checks of the resilience skill, run from the project root.

    resilience.py dependencies     every client in the code against the declared dependencies (OPS-R1 to OPS-R3)
    resilience.py data             copies, tried restores and times of every kind of data (OPS-R7 to OPS-R10)

The tailoring file, .ops-skills/resilience.md (`--tailoring` for another path), holds the figures. The checks read
them and look for the files they name: they do not judge what those files do. `data` depends on today's date
(`--today` for another). Exit status: 0 passed, 1 failed, 2 not run. The output ends with a findings block a script
can read.

Requires Python 3.9 or later and PyYAML. The file is copied into projects alone, so the trace writer is inline and the
plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass, replace
from datetime import date, datetime
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run
    yaml = None

TAILORING = ".ops-skills/resilience.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.2.1"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "resilience", "skills/resilience/scripts/resilience.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
SEVERITY = {"OPS-R1": "medium", "OPS-R2": "high", "OPS-R3": "high", "OPS-R7": "high", "OPS-R8": "high",
            "OPS-R9": "high", "OPS-R10": "medium"}
RULES = {"dependencies": ("OPS-R1", "OPS-R2", "OPS-R3"), "data": ("OPS-R7", "OPS-R8", "OPS-R9", "OPS-R10")}
MECHANISMS = ("library-policies", "service-mesh", "none")  # the options of the shared taxonomy
SUFFIXES = {"dotnet": ".cs", "java": ".java"}
SKIPPED_DIRS = {"bin", "obj", "target", "build", "node_modules", ".git", ".gradle", "test", "tests"}

# The types that reach something outside the process, by kind.
CLIENTS = {
    "dotnet": {
        "http": r"HttpClient|IHttpClientFactory|HttpMessageInvoker|RestClient|GrpcChannel",
        "database": r"NpgsqlDataSource|NpgsqlConnection|SqlConnection|MySqlConnection|SqliteConnection|DbContext"
                    r"|IDbConnection|MongoClient|IMongoClient|CosmosClient",
        "broker": r"ConnectionFactory|ServiceBusClient|ServiceBusSender|IPublishEndpoint|IBus|IProducer|IConsumer"
                  r"|IAmazonSQS|IAmazonSimpleNotificationService",
        "mail": r"SmtpClient|ISendGridClient",
        "storage": r"BlobServiceClient|BlobContainerClient|BlobClient|IAmazonS3|AmazonS3Client|IMinioClient",
        "cache": r"ConnectionMultiplexer|IConnectionMultiplexer|IDistributedCache",
    },
    "java": {
        "http": r"RestTemplate|RestClient|WebClient|HttpClient|OkHttpClient|@FeignClient|@HttpExchange|ManagedChannel",
        "database": r"JdbcTemplate|NamedParameterJdbcTemplate|JdbcClient|JpaRepository|CrudRepository"
                    r"|ListCrudRepository|PagingAndSortingRepository|EntityManager|MongoTemplate|MongoRepository|DataSource",
        "broker": r"RabbitTemplate|KafkaTemplate|JmsTemplate|StreamBridge|SqsTemplate|@RabbitListener|@KafkaListener"
                  r"|@JmsListener|@SqsListener",
        "mail": r"JavaMailSender|MailSender",
        "storage": r"S3Client|S3Template|BlobServiceClient|BlobContainerClient|MinioClient",
        "cache": r"RedisTemplate|StringRedisTemplate|JedisPool|RedissonClient",
    },
}
KINDS = (*CLIENTS["dotnet"], "other")
NOT_CODE = re.compile(r'"""[\s\S]*?"""|@"(?:""|[^"])*"|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|//[^\n]*|/\*[\s\S]*?\*/')


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input or dependency."""


@dataclass(frozen=True)
class Finding:
    rule: str
    name: str   # what `known` matches: `<entry>.<key>`, or the file of a client no entry covers
    where: str
    text: str
    waived_by: str | None = None


# ---------------------------------------------------------------- tailoring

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
        data = yaml.safe_load(match.group(1)) if match else None
        tree = yaml.compose(match.group(1)) if match else None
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


def entries(data: dict, key: str) -> list[dict]:
    listed = data.get(key)
    if not isinstance(listed, list) or not listed:
        raise NotRun(f"the tailoring declares no `{key}`")
    if not all(isinstance(e, dict) and said(e.get("name")) for e in listed):
        raise NotRun(f"tailoring: every entry of `{key}` has a name")
    if len({e["name"] for e in listed}) != len(listed):
        raise NotRun(f"tailoring: two entries of `{key}` have the same name")
    return [{**e, "": data[""][f"{key}.{i}"]} for i, e in enumerate(listed)]


def said(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value > 0


def table(entry: dict, key: str) -> dict:
    return entry[key] if isinstance(entry.get(key), dict) else {}


def as_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def paths(value) -> list[str]:
    return [value] if said(value) else [v for v in value if said(v)] if isinstance(value, list) else []


def absent(value) -> str:
    """What is wrong with a file, or list of files, that must exist: empty when nothing is."""
    named = paths(value)
    missing = [p for p in named if not os.path.exists(p)]
    return "is not given" if not named else f"names {missing[0]}, which does not exist" if missing else ""


# ---------------------------------------------------------------- dependencies

def clients(service: dict) -> list[tuple[str, str, str]]:
    """(kind, file, file:line) of the first client of each kind in each source file of a service."""
    found = []
    for folder in [service["path"], *paths(service.get("also"))]:
        root = Path(folder)
        if not root.is_dir():
            raise NotRun(f"service {service['name']}: no folder {folder}")
        for file in sorted(root.rglob(f"*{SUFFIXES[service['stack']]}")):
            parts = [p.lower() for p in file.relative_to(root).parts[:-1]]
            if any(p in SKIPPED_DIRS or p.endswith((".tests", ".test")) for p in parts):
                continue
            text = NOT_CODE.sub(lambda m: re.sub(r"[^\n]", " ", m.group()),
                                file.read_text(encoding="utf-8-sig", errors="replace"))
            for kind, types in CLIENTS[service["stack"]].items():
                match = re.search(rf"(?<![\w@])(?:{types})(?!\w)", text)
                if match:
                    found.append((kind, file.as_posix(), f"{file.as_posix()}:{text.count(chr(10), 0, match.start()) + 1}"))
    return found


def covers(entry: dict, kind: str, file: str) -> bool:
    named = paths(entry.get("code")) + paths(table(entry, "time_limit").get("set_in"))
    places = [os.path.normpath(p).replace(os.sep, "/") for p in named]
    return entry.get("kind") == kind and any(p == "." or file == p or file.startswith(p + "/") for p in places)


def dependency_gaps(entry: dict) -> list[tuple[str, str, str]]:
    """(rule, key, what is wrong) for one dependency with no `open`."""
    gaps = []
    limit, retry = table(entry, "time_limit"), entry.get("retry")
    if not number(limit.get("seconds")):
        gaps.append(("OPS-R2", "time_limit", "no time limit in seconds for one attempt"))
    elif absent(limit.get("set_in")):
        gaps.append(("OPS-R2", "time_limit", f"`set_in`, the file that sets the time limit, {absent(limit.get('set_in'))}"))
    if retry != "none":
        retry = retry if isinstance(retry, dict) else {}
        attempts = retry.get("attempts")
        if not (number(attempts) and attempts == int(attempts) and attempts >= 2):
            gaps.append(("OPS-R3", "retry", "neither `none` nor a limited number of attempts, first one included"))
        lacking = [k for k in ("relies_on", "pause", "then") if not said(retry.get(k))]
        if number(attempts) and lacking:
            gaps.append(("OPS-R3", "retry", f"repeated without saying {', '.join(lacking)}"))
    if not said(entry.get("when_down")):
        gaps.append(("OPS-R1", "when_down", "does not say what users get when it does not answer"))
    if absent(entry.get("tested_by")):
        gaps.append(("OPS-R1", "tested_by", f"the test that makes it slow or failing {absent(entry.get('tested_by'))}"))
    return gaps


def check_dependencies(data: dict, _today: date) -> tuple[list[Finding], list[str]]:
    services, declared = entries(data, "services"), entries(data, "dependencies")
    for entry in declared:
        if entry.get("kind") not in KINDS:
            raise NotRun(f"dependency {entry['name']}: `kind` is one of {', '.join(KINDS)}")
    findings, notices = [], []
    if data.get("mechanism") not in MECHANISMS:
        where = data[""].get("mechanism", data[""][""])
        findings.append(Finding("OPS-R1", "mechanism", where, f"`mechanism` is not one of {', '.join(MECHANISMS)}"))
    for service in services:
        if service.get("stack") not in SUFFIXES:
            notices.append(f"service {service['name']}: its code is not read, only C# and Java are")
            continue
        if not said(service.get("path")):
            raise NotRun(f"service {service['name']}: no `path`")
        found = clients(service)
        if not found:
            raise NotRun(f"service {service['name']}: no client recognised in {service['path']}; correct the path, "
                         "or set `stack: other` and list its dependencies by hand")
        for kind, file, where in found:
            if not any(covers(e, kind, file) for e in declared):
                findings.append(Finding("OPS-R1", file, where, f"a client of kind {kind} that no dependency covers"))
    for entry in declared:
        name, where = entry["name"], entry[""]
        if absent(entry.get("code")):
            findings.append(Finding("OPS-R1", f"{name}.code", where, f"{name}: `code` {absent(entry.get('code'))}"))
        if entry["kind"] == "http" and any(os.path.isdir(p) for p in paths(entry.get("code"))):
            notices.append(f"{name}: `code` names a folder, so a new HTTP client in it is not noticed")
        if said(entry.get("open")):
            notices.append(f"{name} is open: {entry['open']}")
            continue
        findings += [Finding(rule, f"{name}.{key}", where, f"{name}: {text}") for rule, key, text in dependency_gaps(entry)]
    return findings, notices


# ---------------------------------------------------------------- data

def restores_of(data: dict, names: set, today: date) -> dict[str, tuple[dict, date]]:
    """The last restore of each kind of data."""
    listed = data.get("restores") or []
    if not isinstance(listed, list) or not all(isinstance(r, dict) for r in listed):
        raise NotRun("tailoring: `restores` is a list of entries")
    last = {}
    for n, entry in enumerate(listed):
        on, of = as_date(entry.get("done_on")), paths(entry.get("of"))
        if not on or on > today or not of or set(of) - names or not all(
                number(entry.get(k)) for k in ("minutes", "lost_minutes")) or not said(entry.get("evidence")):
            raise NotRun(f"{data['']['restores.%d' % n]}: a restore has `done_on`, a date not in the future, `of`, names of "
                         "`data`, `minutes`, `lost_minutes` and `evidence`")
        for name in of:
            if name not in last or on > last[name][1]:
                last[name] = (entry, on)
    return last


def copy_gaps(entry: dict) -> list[tuple[str, str, str]]:
    copy, gaps = table(entry, "copy"), []
    if said(copy.get("none")):
        return []
    if not copy:
        return [("OPS-R7", "copy", "no copy, and no reason for having `none`")]
    lose = entry.get("lose_at_most_minutes")
    if not number(lose):
        gaps.append(("OPS-R7", "lose_at_most_minutes", "nobody said how much may be lost"))
    if not number(copy.get("every_minutes")):
        gaps.append(("OPS-R7", "copy.every_minutes", "no interval between copies"))
    elif number(lose) and copy["every_minutes"] > lose:
        gaps.append(("OPS-R7", "copy.every_minutes",
                     f"a copy every {copy['every_minutes']:g} minutes, and at most {lose:g} may be lost"))
    if not said(copy.get("away")):
        gaps.append(("OPS-R7", "copy.away", "no copy away from the machine and the account that hold the original"))
    if absent(copy.get("by")):
        gaps.append(("OPS-R7", "copy.by", f"what makes the copy {absent(copy.get('by'))}"))
    if not said(copy.get("alert")):
        gaps.append(("OPS-R8", "copy.alert", "nobody is said to hear when the copy fails or does not start"))
    return gaps


def keep_gaps(entry: dict, today: date) -> list[tuple[str, str, str]]:
    keep, copy = entry.get("keep_days"), table(entry, "copy")
    if keep == "forever":
        return [] if said(entry.get("why")) else [("OPS-R10", "keep_days", "kept forever without a `why`")]
    if not number(keep):
        return [("OPS-R10", "keep_days", "no time after which it is deleted")]
    gaps, due = [], as_date(entry.get("due_from"))
    if absent(entry.get("enforced_by")) and not (entry.get("enforced_by") is None and due and due > today):
        gaps.append(("OPS-R10", "enforced_by", f"what deletes it {absent(entry.get('enforced_by'))}"))
    if copy and not said(copy.get("none")):
        kept = copy.get("kept_days")
        if not number(kept):
            gaps.append(("OPS-R10", "copy.kept_days", "nobody said how long the copies are kept"))
        elif kept > keep and not said(copy.get("outlives")):
            gaps.append(("OPS-R10", "copy.kept_days",
                         f"deleted after {keep:g} days, it stays in copies kept {kept:g}: shorten them, or say why in `outlives`"))
    return gaps


def restore_gaps(entry: dict, last: dict, every: float, today: date) -> list[tuple[str, str, str]]:
    if not table(entry, "copy") or said(table(entry, "copy").get("none")):
        return []
    back, lose, gaps = entry.get("back_within_minutes"), entry.get("lose_at_most_minutes"), []
    if not number(back):
        gaps.append(("OPS-R9", "back_within_minutes", "nobody said how soon it must be back"))
    if entry["name"] not in last:
        return [*gaps, ("OPS-R9", "restore", "no copy of it was ever restored")]
    restore, on = last[entry["name"]]
    if (today - on).days > every:
        gaps.append(("OPS-R9", "restore", f"last restored on {on}, more than {every:g} days ago"))
    if number(back) and restore["minutes"] > back:
        gaps.append(("OPS-R9", "restore", f"the restore of {on} took {restore['minutes']:g} minutes, at most {back:g} allowed"))
    if number(lose) and restore["lost_minutes"] > lose:
        gaps.append(("OPS-R9", "restore", f"the restore of {on} lost {restore['lost_minutes']:g} minutes, at most {lose:g} allowed"))
    return gaps


def check_data(data: dict, today: date) -> tuple[list[Finding], list[str]]:
    kinds, every = entries(data, "data"), data.get("restore_every_days")
    if not number(every):
        raise NotRun("the tailoring has no `restore_every_days`")
    last = restores_of(data, {e["name"] for e in kinds}, today)
    findings, notices = [], []
    for entry in kinds:
        if said(entry.get("open")):
            notices.append(f"{entry['name']} is open: {entry['open']}")
            continue
        gaps = copy_gaps(entry) + restore_gaps(entry, last, every, today) + keep_gaps(entry, today)
        findings += [Finding(rule, f"{entry['name']}.{key}", entry[""], f"{entry['name']}: {text}") for rule, key, text in gaps]
    return findings, notices


CHECKS = {"dependencies": check_dependencies, "data": check_data}


# ---------------------------------------------------------------- report

def apart_known(data: dict, check: str, findings: list[Finding]) -> tuple[list[Finding], int, list[str]]:
    """The findings, with the decision that waives each; how many are not in `known`; the entries to take away."""
    listed = data.get("known") or []
    if not isinstance(listed, list) or not all(
            isinstance(k, dict) and said(k.get("rule")) and said(k.get("name")) for k in listed):
        raise NotRun("tailoring: every entry of `known` has rule and name")
    by_key = {(k["rule"], k["name"]): k for k in listed}
    marked = [replace(f, waived_by=str(by_key[f.rule, f.name]["decision"]))
              if by_key.get((f.rule, f.name), {}).get("decision") else f for f in findings]
    present = {(f.rule, f.name) for f in findings}
    return marked, sum((f.rule, f.name) not in by_key for f in findings), [
        f"`known` lists {rule} {name}, which is no longer found: take it away"
        for rule, name in by_key if rule in RULES[check] and (rule, name) not in present]


def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where} [{f.name}]: {f.text}" for f in findings]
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
    parser.add_argument("check", choices=CHECKS)
    parser.add_argument("--tailoring", default=TAILORING, help=f"tailoring file (default {TAILORING})")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today(), help="date to count from (YYYY-MM-DD)")
    args = parser.parse_args(argv)
    try:
        if yaml is None:
            raise NotRun("PyYAML is not installed (pip install pyyaml)")
        data = tailoring(args.tailoring)
        findings, notices = CHECKS[args.check](data, args.today)
        findings, new, stale = apart_known(data, args.check, findings)
    except (NotRun, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, NotRun) else "a value refers to itself"
        print(f"{args.check}: not run: {reason}")
        print(report(args.check, [], reason))
        return NOT_RUN
    kept = f", {len(findings) - new} listed in `known`" if len(findings) > new else ""
    print(f"{args.check}: {'failed' if new else 'passed'}{kept}")
    for line in dict.fromkeys(notices + stale):
        print(f"notice: {line}")
    print(report(args.check, findings))
    return FAIL if new else PASS


def main(argv: list[str] | None = None) -> int:
    started, clock, outcome = time.time(), time.monotonic(), "failed"
    try:
        code = run_command(argv)
        outcome = OUTCOMES[code]
        return code
    except SystemExit as exc:
        outcome = "ok" if exc.code == 0 else "not_run"
        raise
    finally:
        write_trace(started, time.monotonic() - clock, outcome)


if __name__ == "__main__":
    sys.exit(main())
