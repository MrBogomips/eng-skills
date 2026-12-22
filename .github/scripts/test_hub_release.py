"""Tests of the choice of the hub release: python3 -m unittest discover .github/scripts"""

import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

import hub_release

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github" / "workflows" / "ci.yml"


class HubReleaseTest(unittest.TestCase):
    def run_on(self, declaration):
        """(exit status, standard output, standard error) for a plugin with this filierai.yml; None writes no file."""
        with tempfile.TemporaryDirectory() as folder:
            if declaration is not None:
                (Path(folder) / "filierai.yml").write_text(declaration, encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                status = hub_release.main([folder])
            return status, out.getvalue(), err.getvalue()

    def test_contract_0_4_takes_the_release_that_carries_it(self):
        self.assertEqual(self.run_on('# note\ncontract: "0.4"\nprinciples: "0.5"\n')[:2], (0, "v0.3.1\n"))

    def test_contract_0_5_takes_the_release_that_carries_it(self):
        self.assertEqual(self.run_on('contract: "0.5"   # current\n')[:2], (0, "v0.4.0\n"))

    def test_anything_else_fails_and_prints_no_release(self):
        cases = {"unknown": 'contract: "0.6"\n', "longer": 'contract: "0.50"\n', "missing": 'principles: "0.5"\n',
                 "nested": 'skills:\n  contract: "0.5"\n', "empty": "contract:\n", "no file": None,
                 "twice": 'contract: "0.4"\ncontract: "0.5"\n'}
        for name, declaration in cases.items():
            with self.subTest(case=name):
                status, out, err = self.run_on(declaration)
                self.assertEqual((status, out), (1, ""))
                self.assertIn("contract", err)


class WorkflowTest(unittest.TestCase):
    """The workflow must have one conformance step per release, or a chosen release would run nothing."""

    def test_every_release_has_its_conformance_step(self):
        steps = re.findall(r"if: steps\.hub\.outputs\.release == '([^']+)'\n\s+uses: MrBogomips/filierai-hub@[0-9a-f]{40} # (\S+)",
                           CI.read_text(encoding="utf-8"))
        self.assertEqual(sorted(steps), sorted((r, r) for r in hub_release.RELEASES.values()))


if __name__ == "__main__":
    unittest.main()
