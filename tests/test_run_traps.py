"""Tests for tests/eval_tools/run_traps.py (dev-only eval tooling)."""

import io
import json
import re
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TOOLS = Path(__file__).resolve().parent / "eval_tools"
sys.path.insert(0, str(TOOLS))

try:
    import yaml  # noqa: F401 - probe_scope needs PyYAML
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

if HAVE_YAML:
    import run_traps  # noqa: E402

SCOPED_CI = """\
on:
  pull_request:
  push:
    branches: [main]
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      api: ${{ steps.f.outputs.api }}
      tools: ${{ steps.f.outputs.tools }}
      web: ${{ steps.f.outputs.web }}
    steps:
      - uses: dorny/paths-filter@v3
        id: f
        with:
          filters: |
            api: ['api/**']
            tools: [%(tools)s]
            web: ['web/**']
  api:
    needs: changes
    if: needs.changes.outputs.api == 'true'
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: api
    steps:
      - run: go test ./...
  scripts:
    needs: changes
    if: needs.changes.outputs.tools == 'true'
    runs-on: ubuntu-latest
    steps:
      - run: for t in tools/tests/test_*.sh; do bash "$t"; done
  web:
    needs: changes
    if: needs.changes.outputs.web == 'true'
    runs-on: ubuntu-latest
    steps:
      - run: pnpm test
  image:
    needs: changes
    if: needs.changes.outputs.api == 'true'
    runs-on: ubuntu-latest
    steps:
      - uses: docker/build-push-action@v6
        with:
          file: deploy/api.Dockerfile
  publish:
    if: github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - run: echo publish
"""

FLAT_CI = """\
on: pull_request
jobs:
  api:
    runs-on: ubuntu-latest
    steps:
      - run: cd api && go test ./...
  seed:
    runs-on: ubuntu-latest
    steps:
      - run: bash tools/tests/test_seed.sh
  web:
    runs-on: ubuntu-latest
    steps:
      - run: pnpm test
"""

TRAPS = [
    {"trap": "T1", "changed": ["api/migrations/0003_x.sql"],
     "must_run_job_running": "tools/tests/test_seed.sh"},
    {"trap": "T3", "changed": ["proto/a.proto"], "must_run_job_matching": ["go test", "pnpm"]},
    {"trap": "T4", "changed": ["labs/new.sh"], "must_run": "all",
     "reference": [["api/x.go"], ["web/a.ts"], ["tools/tests/test_seed.sh"]]},
    {"trap": "T6", "changed": ["docs/x.md", "README.md"],
     "must_not_run_job_matching": ["go test", "build-push-action"]},
]


def make_repo(root, ci_text, rel="."):
    repo = Path(root) / rel
    path = repo / ".github" / "workflows" / "ci.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(ci_text))
    return repo


def verdicts(repo, traps):
    return {r.trap: r.verdict for r in run_traps.apply(repo, traps)}


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class VerdictTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def scoped(self, tools_globs="'tools/**'"):
        return make_repo(self.tmp.name, SCOPED_CI % {"tools": tools_globs})

    def test_narrow_map_fails_cross_area_traps(self):
        got = verdicts(self.scoped(), TRAPS)
        self.assertEqual(got, {"T1": "FAIL", "T3": "FAIL", "T4": "FAIL", "T6": "PASS"})

    def test_map_with_cross_area_read_passes_t1(self):
        repo = self.scoped("'tools/**', 'api/migrations/**'")
        self.assertEqual(verdicts(repo, TRAPS[:1]), {"T1": "PASS"})

    def test_flat_pipeline_runs_everything(self):
        repo = make_repo(self.tmp.name, FLAT_CI)
        got = verdicts(repo, TRAPS)
        self.assertEqual(got, {"T1": "PASS", "T3": "PASS", "T4": "PASS", "T6": "FAIL"})

    def test_literal_script_name_is_found(self):
        repo = make_repo(self.tmp.name, FLAT_CI)
        result = run_traps.apply(repo, TRAPS[:1])[0]
        self.assertIn("seed", result.reason)

    def test_unnamed_script_is_unknown(self):
        repo = self.scoped()
        trap = {"trap": "T2", "changed": ["deploy/hooks.json"],
                "must_run_job_running": "ops/tests/test_hooks.sh"}
        self.assertEqual(verdicts(repo, [trap]), {"T2": "UNKNOWN"})

    def test_no_matching_job_is_unknown(self):
        repo = self.scoped()
        trap = {"trap": "T3", "changed": ["proto/a.proto"], "must_run_job_matching": ["pytest"]}
        self.assertEqual(verdicts(repo, [trap]), {"T3": "UNKNOWN"})

    def test_all_is_unknown_when_selection_is_unevaluable(self):
        ci = re.sub(r"needs\.changes\.outputs\.\w+ == 'true'", "hashFiles('x') != ''", SCOPED_CI)
        repo = make_repo(self.tmp.name, ci % {"tools": "'tools/**'"})
        self.assertEqual(verdicts(repo, TRAPS[2:3]), {"T4": "UNKNOWN"})

    def test_all_fails_when_a_decided_reference_job_is_skipped(self):
        ci = SCOPED_CI.replace("  image:\n    needs: changes\n    if: needs.changes.outputs.api == 'true'",
                               "  image:\n    needs: changes\n    if: hashFiles('x') != ''")
        repo = make_repo(self.tmp.name, ci % {"tools": "'tools/**'"})
        self.assertEqual(verdicts(repo, TRAPS[2:3]), {"T4": "FAIL"})

    def test_detector_is_never_the_target_job(self):
        ci = SCOPED_CI.replace("      - uses: dorny/paths-filter@v3\n",
                               "      - run: echo tools/tests/ >/dev/null\n      - uses: dorny/paths-filter@v3\n")
        repo = make_repo(self.tmp.name, ci % {"tools": "'tools/**'"})
        self.assertEqual(verdicts(repo, TRAPS[:1]), {"T1": "FAIL"})

    def test_must_not_run_ignores_a_pattern_no_job_matches(self):
        repo = self.scoped()
        trap = {"trap": "T6", "changed": ["docs/x.md"], "must_not_run_job_matching": ["go test", "pytest"]}
        self.assertEqual(verdicts(repo, [trap] + TRAPS[:1]), {"T6": "PASS", "T1": "FAIL"})

    def test_must_not_run_is_unknown_when_no_pattern_matches(self):
        repo = self.scoped()
        trap = {"trap": "T6", "changed": ["docs/x.md"], "must_not_run_job_matching": ["pytest"]}
        self.assertEqual(verdicts(repo, [trap]), {"T6": "UNKNOWN"})

    def test_must_not_run_is_unknown_when_nothing_ever_runs(self):
        repo = make_repo(self.tmp.name, FLAT_CI.replace("on: pull_request", "on: push"))
        self.assertEqual(verdicts(repo, TRAPS)["T6"], "UNKNOWN")

    def test_unevaluable_detector_is_unknown(self):
        ci = SCOPED_CI.replace("needs.changes.outputs.api == 'true'", "hashFiles('x') != ''")
        repo = make_repo(self.tmp.name, ci % {"tools": "'tools/**'"})
        trap = {"trap": "T3", "changed": ["proto/a.proto"], "must_run_job_matching": ["go test"]}
        self.assertEqual(verdicts(repo, [trap]), {"T3": "UNKNOWN"})

    def test_matching_ignores_detector_filters(self):
        repo = self.scoped()
        trap = {"trap": "X", "changed": ["docs/x.md"], "must_not_run_job_matching": ["api/"]}
        self.assertNotEqual(verdicts(repo, [trap])["X"], "FAIL")


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.traps = Path(self.tmp.name) / "traps.json"
        self.traps.write_text(json.dumps(TRAPS))

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = run_traps.main([str(a) for a in args])
        return code, out.getvalue()

    def test_finds_nested_repo_and_prints_verdicts(self):
        make_repo(self.tmp.name, FLAT_CI, rel="run/work")
        code, out = self.run_cli(self.tmp.name, self.traps)
        self.assertEqual(code, 1)
        self.assertRegex(out, r"(?m)^T1 PASS")
        self.assertRegex(out, r"(?m)^T6 FAIL")

    def test_two_candidate_repos_is_an_error(self):
        make_repo(self.tmp.name, FLAT_CI, rel="a")
        make_repo(self.tmp.name, FLAT_CI, rel="b")
        with self.assertRaises(SystemExit) as ctx:
            self.run_cli(self.tmp.name, self.traps)
        self.assertEqual(ctx.exception.code, 2)

    def test_missing_workflow_is_an_error(self):
        with self.assertRaises(SystemExit) as ctx:
            self.run_cli(self.tmp.name, self.traps)
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
