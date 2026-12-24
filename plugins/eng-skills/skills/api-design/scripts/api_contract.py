#!/usr/bin/env python3
"""Checks and inventory of a project's API and message contracts, driven by its api-design tailoring.

The tailoring file (`.eng-skills/api-design.md` by default) holds the values in its YAML front
matter, one `key: value` line each. The project keeps a copy of this script and runs it in CI, with no plugin installed.

Usage, from the project root:
    python3 api_contract.py [--root DIR] [--config FILE] config      # the tailoring values, as JSON
    python3 api_contract.py [--root DIR] [--config FILE] migrate     # earlier ```api-config block to front matter
    python3 api_contract.py [--root DIR] [--config FILE] [--restore] drift   # contract file = what the code exposes
    python3 api_contract.py [--root DIR] [--config FILE] [--base REF] compat   # no breaking change against base_ref
    python3 api_contract.py [--root DIR] [--config FILE] errors      # error responses in the one format
    python3 api_contract.py [--root DIR] [--config FILE] [--base REF] messages   # published examples unchanged
    python3 api_contract.py [--root DIR] [--config FILE] inventory   # operations, errors, version
    python3 api_contract.py [--root DIR] --contract FILE inventory   # the same, with no tailoring yet

Exit codes: 0 passed, 1 failed, 2 not run (the check could not reach a verdict: missing tool, ref,
tailoring or a generator that did not finish). Each check ends with a YAML block of its findings.
"""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_CONFIG = ".eng-skills/api-design.md"
CONFIG_BLOCK = "api-config"  # the earlier form of the tailoring, which migrate converts
PASSED, FAILED, NOT_RUN = 0, 1, 2
MESSAGE_KEYS = ("messages_path", "base_ref")  # all that `messages` needs: a service may have no HTTP contract
REQUIRED = ("contract_source", "contract_path", "base_ref", "version_policy", "error_media_type")
CHOICES = {
    "contract_source": ("code", "file"),
    "version_policy": ("info-version", "url-path"),
}
METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")
VERSION_PREFIX = re.compile(r"^/v(\d+)(?=/|$)")
OASDIFF_ERR = 3


class ConfigError(Exception):
    """The tailoring file has no front matter or an invalid value."""


class NotRun(Exception):
    """The check could not reach a verdict."""


# --- tailoring file: YAML front matter ------------------------------------------------------------
# The same code is in adr_index.py and api_contract.py: each script stays a single file a project can copy.

_PLAIN = re.compile(r"[A-Za-z0-9_./][A-Za-z0-9_./ +-]*")
_RESERVED = {"true", "false", "yes", "no", "on", "off", "null", "~"}


def split_front_matter(text: str) -> tuple[str | None, str]:
    """(front matter, body); front matter is None when the file does not start with one."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return None, text
    for number in range(1, len(lines)):
        if lines[number].rstrip("\r\n") == "---":
            return "".join(lines[1:number]), "".join(lines[number + 1:])
    return None, text


def _unquote(value: str) -> str:
    if value.startswith("'"):
        end = value.rfind("'")
        return value[1:end].replace("''", "'") if end > 0 else value
    if value.startswith('"'):
        end = value.rfind('"')
        inner = value[1:end] if end > 0 else value[1:]
        return re.sub(r'\\(["\\])', r"\1", inner)
    return re.sub(r"\s+#.*$", "", value).strip()


def parse_front_matter(front: str) -> dict:
    """Top-level `key: value` pairs of a front matter, values as strings; nested lines are skipped."""
    values = {}
    for raw in front.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#") or raw[0] in " \t-":
            continue
        key, sep, value = raw.partition(":")
        if not sep or not re.fullmatch(r"[A-Za-z0-9_-]+", key.strip()):
            raise ConfigError(f"not a key: value line in the front matter: {raw!r}")
        values[key.strip()] = _unquote(value.strip())
    return values


def yaml_scalar(value: str) -> str:
    """The value as a YAML scalar that reads back as the same string."""
    if _PLAIN.fullmatch(value) and value.lower() not in _RESERVED and not value.endswith(" "):
        return value
    return "'" + value.replace("'", "''") + "'"


def _fenced_block(text: str, name: str) -> re.Match | None:
    return re.search(r"```" + re.escape(name) + r"\n(.*?)```\n?", text, re.S)


def read_tailoring(text: str, block: str) -> dict:
    """The keys of a tailoring file's front matter. The earlier fenced-block form is refused."""
    front, _ = split_front_matter(text)
    if front is not None:
        return parse_front_matter(front)
    if _fenced_block(text, block):
        raise ConfigError(f"tailoring file in the earlier form (```{block} block): run the migrate command")
    raise ConfigError("no YAML front matter in the tailoring file")


def migrate_tailoring(text: str, block: str) -> str | None:
    """The file rewritten with its fenced block as front matter, every key, value and comment kept.
    None when there is nothing to migrate (already front matter, or no block)."""
    if split_front_matter(text)[0] is not None:
        return None
    match = _fenced_block(text, block)
    if not match:
        return None
    front = []
    for raw in match.group(1).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            front.append(line)
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ConfigError(f"not a key: value line: {raw!r}")
        comment = re.search(r"\s+(#.*)$", value)
        value = value[:comment.start()] if comment else value
        entry = f"{key.strip()}: {yaml_scalar(value.strip())}"
        front.append(f"{entry}  {comment.group(1)}" if comment else entry)
    body = (text[:match.start()] + text[match.end():]).lstrip("\n")
    body = re.sub(r"\n{3,}", "\n\n", body)
    return "---\n" + "\n".join(front).strip("\n") + "\n---\n\n" + body


def run_migrate(config: Path, block: str) -> int:
    """The migrate command: rewrite a tailoring file of the earlier form in place."""
    try:
        text = config.read_text(encoding="utf-8")
        new = migrate_tailoring(text, block)
        if new is not None:
            with open(config, "w", encoding="utf-8", newline="") as out:
                out.write(new)
    except FileNotFoundError:
        print(f"tailoring file not found: {config}")
        return 2
    except (ConfigError, OSError, UnicodeDecodeError) as error:
        print(f"{config}: {error}")
        return 2
    if new is None:
        print(f"{config}: nothing to migrate (already in front matter form, or no ```{block} block)")
    else:
        print(f"{config}: ```{block} block moved to the YAML front matter, every key and value kept")
    return 0


def parse_config(text: str, command: str = "") -> dict:
    cfg = read_tailoring(text, CONFIG_BLOCK)
    messages_only = command == "config" and cfg.get("messages_path") and not cfg.get("contract_path")
    required = MESSAGE_KEYS if command == "messages" or messages_only else REQUIRED
    missing = [k for k in required if not cfg.get(k)]
    if missing:
        raise ConfigError(f"missing keys: {', '.join(missing)}")
    if required != REQUIRED:
        return cfg
    for key, allowed in CHOICES.items():
        if cfg[key] not in allowed:
            raise ConfigError(f"{key}: {cfg[key]!r} is not one of {', '.join(allowed)}")
    return cfg


# --- findings block -------------------------------------------------------------------------------

def _finding(n: int, severity: str, rule: str, where: str) -> str:
    return (f'  - {{n: {n}, source: check, severity: {severity}, rule: {rule}, where: "{where}", '
            f"waived_by: null}}")


def print_block(findings: list[tuple[str, str, str]], not_run: list[str]) -> None:
    """findings: (severity, rule, where)."""
    print("```yaml")
    if findings:
        print("findings:")
        for n, (severity, rule, where) in enumerate(findings, 1):
            print(_finding(n, severity, rule, where))
    else:
        print("findings: []")
    counts = {s: sum(1 for f in findings if f[0] == s) for s in ("high", "medium", "low")}
    print(f"verdict: {{high: {counts['high']}, medium: {counts['medium']}, low: {counts['low']}}}")
    print(f"not_run: [{', '.join(not_run)}]")
    print("```")


def not_run(check: str, reason: str) -> int:
    print(f"NOT RUN {check}: {reason}")
    print_block([], [check])
    return NOT_RUN


# --- contract helpers -----------------------------------------------------------------------------

def load_contract(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    return json.loads(text), text


def path_line(text: str, key: str) -> int:
    """Line of the first occurrence of a JSON key, 1-based; 1 when not found."""
    needle = json.dumps(key) + ":"
    for i, line in enumerate(text.splitlines(), 1):
        if needle in line.replace('": ', '":'):
            return i
    return 1


def operations(doc: dict):
    for path, item in (doc.get("paths") or {}).items():
        for method in METHODS:
            if isinstance(item, dict) and method in item:
                yield path, method, item[method]


def resolve(doc: dict, node: dict) -> dict:
    ref = node.get("$ref") if isinstance(node, dict) else None
    if not ref or not ref.startswith("#/"):
        return node
    target = doc
    for part in ref[2:].split("/"):
        target = target.get(part, {}) if isinstance(target, dict) else {}
    return target


def major(version: str) -> int | None:
    match = re.match(r"^v?(\d+)", str(version or "").strip())
    return int(match.group(1)) if match else None


# --- compat ---------------------------------------------------------------------------------------

def _is_removal(change: dict) -> bool:
    return change.get("id", "").startswith(("api-removed", "api-path-removed"))


def classify(changes: list[dict], base: dict, head: dict, policy: str) -> tuple[list[dict], list[dict]]:
    """Split the breaking changes (oasdiff level ERR) into blocking and allowed by the version policy."""
    breaking = [c for c in changes if c.get("level", 0) >= OASDIFF_ERR]
    if policy == "info-version":
        b, h = major(base.get("info", {}).get("version")), major(head.get("info", {}).get("version"))
        bumped = b is not None and h is not None and h > b
        return ([], breaking) if bumped else (breaking, [])
    newest = max((int(m.group(1)) for p in (head.get("paths") or {}) if (m := VERSION_PREFIX.match(p))), default=None)
    blocking, allowed = [], []
    for change in breaking:
        m = VERSION_PREFIX.match(change.get("path", ""))
        retired = m is not None and newest is not None and int(m.group(1)) < newest and _is_removal(change)
        (allowed if retired else blocking).append(change)
    return blocking, allowed


def _change_line(change: dict, head_text: str) -> int:
    """Line in the head contract: oasdiff's own when it has one, else the line of the operation's path."""
    source = change.get("revisionSource") or {}
    return int(source.get("line") or path_line(head_text, change.get("path", "")))


def _git_show(root: Path, ref: str, rel: str) -> str | None:
    """Text of rel at ref; None when the file is absent there. NotRun when the ref does not resolve."""
    if shutil.which("git") is None:
        raise NotRun("git not found on PATH")
    probe = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd=root,
                           capture_output=True, text=True)
    if probe.returncode != 0:
        raise NotRun(f"base ref {ref!r} does not resolve: fetch it first "
                     "(in CI, checkout with fetch-depth: 0 or fetch the base branch)")
    shown = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=root, capture_output=True, text=True)
    return shown.stdout if shown.returncode == 0 else None


def compat(root: Path, cfg: dict) -> int:
    check, rel = "contract-compat", cfg["contract_path"]
    head_path = root / rel
    if not head_path.is_file():
        print(f"FAILED {check}: no contract at {rel}")
        print_block([("high", "API-C1", f"{rel}:1")], [])
        return FAILED
    try:
        base_text = _git_show(root, cfg["base_ref"], rel)
    except NotRun as exc:
        return not_run(check, str(exc))
    if base_text is None:
        print(f"PASSED {check}: no contract at {rel} on {cfg['base_ref']}: nothing a consumer relies on yet")
        print_block([], [])
        return PASSED
    tool = shutil.which("oasdiff")
    if tool is None:
        return not_run(check, "oasdiff not found on PATH (install the version the project pins)")
    with tempfile.TemporaryDirectory() as tmp:
        base_path = Path(tmp) / "base.json"
        base_path.write_text(base_text, encoding="utf-8")
        run = subprocess.run([tool, "breaking", str(base_path), str(head_path), "--format", "json"],
                             capture_output=True, text=True)
    if run.returncode != 0:
        return not_run(check, f"oasdiff exited {run.returncode}: {run.stderr.strip()[:300]}")
    try:
        changes = json.loads(run.stdout or "[]") or []
        head_text = head_path.read_text(encoding="utf-8")
        base, head = json.loads(base_text), json.loads(head_text)
    except json.JSONDecodeError as exc:
        return not_run(check, f"unreadable JSON: {exc}")
    blocking, allowed = classify(changes, base, head, cfg["version_policy"])
    for change in allowed:
        print(f"allowed by the version policy ({cfg['version_policy']}): "
              f"{change.get('operation', '')} {change.get('path', '')}: {change.get('text', '')}")
    for change in blocking:
        print(f"BREAKING {change.get('operation', '')} {change.get('path', '')}: {change.get('text', '')} "
              f"[{change.get('id', '')}]")
    verdict = "FAILED" if blocking else "PASSED"
    print(f"{verdict} {check}: {len(blocking)} breaking change(s) not allowed by {cfg['version_policy']}, "
          f"against {cfg['base_ref']}")
    print_block([("high", "API-C2", f"{rel}:{_change_line(c, head_text)}") for c in blocking], [])
    return FAILED if blocking else PASSED


# --- messages -------------------------------------------------------------------------------------

def _git(root: Path, *args: str) -> str | None:
    run = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    return run.stdout if run.returncode == 0 else None


def _form(content: bytes) -> str:
    """The message whatever its layout and key order; 1, 1.0 and true stay different. ValueError when not JSON."""
    return json.dumps(json.loads(content.decode("utf-8-sig")), sort_keys=True)


def _folder(cfg: dict) -> str:
    return posixpath.normpath(cfg["messages_path"])


def _fork(root: Path, cfg: dict, config: str) -> str:
    """The commit the branch started from. NotRun when there is none, or nothing to compare with it."""
    if shutil.which("git") is None:
        raise NotRun("git not found on PATH")
    head = (_git(root, "rev-parse", "HEAD") or "").strip()
    fork = (_git(root, "merge-base", "HEAD", cfg["base_ref"]) or "").strip()
    if not fork:
        raise NotRun(f"no common commit with {cfg['base_ref']!r}: fetch it first (in CI, fetch-depth: 0)")
    read = [_folder(cfg)]  # what the check reads: a change to another file gives it nothing to compare
    if (root / config).resolve().is_relative_to(root.resolve()):
        read.append(config)
    if fork == head and _git(root, "status", "--porcelain", "--", *read) == "":
        raise NotRun(f"HEAD is already in {cfg['base_ref']}: pass --base with an earlier commit or release tag")
    return fork


def _published(root: Path, cfg: dict, config: str, fork: str) -> dict[str, bytes]:
    """Examples at the fork commit, by name inside the folder the tailoring gave then."""
    folder, before = _folder(cfg), _git(root, "show", f"{fork}:./{config}")
    if before and split_front_matter(before)[0] is not None:
        folder = posixpath.normpath(read_tailoring(before, CONFIG_BLOCK).get("messages_path") or folder)
    listed = _git(root, "ls-tree", "-r", "-z", "--name-only", fork, "--", f"{folder}/")
    if listed is None:
        raise NotRun(f"git could not list {folder} at {fork[:9]}")
    found = {}
    for rel in filter(lambda name: name.endswith(".json"), listed.split("\0")):
        shown = subprocess.run(["git", "show", f"{fork}:./{rel}"], cwd=root, capture_output=True)
        if shown.returncode != 0:
            raise NotRun(f"git could not read {rel} at {fork[:9]}")
        found[rel[len(folder) + 1:]] = shown.stdout
    return found


def _changed(name: str, before: bytes, now: dict[str, bytes], retired: set[str]) -> str | None:
    """What happened to a published example that must not have, or None. ValueError when one of the two is not JSON."""
    if name not in now:
        if name in retired:
            print(f"retired: {name}")
            return None
        return f"REMOVED {name}: a message in this form may still be in a queue, or sent by an older release"
    return None if _form(before) == _form(now[name]) else f"CHANGED {name}: put the new form in a file of its own, beside this one"


def messages(root: Path, cfg: dict, config: str = DEFAULT_CONFIG) -> int:
    """Every example the branch started from is still there, with the same content, or retired and gone."""
    check, folder, findings = "message-contract", _folder(cfg), []
    now = {path.relative_to(root / folder).as_posix(): path.read_bytes()
           for path in sorted((root / folder).rglob("*.json"))}
    retired = {name.strip().strip("'\"") for name in cfg.get("messages_retired", "").strip("[]").split(",")} - {""}
    for name, content in now.items():
        try:
            _form(content)
        except ValueError as exc:
            print(f"UNREADABLE {folder}/{name}: {exc}")
            findings.append(("high", "API-M1", f"{folder}/{name}:1"))
    if not now and not retired:
        print(f"no example of a message in {folder}")
        findings.append(("high", "API-M1", f"{folder}:1"))
    try:
        published, missed = _published(root, cfg, config, _fork(root, cfg, config)), []
    except (NotRun, ConfigError) as exc:
        if not findings:
            return not_run(check, str(exc))
        print(f"published examples not compared: {exc}")
        published, missed = {}, [check]
    uncompared = 0
    for name, before in published.items():
        try:
            problem = _changed(name, before, now, retired)
        except ValueError:  # the new one, when it is the one that is not JSON, has its own finding
            print(f"not compared: {name} is not JSON on one side")
            uncompared, missed = uncompared + 1, [check]
            continue
        if problem:
            print(problem)
            findings.append(("high", "API-M2", f"{folder}/{name}:1"))
    print(f"{'FAILED' if findings else 'PASSED'} {check}: published examples: "
          f"{len(published) - uncompared} compared, {uncompared} not compared; "
          f"{len(findings)} finding(s), against {cfg['base_ref']}")
    print_block(findings, missed)
    return FAILED if findings else PASSED


# --- drift ----------------------------------------------------------------------------------------

def _work_tree(root: Path) -> None:
    """NotRun unless git is on the path and root is inside a work tree."""
    if shutil.which("git") is None:
        raise NotRun("git not found on PATH")
    probe = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=root, capture_output=True, text=True)
    if probe.returncode != 0 or probe.stdout.strip() != "true":
        raise NotRun(f"{root} is not inside a git work tree")


def drift(root: Path, cfg: dict, restore: bool = False) -> int:
    """With restore, the contract file is put back as it was before the generate command ran."""
    check, rel = "contract-drift", cfg["contract_path"]
    if cfg["contract_source"] != "code":
        return not_run(check, "contract_source: file is not supported by this version of the check")
    command = cfg.get("generate")
    if not command:
        return not_run(check, "no generate command in the tailoring")
    try:
        _work_tree(root)
    except NotRun as exc:
        return not_run(check, str(exc))
    target = root / rel
    committed = target.read_bytes() if target.is_file() else None
    try:
        return _drift(root, check, rel, command, target, committed)
    finally:
        if restore:
            if committed is None:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(committed)


def _drift(root: Path, check: str, rel: str, command: str, target: Path, committed: bytes | None) -> int:
    run = subprocess.run(command, shell=True, cwd=root, capture_output=True, text=True)
    if run.returncode != 0:
        tail = (run.stdout + run.stderr).strip().splitlines()[-5:]
        return not_run(check, f"generate command exited {run.returncode}: " + " | ".join(tail))
    if not target.is_file():
        print(f"FAILED {check}: the generate command wrote no contract at {rel}")
        print_block([("high", "API-C1", f"{rel}:1")], [])
        return FAILED
    diff = subprocess.run(["git", "diff", "--no-color", "--unified=0", "--", rel], cwd=root,
                          capture_output=True, text=True)
    tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=root, capture_output=True)
    changed = target.read_bytes() != committed or diff.stdout.strip() or tracked.returncode != 0
    if not changed:
        print(f"PASSED {check}: {rel} matches what the code exposes")
        print_block([], [])
        return PASSED
    print(diff.stdout[:4000] if diff.stdout else f"{rel} is not committed")
    first = re.search(r"^@@ -\d+(?:,\d+)? \+(\d+)", diff.stdout, re.M)
    print(f"FAILED {check}: {rel} differs from what the code exposes: commit the regenerated file")
    print_block([("high", "API-C1", f"{rel}:{first.group(1) if first else 1}")], [])
    return FAILED


# --- errors ---------------------------------------------------------------------------------------

def _is_error_status(status: str) -> bool:
    return status == "default" or status[:1] in ("4", "5")


def error_findings(doc: dict, text: str, cfg: dict, rel: str) -> list[tuple[str, str, str, str]]:
    """(severity, rule, where, message) for error responses outside the one format, and a missing code list."""
    media = cfg["error_media_type"]
    found = []
    for path, method, op in operations(doc):
        for status, response in (op.get("responses") or {}).items():
            if not _is_error_status(str(status)):
                continue
            content = (resolve(doc, response) or {}).get("content") or {}
            if media not in content:
                found.append(("medium", "API-S2", f"{rel}:{path_line(text, path)}",
                              f"{method.upper()} {path} {status}: no {media} body "
                              f"(declares {', '.join(content) or 'no body'})"))
    schema_name = cfg.get("error_schema")
    field = cfg.get("error_code_field")
    if schema_name and field:
        schema = (doc.get("components", {}).get("schemas", {}) or {}).get(schema_name)
        prop = resolve(doc, ((schema or {}).get("properties") or {}).get(field) or {})
        if not schema:
            found.append(("medium", "API-S3", f"{rel}:1", f"error schema {schema_name} is not in the contract"))
        elif not prop.get("enum"):
            found.append(("medium", "API-S3", f"{rel}:{path_line(text, schema_name)}",
                          f"error schema {schema_name} lists no codes in {field} (enum)"))
    return found


def errors(root: Path, cfg: dict) -> int:
    check, rel = "error-format", cfg["contract_path"]
    path = root / rel
    if not path.is_file():
        return not_run(check, f"no contract at {rel}")
    try:
        doc, text = load_contract(path)
    except json.JSONDecodeError as exc:
        return not_run(check, f"unreadable JSON: {exc}")
    found = error_findings(doc, text, cfg, rel)
    for _, rule, where, message in found:
        print(f"{rule} {where}: {message}")
    print(f"{'FAILED' if found else 'PASSED'} {check}: {len(found)} finding(s)")
    print_block([(s, r, w) for s, r, w, _ in found], [])
    return FAILED if found else PASSED


# --- inventory ------------------------------------------------------------------------------------

def inventory(root: Path, cfg: dict) -> int:
    rel = cfg["contract_path"]
    path = root / rel
    if not path.is_file():
        print(f"NOT RUN inventory: no contract at {rel}")
        return NOT_RUN
    try:
        doc, text = load_contract(path)
    except json.JSONDecodeError as exc:
        print(f"NOT RUN inventory: {rel} is not JSON ({exc}); this version reads JSON contracts only")
        return NOT_RUN
    print(f"contract: {rel} · OpenAPI {doc.get('openapi', '?')} · contract version: "
          f"{doc.get('info', {}).get('version', '?')}")
    print()
    print("| Method | Path | Operation | Version prefix | Success | Errors | Deprecated | Contract line |")
    print("|---|---|---|---|---|---|---|---|")
    for p, method, op in operations(doc):
        responses = op.get("responses") or {}
        ok = ", ".join(s for s in responses if not _is_error_status(str(s))) or "—"
        errs = ", ".join(
            f"{s} {', '.join((resolve(doc, r) or {}).get('content') or {}) or 'no body'}"
            for s, r in responses.items() if _is_error_status(str(s))
        ) or "—"
        prefix = VERSION_PREFIX.match(p)
        print(f"| {method.upper()} | {p} | {op.get('operationId', '—')} | {prefix.group(0) if prefix else '—'} "
              f"| {ok} | {errs} | {'deprecated' if op.get('deprecated') else '—'} | {rel}:{path_line(text, p)} |")
    return PASSED


COMMANDS = {"drift": drift, "compat": compat, "errors": errors, "messages": messages, "inventory": inventory}
CHECK_IDS = {"drift": "contract-drift", "compat": "contract-compat", "errors": "error-format",
             "messages": "message-contract", "inventory": "inventory"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="project root")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="tailoring file, relative to the root")
    parser.add_argument("--base", help="ref to compare with, instead of the tailoring's base_ref")
    parser.add_argument("--restore", action="store_true",
                        help="drift: put the contract file back as it was (for reviews, which change nothing)")
    parser.add_argument("--contract", help="contract file, relative to the root; lets inventory run with no tailoring")
    parser.add_argument("command", choices=["config", "migrate", *COMMANDS])
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    config = root / args.config
    if args.command == "migrate":
        return run_migrate(config, CONFIG_BLOCK)
    try:
        cfg = parse_config(config.read_text(encoding="utf-8"), args.command)
    except FileNotFoundError:
        cfg_error = f"tailoring file not found: {args.config}"
    except ConfigError as exc:
        cfg_error = f"{args.config}: {exc}"
    else:
        cfg_error = None
    if cfg_error and args.command == "inventory" and args.contract:
        return inventory(root, {"contract_path": args.contract})
    if cfg_error:
        if args.command == "inventory":
            cfg_error += " (pass --contract FILE to list a contract with no tailoring)"
        if args.command == "config":
            print(cfg_error)
            return NOT_RUN
        return not_run(CHECK_IDS[args.command], cfg_error)
    if args.base:
        cfg["base_ref"] = args.base
    if args.command == "config":
        print(json.dumps(cfg, indent=2))
        return PASSED
    if args.command == "drift":
        return drift(root, cfg, restore=args.restore)
    if args.command == "messages":
        return messages(root, cfg, args.config)
    return COMMANDS[args.command](root, cfg)


if __name__ == "__main__":
    try:
        from trace_event import traced
    except ImportError:  # the project's own copy runs alone, untraced
        sys.exit(main())
    sys.exit(traced("api-design", __file__, main))
