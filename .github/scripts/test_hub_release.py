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

    def test_the_known_contract_takes_the_release_that_carries_it(self):
        self.assertEqual(self.run_on('# note\ncontract: "0.5"   # current\nprinciples: "0.5"\n')[:2], (0, "v0.4.1\n"))

    def test_anything_else_fails_and_prints_no_release(self):
        cases = {"older": 'contract: "0.4"\n', "newer": 'contract: "0.6"\n', "longer": 'contract: "0.50"\n',
                 "missing": 'principles: "0.5"\n', "nested": 'skills:\n  contract: "0.5"\n', "empty": "contract:\n", "no file": None,
                 "twice": 'contract: "0.5"\ncontract: "0.5"\n'}
        for name, declaration in cases.items():
            with self.subTest(case=name):
                status, out, err = self.run_on(declaration)
                self.assertEqual((status, out), (1, ""))
                self.assertIn("contract", err)


class WorkflowTest(unittest.TestCase):
    """The workflow must run the release the script chooses, for every plugin."""

    def setUp(self):
        self.workflow = CI.read_text(encoding="utf-8")

    def test_every_hub_step_pins_the_known_release(self):
        pins = re.findall(r"uses: MrBogomips/filierai-hub@(\S+) # (\S+)", self.workflow)
        self.assertEqual(len(pins), self.workflow.count("uses: MrBogomips/filierai-hub@"))
        self.assertEqual(len(set(pins)), 1, pins)
        commit, release = pins[0]
        self.assertRegex(commit, r"^[0-9a-f]{40}$")
        self.assertEqual([release], list(hub_release.RELEASES.values()))

    def test_the_contract_and_conformance_steps_are_these(self):
        # Whole steps, up to the blank line after them: a condition, a tolerated failure or a fixed folder fails here.
        contract = """
      - name: The plugin declares a contract with a known hub release
        run: python3 .github/scripts/hub_release.py "plugins/${{ matrix.plugin }}"

"""
        conformance = """
      - name: Conformance with the interface contract
        uses: MrBogomips/filierai-hub@<pin>
        with:
          mode: plugin
          root: plugins/${{ matrix.plugin }}

"""
        workflow = re.sub(r"(uses: MrBogomips/filierai-hub@).*", r"\1<pin>", self.workflow)
        for step in (contract, conformance):
            with self.subTest(step=step.split("\n")[1]):
                self.assertEqual(workflow.count(step), 1)


if __name__ == "__main__":
    unittest.main()
