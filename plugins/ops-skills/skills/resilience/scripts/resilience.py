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
import os
import re
import sys
import time
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run
    yaml = None

TAILORING = ".ops-skills/resilience.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.4.0"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "resilience", "skills/resilience/scripts/resilience.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
SEVERITY = {"OPS-R1": "medium", "OPS-R2": "high", "OPS-R3": "high", "OPS-R7": "high", "OPS-R8": "high",
            "OPS-R9": "high", "OPS-R10": "medium"}
RULES = {"dependencies": ("OPS-R1", "OPS-R2", "OPS-R3"), "data": ("OPS-R7", "OPS-R8", "OPS-R9", "OPS-R10")}
MECHANISMS = ("library-policies", "service-mesh", "none")  # the options of the shared taxonomy
SUFFIXES = {"dotnet": ".cs", "java": ".java"}
TEST_ENDINGS = (".test", ".tests")
RESTORE_DAYS = 90    # used, with a notice, when the project gives no figure
LONGEST_OPEN = 180   # days an entry may stay open
# Findings that come with the passing of time: `known` covers them only with an accepted decision.
TIMED = (".restore.missing", ".restore.old", ".decide_by.passed")

# The types that reach something outside the process, by kind.
CLIENTS = {
    "dotnet": {
        "http": r"HttpClient|IHttpClientFactory|HttpMessageInvoker|I?RestClient|GrpcChannel|HttpWebRequest|RestService|AddRefitClient",
        "database": r"NpgsqlDataSource|NpgsqlConnection|SqlConnection|MySqlConnection|SqliteConnection|OracleConnection"
                    r"|(?!(?:Add|Use)[A-Z])\w*DbContext|IDbContextFactory|IDbConnection|I?MongoClient|CosmosClient",
        "broker": r"I?ConnectionFactory|ServiceBusClient|ServiceBusSender|ServiceBusProcessor|ServiceBusReceiver"
                  r"|IPublishEndpoint|IBus|IProducer|IConsumer|ProducerBuilder|ConsumerBuilder|IAmazonSQS"
                  r"|IAmazonSimpleNotificationService",
        "mail": r"I?SmtpClient|ISendGridClient|SendGridClient",
        "storage": r"BlobServiceClient|BlobContainerClient|BlobClient|IAmazonS3|AmazonS3Client|IMinioClient",
        "cache": r"I?ConnectionMultiplexer|IDistributedCache",
    },
    "java": {
        "http": r"RestTemplate|RestClient|WebClient|HttpClient|OkHttpClient|HttpURLConnection|ManagedChannel"
                r"|@(?:\w+\.)*(?:FeignClient|HttpExchange)",
        "database": r"JdbcTemplate|NamedParameterJdbcTemplate|JdbcClient|JpaRepository|CrudRepository|ListCrudRepository"
                    r"|PagingAndSortingRepository|ReactiveCrudRepository|R2dbcRepository|R2dbcEntityTemplate|EntityManager"
                    r"|EntityManagerFactory|ReactiveMongoTemplate|MongoTemplate|MongoRepository|DataSource",
        "broker": r"RabbitTemplate|AmqpTemplate|KafkaTemplate|KafkaConsumer|KafkaProducer|JmsTemplate|StreamBridge"
                  r"|SqsTemplate|@(?:\w+\.)*(?:RabbitListener|KafkaListener|JmsListener|SqsListener)",
        "mail": r"JavaMailSender|MailSender",
        "storage": r"S3Client|S3Template|BlobServiceClient|BlobContainerClient|MinioClient",
        "cache": r"RedisTemplate|StringRedisTemplate|ReactiveRedisTemplate|JedisPool|RedissonClient",
    },
}
KINDS = (*CLIENTS["dotnet"], "other")
STRING = r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\'|//[^\n]*|/\*[\s\S]*?\*/'
NOT_CODE = {
    "dotnet": re.compile(r'(?P<raw>"{3,})[\s\S]*?(?P=raw)|(?:@\$?|\$@)"(?:""|[^"])*"|' + STRING
                         + r"|^[ \t]*#(?:region|endregion)[^\n]*|^[ \t]*(?:global\s+)?using\s+(?:\w+\s*=|(?:static\s+)?[\w.<>]+\s*;)", re.MULTILINE),
    "java": re.compile(r'"""(?:\\[\s\S]|[^\\])*?"""|' + STRING + r"|^[ \t]*import\s[^;]+;", re.MULTILINE),
}

class NotRun(Exception):
    """The check cannot reach an outcome: a missing input or dependency."""


@dataclass(frozen=True)
class Finding:
    rule: str
    name: str   # what `known` matches: `<entry>.<what>`, or `<file>:<kind>` for a client no entry covers
    where: str
    text: str
    waived_by: str | None = None


# ---------------------------------------------------------------- tailoring

def well_written(node, path: str, text: str) -> None:
    """Refuse what YAML would take in silence: a key given twice, and a text cut at its comma."""
    if isinstance(node, yaml.SequenceNode):
        for item in node.value:
            well_written(item, path, text)
    elif isinstance(node, yaml.MappingNode):
        seen = set()
        for key, value in node.value:
            where = f"{path}:{key.start_mark.line + 2}"
            if key.value in seen and isinstance(key.value, str):
                raise NotRun(f"{where}: a key is given twice")
            if node.flow_style and not value.value and ":" not in text[key.end_mark.index:value.end_mark.index]:
                raise NotRun(f"{where}: a text with a comma goes in quotes inside {{ }}")
            if isinstance(key.value, str):
                seen.add(key.value)
            well_written(value, path, text)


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


def entries(data: dict, key: str) -> list[dict]:
    listed = data.get(key)
    if not isinstance(listed, list) or not listed:
        raise NotRun(f"the tailoring declares no `{key}`")
    if not all(isinstance(e, dict) and said(e.get("name")) for e in listed):
        raise NotRun(f"tailoring: every entry of `{key}` has a name")
    if len({e["name"] for e in listed}) != len(listed):
        raise NotRun(f"tailoring: two entries of `{key}` have the same name")
    return [{**e, "": data[""].get(f"{key}.{i}", data[""][""])} for i, e in enumerate(listed)]


def said(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def number(value, least: float = 1e-9) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and least <= value < 1e9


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


def outside(value) -> str:
    """What a `{outside: ...}` names: something real that the repository does not hold."""
    return value["outside"] if isinstance(value, dict) and said(value.get("outside")) else ""


def absent(value) -> str:
    """What is wrong with a file, or list of files, that must exist: empty when nothing is."""
    named = paths(value)
    missing = [p for p in named if not os.path.exists(p)]
    return "" if outside(value) else "is not given" if not named else \
        f"names {missing[0]}, which does not exist" if missing else ""


def open_state(entry: dict, rule: str, today: date) -> tuple[list[Finding], list[str]]:
    """An entry left open says until when."""
    name, by = entry["name"], as_date(entry.get("decide_by"))
    if not by or by > today + timedelta(days=LONGEST_OPEN):
        what, text = "decide_by", f"open without `decide_by`, a date within {LONGEST_OPEN} days"
    elif by < today:
        what, text = "decide_by.passed", f"still open, and was to be decided by {by}"
    else:
        return [], [f"{name} is open until {by}: {entry['open']}"]
    return [Finding(rule, f"{name}.{what}", entry[""], f"{name}: {text}")], [f"{name} is open: {entry['open']}"]


def declared_only(entry: dict, places: dict) -> list[str]:
    """Notices for what an entry says and nothing here can verify."""
    notices = [f"{entry['name']}: `{key}` is outside the repository: {outside(value)}" for key, value in places.items()
               if outside(value)]
    if paths(entry.get("proposed")):
        notices.append(f"{entry['name']}: proposed, for the owner to confirm: {', '.join(paths(entry['proposed']))}")
    return notices


# ---------------------------------------------------------------- dependencies

def is_production(parts: tuple, stack: str) -> bool:
    """Whether a folder, relative to the service, holds code that runs in production."""
    if stack == "java":
        built = {"build", "target", "node_modules", ".gradle"}
        for i, part in enumerate(parts):
            if part == "src" and parts[i + 2:i + 3] == ("java",):
                return parts[i + 1] == "main" and not built & set(parts[:i])
        return not (built | {"test", "tests"}) & set(parts) and not any(p.lower().endswith(TEST_ENDINGS) for p in parts)
    return not any(p.lower() in ("bin", "obj", "test", "tests", "node_modules") or p.lower().endswith(TEST_ENDINGS)
                   or re.search(r"(?:^|\.)\w*Tests?(?:\.|$)", p) for p in parts)


def doubtful(root: Path, parts: tuple) -> str:
    """The folder left out only because its name ends like a test's, with no project file to confirm it."""
    for i, part in enumerate(parts):
        folder = root.joinpath(*parts[:i + 1])
        if re.fullmatch(r"\w+Tests?", part) and is_production(parts[:i] + parts[i + 1:], "dotnet") \
                and not any(folder.glob("*.csproj")):
            return folder.as_posix()
    return ""


def clients_in(file: Path, stack: str) -> list[tuple[str, int]]:
    """The first client of each kind in a source file, with its line."""
    text = NOT_CODE[stack].sub(lambda m: re.sub(r"[^\n]", " ", m.group()),
                               file.read_text(encoding="utf-8-sig", errors="replace"))
    matches = {kind: re.search(rf"(?<![\w@])(?:{types})(?!\w)", text) for kind, types in CLIENTS[stack].items()}
    return [(kind, text.count("\n", 0, match.start()) + 1) for kind, match in matches.items() if match]


def clients(service: dict) -> tuple[list[tuple[str, str, str]], list[str]]:
    """(kind, file, file:line) of the first client of each kind in each source file of a service, and notices."""
    found, notices, stack = [], [], service["stack"]
    listed = {Path(os.path.normpath(p)).as_posix() for p in paths(service.get("also"))}
    for folder in [service["path"], *paths(service.get("also"))]:
        root = Path(os.path.normpath(folder))
        if not root.is_dir():
            raise NotRun(f"service {service['name']}: no folder {folder}")
        for file in sorted(root.rglob(f"*{SUFFIXES[stack]}")):
            parts = file.relative_to(root).parts[:-1]
            if not file.is_file():
                continue
            if is_production(parts, stack):
                found += [(kind, file.as_posix(), f"{file.as_posix()}:{line}") for kind, line in clients_in(file, stack)]
            elif stack == "dotnet" and (folder := doubtful(root, parts)) and folder not in listed \
                    and clients_in(file, stack):
                notices.append(f"service {service['name']}: {folder} taken for test code by its name, and it holds a "
                               "client: if it runs in production, list it in `also`")
    return found, notices


def covers(entry: dict, kind: str, file: str) -> bool:
    places = [os.path.normpath(p).replace(os.sep, "/") for p in paths(entry.get("code"))]
    return entry.get("kind") == kind and any(p == "." or file == p or file.startswith(p + "/") for p in places)


def dependency_gaps(entry: dict) -> list[tuple[str, str, str]]:
    """(rule, what, text) for one dependency that is not open."""
    gaps = []
    limit, retry = table(entry, "time_limit"), entry.get("retry")
    if said(limit.get("none")):
        pass
    elif not number(limit.get("seconds")):
        gaps.append(("OPS-R2", "time_limit.seconds", "no time limit in seconds for one attempt"))
    elif absent(limit.get("set_in")):
        gaps.append(("OPS-R2", "time_limit.set_in", f"`set_in`, the file that sets the time limit, {absent(limit.get('set_in'))}"))
    if retry != "none":
        retry = retry if isinstance(retry, dict) else {}
        attempts = retry.get("attempts")
        if not (number(attempts, 2) and attempts == int(attempts)):
            gaps.append(("OPS-R3", "retry.attempts", "`retry` is neither `none` nor a number of attempts from 2 up, first one included"))
        gaps += [("OPS-R3", f"retry.{key}", f"repeated, and `{key}` does not say {what}") for key, what in
                 (("relies_on", "what makes a repeat harmless"), ("pause", "how long it waits in between"),
                  ("then", "what happens after the last attempt"))
                 if retry and not said(retry.get(key)) and not (key == "pause" and number(retry.get(key)))]
    if not said(entry.get("when_down")):
        gaps.append(("OPS-R1", "when_down", "does not say what users get when it does not answer"))
    if absent(entry.get("tested_by")):
        gaps.append(("OPS-R1", "tested_by", f"the test that makes it slow or failing {absent(entry.get('tested_by'))}"))
    return gaps


def uncovered(services: list[dict], declared: list[dict]) -> tuple[list[Finding], list[str], list[str]]:
    """Clients no entry covers, notices, and the services where no client was recognised."""
    findings, notices, blind = {}, [], []
    for service in services:
        name, stack = service["name"], service.get("stack")
        if stack == "other":
            notices.append(f"service {name}: its code is not read, only C# and Java are")
            continue
        if not isinstance(stack, str) or stack not in SUFFIXES:
            raise NotRun(f"service {name}: `stack` is dotnet, java or other")
        if not said(service.get("path")):
            raise NotRun(f"service {name}: no `path`")
        found, left_out = clients(service)
        notices += left_out
        if not found:
            blind.append(f"service {name}: no client recognised in {service['path']}; correct the path, or set "
                         "`stack: other` and list its dependencies by hand")
        for kind, file, where in found:
            if not any(covers(e, kind, file) for e in declared):
                findings[file, kind] = Finding("OPS-R1", f"{file}:{kind}", where, f"a client of kind {kind} that no dependency covers")
    return list(findings.values()), notices, blind


def check_dependencies(data: dict, today: date) -> tuple[list[Finding], list[str], list[str]]:
    """Findings, notices, and the services that could not be read."""
    services, declared = entries(data, "services"), entries(data, "dependencies")
    for entry in declared:
        if entry.get("kind") not in KINDS:
            raise NotRun(f"dependency {entry['name']}: `kind` is one of {', '.join(KINDS)}")
    findings, notices, blind = uncovered(services, declared)
    if data.get("mechanism") is None:
        notices.append(f"`mechanism` is not given: one of {', '.join(MECHANISMS)}")
    elif data["mechanism"] not in MECHANISMS:
        raise NotRun(f"tailoring: `mechanism` is one of {', '.join(MECHANISMS)}")
    for entry in declared:
        name, where, limit = entry["name"], entry[""], table(entry, "time_limit")
        if absent(entry.get("code")):
            findings.append(Finding("OPS-R1", f"{name}.code", where, f"{name}: `code` {absent(entry.get('code'))}"))
        if entry["kind"] == "http" and any(os.path.isdir(p) for p in paths(entry.get("code"))):
            notices.append(f"{name}: `code` names a folder, so a new HTTP client in it is not noticed")
        notices += declared_only(entry, {"code": entry.get("code"), "time_limit.set_in": limit.get("set_in"),
                                         "tested_by": entry.get("tested_by")})
        if said(limit.get("none")):
            notices.append(f"{name}: no time limit: {limit['none']}")
        if said(entry.get("open")):
            late, said_open = open_state(entry, "OPS-R1", today)
            findings, notices = findings + late, notices + said_open
            continue
        findings += [Finding(rule, f"{name}.{what}", where, f"{name}: {text}") for rule, what, text in dependency_gaps(entry)]
    return findings, notices, blind


# ---------------------------------------------------------------- data

def restores_of(data: dict, names: set, today: date) -> tuple[dict, list[str]]:
    """The last restore of each kind of data, and why an entry of `restores` does not count."""
    listed, last, notices = data.get("restores") or [], {}, []
    if not isinstance(listed, list):
        raise NotRun("tailoring: `restores` is a list of entries")
    for n, entry in enumerate(listed):
        entry = entry if isinstance(entry, dict) else {}
        on, of = as_date(entry.get("done_on")), paths(entry.get("of"))
        evidence = entry.get("evidence")
        wrong = ("`done_on` is not a date, or is in the future" if not on or on > today + timedelta(days=1) else
                 "`of` names nothing" if not of else
                 f"`of` names {(set(of) - names).pop()}, which is not in `data`" if set(of) - names else
                 "`minutes` is not a number above zero" if not number(entry.get("minutes")) else
                 "`lost_minutes` is not a number" if not number(entry.get("lost_minutes"), 0) else
                 "" if said(evidence) and "://" in evidence else
                 f"`evidence` {absent(evidence)}" if absent(evidence) else "")
        if wrong:
            notices.append(f"{data[''].get(f'restores.{n}', data[''][''])}: this restore is not counted: {wrong}")
            continue
        last.update({name: (entry, on) for name in of if name not in last or on >= last[name][1]})
    return last, notices


def copy_gaps(entry: dict) -> list[tuple[str, str, str, bool]]:
    """(rule, what, text, whether a value is only missing)."""
    copy, lose, gaps = table(entry, "copy"), entry.get("lose_at_most_minutes"), []
    if not copy:
        return [("OPS-R7", "copy", "no copy, and no reason for having `none`", True)]
    if not number(lose, 0):
        gaps.append(("OPS-R7", "lose_at_most_minutes", "nobody said how much may be lost", True))
    if not number(copy.get("every_minutes"), 0):
        gaps.append(("OPS-R7", "copy.every_minutes", "no interval between copies: 0 when every change is copied", True))
    elif number(lose, 0) and copy["every_minutes"] > lose:
        gaps.append(("OPS-R7", "copy.too_rare",
                     f"a copy every {copy['every_minutes']:g} minutes, and at most {lose:g} may be lost", False))
    if not said(copy.get("away")):
        gaps.append(("OPS-R7", "copy.away", "no copy away from the machine and the account that hold the original", True))
    if absent(copy.get("by")):
        gaps.append(("OPS-R7", "copy.by", f"what makes the copy {absent(copy.get('by'))}", not paths(copy.get("by"))))
    if not said(copy.get("alert")):
        gaps.append(("OPS-R8", "copy.alert", "nobody is said to hear when the copy fails or does not start", True))
    return gaps


def keep_gaps(entry: dict, kept, today: date) -> list[tuple[str, str, str, bool]]:
    """`kept` is how long the copies that hold it are kept; None when it has no copy."""
    keep, copy, gaps = entry.get("keep_days"), table(entry, "copy"), []
    if keep == "forever":
        return [] if said(entry.get("why")) else [("OPS-R10", "why", "kept forever without a `why`", True)]
    if not number(keep):
        return [("OPS-R10", "keep_days", "no time after which it is deleted", True)]
    due, since = as_date(entry.get("due_from")), as_date(entry.get("deletes_since"))
    if due and due > today + timedelta(days=min(keep, 36500)):
        gaps.append(("OPS-R10", "due_from", f"`due_from` is further away than the {keep:g} days it is kept", False))
    elif not (due and due > today):
        if absent(entry.get("enforced_by")):
            gaps.append(("OPS-R10", "enforced_by", f"what deletes it {absent(entry.get('enforced_by'))}",
                         not paths(entry.get("enforced_by"))))
        elif not since or since > today:
            gaps.append(("OPS-R10", "deletes_since", "the deletion exists and is not switched on", False))
    if kept is not None and not number(kept):
        gaps.append(("OPS-R10", "copy.kept_days", "no number of days for how long the copies are kept", True))
    elif kept is not None and kept > keep and not said(copy.get("outlives")):
        gaps.append(("OPS-R10", "copy.kept_longer", f"deleted after {keep:g} days, it stays in copies kept {kept:g}: "
                     "shorten them, or say why in `copy.outlives`", False))
    return gaps


def restore_gaps(entry: dict, last: dict, every: float, today: date) -> list[tuple[str, str, str, bool]]:
    back, lose, gaps = entry.get("back_within_minutes"), entry.get("lose_at_most_minutes"), []
    if not number(back):
        gaps.append(("OPS-R9", "back_within_minutes", "nobody said how soon it must be back", True))
    if entry["name"] not in last:
        return [*gaps, ("OPS-R9", "restore.missing", "no copy of it was ever restored", False)]
    restore, on = last[entry["name"]]
    if (today - on).days > every:
        gaps.append(("OPS-R9", "restore.old", f"last restored on {on}, more than {every:g} days ago", False))
    if number(back) and restore["minutes"] > back:
        gaps.append(("OPS-R9", "restore.slow", f"the restore of {on} took {restore['minutes']:g} minutes, at most {back:g} allowed", False))
    if number(lose, 0) and restore["lost_minutes"] > lose:
        gaps.append(("OPS-R9", "restore.lost", f"the restore of {on} lost {restore['lost_minutes']:g} minutes, at most {lose:g} allowed", False))
    return gaps


def exemptions(entry: dict) -> list[str]:
    copy, name = table(entry, "copy"), entry["name"]
    return [f"{name}: {what}: {why}" for what, why in (
        ("no copy", copy.get("none")), ("stays in the copies after its time", copy.get("outlives")),
        ("kept forever", entry.get("why") if entry.get("keep_days") == "forever" else None),
        ("nothing deletes it yet, first due", str(entry["due_from"]) if entry.get("due_from") else None)) if said(why)]


def data_gaps(entry: dict, by_name: dict, last: dict, every: float, today: date) -> list[tuple[str, str, str, bool]]:
    copy = table(entry, "copy")
    if said(copy.get("none")):
        return keep_gaps(entry, None, today)
    if "with" in copy:
        holder = table(by_name.get(copy["with"], {}), "copy") if said(copy["with"]) else {}
        if not holder or "with" in holder or "none" in holder:
            raise NotRun(f"{entry['name']}: `copy.with` names an entry of `data` that has a copy of its own")
        return keep_gaps(entry, holder.get("kept_days", ""), today)
    restores = restore_gaps(entry, last, every, today) if copy else []
    return copy_gaps(entry) + restores + keep_gaps(entry, copy.get("kept_days", "") if copy else None, today)


def check_data(data: dict, today: date) -> tuple[list[Finding], list[str], list[str]]:
    kinds, every, notices = entries(data, "data"), data.get("restore_every_days"), []
    if every is None:
        every, notices = RESTORE_DAYS, [f"`restore_every_days` is not given: {RESTORE_DAYS} was used"]
    if not number(every):
        raise NotRun("tailoring: `restore_every_days` is a number of days")
    by_name = {e["name"]: e for e in kinds}
    last, uncounted = restores_of(data, set(by_name), today)
    findings, notices = [], notices + uncounted
    copied = [e for e in kinds if table(e, "copy") and not {"none", "with"} & set(e["copy"])]
    steps = data.get("restore_steps")
    if copied and absent(steps):
        findings.append(Finding("OPS-R9", "restore_steps", data[""].get("restore_steps", data[""][""]),
                                f"`restore_steps`, the written steps to restore, {absent(steps)}"))
    for entry in kinds:
        gaps = data_gaps(entry, by_name, last, every, today)
        notices += exemptions(entry) + declared_only(entry, {"copy.by": table(entry, "copy").get("by"),
                                                             "enforced_by": entry.get("enforced_by")})
        if said(entry.get("open")):  # what is missing is what is open; what is there is still compared
            late, said_open = open_state(entry, "OPS-R7", today)
            findings, notices, gaps = findings + late, notices + said_open, [g for g in gaps if not g[3]]
        findings += [Finding(rule, f"{entry['name']}.{what}", entry[""], f"{entry['name']}: {text}") for rule, what, text, _ in gaps]
    return findings, notices, []


CHECKS = {"dependencies": check_dependencies, "data": check_data}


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
        if entry and not decision and finding.name.endswith(TIMED):
            entry = None
            notices.append(f"`known` does not cover {finding.name}, which comes with time: only an accepted decision does")
        new += entry is None
        marked.append(replace(finding, waived_by=decision) if decision else finding)
    present = {(f.rule, f.name) for f in findings}
    return marked, new, notices + [f"`known` lists {rule} {name}, which is no longer found: take it away"
                                   for rule, name in by_key if rule in RULES[check] and (rule, name) not in present]


def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where} [{f.name}]: {clean(f.text)}" for f in findings]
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
        findings, notices, blind = CHECKS[args.check](data, args.today)
        findings, new, stale = apart_known(data, args.check, findings)
        if blind and not new:
            raise NotRun(blind[0])
    except Exception as exc:  # never the text of an unexpected error, which can quote a value
        reason = clean(exc) if isinstance(exc, NotRun) else f"unexpected {type(exc).__name__}"
        print(f"{args.check}: not run: {reason}")
        print(report(args.check, [], reason))
        return NOT_RUN
    kept = f", {len(findings) - new} listed in `known`" if len(findings) > new else ""
    print(f"{args.check}: {'failed' if new else 'passed'}{kept}")
    for line in dict.fromkeys(notices + blind + stale):
        print(f"notice: {clean(line)}")
    print(report(args.check, findings))
    return FAIL if new else PASS


def main(argv: list[str] | None = None) -> int:
    started, clock, outcome = time.time(), time.monotonic(), "failed"
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")  # a console that lacks a character of the project's texts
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
