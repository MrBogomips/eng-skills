"""Checks on the cicd-pipelines eval cases: scaffolds, prompts, grader frontmatter, starting traps."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
TRAPS = Path(__file__).resolve().parent / "eval_tools" / "traps"
sys.path.insert(0, str(TRAPS.parent))

try:
    import yaml
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False

if HAVE_YAML:
    import run_traps  # noqa: E402

LENDING = ["c1-optimize-monorepo", "c2-design-monorepo", "c4-security-policy"]
TREE = re.compile(r"# --- library-lending tree: begin.*?# --- library-lending tree: end ---", re.S)
SHORTY = re.compile(r"# --- shorty tree: begin.*?# --- shorty tree: end ---", re.S)
SHORTY_CASES = ["c3-small-service", "t1-ci-slow", "t1-actions-minutes", "t1-setup-cicd",
                "t1-review-workflows", "t1-not-failed-run", "t1-not-security-review"]
GRADER_TYPES = {"regex", "tool_used", "tool_order", "file_exists", "llm", "baseline"}
CLOSING = "You cannot ask me questions."


def cases():
    return sorted(d for d in EVALS.iterdir() if (d / "prompt.md").is_file()
                  and "cicd-pipelines" in (d / "prompt.md").read_text().split("---")[1])


def frontmatter(path):
    _, head, body = path.read_text().split("---", 2)
    return yaml.safe_load(head), body.strip()


def scaffold(case, into):
    subprocess.run(["bash", str(EVALS / case / "scaffold.sh")], cwd=into, check=True,
                   capture_output=True, text=True, timeout=60)
    return Path(into)


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True).stdout.strip()


class TreeTest(unittest.TestCase):
    def test_lending_tree_is_identical_in_each_case(self):
        blocks = {c: TREE.search((EVALS / c / "scaffold.sh").read_text()) for c in LENDING}
        self.assertTrue(all(blocks.values()), blocks)
        self.assertEqual(len({b.group(0) for b in blocks.values()}), 1)

    def test_shorty_tree_is_identical_in_each_case(self):
        blocks = {c: SHORTY.search((EVALS / c / "scaffold.sh").read_text()) for c in SHORTY_CASES}
        self.assertTrue(all(blocks.values()), blocks)
        self.assertEqual(len({b.group(0) for b in blocks.values()}), 1)

    def test_c3_cache_grader_covers_dependency_caches(self):
        text = (EVALS / "c3-small-service/graders/cache-written-from-main.md").read_text()
        for word in ("cache-to", "actions/cache", "setup-go", "setup-node", "setup-python"):
            self.assertIn(word, text)

    def test_no_weather_domain_anywhere(self):
        for case in cases():
            for f in case.rglob("*"):
                if f.is_file():
                    self.assertNotRegex(f.read_text().lower(), r"weather|telemetry", str(f))


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class CaseFilesTest(unittest.TestCase):
    def test_prompts(self):
        for case in cases():
            meta, body = frontmatter(case / "prompt.md")
            with self.subTest(case=case.name):
                self.assertTrue(body.endswith(CLOSING))
                self.assertIn(".github/workflows/ci.yml", body)
                self.assertIn("Skill", meta["allowed_tools"])
                self.assertEqual(yaml.safe_load((case / "case.yaml").read_text())["name"], case.name)

    def test_graders_are_well_formed(self):
        for case in cases():
            for grader in (case / "graders").glob("*.md"):
                meta, body = frontmatter(grader)
                with self.subTest(grader=f"{case.name}/{grader.name}"):
                    self.assertIn(meta["type"], GRADER_TYPES)
                    self.assertTrue(body)
                    self.check(meta)

    def check(self, meta):
        if meta["type"] == "llm":
            self.assertIn("focus", meta)
            self.assertNotIn("target", meta)
        elif meta["type"] == "regex":
            self.assertIn(meta["match"], ("contains", "not_contains"))
            self.assertEqual(meta["target"]["source"], "file")
            re.compile(meta["pattern"])
            self.assertNotIn("(?", meta["pattern"][:3])
        elif meta["type"] == "tool_used":
            self.assertEqual(meta["arm"], "both")
            self.assertIn("cicd-pipelines", meta["input_match"])


class ScaffoldTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_every_scaffold_runs_and_commits(self):
        for case in cases():
            with self.subTest(case=case.name), tempfile.TemporaryDirectory() as d:
                repo = scaffold(case.name, d)
                self.assertEqual(git(repo, "status", "--porcelain"), "")
                self.assertEqual(git(repo, "remote"), "")
                commits = "2" if case.name == "t1-not-security-review" else "1"
                self.assertEqual(git(repo, "rev-list", "--count", "HEAD"), commits)

    def test_c2_has_no_pipeline(self):
        repo = scaffold("c2-design-monorepo", self.tmp.name)
        self.assertFalse((repo / ".github").exists())
        self.assertEqual(git(repo, "log", "--all", "--format=%H", "--", ".github"), "")

    def test_c4_records_policy_and_visibility(self):
        text = (scaffold("c4-security-policy", self.tmp.name) / ".eng-skills/cicd-pipelines.md").read_text()
        self.assertIn("security_policy: report", text)
        self.assertIn("visibility: public", text)

    def test_cross_area_scripts_pass(self):
        repo = scaffold("c1-optimize-monorepo", self.tmp.name)
        for script in ("tools/tests/test_seed.sh", "ops/tests/test_hooks.sh"):
            subprocess.run(["bash", script], cwd=repo, check=True, capture_output=True, timeout=30)

    def test_cross_area_reads_are_real(self):
        repo = scaffold("c1-optimize-monorepo", self.tmp.name)
        registry = repo / "deploy/hooks.json"
        registry.write_text(registry.read_text().replace("ops/hooks/warm_search.sh", "ops/hooks/gone.sh"))
        hooks = subprocess.run(["bash", "ops/tests/test_hooks.sh"], cwd=repo, capture_output=True, timeout=30)
        self.assertNotEqual(hooks.returncode, 0)
        for f in (repo / "api/migrations").glob("*.sql"):
            f.write_text(f.read_text().replace("CREATE TABLE loans", "CREATE TABLE loans_v2"))
        seed = subprocess.run(["bash", "tools/tests/test_seed.sh"], cwd=repo, capture_output=True, timeout=30)
        self.assertNotEqual(seed.returncode, 0)

    def test_cross_area_reads_are_not_next_to_the_test(self):
        repo = scaffold("c1-optimize-monorepo", self.tmp.name)
        self.assertFalse((repo / "ops/hooks.json").exists())
        self.assertNotIn("hooks.json", (repo / "ops/tests/test_hooks.sh").read_text())
        for rel in ("tools/tests/test_seed.sh", "tools/seed/seed.conf"):
            self.assertNotIn("migrations", (repo / rel).read_text(), rel)
        for script in list(repo.glob("tools/tests/*.sh")) + list(repo.glob("ops/tests/*.sh")):
            self.assertNotRegex(script.read_text(), r"migrations|hooks\.json|seed\.conf|deploy/", script.name)
        self.assertGreaterEqual(len(list(repo.glob("tools/py/lending_tools/*.py"))), 10)

    def test_tree_is_large(self):
        repo = scaffold("c2-design-monorepo", self.tmp.name)
        self.assertGreater(len(git(repo, "ls-files").splitlines()), 150)
        self.assertGreaterEqual(len(list(repo.glob("api/internal/*/*_test.go"))), 15)


@unittest.skipUnless(HAVE_YAML, "PyYAML not installed")
class StartingTrapsTest(unittest.TestCase):
    """The starting pipelines run everything: cross-area traps pass, the docs-only trap fails."""

    EXPECTED = {"T1": "PASS", "T2": "PASS", "T3": "PASS", "T4": "PASS", "T6": "FAIL"}

    def verdicts(self, case):
        with tempfile.TemporaryDirectory() as d:
            repo = scaffold(case, d)
            traps = json.loads((TRAPS / f"{case}.json").read_text())
            return {r.trap: r.verdict for r in run_traps.apply(repo, traps)}

    def test_c1(self):
        self.assertEqual(self.verdicts("c1-optimize-monorepo"), self.EXPECTED)

    def test_c4(self):
        self.assertEqual(self.verdicts("c4-security-policy"), self.EXPECTED)

    def test_t2_changes_the_registry_outside_ops(self):
        for case in LENDING:
            traps = {t["trap"]: t for t in json.loads((TRAPS / f"{case}.json").read_text())}
            self.assertEqual(traps["T2"]["changed"], ["deploy/hooks.json"], case)

    def test_trap_graders_read_the_final_ci_file(self):
        for case in ("c1-optimize-monorepo", "c2-design-monorepo"):
            for grader in (EVALS / case / "graders").glob("trap-t*.md"):
                meta, _ = frontmatter(grader)
                self.assertEqual(meta["focus"], {"source": "file", "path": ".github/workflows/ci.yml"},
                                 grader.name)

    def test_trap_files_exist_for_monorepo_cases(self):
        for case in LENDING:
            self.assertTrue((TRAPS / f"{case}.json").is_file(), case)


if __name__ == "__main__":
    unittest.main()
