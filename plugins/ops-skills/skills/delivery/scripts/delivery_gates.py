#!/usr/bin/env python3
"""Checks the pipeline and the branches against what the delivery tailoring file declares.

Subcommands, run from the project root:

  map     every job named in `gates`, `paths` and `branches` exists in the workflows, the job of a blocking
          gate does not continue on error, a pipeline with jobs declares at least one gate, and the declared
          branches keep a full verification where a release starts (OPS-D1, OPS-D2, OPS-D6, OPS-D13); with a
          `branching` model, the branches fit it, are protected, and are the ones the workflows name
          (OPS-D16, OPS-D17, OPS-D18);
  guard   a change that removes or loosens a blocking gate or a protection carries nothing but the tailoring
          file and the workflows (OPS-D1);
  protection   what GitHub enforces on each declared branch is not weaker than its `protection` (OPS-D16 to
          OPS-D18). It reads with `gh api`, never writes.

Exit status: 0 passed, 1 failed, 2 not run. The last line states the outcome.
Requires Python 3.9+ and PyYAML; `protection` also needs `gh`, signed in.

When the environment variable HARNESS_TRACE_DIR holds the absolute path of a folder, each run appends one
event to `<plugin>.jsonl` there: names, times and the outcome only. The file is copied alone into projects, so
the writer is inline and the plugin's name and version are constants.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from urllib.parse import quote, urlsplit

TAILORING = ".ops-skills/delivery.md"
WORKFLOWS = ".github/workflows"
PASS, FAIL, NOT_RUN = 0, 1, 2
PLUGIN, VERSION = "ops-skills", "0.3.0"  # the plugin's manifest; a unit test keeps them equal
SCRIPT = "skills/delivery/scripts/delivery_gates.py"
TRACE_VARIABLE = "HARNESS_TRACE_DIR"
OUTCOMES = {PASS: "ok", FAIL: "failed", NOT_RUN: "not_run"}
ROLES = ("development", "acceptance", "pre-production", "production", "maintenance")
VERIFICATIONS = ("full", "scoped", "light")
PROMOTION_ROLES = ("pre-production", "production", "maintenance")
MODELS = ("trunk-based", "github-flow", "gitflow", "other")
PULL_REQUEST_EVENTS = ("pull_request", "pull_request_target")
PULL_REQUEST_TYPES = {"opened", "synchronize", "reopened"}  # the ones a workflow gets when it names none
PAGE = 100
CODEOWNERS = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")

try:
    import yaml
except ImportError:  # reported as not run by main()
    yaml = None


class NotRun(Exception):
    """The check cannot run: missing input, missing dependency, unresolved ref."""


class Invalid(Exception):
    """An input exists but cannot be read as declared: the check fails."""


@dataclass(frozen=True)
class Job:
    workflow: str
    line: int
    continue_on_error: bool
    triggers: tuple  # (workflow, events) of every workflow with a job of this identifier
    lenient: tuple = ()  # the workflows where that job has continue-on-error

    @property
    def where(self) -> str:
        return f"{self.workflow}:{self.line}"


@dataclass(frozen=True)
class Gate:
    id: str
    stage: str
    blocking: bool
    rules: frozenset


# ---------------------------------------------------------------- reading


def front_matter(text: str, where: str) -> dict:
    match = re.match(r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(\r?\n|\Z)", text, re.DOTALL)
    if not match:
        return {}
    try:
        data = yaml.safe_load(match.group(1))
    except (yaml.YAMLError, ValueError) as exc:  # ValueError: a date that does not exist
        raise Invalid(f"{where}: front matter is not valid YAML: {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise Invalid(f"{where}: front matter is not a mapping")
    return data


def gates_of(data: dict, where: str) -> dict[str, Gate]:
    gates: dict[str, Gate] = {}
    for i, entry in enumerate(data.get("gates") or []):
        if not isinstance(entry, dict) or not entry.get("id") or not entry.get("stage"):
            raise Invalid(f"{where}: gates[{i}] needs an id and a stage")
        gates[str(entry["id"])] = Gate(
            id=str(entry["id"]),
            stage=str(entry["stage"]),
            blocking=entry.get("blocking") is True,
            rules=frozenset(str(r) for r in entry.get("rules") or []),
        )
    return gates


def path_stages(data: dict, where: str) -> list[str]:
    stages: list[str] = []
    for i, entry in enumerate(data.get("paths") or []):
        if not isinstance(entry, dict) or not isinstance(entry.get("stages", []), list):
            raise Invalid(f"{where}: paths[{i}] needs a list of stages")
        stages += [str(s) for s in entry.get("stages") or []]
    return stages


def branch_findings(data: dict, where: str, jobs: dict) -> list[str]:
    """Findings on the declared `branches`: roles, depth of verification and deferred jobs."""
    declared = data.get("branches") or []
    if not isinstance(declared, list):
        return [f"{where}: branches must be a list of branches (OPS-D6)"]
    findings = []
    for i, entry in enumerate(declared):
        if not isinstance(entry, dict) or not entry.get("name"):
            findings.append(f"{where}: branches[{i}] needs a name (OPS-D6)")
            continue
        name, role, depth = entry["name"], entry.get("role"), entry.get("verification")
        deferred = entry.get("deferred") or []
        if role not in ROLES:
            findings.append(f"{where}: branch {name}: role must be one of {', '.join(ROLES)} (OPS-D6)")
        if depth not in VERIFICATIONS:
            findings.append(f"{where}: branch {name}: verification must be one of {', '.join(VERIFICATIONS)} (OPS-D6)")
        elif role in PROMOTION_ROLES and depth != "full":
            findings.append(f"{where}: branch {name}: a {role} branch is verified in full, not {depth} (OPS-D13)")
        if not isinstance(deferred, list):
            findings.append(f"{where}: branch {name}: deferred must be a list of jobs (OPS-D6)")
            continue
        if deferred and depth != "light":
            findings.append(f"{where}: branch {name}: deferred jobs need verification light (OPS-D6)")
        findings += [f"{where}: branch {name}: deferred job {job} is not in the workflows (OPS-D2)"
                     for job in sorted(map(str, deferred)) if job not in jobs]
    return findings


def job_line(text: str, job: str) -> int:
    for number, line in enumerate(text.splitlines(), start=1):
        if re.match(rf"^\s+['\"]?{re.escape(job)}['\"]?\s*:", line):
            return number
    return 1


def jobs_of(files: dict[str, str]) -> dict[str, Job]:
    jobs: dict[str, Job] = {}
    for rel, text in sorted(files.items()):
        try:
            data = yaml.safe_load(text)
        except (yaml.YAMLError, ValueError) as exc:
            raise Invalid(f"{rel}: not valid YAML: {exc}") from exc
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), dict):
            continue
        for name, body in data["jobs"].items():
            body = body if isinstance(body, dict) else {}
            job = jobs.get(str(name)) or Job(rel, job_line(text, str(name)), body.get("continue-on-error") is True, ())
            lenient = (rel,) if body.get("continue-on-error") is True else ()
            jobs[str(name)] = replace(job, triggers=job.triggers + ((rel, triggers_of(data)),), lenient=job.lenient + lenient)
    return jobs


def triggers_of(workflow: dict) -> dict[str, dict]:
    """The events of a workflow, each with its filters. YAML 1.1 reads the key `on` as true."""
    events = workflow.get("on", workflow.get(True))
    if isinstance(events, dict):
        return {str(name): body if isinstance(body, dict) else {} for name, body in events.items()}
    names = events if isinstance(events, list) else [events] if events else []
    return {str(name): {} for name in names}


# ---------------------------------------------------------------- branching


@dataclass(frozen=True)
class Protection:
    approvals: int
    code_owners: bool


def as_list(value: object) -> list[str]:
    return [str(v) for v in value] if isinstance(value, list) else [str(value)] if value else []


def declared_branches(data: dict) -> list[dict]:
    entries = data.get("branches") or []
    return [e for e in entries if isinstance(e, dict) and e.get("name")] if isinstance(entries, list) else []


def protection_of(entry: dict) -> Protection | None:
    """The declared protection, or None when there is none or its values are of the wrong kind."""
    body = entry.get("protection")
    approvals = body.get("approvals") if isinstance(body, dict) else None
    if isinstance(approvals, bool) or not isinstance(approvals, int) or approvals < 0:
        return None
    owners = body.get("code_owners", False)
    return Protection(approvals, owners) if isinstance(owners, bool) else None


def protection_meant(entry: dict) -> Protection | None:
    """The protection as `guard` compares it: a wrong `code_owners` must not hide the approvals beside it."""
    body = entry.get("protection")
    if isinstance(body, dict):
        entry = {**entry, "protection": {**body, "code_owners": bool(body.get("code_owners"))}}
    return protection_of(entry)


def end_of(entry: dict) -> datetime.date | None:
    """The date in `until`, quoted or not."""
    value = entry.get("until")
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        return None


def is_pattern(name: object) -> bool:
    return re.search(r"[*?\[]", str(name)) is not None


def matches(pattern: str, branch: str) -> bool:
    """GitHub's branch filters: `*` stops at a slash, `**` does not, `?` and `+` repeat what comes before them."""
    if pattern == branch:
        return True
    parts = re.findall(r"\*\*|\*|\[[^\]]*\]|[?+]|.", pattern)
    expression = "".join({"**": "(?:.*)", "*": "(?:[^/]*)"}.get(part) or
                         (part if part in "?+" or part[0] == "[" and len(part) > 1 else re.escape(part))
                         for part in parts)
    try:
        return re.fullmatch(expression, branch) is not None
    except re.error:
        return False


def covers(patterns: list[str], branch: str) -> bool:
    """Whether a list of branch filters selects a branch: the last pattern that matches decides, `!` excludes."""
    chosen = False
    for pattern in patterns:
        if matches(pattern[1:] if pattern.startswith("!") else pattern, branch):
            chosen = not pattern.startswith("!")
    return chosen


def runs_on_pull_requests_to(branch: str, events: dict) -> bool:
    for name in PULL_REQUEST_EVENTS:
        if name not in events:
            continue
        filters = events[name]
        if "types" in filters and not PULL_REQUEST_TYPES & set(as_list(filters["types"])):
            continue
        if covers(as_list(filters["branches"]), branch) if "branches" in filters else \
                not covers(as_list(filters.get("branches-ignore")), branch):
            return True
    return False


def model_findings(data: dict, where: str) -> list[str]:
    body = data["branching"] if isinstance(data["branching"], dict) else {}
    model, branches = body.get("model"), declared_branches(data)
    if model not in MODELS:
        return [f"{where}: branching.model must be one of {', '.join(MODELS)} (OPS-D16)"]
    if not branches:
        return [f"{where}: branching: no branches declared (OPS-D16)"]
    lines = [b["name"] for b in branches if b.get("role") != "maintenance"]
    roles = {str(b.get("role")) for b in branches}
    if model == "other" and not body.get("why"):
        return [f"{where}: branching: model other needs `why` (OPS-D16)"]
    if model == "gitflow" and not {"development", "production"} <= roles:
        return [f"{where}: branching: gitflow needs a development and a production branch (OPS-D16)"]
    if model in ("trunk-based", "github-flow") and len(lines) != 1:
        return [f"{where}: branching: {model} has one long-lived branch besides those in maintenance, "
                f"not {len(lines)}: {', '.join(map(str, lines))} (OPS-D16)"]
    return []


def protection_findings(entry: dict, where: str) -> list[str]:
    name, body = entry["name"], entry.get("protection")
    if not isinstance(body, dict):
        return [f"{where}: branch {name}: no protection declared (OPS-D17)"]
    if not isinstance(body.get("code_owners", False), bool):
        return [f"{where}: branch {name}: protection.code_owners must be true or false (OPS-D18)"]
    declared = protection_of(entry)
    if declared is None:
        return [f"{where}: branch {name}: protection.approvals must be a number, 0 or more (OPS-D18)"]
    if declared.approvals == 0 and not body.get("why"):
        return [f"{where}: branch {name}: a branch with no approval needs `why` in its protection (OPS-D18)"]
    if declared.code_owners and not any(os.path.isfile(path) for path in CODEOWNERS):
        return [f"{where}: branch {name}: code owners have to approve, but there is no CODEOWNERS file (OPS-D18)"]
    return []


def stale_names(data: dict, jobs: dict[str, Job]) -> tuple[list[str], list[str]]:
    """Branches a workflow names and nobody declares: a finding for pull requests, a notice for pushes."""
    names = [str(b["name"]) for b in declared_branches(data)]
    events = {workflow: found for job in jobs.values() for workflow, found in job.triggers}
    findings, notices = [], []
    for workflow, found in sorted(events.items()):
        for event in (*PULL_REQUEST_EVENTS, "merge_group", "push"):
            for pattern in as_list(found.get(event, {}).get("branches")):
                if pattern.startswith("!") or is_pattern(pattern) or "+" in pattern or any(matches(name, pattern) for name in names):
                    continue
                text = f"{workflow}: {event} names the branch {pattern}, which `branches` does not declare"
                if event == "push":
                    notices.append(f"{text}: is it still there?")
                else:
                    findings.append(f"{text} (OPS-D16)")
    return findings, notices


def uncovered_gates(data: dict, jobs: dict[str, Job], gates: dict[str, Gate]) -> tuple[list[str], list[str]]:
    """Blocking gates that never run on the pull requests to a declared branch."""
    findings, notices = [], []
    for gate in gates.values():
        job = jobs.get(gate.stage)
        if not gate.blocking or job is None:
            continue
        events = [found for _, found in job.triggers]
        missed = [str(e["name"]) for e in declared_branches(data)
                  if e.get("role") != "maintenance" and not is_pattern(e["name"])
                  and gate.stage not in as_list(e.get("deferred"))
                  and not any(runs_on_pull_requests_to(str(e["name"]), found) for found in events)]
        if missed and any("workflow_call" in found for found in events):
            notices.append(f"gate {gate.id}: its workflow is called by another: see that it runs on pull requests to "
                           + ", ".join(missed))
            continue
        findings += [f"{job.where}: gate {gate.id} does not run on pull requests to {name} (OPS-D17)"
                     for name in missed]
    return findings, notices


def branching_findings(data: dict, where: str, jobs: dict[str, Job], gates: dict[str, Gate]) -> tuple[list, list]:
    """Returns (findings, notices) on the branching model; nothing when the project declares none."""
    if data.get("branching") is None:
        return [], []
    findings, notices = model_findings(data, where), []
    for entry in declared_branches(data):
        name = entry["name"]
        if not isinstance(name, str):
            findings.append(f"{where}: branch {name}: the name is read as a number or a date: quote it (OPS-D16)")
        findings += protection_findings(entry, where)
        if entry.get("until") is not None and end_of(entry) is None:
            findings.append(f"{where}: branch {name}: until must be a date, YYYY-MM-DD (OPS-D16)")
        if entry.get("role") == "maintenance":
            notices.append(f"branch {name}: its workflows are the ones on that branch, not read here")
            if entry.get("until") is None:
                findings.append(f"{where}: branch {name}: a maintenance branch needs `until`, a date (OPS-D16)")
    for found, told in (stale_names(data, jobs), uncovered_gates(data, jobs, gates)):
        findings, notices = findings + found, notices + told
    return findings, notices


def is_workflow(rel: str) -> bool:
    path = PurePosixPath(rel)
    return str(path.parent) == WORKFLOWS and path.suffix in (".yml", ".yaml")


def worktree_workflows() -> dict[str, str]:
    if not os.path.isdir(WORKFLOWS):
        return {}
    files = {}
    for name in sorted(os.listdir(WORKFLOWS)):
        rel = f"{WORKFLOWS}/{name}"
        if is_workflow(rel) and os.path.isfile(rel):
            with open(rel, encoding="utf-8") as handle:
                files[rel] = handle.read()
    return files


def read_tailoring(path: str) -> str:
    if not os.path.isfile(path):
        raise NotRun(f"no tailoring file at {path}")
    with open(path, encoding="utf-8") as handle:
        return handle.read()


# ---------------------------------------------------------------- git


def git(*args: str) -> str:
    # quotepath: without it a name outside ASCII comes back quoted, and its workflow would be left out
    result = subprocess.run(["git", "-c", "core.quotepath=off", *args], capture_output=True, encoding="utf-8",
                            errors="replace")
    if result.returncode != 0:
        raise NotRun(f"git {' '.join(args)}: {result.stderr.strip() or 'failed'}")
    return result.stdout


def default_base() -> str:
    branch = os.environ.get("GITHUB_BASE_REF")
    return f"origin/{branch}" if branch else "origin/HEAD"


def at_base(base: str, rel: str) -> str | None:
    result = subprocess.run(["git", "show", f"{base}:{rel}"], capture_output=True, encoding="utf-8", errors="replace")
    return result.stdout if result.returncode == 0 else None


def base_workflows(base: str) -> dict[str, str]:
    names = git("ls-tree", "-r", "--name-only", base, "--", WORKFLOWS).splitlines()
    return {rel: at_base(base, rel) or "" for rel in names if is_workflow(rel)}


# ---------------------------------------------------------------- checks


def check_map(tailoring: str) -> tuple[list[str], list[str]]:
    """Returns (findings, notices)."""
    data = front_matter(read_tailoring(tailoring), tailoring)
    workflows = worktree_workflows()
    if not workflows:
        raise NotRun(f"no workflows under {WORKFLOWS}")
    jobs = jobs_of(workflows)
    gates = gates_of(data, tailoring)
    findings = []
    if jobs and not gates:
        findings.append(f"{tailoring}: no gates declared, but the workflows define {len(jobs)} jobs (OPS-D1)")
    for gate in gates.values():
        job = jobs.get(gate.stage)
        if job is None:
            findings.append(f"{tailoring}: gate {gate.id}: no job {gate.stage} in the workflows (OPS-D2)")
        elif gate.blocking and job.continue_on_error:
            findings.append(f"{job.where}: blocking gate {gate.id}: job {gate.stage} has continue-on-error (OPS-D2)")
    for stage in sorted(set(path_stages(data, tailoring))):
        if stage not in jobs:
            findings.append(f"{tailoring}: paths: no job {stage} in the workflows (OPS-D2)")
    more, notices = branching_findings(data, tailoring, jobs, gates)
    return findings + branch_findings(data, tailoring, jobs) + more, notices


def loosenings(old: dict[str, Gate], new: dict[str, Gate], old_jobs: dict[str, Job],
               new_jobs: dict[str, Job]) -> list[str]:
    out = []
    for gate in old.values():
        if not gate.blocking:
            continue
        now = new.get(gate.id)
        if now is None:
            out.append(f"blocking gate {gate.id} removed")
            continue
        if not now.blocking:
            out.append(f"gate {gate.id} no longer blocking")
        if now.stage != gate.stage:
            out.append(f"gate {gate.id} moved from job {gate.stage} to {now.stage}")
        if gate.rules - now.rules:
            out.append(f"gate {gate.id} answers fewer rules: {', '.join(sorted(gate.rules - now.rules))}")
    for gate in new.values():
        before = old.get(gate.id)
        if not gate.blocking or before is None or not before.blocking:
            continue
        job_before, job_now = old_jobs.get(gate.stage), new_jobs.get(gate.stage)
        if job_before is not None and job_now is None:
            out.append(f"gate {gate.id}: job {gate.stage} removed from the workflows")
        elif job_before is not None and (job_now.continue_on_error and not job_before.continue_on_error
                                         or len(job_now.lenient) > len(job_before.lenient)):
            added = [w for w in job_now.lenient if w not in job_before.lenient] or job_now.lenient
            out.append(f"gate {gate.id}: job {gate.stage} now has continue-on-error ({', '.join(added)})")
    return out


def protection_loosenings(old: dict, new: dict) -> list[str]:
    now, out = {str(b["name"]): b for b in declared_branches(new)}, []
    for entry in declared_branches(old):
        name, before = str(entry["name"]), protection_meant(entry)
        if before is None:
            continue
        after = protection_meant(now[name]) if name in now else None
        if after is None:
            out.append(f"protection of branch {name} removed")
            continue
        if after.approvals < before.approvals:
            out.append(f"branch {name}: approvals: {after.approvals} instead of {before.approvals}")
        if before.code_owners and not after.code_owners:
            out.append(f"branch {name}: code owners no longer have to approve")
    if old.get("branching") is not None:
        if new.get("branching") is None:
            out.append("`branching` removed")
        gone = sorted(set(as_list(old.get("required_checks"))) - set(as_list(new.get("required_checks"))))
        out += [f"check {name} no longer required" for name in gone]
    return out


def check_guard(tailoring: str, base: str) -> tuple[list[str], list[str]]:
    """Returns (findings, notices)."""
    head_text = read_tailoring(tailoring)
    try:
        merge_base = git("merge-base", base, "HEAD").strip()
    except NotRun as exc:
        raise NotRun(f"base {base} cannot be resolved; fetch it or pass --base ({exc})") from exc
    base_text = at_base(merge_base, tailoring)
    if base_text is None:
        return [], [f"{tailoring} is new in this change: no gate to compare with"]
    old_data, new_data = front_matter(base_text, f"{base}:{tailoring}"), front_matter(head_text, tailoring)
    old, new = gates_of(old_data, f"{base}:{tailoring}"), gates_of(new_data, tailoring)
    found = loosenings(old, new, jobs_of(base_workflows(merge_base)), jobs_of(worktree_workflows()))
    found += protection_loosenings(old_data, new_data)
    if not found:
        return [], []
    changed = git("diff", "--name-only", "--no-renames", merge_base).splitlines()
    changed += git("ls-files", "--others", "--exclude-standard").splitlines()
    others = sorted({p for p in changed if p != tailoring and not is_workflow(p)})
    if not others:
        return [], [f"{item}: in a change of its own, for the reviewer" for item in found]
    findings = [f"{item} (OPS-D1)" for item in found]
    findings.append("the same change also touches: " + ", ".join(others))
    return findings, []


# ---------------------------------------------------------------- GitHub


class Missing(Exception):
    """GitHub answered that the thing asked for does not exist, or is not visible to this account."""


@dataclass
class Enforced:
    """What GitHub enforces on a branch, whatever the number of rulesets it comes from."""
    pull_request: bool = False
    approvals: int = 0
    code_owners: bool = False
    fresh: bool = False  # a commit after the approval calls for a new one
    checks: frozenset = frozenset()
    no_force: bool = False
    no_delete: bool = False

    def review(self, body: dict, owners: str, stale: str) -> None:
        self.pull_request = True
        self.approvals = max(self.approvals, int(body.get("required_approving_review_count") or 0))
        self.code_owners |= body.get(owners) is True
        self.fresh |= body.get(stale) is True or body.get("require_last_push_approval") is True


def gh(path: str) -> object:
    host = urlsplit(os.environ.get("GITHUB_SERVER_URL", "")).hostname  # set in a workflow run
    try:
        result = subprocess.run(["gh", "api", path, *(["--hostname", host] if host else [])],
                                capture_output=True, text=True)
    except OSError as exc:
        raise NotRun("gh is not installed") from exc
    if result.returncode != 0:
        reason = (result.stderr.strip().splitlines() or ["failed"])[-1]
        raise (Missing if "HTTP 404" in result.stderr else NotRun)(f"gh api {path}: {reason}")
    try:
        return json.loads(result.stdout)
    except ValueError as exc:
        raise NotRun(f"gh api {path}: the answer is not JSON") from exc


def rules_of(repo: str, branch: str) -> list[dict]:
    rules, page = [], 1
    while True:
        try:
            more = gh(f"repos/{repo}/rules/branches/{quote(branch, safe='')}?per_page={PAGE}&page={page}")
        except Missing as exc:
            raise NotRun(str(exc)) from exc
        rules += more
        if len(more) < PAGE:
            return rules
        page += 1


def read_rules(repo: str, branch: str) -> Enforced:
    found = Enforced()
    for rule in rules_of(repo, branch):
        kind, body = rule.get("type"), rule.get("parameters") or {}
        if kind == "pull_request":
            found.review(body, "require_code_owner_review", "dismiss_stale_reviews_on_push")
        elif kind == "required_status_checks":
            found.checks |= {c.get("context") for c in body.get("required_status_checks") or []}
        found.no_force |= kind == "non_fast_forward"
        found.no_delete |= kind == "deletion"
    return found


def add_classic(found: Enforced, body: dict) -> bool:
    """Adds the classic protection of a branch; returns whether administrators are bound by it."""
    if body.get("required_pull_request_reviews"):
        found.review(body["required_pull_request_reviews"], "require_code_owner_reviews", "dismiss_stale_reviews")
    found.checks |= set((body.get("required_status_checks") or {}).get("contexts") or [])
    found.no_force |= (body.get("allow_force_pushes") or {}).get("enabled") is False
    found.no_delete |= (body.get("allow_deletions") or {}).get("enabled") is False
    return (body.get("enforce_admins") or {}).get("enabled") is True


def gaps(name: str, declared: Protection, checks: list[str], found: Enforced) -> list[str]:
    out = []
    if not found.pull_request:
        out.append(f"{name}: a change needs no pull request (OPS-D17)")
    elif found.approvals < declared.approvals:
        out.append(f"{name}: approvals: {found.approvals} required, {declared.approvals} declared (OPS-D18)")
    if found.pull_request and declared.approvals and not found.fresh:
        out.append(f"{name}: an approval survives later commits (OPS-D18)")
    if found.pull_request and declared.code_owners and not found.code_owners:
        out.append(f"{name}: code owners do not have to approve (OPS-D18)")
    out += [f"{name}: check {check} is not required (OPS-D17)" for check in checks if check not in found.checks]
    if not found.no_force:
        out.append(f"{name}: force pushes are allowed (OPS-D17)")
    if not found.no_delete:
        out.append(f"{name}: it can be deleted (OPS-D17)")
    return out


def compare_branch(repo: str, entry: dict, checks: list[str]) -> tuple[list[str], list[str]]:
    """Returns (findings, notices) on one branch. Raises NotRun when what GitHub enforces cannot be read."""
    name, declared = str(entry["name"]), protection_of(entry)
    if declared is None or not isinstance(entry["name"], str):
        raise NotRun("its `protection` is not valid: `approvals` must be a number, 0 or more, `code_owners` true or "
                     "false, and the branch name quoted when it looks like a number")
    if is_pattern(name):  # the rules of a branch that does not exist are the ones it would get
        example = re.sub(r"[*?]+", "x", re.sub(r"\[([^\]])[^\]]*\]\+?", r"\1", name))
        missing = gaps(name, declared, checks, read_rules(repo, example))
        if missing:  # classic protection of a pattern may give what the rulesets do not
            raise NotRun(f"the rulesets alone, asked for {example}, do not give it: " + "; ".join(missing))
        return [], [f"{name}: asked as {example}"]
    try:
        branch = gh(f"repos/{repo}/branches/{quote(name, safe='')}")
    except Missing:
        return [f"{name}: no such branch on GitHub (OPS-D16)"], []
    if branch.get("name", name) != name:  # GitHub redirects the old name of a renamed branch
        return [f"{name}: no such branch on GitHub: it is now {branch['name']} (OPS-D16)"], []
    found, notices = read_rules(repo, name), []
    missing = gaps(name, declared, checks, found)
    if missing and (branch.get("protection") or {}).get("enabled"):
        try:
            if not add_classic(found, gh(f"repos/{repo}/branches/{quote(name, safe='')}/protection")):
                notices.append(f"{name}: administrators are not bound by its classic protection")
        except Missing as exc:
            raise NotRun("its classic protection is read by an administrator only") from exc
        missing = gaps(name, declared, checks, found)
    return missing, notices


def check_protection(tailoring: str, repo: str | None, today: datetime.date) -> tuple[list[str], list[str]]:
    """Returns (findings, notices)."""
    data = front_matter(read_tailoring(tailoring), tailoring)
    branches = [b for b in declared_branches(data) if b.get("protection") is not None]
    if not branches:
        raise NotRun(f"{tailoring} declares no branch with a `protection`")
    if not repo:
        raise NotRun("no repository: pass --repo OWNER/NAME")
    try:
        gh(f"repos/{repo}")
    except Missing as exc:
        raise NotRun(str(exc)) from exc
    findings, unread = [], []
    notices = [f"{b['name']}: no `protection` declared, not compared"
               for b in declared_branches(data) if b not in branches]
    if not data.get("required_checks"):
        notices.append("no `required_checks` declared: the checks GitHub requires are not compared")
    for entry in branches:
        until = end_of(entry)
        if until and until < today:
            findings.append(f"{entry['name']}: kept until {until}, which has passed (OPS-D16)")
        try:
            found, told = compare_branch(repo, entry, as_list(data.get("required_checks")))
        except NotRun as exc:
            unread.append(f"{entry['name']}: not compared: {exc}")
            continue
        findings, notices = findings + found, notices + told
    if unread and not findings:
        raise NotRun("; ".join(unread))
    return findings, notices + unread + ["who may bypass the rules is not read: look at each ruleset's bypass list"]


# ---------------------------------------------------------------- trace


def write_trace(started: float, elapsed_s: float, outcome: str) -> None:
    """Append this run's event in one binary write; a trace that cannot be written is dropped."""
    folder = os.environ.get(TRACE_VARIABLE, "")
    if not folder or not os.path.isabs(folder):  # the variable names an absolute path, or nothing is written
        return
    try:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(started)) + f".{int(started * 1000) % 1000:03d}Z"
        event = {"plugin": PLUGIN, "version": VERSION, "skill": "delivery", "script": SCRIPT, "start": stamp,
                 "duration_ms": int(elapsed_s * 1000), "outcome": outcome}
        os.makedirs(folder, exist_ok=True)
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0)
        fd = os.open(os.path.join(folder, f"{PLUGIN}.jsonl"), flags, 0o644)
        try:
            os.write(fd, (json.dumps(event, separators=(", ", ": ")) + "\n").encode("utf-8"))
        finally:
            os.close(fd)
    except Exception:
        pass


# ---------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    started, clock = time.time(), time.monotonic()
    outcome = "failed"
    try:
        code = run_checks(argv)
        outcome = OUTCOMES.get(code, "failed")
        return code
    except SystemExit:
        outcome = "not_run"
        raise
    finally:
        write_trace(started, time.monotonic() - clock, outcome)


CHECKS = {"map": "delivery-map", "guard": "gate-guard", "protection": "branch-protection"}


def run_checks(argv: list[str] | None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("command", choices=list(CHECKS), help="map: the workflows against the tailoring file; "
                        "guard: this change against its base; protection: GitHub against the tailoring file")
    parser.add_argument("--tailoring", default=TAILORING, help=f"tailoring file (default {TAILORING})")
    parser.add_argument("--base", help="base ref for guard (default origin/$GITHUB_BASE_REF or origin/HEAD)")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"),
                        help="OWNER/NAME for protection (default $GITHUB_REPOSITORY)")
    parser.add_argument("--today", type=datetime.date.fromisoformat, default=datetime.date.today(),
                        help="date for protection to count from (YYYY-MM-DD)")
    args = parser.parse_args(argv)
    check = CHECKS[args.command]
    try:
        if yaml is None:
            raise NotRun("PyYAML is not installed (pip install pyyaml)")
        if args.command == "map":
            findings, notices = check_map(args.tailoring)
        elif args.command == "guard":
            findings, notices = check_guard(args.tailoring, args.base or default_base())
        else:
            findings, notices = check_protection(args.tailoring, args.repo, args.today)
    except NotRun as exc:
        print(f"{check}: not run: {exc}")
        return NOT_RUN
    except Invalid as exc:
        print(f"{check}: failed: {exc}")
        return FAIL
    for line in notices:
        print(f"notice: {line}")
    for line in findings:
        print(f"finding: {line}")
    if findings:
        print(f"{check}: failed: {len(findings)} finding(s)")
        return FAIL
    print(f"{check}: passed")
    return PASS


if __name__ == "__main__":
    sys.exit(main())
