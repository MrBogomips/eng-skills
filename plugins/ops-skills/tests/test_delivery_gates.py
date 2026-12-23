"""Tests for skills/delivery/scripts/delivery_gates.py (checks delivery-map, gate-guard and branch-protection)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "delivery" / "scripts" / "delivery_gates.py"

TAILORING = """\
---
security_policy: report
gates:
  - {id: build-and-test, stage: check, blocking: true, rules: [OPS-D1]}
  - {id: sbom, stage: sbom, blocking: false}
paths:
  - {when: ["src/**"], stages: [check]}
---

# delivery
"""

WORKFLOW = """\
name: CI
on:
  pull_request:
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - run: ./check.sh
  sbom:
    runs-on: ubuntu-latest
    continue-on-error: true
    steps:
      - run: echo sbom
"""


def git(root: Path, *args: str) -> str:
    out = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return out.stdout


class Repo:
    """A throwaway git repository with a tailoring file and one workflow."""

    def __init__(self, tailoring: str | None = TAILORING, workflow: str | None = WORKFLOW) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        if tailoring is not None:
            self.write(".ops-skills/delivery.md", tailoring)
        if workflow is not None:
            self.write(".github/workflows/ci.yml", workflow)
        self.write("src/app.txt", "v1\n")
        self.commit("base")
        git(self.root, "checkout", "-q", "-b", "change")

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def delete(self, rel: str) -> None:
        (self.root / rel).unlink()

    def commit(self, message: str) -> None:
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message, "--allow-empty")

    def run(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, capture_output=True, text=True,
                              env={**os.environ, **(env or {})})

    def close(self) -> None:
        self._tmp.cleanup()


class MapTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()

    def tearDown(self) -> None:
        self.repo.close()

    def test_matching_map_passes(self) -> None:
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_gate_on_missing_job_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("stage: check", "stage: build"))
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 1)
        self.assertIn("build", result.stdout)

    def test_path_stage_on_missing_job_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("stages: [check]", "stages: [docs]"))
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 1)
        self.assertIn("docs", result.stdout)

    def test_blocking_gate_that_continues_on_error_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("blocking: false", "blocking: true"))
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 1)
        self.assertIn("continue-on-error", result.stdout)

    def test_jobs_without_gates_fail(self) -> None:
        self.repo.write(".ops-skills/delivery.md", "---\nsecurity_policy: report\n---\n")
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no gates", result.stdout)

    def test_finding_cites_workflow_line(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("blocking: false", "blocking: true"))
        result = self.repo.run("map")
        self.assertIn(".github/workflows/ci.yml:9", result.stdout)

    def test_missing_tailoring_is_not_run(self) -> None:
        self.repo.delete(".ops-skills/delivery.md")
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not run", result.stdout)

    def test_missing_workflows_is_not_run(self) -> None:
        self.repo.delete(".github/workflows/ci.yml")
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 2)

    def test_broken_front_matter_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", "---\ngates: [\n---\n")
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 1)


class BranchesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()

    def tearDown(self) -> None:
        self.repo.close()

    def with_branches(self, *entries: str) -> subprocess.CompletedProcess:
        block = "branches:\n" + "".join(f"  - {e}\n" for e in entries)
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("paths:\n", block + "paths:\n"))
        return self.repo.run("map")

    def test_valid_branches_pass(self) -> None:
        result = self.with_branches("{name: develop, role: development, verification: light, deferred: [sbom]}",
                                    "{name: main, role: production, verification: full}")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_production_lighter_than_full_fails(self) -> None:
        result = self.with_branches("{name: main, role: production, verification: scoped}")
        self.assertEqual(result.returncode, 1)
        self.assertIn("OPS-D13", result.stdout)

    def test_pre_production_lighter_than_full_fails(self) -> None:
        result = self.with_branches("{name: rc, role: pre-production, verification: light}")
        self.assertEqual(result.returncode, 1)
        self.assertIn("OPS-D13", result.stdout)

    def test_unknown_role_and_depth_fail(self) -> None:
        result = self.with_branches("{name: qa, role: staging, verification: deep}")
        self.assertEqual(result.returncode, 1)
        self.assertIn("role must be one of", result.stdout)
        self.assertIn("verification must be one of", result.stdout)

    def test_deferred_job_must_exist(self) -> None:
        result = self.with_branches("{name: develop, role: development, verification: light, deferred: [e2e]}")
        self.assertEqual(result.returncode, 1)
        self.assertIn("deferred job e2e", result.stdout)

    def test_branches_must_be_a_list(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("paths:\n", "branches: main\npaths:\n"))
        result = self.repo.run("map")
        self.assertEqual(result.returncode, 1)
        self.assertIn("branches must be a list", result.stdout)

    def test_deferred_needs_light(self) -> None:
        result = self.with_branches("{name: develop, role: development, verification: scoped, deferred: [sbom]}")
        self.assertEqual(result.returncode, 1)
        self.assertIn("need verification light", result.stdout)


class GuardTest(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Repo()

    def tearDown(self) -> None:
        self.repo.close()

    def guard(self) -> subprocess.CompletedProcess:
        return self.repo.run("guard", "--base", "main")

    def test_code_change_alone_passes(self) -> None:
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("code")
        self.assertEqual(self.guard().returncode, 0)

    def test_gate_removed_with_code_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace(
            "  - {id: build-and-test, stage: check, blocking: true, rules: [OPS-D1]}\n", ""))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("mixed")
        result = self.guard()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("build-and-test", result.stdout)
        self.assertIn("src/app.txt", result.stdout)

    def test_gate_made_non_blocking_with_code_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("blocking: true", "blocking: false", 1))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("mixed")
        self.assertEqual(self.guard().returncode, 1)

    def test_gate_rules_narrowed_with_code_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("rules: [OPS-D1]", "rules: []"))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("mixed")
        self.assertEqual(self.guard().returncode, 1)

    def test_gate_job_continuing_on_error_with_code_fails(self) -> None:
        self.repo.write(".github/workflows/ci.yml", WORKFLOW.replace(
            "  check:\n    runs-on: ubuntu-latest\n",
            "  check:\n    runs-on: ubuntu-latest\n    continue-on-error: true\n"))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("mixed")
        result = self.guard()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("continue-on-error", result.stdout)

    def test_second_job_with_the_identifier_continuing_on_error_fails(self) -> None:
        self.repo.write(".github/workflows/z.yml", WORKFLOW)
        self.repo.commit("two workflows")
        git(self.repo.root, "branch", "-f", "main", "HEAD")
        self.repo.write(".github/workflows/z.yml", WORKFLOW.replace("  check:\n", "  check:\n    continue-on-error: true\n"))
        self.repo.write("src/app.txt", "v2\n")
        result = self.guard()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("z.yml", result.stdout)

    def test_workflow_with_an_accented_name(self) -> None:
        self.repo.delete(".github/workflows/ci.yml")
        self.repo.write(".github/workflows/déploi.yml", WORKFLOW)
        self.repo.commit("renamed")
        git(self.repo.root, "branch", "-f", "main", "HEAD")
        self.repo.write(".github/workflows/déploi.yml", WORKFLOW.replace("  check:\n", "  other:\n"))
        self.assertEqual(self.guard().returncode, 0, "alone, a workflow is not code")
        self.repo.write("src/app.txt", "v2\n")
        self.assertEqual(self.guard().returncode, 1)

    def test_gate_job_removed_with_code_fails(self) -> None:
        self.repo.write(".github/workflows/ci.yml", WORKFLOW.replace(
            "  check:\n    runs-on: ubuntu-latest\n    steps:\n      - run: ./check.sh\n", ""))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("mixed")
        self.assertEqual(self.guard().returncode, 1)

    def test_loosening_alone_passes_with_notice(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("blocking: true", "blocking: false", 1))
        self.repo.commit("loosen alone")
        result = self.guard()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("build-and-test", result.stdout)

    def test_non_blocking_gate_change_with_code_passes(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace(
            "  - {id: sbom, stage: sbom, blocking: false}\n", ""))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("drop optional gate")
        self.assertEqual(self.guard().returncode, 0)

    def test_tightening_with_code_passes(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING.replace("blocking: false", "blocking: true"))
        self.repo.write(".github/workflows/ci.yml", WORKFLOW.replace("    continue-on-error: true\n", ""))
        self.repo.write("src/app.txt", "v2\n")
        self.repo.commit("tighten")
        self.assertEqual(self.guard().returncode, 0)

    def test_unresolved_base_is_not_run(self) -> None:
        result = self.repo.run("guard", "--base", "no-such-ref")
        self.assertEqual(result.returncode, 2)
        self.assertIn("not run", result.stdout)

    def test_tailoring_new_in_change_passes(self) -> None:
        repo = Repo(tailoring=None)
        try:
            repo.write(".ops-skills/delivery.md", TAILORING)
            repo.write("src/app.txt", "v2\n")
            repo.commit("introduce gates")
            self.assertEqual(repo.run("guard", "--base", "main").returncode, 0)
        finally:
            repo.close()


MAIN = "{name: main, role: production, verification: full, protection: {approvals: 1, code_owners: true}}"
OLD = "{name: v2, role: maintenance, verification: full, until: 2027-12-31, protection: {approvals: 1}}"


def branching(model: str = "github-flow", *entries: str, extra: str = "") -> str:
    block = f"required_checks: [check]\nbranching: {{model: {model}{extra}}}\nbranches:\n"
    block += "".join(f"  - {e}\n" for e in entries or (MAIN, OLD))
    return TAILORING.replace("paths:\n", block + "paths:\n")


class BranchingTest(unittest.TestCase):
    """The branching model and the protections, as far as the repository alone can tell."""

    def setUp(self) -> None:
        self.repo = Repo(branching())
        self.repo.write(".github/CODEOWNERS", "* @team/maintainers\n")

    def tearDown(self) -> None:
        self.repo.close()

    def map(self, tailoring: str | None = None, workflow: str | None = None) -> subprocess.CompletedProcess:
        if tailoring is not None:
            self.repo.write(".ops-skills/delivery.md", tailoring)
        if workflow is not None:
            self.repo.write(".github/workflows/ci.yml", workflow)
        return self.repo.run("map")

    def fails(self, words: str, tailoring: str | None = None, workflow: str | None = None) -> None:
        result = self.map(tailoring, workflow)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(words, result.stdout)

    def test_declared_model_passes(self) -> None:
        result = self.map()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("notice: branch v2: its workflows are the ones on that branch", result.stdout)

    def test_unknown_model_fails(self) -> None:
        self.fails("branching.model must be one of", branching("feature-branches"))

    def test_other_needs_a_reason(self) -> None:
        self.fails("needs `why`", branching("other"))
        self.assertEqual(self.map(branching("other", extra=", why: one branch for each customer")).returncode, 0)

    def test_github_flow_has_one_line_of_development(self) -> None:
        self.fails("one long-lived branch", branching(
            "github-flow", MAIN, "{name: develop, role: development, verification: scoped, protection: {approvals: 1}}"))

    def test_gitflow_needs_a_development_branch(self) -> None:
        self.fails("gitflow needs", branching("gitflow", MAIN))

    def test_model_without_branches_fails(self) -> None:
        self.fails("no branches declared", TAILORING.replace("paths:\n", "branching: {model: trunk-based}\npaths:\n"))

    def test_branch_without_protection_fails(self) -> None:
        self.fails("branch main: no protection", branching("github-flow", "{name: main, role: production, verification: full}"))

    def test_approvals_are_a_number(self) -> None:
        self.fails("approvals must be", branching("github-flow", MAIN.replace("approvals: 1", "approvals: yes")))

    def test_no_approval_needs_a_reason(self) -> None:
        alone = "{name: main, role: production, verification: full, protection: {approvals: 0%s}}"
        self.fails("needs `why`", branching("github-flow", alone % ""))
        self.assertEqual(self.map(branching("github-flow", alone % ", why: one maintainer")).returncode, 0)

    def test_code_owners_need_their_file(self) -> None:
        self.repo.delete(".github/CODEOWNERS")
        self.fails("no CODEOWNERS file")

    def test_maintenance_branch_is_verified_in_full(self) -> None:
        self.fails("verified in full", branching("github-flow", MAIN, OLD.replace("full", "scoped")))

    def test_maintenance_branch_needs_an_end(self) -> None:
        self.fails("needs `until`", branching("github-flow", MAIN, OLD.replace("until: 2027-12-31, ", "")))

    def on(self, events: str) -> subprocess.CompletedProcess:
        return self.map(workflow=WORKFLOW.replace("  pull_request:\n", events))

    def test_workflow_naming_a_branch_that_is_gone_fails(self) -> None:
        self.fails("ci.yml: pull_request names the branch develop", workflow=WORKFLOW.replace(
            "  pull_request:\n", "  pull_request:\n    branches: [develop, main]\n"))

    def test_a_repeated_character_is_a_pattern(self) -> None:
        result = self.on("  pull_request:\n    branches: [main, 'release/1+']\n")
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_other_events_naming_an_undeclared_branch(self) -> None:
        result = self.on("  pull_request:\n  push:\n    branches: [gh-pages, main]\n")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("notice: .github/workflows/ci.yml: push names the branch gh-pages", result.stdout)
        result = self.on("  pull_request:\n  workflow_run:\n    branches: [fix]\n")
        self.assertNotIn("branch fix", result.stdout)

    def test_same_job_in_two_workflows(self) -> None:
        self.repo.write(".github/workflows/a-deploy.yml", WORKFLOW.replace(
            "  pull_request:\n", "  push:\n    branches: [develop]\n"))
        result = self.map()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("a-deploy.yml: push names the branch develop", result.stdout)

    def test_branch_filters_follow_github(self) -> None:
        for pattern, branch, runs in (("*", "release/1", False), ("**", "release/1", True), ("mai?", "main", False),
                                      ("v[0-9]+", "v12", True), ("mainx?", "main", True), ("release/*", "release/1", True),
                                      ("main", "main", True), ("a.b", "axb", False)):
            for key, expected in (("branches", runs), ("branches-ignore", not runs)):
                with self.subTest(pattern=pattern, branch=branch, key=key):
                    self.repo.write(".ops-skills/delivery.md", branching("github-flow", MAIN.replace("main", branch)))
                    result = self.on(f"  pull_request:\n    {key}: ['{pattern}']\n")
                    self.assertEqual("does not run on pull requests" not in result.stdout, expected, result.stdout)

    def test_excluded_branch_is_not_covered(self) -> None:
        result = self.on("  pull_request:\n    branches: ['**', '!main']\n")
        self.assertIn("does not run on pull requests to main", result.stdout)

    def test_pull_request_types(self) -> None:
        self.assertEqual(self.on("  pull_request:\n    types: [closed]\n").returncode, 1)
        self.assertEqual(self.on("  pull_request:\n    types: [opened, synchronize]\n").returncode, 0)
        self.assertEqual(self.on("  pull_request_target:\n").returncode, 0)

    def test_deferred_gate_need_not_run_on_its_branch(self) -> None:
        light = "{name: develop, role: development, verification: light, deferred: [check], protection: {approvals: 1}}"
        text = branching("gitflow", light, MAIN)
        self.assertEqual(self.map(text, WORKFLOW.replace("  pull_request:\n", "  pull_request:\n    branches: [main]\n")
                                  ).returncode, 0)

    def test_values_of_the_wrong_kind_are_findings(self) -> None:
        self.fails("quote it", branching("github-flow", MAIN.replace("name: main", "name: 1.10")))
        self.fails("code_owners must be true or false", branching("github-flow", MAIN.replace("true", '"true"')))
        self.fails("role must be one of", branching("github-flow", MAIN.replace("production", "[production]")))
        for value in ("2027-09-31", "soon"):
            with self.subTest(until=value):
                result = self.map(branching("github-flow", MAIN, OLD.replace("2027-12-31", value)))
                self.assertEqual(result.returncode, 1)
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn("delivery-map: failed", result.stdout)
        for value in ('"2027-12-31"', "2027-12-31 00:00:00"):
            with self.subTest(until=value):
                self.assertEqual(self.map(branching("github-flow", MAIN, OLD.replace("2027-12-31", value))).returncode, 0)

    def test_branch_the_gate_never_runs_on_fails(self) -> None:
        self.fails("gate build-and-test does not run on pull requests to main", workflow=WORKFLOW.replace(
            "  pull_request:\n", "  pull_request:\n    branches: [v2]\n"))

    def test_gate_with_no_pull_request_trigger_fails(self) -> None:
        self.fails("does not run on pull requests to main", workflow=WORKFLOW.replace("  pull_request:\n", "  push:\n"))

    def test_triggers_as_a_list_and_patterns_pass(self) -> None:
        self.assertEqual(self.map(workflow=WORKFLOW.replace("on:\n  pull_request:\n", "on: [pull_request]\n")).returncode, 0)
        result = self.map(workflow=WORKFLOW.replace("  pull_request:\n", "  pull_request:\n    branches: ['m*', 'v[0-9]', '!x']\n"))
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_called_workflow_is_not_judged(self) -> None:
        result = self.on("  workflow_call:\n")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("notice: gate build-and-test: its workflow is called by another", result.stdout)

    def test_merge_queue_does_not_replace_the_pull_request(self) -> None:
        self.assertEqual(self.on("  merge_group:\n  pull_request:\n    branches: [v2]\n").returncode, 1)

    def test_ignored_branch_is_not_covered(self) -> None:
        self.fails("does not run on pull requests to main", workflow=WORKFLOW.replace(
            "  pull_request:\n", "  pull_request:\n    branches-ignore: [main]\n"))

    def test_nothing_changes_without_a_model(self) -> None:
        self.assertEqual(self.map(TAILORING).returncode, 0)

    def test_loosened_protection_with_code_fails_the_guard(self) -> None:
        self.repo.commit("owners")
        git(self.repo.root, "branch", "-f", "main", "HEAD")
        for change in (branching("github-flow", MAIN.replace("approvals: 1", "approvals: 0, why: hurry"), OLD),
                       branching("github-flow", MAIN.replace(", code_owners: true", ""), OLD),
                       branching("github-flow", MAIN),
                       branching().replace("branching: {model: github-flow}\n", ""),
                       branching().replace("required_checks: [check]", "required_checks: []")):
            with self.subTest(change=change):
                self.repo.write(".ops-skills/delivery.md", change)
                self.repo.write("src/app.txt", "v2\n")
                result = self.repo.run("guard", "--base", "main")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)

    def test_approvals_lowered_beside_a_wrong_code_owners(self) -> None:
        for value in ("", '"true"', "1"):
            wrong = MAIN.replace("approvals: 1, code_owners: true", f"approvals: 2, code_owners: {value}")
            self.repo.write(".ops-skills/delivery.md", branching("github-flow", wrong))
            self.repo.commit("wrong value")
            git(self.repo.root, "branch", "-f", "main", "HEAD")
            self.repo.write("src/app.txt", f"v{value}\n")
            self.assertEqual(self.repo.run("guard", "--base", "main").returncode, 0)
            for change in (wrong.replace("approvals: 2", "approvals: 0"), wrong[:wrong.index(", protection")] + "}"):
                with self.subTest(value=value, change=change):
                    self.repo.write(".ops-skills/delivery.md", branching("github-flow", change))
                    result = self.repo.run("guard", "--base", "main")
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)


FAKE_GH = """\
#!/bin/sh
# gh api <path>: answers from the file named after the path; a missing file is the error GitHub gives.
file="$FAKE_GH/$(printf %s "$2" | tr '/%' '__').json"
[ -f "$file" ] && exec cat "$file"
[ -f "$FAKE_GH/error" ] && { cat "$FAKE_GH/error" >&2; exit 1; }
printf '%s\\n' "$*" >> "$FAKE_GH/calls"
echo "gh: Not Found (HTTP 404)" >&2
exit 1
"""
RULES = [
    {"type": "deletion"}, {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {"required_approving_review_count": 1, "require_code_owner_review": True,
                                            "require_last_push_approval": True, "dismiss_stale_reviews_on_push": False}},
    {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": "check"}]}},
]
CLASSIC = {
    "required_pull_request_reviews": {"required_approving_review_count": 1, "require_code_owner_reviews": True,
                                      "dismiss_stale_reviews": True},
    "required_status_checks": {"contexts": ["check"]},
    "allow_force_pushes": {"enabled": False}, "allow_deletions": {"enabled": False}, "enforce_admins": {"enabled": False},
}


@unittest.skipIf(os.name == "nt", "the stand-in for gh is a shell script")
class ProtectionTest(unittest.TestCase):
    """What GitHub enforces against what the tailoring declares."""

    def setUp(self) -> None:
        self.repo = Repo(branching("github-flow", MAIN))
        self._tmp = tempfile.TemporaryDirectory()
        self.bin = Path(self._tmp.name)
        (self.bin / "gh").write_text(FAKE_GH, encoding="utf-8")
        (self.bin / "gh").chmod(0o755)
        self.answer("repos/o/r", {"name": "r"})
        self.branch("main", RULES)

    def tearDown(self) -> None:
        self.repo.close()
        self._tmp.cleanup()

    def answer(self, path: str, data: object) -> None:
        (self.bin / (path.replace("/", "_").replace("%", "_") + ".json")).write_text(json.dumps(data), encoding="utf-8")

    def branch(self, name: str, rules: list, classic: bool = False) -> None:
        self.answer(f"repos/o/r/branches/{name}", {"name": name, "protection": {"enabled": classic}})
        self.answer(f"repos/o/r/rules/branches/{name}?per_page=100&page=1", rules)

    def check(self, *args: str, **extra: str) -> subprocess.CompletedProcess:
        env = {"PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}", "FAKE_GH": str(self.bin),
               "GITHUB_SERVER_URL": "", **extra}
        return self.repo.run("protection", "--repo", "o/r", "--today", "2026-12-23", *args, env=env)

    def fails(self, *words: str) -> None:
        result = self.check()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        for word in words:
            self.assertIn(word, result.stdout)

    def test_matching_rules_pass(self) -> None:
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("who may bypass", result.stdout)

    def test_nothing_applied_fails(self) -> None:
        self.branch("main", [])
        self.fails("main: a change needs no pull request", "main: force pushes are allowed", "main: it can be deleted",
                   "main: check check is not required")

    def test_weaker_rules_fail(self) -> None:
        weak = json.loads(json.dumps(RULES))
        weak[2]["parameters"].update(required_approving_review_count=0, require_code_owner_review=False,
                                     require_last_push_approval=False)
        self.branch("main", weak)
        self.fails("main: approvals: 0 required, 1 declared", "main: code owners do not have to approve",
                   "main: an approval survives later commits")

    def test_two_rulesets_add_up(self) -> None:
        self.branch("main", RULES[:2] + RULES[3:] + [
            {"type": "pull_request", "parameters": {"required_approving_review_count": 1}},
            {"type": "pull_request", "parameters": {"required_approving_review_count": 0, "require_code_owner_review": True,
                                                    "dismiss_stale_reviews_on_push": True}}])
        self.assertEqual(self.check().returncode, 0)

    def test_classic_protection_is_read(self) -> None:
        self.branch("main", [], classic=True)
        self.answer("repos/o/r/branches/main/protection", CLASSIC)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("administrators are not bound", result.stdout)

    def test_classic_protection_that_cannot_be_read_is_not_run(self) -> None:
        self.branch("main", [], classic=True)
        result = self.check()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("administrator", result.stdout)

    def test_unreadable_branch_does_not_hide_a_finding(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching())
        self.branch("main", [], classic=True)
        self.branch("v2", [])
        self.fails("v2: a change needs no pull request", "notice: main: not compared")

    def test_missing_branch_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching())
        self.fails("v2: no such branch on GitHub")

    def test_pattern_is_asked_with_an_example(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching(
            "github-flow", MAIN, OLD.replace("name: v2", 'name: "release/*"')))
        self.answer("repos/o/r/rules/branches/release_2Fx?per_page=100&page=1", RULES)
        self.assertEqual(self.check().returncode, 0, self.check().stdout)
        self.answer("repos/o/r/rules/branches/release_2Fx?per_page=100&page=1", [])  # classic rules may cover it
        self.assertEqual(self.check().returncode, 2, self.check().stdout)

    def test_pattern_with_a_class_is_asked_with_one_of_it(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching(
            "github-flow", MAIN, OLD.replace("name: v2", 'name: "v[0-9]+/*"')))
        self.answer("repos/o/r/rules/branches/v0_2Fx?per_page=100&page=1", RULES)
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    def test_renamed_branch_is_missing(self) -> None:
        self.answer("repos/o/r/branches/main", {"name": "trunk", "protection": {"enabled": False}})
        self.fails("main: no such branch on GitHub", "trunk")

    def test_rules_on_a_second_page_count(self) -> None:
        self.answer("repos/o/r/rules/branches/main?per_page=100&page=1", [{"type": "creation"}] * 100)
        self.answer("repos/o/r/rules/branches/main?per_page=100&page=2", RULES)
        self.assertEqual(self.check().returncode, 0, self.check().stdout)

    def test_refused_or_broken_answers_are_not_run(self) -> None:
        (self.bin / "repos_o_r_rules_branches_main?per_page=100&page=1.json").write_text("<html>", encoding="utf-8")
        self.assertEqual(self.check().returncode, 2)
        self.branch("main", [], classic=True)
        (self.bin / "error").write_text("gh: Resource not accessible by integration (HTTP 403)\n", encoding="utf-8")
        self.assertEqual(self.check().returncode, 2)
        (self.bin / "error").unlink()
        (self.bin / "repos_o_r_rules_branches_main?per_page=100&page=1.json").unlink()
        result = self.check()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)

    def test_classic_protection_that_lets_through_fails(self) -> None:
        self.branch("main", [], classic=True)
        self.answer("repos/o/r/branches/main/protection",
                    {**CLASSIC, "allow_force_pushes": {"enabled": True}, "allow_deletions": {"enabled": True}})
        self.fails("main: force pushes are allowed", "main: it can be deleted")

    def test_another_server_is_asked(self) -> None:
        (self.bin / "repos_o_r.json").unlink()
        self.assertEqual(self.check(GITHUB_SERVER_URL="https://git.example.com").returncode, 2)
        self.assertIn("--hostname git.example.com", (self.bin / "calls").read_text(encoding="utf-8"))

    def test_what_is_not_declared_is_said(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching(
            "gitflow", MAIN, "{name: develop, role: development, verification: scoped}").replace(
            "required_checks: [check]\n", ""))
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("notice: no `required_checks` declared", result.stdout)
        self.assertIn("notice: develop: no `protection` declared", result.stdout)

    def test_number_as_a_name_is_not_compared(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching("github-flow", MAIN.replace("name: main", "name: 1.10")))
        self.branch("1.1", RULES)
        self.assertEqual(self.check().returncode, 2)

    def test_branch_past_its_end_fails(self) -> None:
        self.repo.write(".ops-skills/delivery.md", branching("github-flow", MAIN, OLD.replace("2027-12-31", "2026-11-30")))
        self.branch("v2", RULES)
        self.fails("v2: kept until 2026-11-30, which has passed")

    def test_unreachable_repository_is_not_run(self) -> None:
        for path in self.bin.glob("*.json"):
            path.unlink()
        self.assertEqual(self.check().returncode, 2)

    def test_nothing_declared_is_not_run(self) -> None:
        self.repo.write(".ops-skills/delivery.md", TAILORING)
        self.assertEqual(self.check().returncode, 2)

    def test_missing_gh_is_not_run(self) -> None:
        result = self.repo.run("protection", "--repo", "o/r", env={"PATH": "/nonexistent"})
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)


class FrontMatterTest(unittest.TestCase):
    def test_unknown_fields_are_ignored(self) -> None:
        repo = Repo(tailoring=TAILORING.replace("security_policy: report", "security_policy: report\nowner: x"))
        try:
            self.assertEqual(repo.run("map").returncode, 0)
        finally:
            repo.close()

    def test_workflow_yaml_on_key_does_not_break_parsing(self) -> None:
        workflow = textwrap.dedent(WORKFLOW).replace("on:\n  pull_request:\n", "on: [push, pull_request]\n")
        repo = Repo(workflow=workflow)
        try:
            self.assertEqual(repo.run("map").returncode, 0)
        finally:
            repo.close()


if __name__ == "__main__":
    unittest.main()
