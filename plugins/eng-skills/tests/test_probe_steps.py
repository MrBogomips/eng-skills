"""Tests for tests/eval_tools/probe_steps.py (stdlib only, no PyYAML needed)."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent / "eval_tools"))

import probe_steps  # noqa: E402


class ScriptEnvTest(unittest.TestCase):
    def test_detector_scripts_get_a_minimal_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp, "ci", "detect.py")
            script.parent.mkdir()
            script.write_text("import os\nprint('token=' + os.environ.get('PROBE_TEST_TOKEN', 'absent'))\n"
                              "print('event=' + os.environ['GITHUB_EVENT_NAME'])\n", encoding="utf-8")
            with mock.patch.dict("os.environ", {"PROBE_TEST_TOKEN": "s3cret"}):
                outputs = probe_steps.script_outputs({"run": "python3 ci/detect.py"}, Path(tmp), ["a.txt"])
        self.assertEqual(outputs, {"token": "absent", "event": "pull_request"})


if __name__ == "__main__":
    unittest.main()
