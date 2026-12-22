"""The checks on the census of personal data, on small projects in a temporary folder."""

import contextlib
import filecmp
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PLUGIN = Path(__file__).resolve().parents[2]
SCRIPTS = PLUGIN / "skills" / "data-protection" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import data_protection  # noqa: E402

TAILORING = """---
census: docs/personal-data.md
census_test: "{test}"
classes:
  - {{class: contact, encrypt: false, trace_access: false}}
  - {{class: restricted, encrypt: true, trace_access: true}}
retention:
  - {{name: guest, keep: 12 months after the last stay, stated_in: README.md, enforced_by: {enforced}, tested_by: tests/T.cs}}
decisions_dir: docs/adr
exceptions: {exceptions}
---
"""
CENSUS = """---
fields:
  - {field: Guest.Email, class: contact, purpose: booking confirmation, retention: guest}
  - {field: Guest.Passport, class: restricted, purpose: police register, retention: guest}
not_personal:
  - Room.Number
destinations:
  - {destination: mail service, fields: [Guest.Email], purpose: booking confirmation}
---
"""


class CensusTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.tailor()
        self.write("docs/personal-data.md", CENSUS)
        self.write("src/Job.cs", "")
        self.write("tests/T.cs", "")

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def tailor(self, test="", enforced="src/Job.cs", exceptions="[]"):
        self.write(".sec-skills/data-protection.md", TAILORING.format(test=test, enforced=enforced, exceptions=exceptions))

    def census(self, old, new):
        self.assertIn(old, CENSUS)
        self.write("docs/personal-data.md", CENSUS.replace(old, new))

    def run_script(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = data_protection.main([*args, "--root", str(self.root)])
        return code, out.getvalue(), err.getvalue()

    def check(self, name):
        """(exit status, texts of the findings, outcome line)."""
        code, out, _ = self.run_script("check", name)
        rows = re.findall(r"^\| \d+ \| \w+ \| SEC-D\d \| `[^`]*` \| (.*?) \| ", out, re.MULTILINE)
        return code, rows, re.search(r"^Outcome: (.*)$", out, re.MULTILINE).group(1)

    def test_a_complete_census_has_no_findings(self):
        self.assertEqual(self.check("census-values"), (0, [], "no findings on the rules verified"))
        self.assertEqual(self.check("retention-enforced")[0], 0)

    def test_every_field_has_a_known_class_a_purpose_and_a_known_retention(self):
        for old, new, said in ((", class: contact", "", "no class"), ("class: contact", "class: secret", "class secret"),
                               ("purpose: police register, ", "", "no purpose"), ("purpose: police register", "purpose: null", "no purpose"),
                               ("register, retention: guest", "register, retention: forever", "retention forever")):
            self.census(old, new)
            code, rows, _ = self.check("census-values")
            self.assertEqual((code, len(rows)), (1, 1), new)
            self.assertIn(said, rows[0])

    def test_a_field_is_listed_once(self):
        self.census("  - Room.Number", "  - Room.Number\n  - Guest.Email")
        self.assertIn("listed twice", self.check("census-values")[1][0])

    def test_a_destination_gets_fields_of_the_census(self):
        self.census("[Guest.Email]", "[Guest.Email, Guest.Phone]")
        self.assertIn("Guest.Phone", self.check("census-values")[1][0])
        self.census(", purpose: booking confirmation}\n---", "}\n---")
        self.assertIn("no purpose", self.check("census-values")[1][0])

    def test_an_entry_that_is_not_a_field_stops_the_check(self):
        self.census("  - {field: Guest.Email, class: contact, purpose: booking confirmation, retention: guest}", "  - Guest.Email")
        self.assertEqual(self.check("census-values")[0], 2)

    def test_an_empty_or_missing_census_is_not_clean(self):
        self.write("docs/personal-data.md", "---\nfields: []\nnot_personal: []\ndestinations: []\n---\n")
        self.assertEqual(self.check("census-values")[0], 2)
        (self.root / "docs/personal-data.md").unlink()
        self.assertEqual(self.check("census-values")[0], 2)

    def test_retention_needs_code_and_a_test_that_exist(self):
        for value, said in (("null", "no code"), ("src/Gone.cs", "src/Gone.cs")):
            self.tailor(enforced=value)
            code, rows, _ = self.check("retention-enforced")
            self.assertEqual(code, 1)
            self.assertIn(said, rows[0])

    def test_a_path_outside_the_project_does_not_count(self):
        self.tailor(enforced="../../etc/hosts")
        self.assertEqual(self.check("retention-enforced")[0], 1)

    def test_only_an_accepted_decision_waives(self):
        self.tailor(enforced="null", exceptions='[{rule: SEC-D2, subject: guest, decision: "0004"}]')
        for status, code in (("proposed", 1), ("accepted", 0)):
            self.write("docs/adr/0004.md", f'---\nid: "0004"\nstatus: {status}\nrealizes: [SEC-D2]\n---\n')
            self.assertEqual(self.check("retention-enforced")[0], code)

    def command(self, code, text):
        """A test command that prints a text and ends with a status, through the interpreter: no shell is involved."""
        self.write("fake.py", f"import sys\nprint({text!r})\nsys.exit({code})\n")
        self.tailor(test=f"{Path(sys.executable).as_posix()} fake.py")
        return self.check("census-complete")

    def test_the_census_test_says_which_fields_are_missing(self):
        code, rows, _ = self.command(1, "PersonalDataCensusTests FAILED\n  census: Guest.Nickname is stored and not listed\n"
                                        "  census: Guest.Nickname is stored and not listed\n  census: Room.Old is listed and not stored")
        self.assertEqual(code, 1)
        self.assertEqual(len(rows), 2)
        self.assertIn("Guest.Nickname", rows[0])

    def test_a_test_that_fails_without_details_is_still_a_finding(self):
        self.assertEqual(self.command(1, "PersonalDataCensusTest > everyStoredFieldIsListed() FAILED")[0], 1)

    def test_a_test_that_did_not_run_is_not_clean(self):
        for code, text in ((1, "error CS1002: ; expected"), (0, "No test matches the given testcase filter"),
                           (0, "Tests run: 0, Failures: 0"), (0, "nothing to say")):
            self.assertEqual(self.command(code, text)[0], 2, text)

    def test_a_test_that_ran_is_clean(self):
        for text in ("Passed!  - Failed:     0, Passed:     1, Skipped:     0, Total:     1", "Tests run: 1, Failures: 0, Errors: 0, Skipped: 0",
                     "Test summary: total: 1, failed: 0, succeeded: 1, skipped: 0", "BUILD SUCCESSFUL in 3s"):
            self.assertEqual(self.command(0, text)[0], 0, text)
        self.assertEqual(self.command(0, "Passed!  - Failed: 0, Passed: 0, Skipped: 1, Total: 1")[0], 2)

    def test_no_command_or_a_missing_one_is_not_run(self):
        self.assertEqual(self.check("census-complete")[0], 2)
        self.tailor(test="no-such-program-here test")
        self.assertEqual(self.check("census-complete")[0], 2)

    def test_config_validates_and_lists_what_is_open(self):
        self.tailor(enforced="null")
        code, out, _ = self.run_script("config")
        self.assertEqual(code, 0)
        self.assertIn("census_test", out.splitlines()[-1])
        self.assertIn("guest", out.splitlines()[-1])
        self.write(".sec-skills/data-protection.md", "---\nclasses: [contact]\n---\n")
        self.assertEqual(self.run_script("config")[0], 2)

    def test_no_report_gives_a_positive_outcome(self):
        _, out, _ = self.run_script("check", "census-values")
        self.assertIsNone(re.search(r"\b(passed|compliant|green)\b", out, re.IGNORECASE))
        self.assertLess(out.index("## Not covered"), out.index("Outcome:"))

    def test_a_run_leaves_a_trace(self):
        with mock.patch.dict("os.environ", {"HARNESS_TRACE_DIR": str(self.root / "traces")}):
            self.check("census-values")
            stamp = self.run_skill()
            self.run_skill("--since", stamp)
        events = [json.loads(line) for line in (self.root / "traces/sec-skills.jsonl").read_text().splitlines()]
        self.assertEqual([(e["skill"], e.get("check"), e["outcome"]) for e in events],
                         [("data-protection", "census-values", "ok"), ("data-protection", None, "ok")])

    def run_skill(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            data_protection.main(["skill-run", *args])
        return out.getvalue().strip()


class SharedScriptTest(unittest.TestCase):
    def test_the_copies_of_the_shared_script_are_equal(self):
        copies = sorted((PLUGIN / "skills").glob("*/scripts/sec_common.py"))
        self.assertGreater(len(copies), 1)
        for copy in copies[1:]:
            self.assertTrue(filecmp.cmp(copies[0], copy, shallow=False), copy)


if __name__ == "__main__":
    unittest.main()
