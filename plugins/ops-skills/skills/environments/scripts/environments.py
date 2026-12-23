#!/usr/bin/env python3
"""Checks of the environments skill, run from the project root.

    environments.py settings       settings of each service against each environment (OPS-E1 to OPS-E5)
    environments.py choices        the platform choices and the monthly cost (OPS-E8, OPS-E9)
    environments.py table          where each setting comes from, as facts: not a check

The tailoring file, .ops-skills/environments.md (`--tailoring` for another path), names services and environments.
Exit status: 0 passed, 1 failed, 2 not run. A check's output ends with a findings block a script can read. The value
of a setting is never printed.

Requires Python 3.9 or later and PyYAML. The file is copied into projects with settings_sources.py and nothing else, so
the trace writer is inline and the plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from datetime import date, datetime

sys.dont_write_bytecode = True  # no __pycache__ beside the copy in a project

from settings_sources import (MARK, SUFFIXES, Given, NotRun, Read, Reader, canonical, given_by, is_spring_file, list_root, loose,
                              own_files, placeholder_reads, profile_matches, read_text, source_files, terraform_values,
                              under, yaml, yaml_error)

TAILORING = ".ops-skills/environments.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.4.0"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "environments", "skills/environments/scripts/environments.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
COMMANDS = ("settings", "choices", "table")
SEVERITY = {"OPS-E1": "high", "OPS-E2": "high", "OPS-E3": "high", "OPS-E4": "medium", "OPS-E5": "medium",
            "OPS-E8": "medium", "OPS-E9": "medium"}
RULES = {"settings": ("OPS-E1", "OPS-E2", "OPS-E3", "OPS-E4", "OPS-E5"), "choices": ("OPS-E8", "OPS-E9")}
OPTIONS = {
    "environments": ("production-only", "dev-production", "dev-staging-production", "ephemeral-per-change"),
    "configuration": ("secret-manager", "environment-variables", "configuration-service"),
    "hosting": ("cloud-containers", "cloud-functions", "cloud-machines", "on-premises"),
    "iac": ("terraform", "bicep", "pulumi", "cloudformation", "none"),
    "deployment_units": ("single-unit", "unit-per-module", "unit-per-group-of-modules"),
    "broker": ("cloud-managed", "self-hosted", "none"),
    "gateway": ("none", "api-gateway", "backend-for-frontend"),
}
BASES = ("invoice", "list-price", "estimate")
STALE_DAYS = 180
SECRET_WORDS = {"password", "passwd", "pwd", "secret", "token", "apikey", "privatekey", "accesskey", "secretkey"}
CREDENTIALS = re.compile(rf"://[^/\s:@]*:(?!{MARK})[^/\s@]+@"
                         rf"|(?i:\b(?:password|pwd|accountkey|sharedaccesskey)\s*=\s*(?!{MARK})[^;\s])")
LOCAL_NAMES = {"development", "dev", "local", "test", "tests"}
USUAL_PORTS = {"80", "443", "1433", "1521", "3306", "5432", "5671", "5672", "6379", "9092", "27017"}


@dataclass(frozen=True)
class Finding:
    rule: str
    name: str   # what `known` matches: the setting, the choice, the cost, or the file for OPS-E4
    where: str
    text: str
    places: tuple = ()  # the environments of OPS-E1 and OPS-E3, the file of OPS-E2: `known` names them in `in`
    waived_by: str | None = None
    service: str = ""   # the one that reads the setting, for OPS-E1 and OPS-E5


# ---------------------------------------------------------------- tailoring

def tailoring(path: str) -> dict:
    if not os.path.isfile(path):
        raise NotRun(f"no tailoring file at {path}")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", read_text(path), re.DOTALL)
    try:
        data = yaml.safe_load(match.group(1)) if match else None
        tree = yaml.compose(match.group(1)) if match else None
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: a date that does not exist
        raise NotRun(f"{path}: the front matter is not valid YAML ({yaml_error(exc)} of it)") from exc
    if not isinstance(data, dict):
        raise NotRun(f"{path}: no front matter with the project's values")
    lines = {}
    for key, value in tree.value:
        lines[key.value] = f"{path}:{key.start_mark.line + 2}"
        inner = value.value if isinstance(value, yaml.MappingNode) else []
        lines.update({f"{key.value}.{k.value}": f"{path}:{k.start_mark.line + 2}" for k, _ in inner})
        for k, v in inner:
            if isinstance(v, yaml.SequenceNode):
                lines.update({f"{key.value}.{k.value}.{i}": f"{path}:{n.start_mark.line + 2}" for i, n in enumerate(v.value)})
    return {**data, "": lines}


def names(data: dict, key: str) -> list[str]:
    value = data.get(key) or []
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise NotRun(f"tailoring: `{key}` is a list of names")
    return value


def entries(data: dict, key: str, required: tuple) -> list[dict]:
    listed = data.get(key)
    if not isinstance(listed, list) or not listed:
        raise NotRun(f"the tailoring declares no `{key}`")
    for entry in listed:
        if not isinstance(entry, dict) or not all(isinstance(entry.get(k), str) and entry[k] for k in required):
            raise NotRun(f"tailoring: every entry of `{key}` has {', '.join(required)}")
    if len({e["name"] for e in listed}) != len(listed):
        raise NotRun(f"tailoring: two entries of `{key}` have the same name")
    return listed


def for_service(environment: dict, key: str, field: str, service: str) -> list[tuple[str, bool]]:
    """(value, whether it names its services) of the entries of `files` or `store` that hold for a service."""
    listed, found = environment.get(key) or [], []
    if not isinstance(listed, list):
        raise NotRun(f"environment {environment['name']}: `{key}` is a list")
    for item in listed:
        value, only = (item.get(field), item.get("services")) if isinstance(item, dict) else (item, None)
        if not isinstance(value, str) or not (only is None or isinstance(only, list)):
            raise NotRun(f"environment {environment['name']}: an entry of `{key}` is a text, or has {field} and services")
        if only is None or service in only:
            found.append((value, only is not None))
    return found


# ---------------------------------------------------------------- settings by service and environment

class Picture:
    """The settings of every service, and where each environment takes them from."""

    def __init__(self, data: dict, strict: bool):
        self.services = entries(data, "services", ("name", "path", "stack"))
        self.environments = entries(data, "environments", ("name",))
        self.stacks = {s["name"]: s["stack"] for s in self.services}
        self.reads, self.sections, self.branches, self.notices, self.every = [], [], [], [], []
        self.given, self.stores, self.fallbacks = {}, {}, {}
        for service in self.services:
            self.read_code(service)
            self.read_files(service)
        unread = [text for service in self.services for text in [self.why_unread(service)] if text]
        if strict and unread:
            raise NotRun("; ".join(unread))
        self.notices += unread

    def why_unread(self, service: dict) -> str:
        """Why nothing can be verified in a service; empty when something can."""
        name, stack = service["name"], service["stack"]
        if "reads" in service:
            return ""
        if stack not in SUFFIXES:
            return f"service {name}: stack {stack} is not covered; list in its `reads` the settings it needs"
        if any(r.service == name for r in self.reads) or any(s == name for s, _ in self.sections):
            return ""
        return f"service {name}: no setting recognised in the code; list them in its `reads`, or write []"

    def read_code(self, service: dict) -> None:
        name, stack, declared = service["name"], service["stack"], names(service, "reads")
        names(service, "also")
        self.reads += [Read((n,), name, "declared in the tailoring", False) for n in declared]
        if stack not in SUFFIXES:
            return
        code = Reader(name, stack, source_files(service)).run()
        self.reads += code.reads
        self.sections += [(name, prefix) for prefix in code.sections]
        self.branches += code.branches
        self.notices += [f"service {name}: `{p}` is bound to a type the source does not show, shows twice or nests too "
                         "deep, so it was only compared between environments" for p in code.untyped]
        self.notices += [f"{where}: the name of the setting is not a literal, so it was not read" for where in code.built]
        self.notices += [f"{where}: `{key}` is read from an object not recognised as the configuration, so it was not compared: "
                         "if it is a setting, list its whole name in `reads`" for where, key in code.unknown]

    def read_files(self, service: dict) -> None:
        name, stack = service["name"], service["stack"]
        common = [replace(g, common=True) for f in own_files(service, None) for g in given_by(f, stack)]
        common = self.spring(common, name, None) if stack == "java" else common
        self.every += [(None, g) for g in common]
        for environment in self.environments:
            label = environment["name"]
            runtime = str(environment.get("runtime_name") or label)
            own = [g for f in own_files(service, runtime) for g in given_by(f, stack)]
            own = self.spring(own, name, label) if stack == "java" else own
            rows, active = [], {p.strip() for p in runtime.split(",")}
            for path, explicit in for_service(environment, "files", "path", name):
                given = self.from_file(path, explicit, service, label)
                spring = stack == "java" and is_spring_file(path)  # with the rows `spring` leaves out
                parts = {g.profile for g in (given_by(path, "java") if spring else given)}
                if parts and not any(profile_matches(p, active) for p in parts):
                    self.notices.append(f"{path}: its parts are for other profiles than {runtime}; set `runtime_name`")
                rows += given
            merged = [g for g in common + own + rows if profile_matches(g.profile, active)]
            self.given[(name, label)] = {canonical(g.name, stack): g for g in merged}
            self.stores[(name, label)] = {n for n, _ in for_service(environment, "store", "name", name)}
            self.every += [(label, g) for g in own + rows]

    def from_file(self, path: str, explicit: bool, service: dict, environment: str) -> list[Given]:
        """What a file gives to a service: in a Compose or Kubernetes file, what its container gets."""
        if not os.path.isfile(path):
            raise NotRun(f"environment {environment}: no file {path}")
        if service["stack"] == "java" and is_spring_file(path):
            return self.spring(given_by(path, "java"), service["name"], environment)
        rows, wanted = given_by(path), str(service.get("container") or service["name"])
        owners = {o for g in rows for o in g.owners or ()}
        if not owners or wanted in owners:
            return [g for g in rows if g.owners is None or wanted in g.owners]
        if explicit:
            return rows
        self.every += [(environment, g) for g in rows]
        self.notices.append(f"service {service['name']}: {path} has no container named {wanted}; set `container`")
        return [g for g in rows if g.owners is None]

    def spring(self, rows: list, service: str, environment: str | None) -> list[Given]:
        """The placeholders of a Spring file are settings the service needs from outside. One that fills a setting of
        its own name, `card.url: ${CARD_URL}`, gives nothing by itself."""
        kept = []
        for item in rows:
            only = [environment] if environment or item.profile is None else [
                e["name"] for e in self.environments
                if profile_matches(item.profile, {p.strip() for p in str(e.get("runtime_name") or e["name"]).split(",")})]
            needed = [r for text in ("${" + ":${".join(chain) + "}" * len(chain) for chain in item.needs)
                      for r in placeholder_reads(text, service, item.where)]
            self.reads += [replace(r, only=e) for r in needed for e in only]
            own = [r for r in needed if loose(item.name) in map(loose, r.names)]
            if not own:
                kept.append(item)
            for read in own:  # `card.url: ${CARD_URL:${PAY_URL}}`: the second may fill it too
                others = [n for n in read.names if loose(n) != loose(item.name)]
                for e in only if others else []:
                    self.fallbacks.setdefault((service, e, loose(item.name)), []).extend(others)
        return kept

    def gives(self, item: Given, service: str, environment: str, seen: tuple = ()) -> bool:
        if item.external:
            return True
        if not item.residue or item in seen:
            return False
        return item.spring or all(any(self.resolves(n, service, environment, (*seen, item)) for n in chain)
                                  for chain in item.needs)

    def resolves(self, name: str, service: str, environment: str, seen: tuple) -> bool:
        if loose(name) in {loose(n) for n in self.stores[(service, environment)]}:
            return True
        return any(e == environment and loose(g.name) == loose(name) and self.gives(g, service, environment, seen)
                   for e, g in self.every)

    def stored(self, name: str, service: str, environment: str) -> bool:
        stack = self.stacks[service]
        return canonical(name, stack) in {canonical(n, stack) for n in self.stores[(service, environment)]}

    def find(self, wanted: tuple, service: str, environment: str) -> tuple[Given | None, bool]:
        """What gives a setting in an environment: the value of a file, and whether a store does."""
        rows, stack = self.given[(service, environment)], self.stacks[service]
        wanted = (*wanted, *(n for name in wanted for e in (None, environment)
                             for n in self.fallbacks.get((service, e, loose(name)), [])))
        for name in wanted:
            exact = rows.get(canonical(name, stack))
            for item in [exact] if exact else [g for g in rows.values() if under(g.name, name, stack)]:
                if self.gives(item, service, environment):
                    return item, self.stored(name, service, environment)
        return None, any(self.stored(n, service, environment) for n in wanted)


# ---------------------------------------------------------------- settings

def missing_settings(view: Picture, optional: list[str]) -> list[Finding]:
    findings, groups = [], {}
    for read in view.reads:
        groups.setdefault((read.service, canonical(read.name, view.stacks[read.service])), []).append(read)
    for (service, key), same in groups.items():
        read = same[0]
        if key in {canonical(n, view.stacks[service]) for n in optional}:
            continue
        asking = [e["name"] for e in view.environments if any(r.only in (None, e["name"]) for r in same)]
        without = [e for e in asking if view.find(read.names, service, e) == (None, False)]
        if not without:
            continue
        places = ", ".join(without)
        if not all(r.default for r in same):
            rule, text = "OPS-E1", f"has no value in {places}"
            read = next(r for r in same if not r.default)
        elif len(without) < len(asking):
            rule, text = "OPS-E1", f"is set elsewhere, and {places} falls back on the default in the code"
        else:
            rule, text = "OPS-E5", "has its only value in the code: no file or store shows it"
        findings.append(Finding(rule, read.name, read.where, f"`{read.name}` {text}",
                                tuple(without) if rule == "OPS-E1" else (), service=service))
    return findings + section_gaps(view, set(groups), optional)


def section_gaps(view: Picture, known: set, optional: list[str]) -> list[Finding]:
    """A section bound as a whole: what one environment gives to it, the others give too."""
    findings, done = [], set(known)
    for service, prefix in view.sections:
        stack = view.stacks[service]
        for environment in view.environments:
            for item in list(view.given[(service, environment["name"])].values()):
                name = list_root(item.name, stack)
                key = (service, canonical(name, stack))
                if key in done or key[1] in {canonical(n, stack) for n in optional} or not under(item.name, prefix, stack):
                    continue
                if any(under(name, r.name, stack) for r in view.reads if r.service == service):
                    continue
                done.add(key)
                without = [e["name"] for e in view.environments if view.find((name,), service, e["name"]) == (None, False)]
                if without:
                    findings.append(Finding("OPS-E1", name, item.where, f"`{name}` is set here and has no value in "
                                                                        f"{', '.join(without)}", tuple(without), service=service))
    return findings


def named_secret(name: str) -> bool:
    words = [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]
    return bool({"".join(words[-1:]), "".join(words[-2:])} & SECRET_WORDS)


def exposes(name: str, value: str, declared: list[str]) -> bool:
    """Whether a value, with MARK where a reference is, holds a secret."""
    if not value or value.lower() in ("true", "false"):
        return False
    if MARK not in value and (named_secret(name) or any(
            canonical(name, s) == canonical(d, s) for d in declared for s in SUFFIXES)):
        return True
    return bool(CREDENTIALS.search(value))


def committed(path: str) -> bool:
    """False only when git says the file is not in the repository."""
    try:
        result = subprocess.run(["git", "ls-files", "--error-unmatch", "--", path], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return True
    return result.returncode != 1


def exposed_secrets(view: Picture, declared: list[str]) -> list[Finding]:
    local = {e["name"] for e in view.environments if e.get("local")}
    rows = [(g.where, g.name) for environment, g in view.every if environment not in local and exposes(g.name, g.residue, declared)]
    rows += [(where, name) for name, where, value in terraform_values() if exposes(name, value, declared)]
    tracked = {path: committed(path) for path in {where.rpartition(":")[0] for where, _ in rows}}
    return [Finding("OPS-E2", name, where, f"the value of `{name}` is in the repository", (where.rpartition(":")[0],))
            for where, name in sorted(dict.fromkeys(rows), key=lambda r: (r[0].rpartition(":")[0], int(r[0].rpartition(":")[2])))
            if tracked[where.rpartition(":")[0]]]


def host_of(address: str, usual: set = USUAL_PORTS) -> str:
    """A host without its scheme and its usual port."""
    host, _, port = re.sub(r"^(?:tcp:|\w+://)", "", address.strip().lower()).strip("/").replace(",", ":").partition(":")
    return host if not port or port in usual else f"{host}:{port}"


def target_of(value: str) -> str:
    """Where a connection string or an address leads, without credentials; the value itself when it is neither."""
    fields = {re.sub(r"\s", "", k).lower(): v.strip().lower()
              for k, _, v in (p.partition("=") for p in value.split(";")) if v.strip()}
    database = next((fields[k] for k in ("database", "initialcatalog", "databasename", "entitypath") if k in fields), "")
    if "accountname" in fields:
        return f"account {fields['accountname']}"
    host = next((fields[k] for k in ("host", "server", "datasource", "address", "endpoint") if k in fields), "")
    if host:
        port = fields.get("port")
        return f"{host_of(f'{host}:{port}' if port else host)}/{database}"
    match = re.match(r"(?:jdbc:)?([\w+.\-:]+?)://(?:[^/@\s]*@)?([^/?;\s]+)(/[^?;\s]*)?", value)
    if not match:
        return value.lower()
    web = {"http": {"80"}, "https": {"443"}}.get(match.group(1).lower(), USUAL_PORTS)
    return f"{','.join(host_of(h, web) for h in match.group(2).split(','))}/{database or (match.group(3) or '').strip('/').lower()}"


def shared_state(view: Picture, isolated: list[str]) -> tuple[list[Finding], list[str]]:
    """The settings of `isolated` that lead an environment to the same place as production."""
    production = [e["name"] for e in view.environments if e.get("production")]
    if not isolated or len(view.environments) == 1:
        return [], []
    if not production:
        raise NotRun("the tailoring marks no environment with `production: true`")
    findings, notices = [], []
    for name in isolated:
        places, unknown = {}, []
        for environment in view.environments:
            label, found = environment["name"], []
            for service in view.stacks:
                item, stored = view.find((name,), service, label)
                if item and not item.external and not (stored and item.common) and MARK not in target_of(item.residue):
                    found.append((target_of(item.residue), item.where))
            places[label] = found
            if not found:
                unknown.append(label)
        live = {target for label in production for target, _ in places[label]}
        for label, found in places.items():
            where = next((w for target, w in found if target in live), None)
            if label not in production and where:
                findings.append(Finding("OPS-E3", name, where, f"`{name}` leads {label} to the same place as "
                                                               f"{' and '.join(production)}", (label,)))
        if unknown:
            notices.append(f"`{name}`: its value for {', '.join(unknown)} is not in the repository, so it was not compared")
    return findings, notices


def check_settings(data: dict) -> tuple[list[Finding], list[str]]:
    if data.get("isolated") is None:
        raise NotRun("the tailoring has no `isolated` list: write [] when nothing has to be kept apart")
    view = Picture(data, strict=True)
    shared, notices = shared_state(view, names(data, "isolated"))
    own = LOCAL_NAMES | {str(e.get("runtime_name") or e["name"]).lower() for e in view.environments if e.get("local")}
    findings = missing_settings(view, names(data, "optional")) + exposed_secrets(view, names(data, "secrets")) + shared
    findings += [Finding("OPS-E4", where.rpartition(":")[0], where,
                         f"the behaviour depends on the name of the environment{f' ({name})' if name else ''}")
                 for where, name in view.branches if name.lower() not in own]
    return findings, view.notices + notices


def table(data: dict) -> list[str]:
    view = Picture(data, strict=False)
    columns, secrets = [e["name"] for e in view.environments], names(data, "secrets")
    lines = [f"| Setting | Service | Read at | Secret | {' | '.join(columns)} |", "|---" * (4 + len(columns)) + "|"]
    for service, stack in view.stacks.items():
        rows = {}
        for read in view.reads:
            if read.service == service:
                rows.setdefault(canonical(read.name, stack), (read.names, read.where, read.default))
        for column in columns:
            for item in view.given[(service, column)].values():
                name = list_root(item.name, stack)
                if any(s == service and under(item.name, p, stack) for s, p in view.sections) and not any(
                        under(name, r.name, stack) for r in view.reads if r.service == service):
                    label = name.replace("__", ":") if stack == "dotnet" else name
                    rows.setdefault(canonical(name, stack), ((label,), "bound with its section", False))
        for wanted, where, default in rows.values():
            cells, secret = [], named_secret(wanted[0]) or any(canonical(wanted[0], stack) == canonical(s, stack) for s in secrets)
            for column in columns:
                item, stored = view.find(wanted, service, column)
                secret = secret or bool(item and exposes(item.name, item.residue, secrets))
                cells.append("outside the repository" if stored and (not item or item.common) else item.where if item
                             else "default in the code" if default else "no value found")
            lines.append(f"| `{wanted[0]}` | {service} | {where} | {'yes' if secret else '—'} | {' | '.join(cells)} |")
    return [*lines, *(f"notice: {n}" for n in view.notices)]


# ---------------------------------------------------------------- choices and cost

def number(value) -> float | None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        return float(value) if math.isfinite(value) and value >= 0 else None
    except OverflowError:
        return None


def choice_gaps(name: str, choice) -> str:
    """What a choice lacks, as a sentence; empty when it is complete."""
    if not isinstance(choice, dict) or not choice.get("option"):
        return "is neither decided nor declared open"
    if choice["option"] == "open":
        return "" if choice.get("missing") else "is open, and `missing` does not say what would settle it"
    if choice["option"] == "other":
        if not choice.get("product"):
            return "is `other`, and `product` does not name it"
    elif choice["option"] not in OPTIONS[name]:
        return f"has an unknown option: {', '.join(OPTIONS[name])}, other or open"
    needed = ("reopen_when",) if choice.get("decision") else ("reason", "discarded", "reopen_when")
    absent = [k for k in needed if not choice.get(k)]
    return f"has no {', '.join(absent)}" if absent else ""


def choice_findings(choices: dict, lines: dict) -> tuple[list[Finding], list[str]]:
    findings, notices = [], []
    for name in OPTIONS:
        choice, where = choices.get(name), lines.get(f"choices.{name}", lines["choices"])
        gap = choice_gaps(name, choice)
        if gap:
            findings.append(Finding("OPS-E8", name, where, f"`{name}` {gap}"))
        if not isinstance(choice, dict) or not choice.get("option"):
            continue
        if choice["option"] == "open":
            notices.append(f"`{name}` is open")
        elif not choice.get("decision"):
            notices.append(f"`{name}` is proposed: no accepted decision is named")
        if choice.get("product") and not choice.get("reference"):
            notices.append(f"`{name}` names a product and no `reference`: the vendor's skill or page it was checked on")
    return findings, notices


def cost_findings(data: dict, lines: dict) -> tuple[list[Finding], list[str]]:
    costs, place = data.get("costs"), lines.get("costs", lines["choices"])
    listed = costs.get("lines") if isinstance(costs, dict) else None
    if not isinstance(listed, list) or not listed or not all(isinstance(line, dict) for line in listed):
        return [Finding("OPS-E9", "costs", place, "`costs` has no `lines` with the monthly cost of each item")], []
    findings, notices, total, by_basis, covered = [], [], 0.0, {}, set()
    for i, line in enumerate(listed):
        label, where = str(line.get("item") or f"line {i + 1}"), lines.get(f"costs.lines.{i}", place)
        amount, basis, checked = number(line.get("monthly")), line.get("basis"), line.get("checked_on")
        named = line.get("environment") or []
        covered |= set(map(str, named if isinstance(named, list) else [named]))
        if amount is None or not line.get("item") or not line.get("environment") or basis not in BASES:
            findings.append(Finding("OPS-E9", label, where, f"cost of {label}: item, environment, monthly and basis "
                                                            f"({', '.join(BASES)}) are needed"))
            continue
        if basis != "estimate" and not (line.get("source") and isinstance(checked, date)):
            findings.append(Finding("OPS-E9", label, where, f"cost of {label}: a {basis} names its source and checked_on"))
        elif basis != "estimate":
            day = checked.date() if isinstance(checked, datetime) else checked
            if (date.today() - day).days > STALE_DAYS:
                notices.append(f"cost of {label}: its price was read more than {STALE_DAYS} days ago")
        total += amount
        by_basis[basis] = by_basis.get(basis, 0) + amount
    environments = data.get("environments") if isinstance(data.get("environments"), list) else []
    for environment in environments if "all" not in covered else []:
        if isinstance(environment, dict) and not environment.get("local") and environment.get("name") not in covered:
            findings.append(Finding("OPS-E9", str(environment.get("name")), place, f"no cost line names the environment "
                                                                                  f"{environment.get('name')}"))
    limit, currency = number(costs.get("monthly_limit")), costs.get("currency") or ""
    parts = ", ".join(f"{amount:g} {basis}" for basis, amount in by_basis.items())
    notices.insert(0, f"monthly cost {total:g} {currency} ({parts})" + (f", limit {limit:g}" if limit is not None else ""))
    if limit is None and costs.get("monthly_limit") is not None:
        findings.append(Finding("OPS-E9", "monthly_limit", place, "`monthly_limit` is not a number"))
    elif limit is None:
        notices.append("no `monthly_limit`: the total was not compared")
    elif total > limit:
        findings.append(Finding("OPS-E9", "monthly_limit", place, f"the monthly cost, {total:g}, is above the limit, {limit:g}"))
    return findings, notices


def check_choices(data: dict) -> tuple[list[Finding], list[str]]:
    choices = data.get("choices")
    if not isinstance(choices, dict) or not choices:
        raise NotRun("the tailoring declares no `choices`")
    findings, notices = choice_findings(choices, data[""])
    more, totals = cost_findings(data, data[""])
    return findings + more, notices + totals


# ---------------------------------------------------------------- report, trace, command line

def apart_known(data: dict, check: str, findings: list[Finding]) -> tuple[list[Finding], int, list[str]]:
    """The findings, with the decision that waives each; how many are not in `known`; the entries to take away."""
    listed = data.get("known") or []
    if not isinstance(listed, list) or not all(
            isinstance(k, dict) and isinstance(k.get("rule"), str) and isinstance(k.get("name"), str)
            and isinstance(k.get("in", []), list) and isinstance(k.get("service", ""), str) for k in listed):
        raise NotRun("tailoring: every entry of `known` has rule, name, for OPS-E1 to OPS-E3 the list `in`, and a `service` "
                     "when several have the same finding")

    def same(entry: dict, finding: Finding) -> bool:
        name, other = entry["name"], finding.name
        return entry["rule"] == finding.rule and (loose(name) or name.casefold()) == (loose(other) or other.casefold()) \
            and entry.get("service", finding.service) == finding.service

    marked, new, notices = [], 0, []
    for finding in findings:
        matching = [k for k in listed if same(k, finding)]
        twins = {f.service for f in findings for k in matching if "service" not in k and same(k, f)}
        if len(twins) > 1:  # an entry for one service must not hide the gap of another
            notices.append(f"`known` lists {finding.rule} {finding.name}, found in {', '.join(sorted(twins))}: name its `service`")
            matching = [k for k in matching if "service" in k]
        covered = {str(place) for k in matching for place in k.get("in", [])}
        listed_here = bool(matching) and set(finding.places) <= covered  # else the same setting, somewhere new
        new += not listed_here
        decided = [k for k in matching if k.get("decision")]
        if listed_here and decided and set(finding.places) <= {str(place) for k in decided for place in k.get("in", [])}:
            useful = [k for k in decided if not finding.places or set(finding.places) & set(map(str, k.get("in", [])))]
            finding = replace(finding, waived_by=", ".join(dict.fromkeys(str(k["decision"]) for k in useful)))
        marked.append(finding)
    return marked, new, list(dict.fromkeys(notices)) + [
        f"`known` lists {k['rule']} {k['name']}, which is no longer found: take it away"
        for k in listed if k["rule"] in RULES[check] and not any(same(k, f) for f in findings)]


def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where}: {f.text}" for f in findings]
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
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--tailoring", default=TAILORING, help=f"tailoring file (default {TAILORING})")
    args = parser.parse_args(argv)
    try:
        if yaml is None:
            raise NotRun("PyYAML is not installed (pip install pyyaml)")
        data = tailoring(args.tailoring)
        if args.command == "table":
            print("\n".join(table(data)))
            return PASS
        findings, notices = check_settings(data) if args.command == "settings" else check_choices(data)
        findings, new, stale = apart_known(data, args.command, findings)
    except (NotRun, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, NotRun) else "a file refers to itself"
        print(f"{args.command}: not run: {reason}")
        if args.command != "table":
            print(report(args.command, [], reason))
        return NOT_RUN
    kept = f", {len(findings) - new} listed in `known`" if len(findings) > new else ""
    print(f"{args.command}: {'failed' if new else 'passed'}{kept}")
    for line in dict.fromkeys(notices + stale):
        print(f"notice: {line}")
    print(report(args.command, findings))
    return FAIL if new else PASS


def main(argv: list[str] | None = None) -> int:
    started, clock, outcome = time.time(), time.monotonic(), "failed"
    try:
        code = run_command(argv)
        outcome = OUTCOMES[code]
        return code
    except SystemExit:
        outcome = "not_run"
        raise
    finally:
        write_trace(started, time.monotonic() - clock, outcome)


if __name__ == "__main__":
    sys.exit(main())
