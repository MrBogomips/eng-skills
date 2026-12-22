#!/usr/bin/env python3
"""Checks of the environments skill, run from the project root.

    environments.py settings       settings of each service against each environment (OPS-E1 to OPS-E5)
    environments.py choices        the platform choices and the monthly cost (OPS-E8, OPS-E9)
    environments.py table          where each setting comes from, as facts: not a check

The tailoring file, .ops-skills/environments.md (`--tailoring` for another path), names services and environments.
Exit status: 0 passed, 1 failed, 2 not run. A check's output ends with a findings block a script can read. The value
of a setting is never printed.

Requires Python 3.9 or later and PyYAML. The file is copied alone into projects, so the trace writer is inline and
the plugin's name and version are constants.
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
from dataclasses import dataclass
from datetime import date
from pathlib import Path

try:
    import yaml
except ImportError:  # reported as not run by main()
    yaml = None

TAILORING = ".ops-skills/environments.md"
PASS, FAIL, NOT_RUN = 0, 1, 2
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
PLUGIN, VERSION = "ops-skills", "0.2.1"  # the plugin's manifest; a unit test keeps them equal
SKILL, SCRIPT = "environments", "skills/environments/scripts/environments.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
COMMANDS = ("settings", "choices", "table")
SEVERITY = {"OPS-E1": "high", "OPS-E2": "high", "OPS-E3": "high", "OPS-E4": "medium", "OPS-E5": "medium",
            "OPS-E8": "medium", "OPS-E9": "medium"}
SUFFIXES = {"dotnet": ".cs", "java": ".java"}
SKIPPED_DIRS = {"bin", "obj", "target", "build", "node_modules", ".git", ".gradle", ".terraform", "test", "tests"}
OPTIONS = {
    "environments": ("dev-staging-production", "dev-production", "ephemeral-per-change"),
    "configuration": ("secret-manager", "environment-variables", "configuration-service"),
    "hosting": ("cloud-containers", "cloud-functions", "cloud-machines", "on-premises"),
    "iac": ("terraform", "bicep", "pulumi", "cloudformation", "none"),
    "deployment_units": ("single-unit", "unit-per-module", "unit-per-group-of-modules"),
    "broker": ("cloud-managed", "self-hosted", "none"),
    "gateway": ("none", "api-gateway", "backend-for-frontend"),
}
BASES = ("invoice", "list-price", "estimate")
SECRET_WORDS = {"password", "passwd", "pwd", "secret", "token", "apikey", "privatekey", "accesskey"}
CREDENTIALS = re.compile(r"://[^/\s:@]*:[^/\s@]+@|(?i:\b(?:password|pwd|accountkey|sharedaccesskey)\s*=\s*[^;\s])")
# A value that points elsewhere: a variable, a template, a reference to a secret store.
REFERENCE = re.compile(r"\s*(?:\$\{[^}]*\}|\$\w+|\{\{.*\}\}|<[^>]*>|@Microsoft\.KeyVault\(.*\)|vault:.*|arn:aws:.*)?\s*")
LOCAL_NAMES = {"development", "dev", "local", "test", "tests"}


class NotRun(Exception):
    """The check cannot reach an outcome: a missing input, dependency or covered stack."""


@dataclass(frozen=True)
class Finding:
    rule: str
    where: str
    text: str


@dataclass(frozen=True)
class Read:
    """A setting the code reads."""
    name: str
    service: str
    where: str
    default: bool  # the code falls back on a value of its own


@dataclass(frozen=True)
class Given:
    """A value a file gives to a setting."""
    name: str
    where: str
    value: str
    literal: bool


def canonical(name: str, stack: str) -> str:
    """One form for the spellings a stack takes as the same setting: `Payments:ApiKey` and `Payments__ApiKey` in .NET,
    `payments.api-key` and `PAYMENTS_API_KEY` in Spring."""
    if stack == "dotnet":
        return re.sub(r"__|\.", ":", name.lower())
    return re.sub(r"[^a-z0-9]", "", name.lower())


# ---------------------------------------------------------------- tailoring

def read_text(path) -> str:
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise NotRun(f"{path}: cannot be read as UTF-8 text ({type(exc).__name__})") from exc


def tailoring(path: str) -> dict:
    if not os.path.isfile(path):
        raise NotRun(f"no tailoring file at {path}")
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", read_text(path), re.DOTALL)
    try:
        data = yaml.safe_load(match.group(1)) if match else None
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: a date that does not exist
        raise NotRun(f"{path}: the front matter is not valid YAML ({str(exc).splitlines()[0]})") from exc
    if not isinstance(data, dict):
        raise NotRun(f"{path}: no front matter with the project's values")
    return data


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


# ---------------------------------------------------------------- what the code reads

TOKENS = re.compile(r'"""[\s\S]*?"""|\$?@\$?"(?:[^"]|"")*"|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])+\''
                    r"|(//[^\n]*|/\*[\s\S]*?(?:\*/|\Z))")
NAME = r'"([^"{}$]+)"'
DOTNET = re.compile(
    rf'\b\w*[cC]onfig(?:uration)?\w*\s*\[\s*{NAME}\s*\]\s*!?\s*(?P<fallback>\?\?)?'
    rf'|\.GetConnectionString\(\s*(?P<connection>{NAME})\s*\)\s*!?\s*(?P<fallback2>\?\?)?'
    rf'|\.GetValue(?:<[^>]+>+)?\(\s*(?P<value>{NAME})\s*(?P<fallback3>,)?'
    rf'|\bGetEnvironmentVariable\(\s*(?P<variable>{NAME})\s*\)\s*(?P<fallback4>\?\?)?')
JAVA = re.compile(
    r'@Value\(\s*(?:value\s*=\s*)?"(?P<template>[^"]*)"'
    rf'|\bSystem\.getenv\(\s*(?P<variable>{NAME})'
    rf'|\.get(?:Required)?Property\(\s*(?P<property>{NAME})\s*(?P<fallback>,)?')
SECTIONS = {"dotnet": re.compile(rf'\.Get(?:Required)?Section\(\s*{NAME}\s*\)'),
            "java": re.compile(rf'@ConfigurationProperties\(\s*(?:(?:prefix|value)\s*=\s*)?{NAME}')}
BRANCHES = {
    "dotnet": re.compile(r'\.Is(?P<name>Production|Staging)\(\)|\.IsEnvironment\(\s*"(?P<quoted>[^"]+)"'
                         r'|\bEnvironmentName\s*(?:==|!=|is|\.Equals\()\s*"(?P<compared>[^"]+)"'),
    "java": re.compile(r'@Profile\(\s*\{?\s*"!?(?P<quoted>[^"]+)"|\.acceptsProfiles\((?P<any>)|\.getActiveProfiles\((?P<any2>)'),
}
PLACEHOLDER = re.compile(r"\$\{([\w.\-\[\]]+)(:[^}]*)?\}")


def without_comments(text: str) -> str:
    return TOKENS.sub(lambda m: re.sub(r"[^\n]", " ", m.group()) if m.group(1) else m.group(), text)


def line_of(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def reads_in(text: str, stack: str, service: str, path: str) -> list[Read]:
    found = []
    for match in (DOTNET if stack == "dotnet" else JAVA).finditer(text):
        groups, where = match.groupdict(), f"{path}:{line_of(text, match.start())}"
        if groups.get("template") is not None:
            found += [Read(m.group(1), service, where, bool(m.group(2))) for m in PLACEHOLDER.finditer(groups["template"])]
            continue
        name = next(g for g in match.groups() if g and g not in ("??", ",")).strip('"')
        prefix = "ConnectionStrings:" if groups.get("connection") else ""
        found.append(Read(prefix + name, service, where, any(v for k, v in groups.items() if k.startswith("fallback"))))
    return found


def source_files(service: dict) -> list[Path]:
    found = set()
    for folder in [service["path"], *names(service, "also")]:
        root = Path(folder)
        if not root.is_dir():
            raise NotRun(f"service {service['name']}: no folder {folder}")
        found |= {p for p in root.rglob(f"*{SUFFIXES[service['stack']]}")
                  if not SKIPPED_DIRS & {part.lower() for part in p.relative_to(root).parts[:-1]}}
    return sorted(found)


# ---------------------------------------------------------------- what the files give

def flatten(node, prefix: str = "") -> list[tuple[str, int, str]]:
    """(name, line, value) of each scalar of a YAML or JSON tree, and of the variables of a container."""
    if isinstance(node, yaml.MappingNode):
        fields = {k.value: v for k, v in node.value if isinstance(k, yaml.ScalarNode)}
        if set(fields) & {"value", "valueFrom"} and isinstance(fields.get("name"), yaml.ScalarNode):
            value = fields.get("value")
            return [(fields["name"].value, node.start_mark.line + 1,
                     value.value if isinstance(value, yaml.ScalarNode) else "${reference}")]
        return [row for k, v in fields.items() for row in flatten(v, f"{prefix}{k}.")]
    if isinstance(node, yaml.SequenceNode):
        return [row for i, v in enumerate(node.value) for row in flatten(v, f"{prefix}{i}.")]
    return [(prefix[:-1], node.start_mark.line + 1, node.value)]


def variables_of(tree) -> list[tuple[str, int, str]] | None:
    """The variables of a Compose file or of Kubernetes objects; None for a file that holds settings itself."""
    fields = {k.value: v for k, v in tree.value} if isinstance(tree, yaml.MappingNode) else {}
    if isinstance(fields.get("services"), yaml.MappingNode):
        rows = []
        for _, service in fields["services"].value:
            inner = {k.value: v for k, v in service.value} if isinstance(service, yaml.MappingNode) else {}
            block = inner.get("environment")
            if isinstance(block, yaml.SequenceNode):
                rows += [(name, line, value or "${reference}") for _, line, text in flatten(block)
                         for name, _, value in [text.partition("=")]]
            elif block is not None:
                rows += flatten(block)
        return rows
    if "kind" in fields and "apiVersion" in fields:
        kind = fields["kind"].value
        blocks = [fields[k] for k in ("data", "stringData") if k in fields] if kind in ("ConfigMap", "Secret") else []
        listed = [r for r in flatten(tree) if "." not in r[0] and r[0] not in fields] if not blocks else []
        return [row for b in blocks for row in flatten(b)] + listed
    return None


def given_by(path: str) -> list[Given]:
    text, suffix = read_text(path), Path(path).suffix.lower()
    if suffix in (".json", ".yml", ".yaml"):
        try:
            trees = [t for t in yaml.compose_all(strip_json_comments(text) if suffix == ".json" else text) if t is not None]
        except yaml.YAMLError as exc:
            raise NotRun(f"{path}: not valid {suffix[1:].upper()} ({str(exc).splitlines()[0]})") from exc
        rows = []
        for tree in trees:
            variables = variables_of(tree)
            rows += flatten(tree) if variables is None else variables
    else:  # .env and .properties
        rows = []
        for number, line in enumerate(text.split("\n"), 1):
            match = re.match(r"\s*(?:export\s+)?([\w.\-:]+)\s*=\s*(.*?)\s*$", line)
            if match and not line.lstrip().startswith("#"):
                rows.append((match.group(1), number, match.group(2).strip("\"'")))
    if suffix == ".json":
        rows = [(n.replace(".", ":"), line, v) for n, line, v in rows]
    return [Given(n, f"{path}:{line}", v, not REFERENCE.fullmatch(v)) for n, line, v in rows if n]


def strip_json_comments(text: str) -> str:
    """JSON with comments, as .NET accepts it; tabs are not YAML."""
    return without_comments(text).replace("\t", "  ")


def own_files(service: dict, runtime: str | None) -> list[str]:
    """The settings files the framework loads: common to every environment, or of the one named."""
    root = Path(service["path"])
    if service["stack"] == "dotnet":
        wanted = [f"appsettings.{runtime}.json" if runtime else "appsettings.json"]
    else:
        wanted = [f"application{'-' + runtime if runtime else ''}{s}" for s in (".yml", ".yaml", ".properties")]
        root = root / "src/main/resources" if (root / "src/main/resources").is_dir() else root
    return [(root / w).as_posix() for w in wanted if (root / w).is_file()]


@dataclass
class Picture:
    """Settings by service, and where each environment takes them from."""
    services: list
    environments: list
    reads: list      # Read
    sections: list   # (service, canonical prefix)
    common: dict     # service -> {canonical name: Given}
    given: dict      # (service, environment) -> {canonical name: Given}
    stores: dict     # (service, environment) -> canonical names given outside the repository
    every: list      # (environment or None, Given): each value of each file, also those another one overrides
    branches: list   # (where, name of the environment)
    notices: list


def files_of(environment: dict, service: str) -> list[str]:
    paths = []
    for item in environment.get("files") or []:
        path, only = (item, None) if isinstance(item, str) else (item.get("path"), item.get("services"))
        if not isinstance(path, str) or not os.path.isfile(path):
            raise NotRun(f"environment {environment['name']}: no file {path}")
        if only is None or service in only:
            paths.append(path)
    return paths


def picture(data: dict) -> Picture:
    services = entries(data, "services", ("name", "path", "stack"))
    environments = entries(data, "environments", ("name",))
    for environment in environments:
        names(environment, "store")
        if not isinstance(environment.get("files") or [], list):
            raise NotRun(f"environment {environment['name']}: `files` is a list")
    notices = [f"service {s['name']}: stack {s['stack']} is not covered, its settings were not read"
               for s in services if s["stack"] not in SUFFIXES]
    services = [s for s in services if s["stack"] in SUFFIXES]
    if not services:
        raise NotRun("; ".join(notices))
    result = Picture(services, environments, [], [], {}, {}, {}, [], [], notices)
    for service in services:
        name, stack, before = service["name"], service["stack"], len(result.reads)
        for file in source_files(service):
            text = without_comments(file.read_text(encoding="utf-8-sig", errors="replace"))
            result.reads += reads_in(text, stack, name, file.as_posix())
            result.sections += [(name, canonical(m.group(1), stack)) for m in SECTIONS[stack].finditer(text)]
            for match in BRANCHES[stack].finditer(text):
                branch = next((g for g in match.groups() if g), "")
                if branch.lower() not in LOCAL_NAMES:
                    result.branches.append((f"{file.as_posix()}:{line_of(text, match.start())}", branch))
        common = [g for f in own_files(service, None) for g in given_by(f)]
        result.common[name] = {canonical(g.name, stack): g for g in common}
        # In Spring a placeholder without a default is a setting the service needs from outside, even under the
        # name it is given to: `card.url: ${CARD_URL}` gives nothing by itself.
        for item in common if stack == "java" else []:
            for needed in (m.group(1) for m in PLACEHOLDER.finditer(item.value) if m.group(2) is None):
                result.reads.append(Read(needed, name, item.where, False))
                if canonical(needed, stack) == canonical(item.name, stack):
                    result.common[name].pop(canonical(item.name, stack), None)
        result.every += [(None, g) for g in common]
        if len(result.reads) == before and not any(s == name for s, _ in result.sections):
            notices.append(f"service {name}: no setting recognised, so nothing was verified in it")
        for environment in environments:
            files = own_files(service, str(environment.get("runtime_name") or environment["name"]))
            rows = [g for f in files + files_of(environment, name) for g in given_by(f)]
            result.given[(name, environment["name"])] = {canonical(g.name, stack): g for g in rows}
            result.stores[(name, environment["name"])] = {canonical(n, stack) for n in names(environment, "store")}
            result.every += [(environment["name"], g) for g in rows]
    return result


# ---------------------------------------------------------------- settings

def words(name: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


def looks_secret(name: str, value: str) -> bool:
    have = words(name)
    return bool({"".join(have[-1:]), "".join(have[-2:])} & SECRET_WORDS or CREDENTIALS.search(value))


def committed(path: str) -> bool:
    """False only when git says the file is not in the repository."""
    try:
        result = subprocess.run(["git", "ls-files", "--error-unmatch", "--", path], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return True
    return result.returncode != 1


def missing_settings(view: Picture) -> list[Finding]:
    findings, done = [], set()
    stacks = {s["name"]: s["stack"] for s in view.services}
    for read in view.reads:
        key = canonical(read.name, stacks[read.service])
        if (read.service, key) in done or key in view.common[read.service]:
            continue
        done.add((read.service, key))
        same = [r for r in view.reads if r.service == read.service and canonical(r.name, stacks[r.service]) == key]
        has = {e["name"]: key in view.given[(read.service, e["name"])] or key in view.stores[(read.service, e["name"])]
               for e in view.environments}
        without = [name for name, given in has.items() if not given]
        if not without:
            continue
        places = ", ".join(without)
        if not all(r.default for r in same):
            findings.append(Finding("OPS-E1", read.where, f"`{read.name}` has no value in {places}"))
        elif any(has.values()):
            findings.append(Finding("OPS-E1", read.where, f"`{read.name}` is set elsewhere, and {places} falls back on "
                                                          "the default in the code"))
        else:
            findings.append(Finding("OPS-E5", read.where, f"`{read.name}` has its only value in the code: no file or "
                                                          "store shows it"))
    return findings + section_gaps(view)


def section_gaps(view: Picture) -> list[Finding]:
    """A section bound as a whole: what one environment gives to it, the others give too."""
    findings = []
    for service, prefix in dict.fromkeys(view.sections):
        given = {k: g for e in view.environments for k, g in view.given[(service, e["name"])].items()
                 if k.startswith(prefix) and k not in view.common[service]}
        for key, item in given.items():
            without = [e["name"] for e in view.environments
                       if key not in view.given[(service, e["name"])] 
                       and key not in view.stores[(service, e["name"])]]
            if without:
                findings.append(Finding("OPS-E1", item.where, f"`{item.name}` is set here and has no value in "
                                                              f"{', '.join(without)}"))
    return findings


def terraform_defaults() -> list[tuple[str, str, str]]:
    rows = []
    for path in sorted(Path(".").rglob("*.tf")):
        if SKIPPED_DIRS & {p.lower() for p in path.parts[:-1]}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r'^variable\s+"([^"]+)"\s*\{(.*?)^\}', text, re.MULTILINE | re.DOTALL):
            default = re.search(r'^\s*default\s*=\s*"([^"]+)"', match.group(2), re.MULTILINE)
            if default:
                rows.append((match.group(1), f"{path.as_posix()}:{line_of(text, match.start(2) + default.start(1))}",
                             default.group(1)))
    return rows


def exposed_secrets(view: Picture, declared: list[str]) -> list[Finding]:
    secret, rows = {canonical(n, s) for n in declared for s in SUFFIXES}, {}
    local = {e["name"] for e in view.environments if e.get("local")}
    for environment, item in view.every:
        if environment not in local and item.literal and (
                {canonical(item.name, s) for s in SUFFIXES} & secret or looks_secret(item.name, item.value)):
            rows[item.where] = item.name
    rows.update({where: name for name, where, value in terraform_defaults()
                 if canonical(name, "java") in secret or looks_secret(name, value)})
    return [Finding("OPS-E2", where, f"the value of `{name}` is in the repository") for where, name in sorted(rows.items())
            if committed(where.rpartition(":")[0])]


def target_of(value: str) -> str:
    """Host and database, or host and path, of a connection string or address; the value itself otherwise."""
    fields = {k.strip().lower(): v.strip().lower() for k, _, v in (p.partition("=") for p in value.split(";")) if v}
    host = next((fields[k] for k in ("host", "server", "data source", "address") if k in fields), "")
    if host:
        return f"{host}/{fields.get('database') or fields.get('initial catalog') or ''}"
    match = re.match(r"(?:jdbc:)?[\w+.\-]+://(?:[^/@\s]*@)?([^?\s]+)", value)
    return (match.group(1) if match else value).lower().rstrip("/")


def shared_state(view: Picture, isolated: list[str]) -> tuple[list[Finding], list[str]]:
    findings, notices = [], []
    for name in isolated:
        seen, unknown = {}, []
        for environment in view.environments:
            items = [g for s in view.services for key in [canonical(name, s["stack"])]
                     for g in [view.given[(s["name"], environment["name"])].get(key) or view.common[s["name"]].get(key)] if g]
            literal = [g for g in items if g.literal]
            if not literal:
                unknown.append(environment["name"])
            for item in literal:
                seen.setdefault(target_of(item.value), {}).setdefault(environment["name"], item.where)
        for places in seen.values():
            if len(places) > 1:
                findings.append(Finding("OPS-E3", next(iter(places.values())),
                                        f"`{name}` leads to the same place in {' and '.join(places)}"))
        if unknown:
            notices.append(f"`{name}`: its value for {', '.join(unknown)} is not in the repository, so it was not compared")
    return findings, notices


def check_settings(data: dict) -> tuple[list[Finding], list[str]]:
    if data.get("isolated") is None:
        raise NotRun("the tailoring has no `isolated` list: write [] when the environments may share everything")
    view = picture(data)
    shared, notices = shared_state(view, names(data, "isolated"))
    findings = missing_settings(view) + exposed_secrets(view, names(data, "secrets")) + shared
    findings += [Finding("OPS-E4", where, f"the behaviour depends on the name of the environment{f' ({name})' if name else ''}")
                 for where, name in view.branches]
    return findings, view.notices + notices


def table(data: dict) -> list[str]:
    view = picture(data)
    columns = [e["name"] for e in view.environments]
    lines = [f"| Setting | Service | Read at | Secret | {' | '.join(columns)} |", "|---" * (4 + len(columns)) + "|"]
    for service in view.services:
        name, common, stack = service["name"], view.common[service["name"]], service["stack"]
        secret, rows = {canonical(n, stack) for n in names(data, "secrets")}, {}
        for read in view.reads:
            if read.service == name:
                rows.setdefault(canonical(read.name, stack), (read.name, read.where, read.default))
        for (other, _), source in view.given.items():
            for key, item in source.items():
                if other == name and any(s == name and key.startswith(p) for s, p in view.sections):
                    rows.setdefault(key, (item.name, "bound with its section", False))
        for key, (label, where, default) in rows.items():
            cells, kept = [], key in secret
            for column in columns:
                item = view.given[(name, column)].get(key) or common.get(key)
                kept = kept or bool(item and item.literal and looks_secret(item.name, item.value))
                cells.append(item.where if item else "outside the repository" if key in view.stores[(name, column)]
                             else "default in the code" if default else "no value found")
            lines.append(f"| `{label}` | {name} | {where} | {'yes' if kept else '—'} | {' | '.join(cells)} |")
    return [*lines, *(f"notice: {n}" for n in view.notices)]


# ---------------------------------------------------------------- choices and cost

def number(value) -> float | None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        return float(value) if math.isfinite(value) and value >= 0 else None
    except OverflowError:
        return None


def choice_findings(choices: dict, where: str) -> tuple[list[Finding], list[str]]:
    findings, notices = [], []
    for name, options in OPTIONS.items():
        choice = choices.get(name)
        if not isinstance(choice, dict) or not choice.get("option"):
            findings.append(Finding("OPS-E8", where, f"`{name}` is neither decided nor declared open"))
        elif choice["option"] == "open":
            if not choice.get("missing"):
                findings.append(Finding("OPS-E8", where, f"`{name}` is open, and `missing` does not say what would settle it"))
            notices.append(f"`{name}` is open")
        elif choice["option"] not in options:
            findings.append(Finding("OPS-E8", where, f"`{name}`: the option is one of {', '.join(options)}"))
        else:
            absent = [k for k in ("reason", "discarded", "reopen_when") if not choice.get(k)]
            if absent:
                findings.append(Finding("OPS-E8", where, f"`{name}` has no {', '.join(absent)}"))
            if not choice.get("decision"):
                notices.append(f"`{name}` is proposed: no accepted decision is named")
    return findings, notices


def cost_findings(costs, where: str) -> tuple[list[Finding], list[str]]:
    lines = costs.get("lines") if isinstance(costs, dict) else None
    if not isinstance(lines, list) or not lines or not all(isinstance(line, dict) for line in lines):
        return [Finding("OPS-E9", where, "`costs` has no `lines` with the monthly cost of each item")], []
    findings, total, by_basis = [], 0.0, {}
    for i, line in enumerate(lines, 1):
        label, amount, basis = line.get("item") or f"line {i}", number(line.get("monthly")), line.get("basis")
        if amount is None or not line.get("item") or basis not in BASES:
            findings.append(Finding("OPS-E9", where, f"cost of {label}: item, monthly and basis ({', '.join(BASES)}) are needed"))
            continue
        if basis != "estimate" and not (line.get("source") and isinstance(line.get("checked_on"), date)):
            findings.append(Finding("OPS-E9", where, f"cost of {label}: a {basis} names its source and checked_on"))
        total += amount
        by_basis[basis] = by_basis.get(basis, 0) + amount
    limit, currency = number(costs.get("monthly_limit")), costs.get("currency") or ""
    parts = ", ".join(f"{amount:g} {basis}" for basis, amount in by_basis.items())
    notices = [f"monthly cost {total:g} {currency} ({parts})" + (f", limit {limit:g}" if limit is not None else "")]
    if limit is None:
        notices.append("no `monthly_limit`: the total was not compared")
    elif total > limit:
        findings.append(Finding("OPS-E9", where, f"the monthly cost, {total:g}, is above the limit, {limit:g}"))
    return findings, notices


def check_choices(data: dict, path: str) -> tuple[list[Finding], list[str]]:
    choices = data.get("choices")
    if not isinstance(choices, dict) or not choices:
        raise NotRun("the tailoring declares no `choices`")
    findings, notices = choice_findings(choices, f"{path}:1")
    more, totals = cost_findings(data.get("costs"), f"{path}:1")
    return findings + more, notices + totals


# ---------------------------------------------------------------- report, trace, command line

def report(check: str, findings: list[Finding], not_run: str = "") -> str:
    """The closing block of the reviewer's report, with `source: check`."""
    lines = [f"- {f.rule} {SEVERITY[f.rule]} {f.where}: {f.text}" for f in findings]
    lines += ["", "```yaml", "findings:" if findings else "findings: []"]
    lines += [f"  - {{n: {n}, source: check, severity: {SEVERITY[f.rule]}, rule: {f.rule}, where: {json.dumps(f.where)}, "
              "waived_by: null}" for n, f in enumerate(findings, 1)]
    verdict = ", ".join(f"{s}: {sum(SEVERITY[f.rule] == s for f in findings)}" for s in ("high", "medium", "low"))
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
        findings, notices = check_settings(data) if args.command == "settings" else check_choices(data, args.tailoring)
    except NotRun as exc:
        print(f"{args.command}: not run: {exc}")
        if args.command != "table":
            print(report(args.command, [], str(exc)))
        return NOT_RUN
    print(f"{args.command}: {'failed' if findings else 'passed'}")
    for line in notices:
        print(f"notice: {line}")
    print(report(args.command, findings))
    return FAIL if findings else PASS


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
