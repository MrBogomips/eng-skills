"""The event of a skill's own run, written by scripts/record_run.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "record_run.py"
MANIFEST = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


def stamp(seconds_ago: float) -> str:
    moment = datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


class RecordRunTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.traces = Path(self._tmp.name) / "traces"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def record(self, *args: str, folder: str | None = "") -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "HARNESS_TRACE_DIR"}
        if folder is not None:
            env["HARNESS_TRACE_DIR"] = folder or str(self.traces)
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env)

    def events(self) -> list[dict]:
        raw = (self.traces / f"{MANIFEST['name']}.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in raw.splitlines()]

    def test_start_prints_a_stamp_that_end_accepts(self) -> None:
        started = self.record("start", "--skill", "delivery")
        self.assertEqual(started.returncode, 0)
        ended = self.record("end", "--skill", "delivery", "--started", started.stdout.strip(), "--outcome", "ok")
        self.assertEqual(ended.returncode, 0)
        [event] = self.events()
        self.assertEqual((event["plugin"], event["version"], event["skill"], event["outcome"]),
                         (MANIFEST["name"], MANIFEST["version"], "delivery", "ok"))
        self.assertNotIn("script", event)
        self.assertEqual(event["start"], started.stdout.strip())

    def test_duration_covers_the_run(self) -> None:
        self.record("end", "--skill", "delivery", "--started", stamp(90), "--outcome", "failed", "--mode", "review")
        [event] = self.events()
        self.assertGreaterEqual(event["duration_ms"], 89_000)
        self.assertLess(event["duration_ms"], 120_000)
        self.assertEqual((event["outcome"], event["mode"]), ("failed", "review"))

    def test_without_the_variable_nothing_is_written(self) -> None:
        for folder in (None, "relative/folder"):
            with self.subTest(folder=folder):
                self.assertEqual(self.record("start", "--skill", "delivery", folder=folder).stdout, "")
                result = self.record("end", "--skill", "delivery", "--started", stamp(1), "--outcome", "ok",
                                     folder=folder)
                self.assertEqual(result.returncode, 0)
                self.assertFalse(self.traces.exists())
                self.assertFalse((Path.cwd() / "relative").exists())

    def test_bad_arguments_write_nothing_and_do_not_fail(self) -> None:
        """A trace never changes the run it describes: a wrong value drops the event and says so."""
        for args in (["--skill", "delivery", "--started", "yesterday", "--outcome", "ok"],
                     ["--skill", "no-such-skill", "--started", stamp(1), "--outcome", "ok"],
                     ["--skill", "../delivery", "--started", stamp(1), "--outcome", "ok"],
                     ["--skill", "delivery", "--started", stamp(1), "--outcome", "passed"],
                     ["--skill", "delivery", "--started", stamp(1), "--outcome", "ok", "--mode", "patient Rossi"],
                     ["--skill", "delivery", "--started", stamp(-60), "--outcome", "ok"]):
            with self.subTest(args=args):
                result = self.record("end", *args)
                self.assertEqual(result.returncode, 0)
                self.assertIn("no trace written", result.stderr)
                self.assertFalse(self.traces.exists())

    def test_a_missing_argument_does_not_fail_the_run(self) -> None:
        self.assertEqual(self.record("end").returncode, 0)

    def test_an_unwritable_folder_changes_nothing(self) -> None:
        blocker = Path(self._tmp.name) / "file"
        blocker.write_text("", encoding="utf-8")
        result = self.record("end", "--skill", "delivery", "--started", stamp(1), "--outcome", "ok",
                             folder=str(blocker / "sub"))
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
