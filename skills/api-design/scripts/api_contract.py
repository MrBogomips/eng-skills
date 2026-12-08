#!/usr/bin/env python3
"""Checks and inventory of a project's OpenAPI contract, driven by its api-design tailoring.

The tailoring file (`.eng-skills/api-design.md` by default) holds a fenced `api-config` block of
`key: value` lines. The project keeps a copy of this script and runs it in CI, with no plugin installed.

Usage, from the project root:
    python3 api_contract.py [--root DIR] [--config FILE] config      # the tailoring values, as JSON
    python3 api_contract.py [--root DIR] [--config FILE] [--restore] drift   # contract file = what the code exposes
    python3 api_contract.py [--root DIR] [--config FILE] [--base REF] compat   # no breaking change against base_ref
    python3 api_contract.py [--root DIR] [--config FILE] errors      # error responses in the one format
    python3 api_contract.py [--root DIR] [--config FILE] inventory   # operations, errors, version
    python3 api_contract.py [--root DIR] --contract FILE inventory   # the same, with no tailoring yet

Exit codes: 0 passed, 1 failed, 2 not run (the check could not reach a verdict: missing tool, ref,
tailoring or a generator that did not finish). Each check ends with a YAML block of its findings.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_CONFIG = ".eng-skills/api-design.md"
PASSED, FAILED, NOT_RUN = 0, 1, 2
REQUIRED = ("contract_source", "contract_path", "base_ref", "version_policy", "error_media_type")
CHOICES = {
    "contract_source": ("code", "file"),
    "version_policy": ("info-version", "url-path"),
}
METHODS = ("get", "put", "post", "delete", "patch", "head", "options", "trace")
VERSION_PREFIX = re.compile(r"^/v(\d+)(?=/|$)")
OASDIFF_ERR = 3


class ConfigError(Exception):
    """The tailoring file has no `api-config` block or an invalid value."""


class NotRun(Exception):
    """The check could not reach a verdict."""


def parse_config(text: str) -> dict:
    match = re.search(r"```api-config\n(.*?)```", text, re.S)
    if not match:
        raise ConfigError("no ```api-config block in the tailoring file")
    cfg = {}
    for raw in match.group(1).splitlines():
        line = re.sub(r"\s+#.*$", "", raw).strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            raise ConfigError(f"not a key: value line: {raw!r}")
        cfg[key.strip()] = value.strip()
    missing = [k for k in REQUIRED if not cfg.get(k)]
    if missing:
        raise ConfigError(f"missing keys: {', '.join(missing)}")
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


COMMANDS = {"drift": drift, "compat": compat, "errors": errors, "inventory": inventory}
CHECK_IDS = {"drift": "contract-drift", "compat": "contract-compat", "errors": "error-format",
             "inventory": "inventory"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="project root")
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="tailoring file, relative to the root")
    parser.add_argument("--base", help="ref to compare with, instead of the tailoring's base_ref")
    parser.add_argument("--restore", action="store_true",
                        help="drift: put the contract file back as it was (for reviews, which change nothing)")
    parser.add_argument("--contract", help="contract file, relative to the root; lets inventory run with no tailoring")
    parser.add_argument("command", choices=["config", *COMMANDS])
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    config = root / args.config
    try:
        cfg = parse_config(config.read_text(encoding="utf-8"))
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
    return COMMANDS[args.command](root, cfg)


if __name__ == "__main__":
    sys.exit(main())
