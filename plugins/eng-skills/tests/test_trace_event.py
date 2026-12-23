"""Execution traces of the bundled scripts: trace_event.py and the entry points that use it."""

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "adr" / "scripts"))

import trace_event  # noqa: E402

COPIES = sorted(ROOT.glob("skills/*/scripts/trace_event.py"))
START = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$")
MANIFEST = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
ENTRY_POINTS = {
    "adr": ["skills/adr/scripts/adr_index.py"],
    "api-design": ["skills/api-design/scripts/api_contract.py"],
    "cicd-pipelines": ["skills/cicd-pipelines/scripts/ci_metrics.py"],
    "docs-impact": ["skills/docs-impact/scripts/docs_impact.py"],
    "safe-migration": ["skills/safe-migration/scripts/change_plans.py"],
    "test-strategy": ["skills/test-strategy/scripts/skipped_tests.py"],
    "technical-writing": ["skills/technical-writing/scripts/scan_leaks.py",
                          "skills/technical-writing/scripts/check_fidelity.py"],
}


def read_events(folder: Path) -> list[dict]:
    data = (folder / "eng-skills.jsonl").read_bytes()
    assert b"\r" not in data
    return [json.loads(line) for line in data.decode("utf-8").splitlines()]


class CopiesTest(unittest.TestCase):
    def test_every_skill_with_traced_scripts_carries_the_same_copy(self):
        self.assertEqual({p.parent.parent.name for p in COPIES}, set(ENTRY_POINTS))
        texts = {p.read_text(encoding="utf-8") for p in COPIES}
        self.assertEqual(len(texts), 1)


class TracedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self.tmp.name) / "traces" / "nested"
        self.env = {trace_event.TRACE_VAR: str(self.folder)}
        self.script = str(ROOT / "skills" / "adr" / "scripts" / "adr_index.py")

    def tearDown(self):
        self.tmp.cleanup()

    def run_traced(self, main, **kwargs):
        return trace_event.traced("adr", self.script, main, environ=self.env, root=ROOT, **kwargs)

    def test_writes_one_event_with_the_contract_fields(self):
        self.assertEqual(self.run_traced(lambda: 0), 0)
        (event,) = read_events(self.folder)
        self.assertEqual(event["plugin"], MANIFEST["name"])
        self.assertEqual(event["version"], MANIFEST["version"])
        self.assertEqual(event["skill"], "adr")
        self.assertEqual(event["script"], "skills/adr/scripts/adr_index.py")
        self.assertRegex(event["start"], START)
        self.assertIsInstance(event["duration_ms"], int)
        self.assertEqual(event["outcome"], "ok")

    def test_exit_status_to_outcome(self):
        for code, outcome in ((0, "ok"), (None, "ok"), (1, "failed"), (2, "not_run")):
            self.run_traced(lambda code=code: code)
        self.assertEqual([e["outcome"] for e in read_events(self.folder)], ["ok", "ok", "failed", "not_run"])

    def test_custom_outcome(self):
        self.run_traced(lambda: 1, outcome=lambda code: "not_run")
        self.assertEqual(read_events(self.folder)[0]["outcome"], "not_run")

    def test_appends_and_keeps_earlier_events(self):
        self.folder.mkdir(parents=True)
        (self.folder / "eng-skills.jsonl").write_bytes(b'{"plugin": "eng-skills", "keep": true}\n')
        self.run_traced(lambda: 0)
        events = read_events(self.folder)
        self.assertEqual(events[0], {"plugin": "eng-skills", "keep": True})
        self.assertEqual(len(events), 2)

    def test_exceptions_and_system_exit_are_recorded_and_propagate(self):
        def boom():
            raise RuntimeError("x")

        def stop():
            raise SystemExit(2)

        with self.assertRaises(RuntimeError):
            self.run_traced(boom)
        with self.assertRaises(SystemExit):
            self.run_traced(stop)
        self.assertEqual([e["outcome"] for e in read_events(self.folder)], ["failed", "not_run"])

    def test_no_variable_no_file(self):
        for env in ({}, {trace_event.TRACE_VAR: ""}):
            self.assertEqual(trace_event.traced("adr", self.script, lambda: 1, environ=env, root=ROOT), 1)
        self.assertFalse(self.folder.parent.exists())

    def test_relative_folder_is_ignored(self):
        self.env = {trace_event.TRACE_VAR: "relative/traces"}
        self.assertEqual(self.run_traced(lambda: 0), 0)
        self.assertFalse(Path("relative").exists())

    def test_unwritable_place_changes_nothing(self):
        blocker = Path(self.tmp.name) / "file"
        blocker.write_text("x")
        self.env = {trace_event.TRACE_VAR: str(blocker / "below")}
        self.assertEqual(self.run_traced(lambda: 1), 1)

    def test_outside_the_plugin_no_event(self):
        with tempfile.TemporaryDirectory() as other:
            code = trace_event.traced("adr", self.script, lambda: 0, environ=self.env, root=Path(other))
        self.assertEqual(code, 0)
        self.assertFalse(self.folder.exists())


class EntryPointsTest(unittest.TestCase):
    """Each traced script, run as a command, writes one event and keeps its exit status and output."""

    def test_each_script_writes_its_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "traces"
            for skill, scripts in ENTRY_POINTS.items():
                for script in scripts:
                    with self.subTest(script=script):
                        env = {k: v for k, v in os.environ.items() if k != trace_event.TRACE_VAR}
                        plain = subprocess.run([sys.executable, script, "--help"], cwd=ROOT, env=env,
                                               capture_output=True, text=True)
                        env[trace_event.TRACE_VAR] = str(folder)
                        traced = subprocess.run([sys.executable, script, "--help"], cwd=ROOT, env=env,
                                                capture_output=True, text=True)
                        self.assertEqual((plain.returncode, plain.stdout), (traced.returncode, traced.stdout))
                        event = read_events(folder)[-1]
                        self.assertEqual((event["skill"], event["script"]), (skill, script))


if __name__ == "__main__":
    unittest.main()
