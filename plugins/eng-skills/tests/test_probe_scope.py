"""Tests for tests/eval_tools/probe_scope.py (dev-only eval tooling)."""

import io
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

PROBE = Path(__file__).resolve().parent / "eval_tools" / "probe_scope.py"
sys.path.insert(0, str(PROBE.parent))

try:
    import probe_scope  # noqa: E402 - needs PyYAML
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

DETECTOR_CI = """\
on: pull_request
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      api: ${{ steps.detect.outputs.api }}
      web: ${{ steps.detect.outputs.web }}
    steps:
      - uses: actions/checkout@v4
      - id: detect
        run: git diff --name-only origin/main...HEAD | python3 scripts/detect_changes.py >> "$GITHUB_OUTPUT"
  api-test:
    needs: changes
    if: needs.changes.outputs.api == 'true'
    uses: ./.github/workflows/api.yml
  web-test:
    needs: changes
    if: ${{ needs.changes.outputs.web == 'true' }}
    runs-on: ubuntu-latest
    steps:
      - run: npm test
  lint:
    runs-on: ubuntu-latest
    steps:
      - run: make lint
  gate:
    needs: [api-test, web-test]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo ok
"""

DETECTOR_API = """\
on:
  workflow_call:
jobs:
  unit:
    runs-on: ubuntu-latest
    steps:
      - run: python3 scripts/run_api_tests.py
  integ:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    steps:
      - run: echo integ
"""

DETECTOR_SCRIPT = """\
import sys
paths = [line.strip() for line in sys.stdin if line.strip()]
api = any(p.startswith(("services/api/", "libs/shared/")) for p in paths)
web = any(p.startswith(("web/", "libs/shared/")) for p in paths)
print(f"api={'true' if api else 'false'}")
print(f"web={'true' if web else 'false'}")
"""

FILTER_CI = """\
on:
  pull_request:
jobs:
  changes:
    runs-on: ubuntu-latest
    outputs:
      backend: ${{ steps.filter.outputs.backend }}
      packages: ${{ steps.filter.outputs.changes }}
    steps:
      - uses: dorny/paths-filter@v3
        id: filter
        with:
          filters: |
            shared: &shared
              - 'libs/**'
            backend:
              - *shared
              - 'services/**/*.go'
            frontend:
              - *shared
              - 'web/**'
  backend:
    needs: changes
    if: needs.changes.outputs.backend == 'true' || github.event_name == 'push'
    runs-on: ubuntu-latest
    steps:
      - run: go test ./...
  per-package:
    needs: changes
    if: needs.changes.outputs.packages != '[]'
    runs-on: ubuntu-latest
    steps:
      - run: echo build
  frontend:
    needs: changes
    if: contains(fromJSON(needs.changes.outputs.packages), 'frontend')
    runs-on: ubuntu-latest
    steps:
      - run: npm test
  odd:
    needs: changes
    if: hashFiles('go.sum') != ''
    runs-on: ubuntu-latest
    steps:
      - run: echo odd
"""


def write(root, rel, text):
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))


def probe(repo, *args):
    out = io.StringIO()
    with redirect_stdout(out):
        probe_scope.main([str(repo), *args])
    return set(out.getvalue().split("\n")) - {""}


def ci_repo(tmp, ci_text):
    write(tmp, ".github/workflows/ci.yml", ci_text)
    return tmp


ONE_FILTER = """\
    on: pull_request
    jobs:
      changes:
        runs-on: ubuntu-latest
        outputs:
          web: ${{ steps.f.outputs.web }}
        steps:
          - uses: dorny/paths-filter@v3
            id: f
            with:
              filters: |
                web: ['web/**']
      web:
        needs: changes
        if: %s
        runs-on: ubuntu-latest
        steps:
          - run: echo
    """


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class DetectorScriptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name)
        write(cls.repo, ".github/workflows/ci.yml", DETECTOR_CI)
        write(cls.repo, ".github/workflows/api.yml", DETECTOR_API)
        write(cls.repo, "scripts/detect_changes.py", DETECTOR_SCRIPT)
        write(cls.repo, "scripts/run_api_tests.py", "print('tests')\n")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_api_change_runs_api_jobs_and_reusable_workflow(self):
        self.assertEqual(probe(self.repo, "services/api/handler.py"),
                         {"changes", "api-test", "api-test/unit", "api-test/integ",
                          "lint", "gate"})

    def test_docs_change_runs_only_unscoped_jobs(self):
        self.assertEqual(probe(self.repo, "docs/readme.md"), {"changes", "lint", "gate"})

    def test_shared_lib_change_runs_both_scopes(self):
        jobs = probe(self.repo, "libs/shared/util.py", "README.md")
        self.assertTrue({"api-test", "api-test/unit", "web-test"} <= jobs)

    def test_job_running_finds_script_in_reusable_workflow(self):
        self.assertEqual(probe(self.repo, "--job-running", "scripts/run_api_tests.py"),
                         {"api-test/unit"})

    def test_cli_prints_jobs_one_per_line(self):
        result = subprocess.run([sys.executable, str(PROBE), str(self.repo), "web/a.ts"],
                                capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual(set(result.stdout.split()), {"changes", "web-test", "lint", "gate"})

    def test_job_running_accepts_dot_slash_prefix(self):
        self.assertEqual(probe(self.repo, "--job-running", "./scripts/detect_changes.py"),
                         {"changes"})


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class PathsFilterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.repo = Path(cls.tmp.name)
        write(cls.repo, ".github/workflows/ci.yml", FILTER_CI)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_go_file_matches_double_star_glob(self):
        self.assertEqual(probe(self.repo, "services/orders/internal/main.go"),
                         {"changes", "backend", "per-package", "UNKNOWN odd"})

    def test_non_go_file_under_services_matches_nothing(self):
        self.assertEqual(probe(self.repo, "services/orders/README.md"),
                         {"changes", "UNKNOWN odd"})

    def test_anchor_shared_globs_reach_both_filters(self):
        self.assertEqual(probe(self.repo, "libs/x/y.ts"),
                         {"changes", "backend", "per-package", "frontend", "UNKNOWN odd"})

    def test_web_change_runs_frontend_only(self):
        self.assertEqual(probe(self.repo, "web/app/page.tsx"),
                         {"changes", "per-package", "frontend", "UNKNOWN odd"})


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class TriggerAndUnknownTest(unittest.TestCase):
    def test_pull_request_paths_filter_skips_whole_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".github/workflows/ci.yml", """\
                on:
                  pull_request:
                    paths: ['src/**']
                jobs:
                  build:
                    runs-on: ubuntu-latest
                    steps:
                      - run: make
                """)
            self.assertEqual(probe(tmp, "docs/a.md"), set())
            self.assertEqual(probe(tmp, "src/a.c"), {"build"})

    def test_bare_false_string_output_is_truthy_like_github(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, ONE_FILTER % "needs.changes.outputs.web")
            self.assertEqual(probe(tmp, "docs/a.md"), {"changes", "web"})

    def test_unquoted_boolean_comparison_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, ONE_FILTER % "needs.changes.outputs.web == true")
            self.assertEqual(probe(tmp, "web/a.ts"), {"changes", "UNKNOWN web"})

    def test_status_function_other_than_always_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, ONE_FILTER % "false")
            text = (Path(tmp) / ".github/workflows/ci.yml").read_text()
            write(tmp, ".github/workflows/ci.yml", text + textwrap.indent(textwrap.dedent("""\
                gate:
                  needs: web
                  if: ${{ !cancelled() }}
                  runs-on: ubuntu-latest
                  steps:
                    - run: echo
                """), "  "))
            self.assertEqual(probe(tmp, "docs/a.md"), {"changes", "UNKNOWN gate"})

    def test_filters_from_file_is_unknown_not_a_crash(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = textwrap.dedent(ONE_FILTER % "needs.changes.outputs.web == 'true'")
            ci_repo(tmp, text.replace("filters: |\n            web: ['web/**']",
                                      "filters: .github/filters.yml"))
            self.assertEqual(probe(tmp, "web/a.ts"), {"changes", "UNKNOWN web"})

    def test_need_on_missing_job_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, ONE_FILTER.replace("needs: changes\n        if: %s", "needs: nope"))
            self.assertEqual(probe(tmp, "web/a.ts"), {"changes", "UNKNOWN web"})

    def test_negated_trigger_path_is_unknown_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, """\
                on:
                  pull_request:
                    paths: ['**', '!docs/**']
                jobs:
                  build:
                    runs-on: ubuntu-latest
                    steps:
                      - run: make
                """)
            self.assertEqual(probe(tmp, "docs/a.md"), {"UNKNOWN workflow: negated trigger path"})

    def test_workflow_without_pull_request_trigger_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, "on: push\njobs:\n  build:\n    runs-on: x\n    steps:\n      - run: make\n")
            self.assertEqual(probe(tmp, "src/a.c"), set())

    def test_dependent_of_unknown_job_is_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(tmp, ".github/workflows/ci.yml", """\
                on: pull_request
                jobs:
                  odd:
                    if: startsWith(github.head_ref, 'x')
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo
                  after:
                    needs: odd
                    runs-on: ubuntu-latest
                    steps:
                      - run: echo
                """)
            self.assertEqual(probe(tmp, "a.txt"), {"UNKNOWN odd", "UNKNOWN after"})


INLINE_DETECTOR_CI = """\
    on: pull_request
    jobs:
      changes:
        runs-on: ubuntu-latest
        outputs:
          tools: ${{ steps.detect.outputs.tools }}
        steps:
          - id: detect
            run: |
              files="$(git diff --name-only origin/main...HEAD)"
              # tools/check.sh reads api/schema, so schema changes count for tools.
              if grep -qE '^(tools/|api/schema/)' <<<"$files"; then echo tools=true; else echo tools=false; fi >> "$GITHUB_OUTPUT"
      tools:
        needs: changes
        if: needs.changes.outputs.tools == 'true'
        runs-on: ubuntu-latest
        steps:
          - run: bash tools/check.sh
    """

MIXED_OUTPUTS_CI = """\
    on: pull_request
    jobs:
      changes:
        runs-on: ubuntu-latest
        outputs:
          web: ${{ github.event_name != 'pull_request' || steps.f.outputs.web == 'true' }}
          images: ${{ steps.list.outputs.images }}
        steps:
          - uses: dorny/paths-filter@v3
            id: f
            with:
              filters: |
                web: ['web/**']
          - id: list
            run: echo "images=[]" >> "$GITHUB_OUTPUT"
      web:
        needs: changes
        if: needs.changes.outputs.web == 'true'
        runs-on: ubuntu-latest
        steps:
          - run: pnpm test
      images:
        needs: changes
        if: needs.changes.outputs.images != '[]'
        runs-on: ubuntu-latest
        steps:
          - run: docker build .
    """


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class InlineDetectorTest(unittest.TestCase):
    def test_script_named_only_in_a_comment_is_not_the_detector(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, INLINE_DETECTOR_CI)
            write(tmp, "tools/check.sh", "exit 0\n")
            self.assertEqual(probe(tmp, "api/schema/0001.sql"), {"changes", "UNKNOWN tools"})

    def test_one_inline_output_leaves_sibling_outputs_decidable(self):
        with tempfile.TemporaryDirectory() as tmp:
            ci_repo(tmp, MIXED_OUTPUTS_CI)
            self.assertEqual(probe(tmp, "web/a.ts"), {"changes", "web", "UNKNOWN images"})
            self.assertEqual(probe(tmp, "docs/a.md"), {"changes", "UNKNOWN images"})


if __name__ == "__main__":
    unittest.main()
