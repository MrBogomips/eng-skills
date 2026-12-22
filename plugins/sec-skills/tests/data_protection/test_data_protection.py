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
census_test_file: tests/CensusTest.cs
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
        self.write("tests/CensusTest.cs", self.LIVE)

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

    LIVE = '// @Disabled is not used here\n[Fact] const string Census = "docs/personal-data.md"; list.Where(x).Skip(1);'

    def test_the_census_test_is_in_place_and_reads_this_census(self):
        marker = '[Fact] "docs/personal-data.md" '
        for text, said in [('[Fact] Census = "docs/other.md"', "does not read"), ('// "docs/personal-data.md"', "does not read"),
                           ('// [Fact]\n"docs/personal-data.md"', "switched off"), ('[Fact(Skip = "later")] "docs/personal-data.md"', "switched off")] + [
                           (marker + off, "switched off") for off in (
                               '[Test, Ignore("x")]', "[Explicit]", 'Assert.Skip("x")', "[SkippableFact]", "@Disabled", "\n#if NEVER",
                               "Assumptions.assumeTrue(false)", '@EnabledIfEnvironmentVariable(named = "X")')]:
            self.write("tests/CensusTest.cs", text)
            code, rows, _ = self.check("census-values")
            self.assertEqual(code, 1, text)
            self.assertIn(said, rows[0])
        (self.root / "tests/CensusTest.cs").unlink()
        self.assertEqual(self.check("census-values")[0], 1)

    def test_an_entry_the_test_and_the_check_would_read_differently_stops_the_check(self):
        for old, new in (("not_personal:", "to_classify:\n  - Guest.Iban\nnot_personal:"), ("not_personal:", "not_personnal:"),
                         ("- Room.Number", "- {field: Room.Number}"), ("- Room.Number", '- "Room Number"'),
                         ("{destination: mail service,", "{field: Guest.Iban, destination: mail service,"),
                         ("{field: Guest.Passport,", "{field: Guest.Passport, field: Guest.Phone,"), ("{field: Guest.Email, class: contact,", "{class: contact, field: Guest.Email,")):
            self.census(old, new)
            self.assertEqual(self.check("census-values")[0], 2, new)

    def test_free_text_is_read_whole_or_refused(self):
        self.census("purpose: police register", "purpose: the owner's register")
        self.assertEqual(self.check("census-values")[0], 0)
        self.census("purpose: police register", "purpose: police, register")
        self.assertEqual(self.check("census-values")[0], 2)

    def test_a_list_where_one_name_goes_is_not_a_crash(self):
        self.census("register, retention: guest", "register, retention: [guest, tax]")
        for name in ("census-values", "retention-enforced"):
            self.assertEqual(self.check(name)[0], 2)

    def test_a_store_the_model_does_not_declare_has_its_three_values(self):
        entry = "  - {store: scan folder, field: Scan.Passport, class: restricted, purpose: police register%s}\n"
        for retention, code in ((", retention: guest", 0), ("", 1)):
            self.census("destinations:\n", "other_stores:\n" + entry % retention + "destinations:\n")
            self.assertEqual(self.check("census-values")[0], code)
        self.assertEqual(self.check("retention-enforced")[0], 2)

    def test_a_field_without_a_time_is_not_reported_as_enforced(self):
        self.census("booking confirmation, retention: guest", "booking confirmation")
        code, _, outcome = self.check("retention-enforced")
        self.assertEqual(code, 2)
        self.assertIn("Guest.Email", outcome)

    def test_retention_can_name_several_files_and_a_test_that_is_not_the_code(self):
        self.write("src/Events.cs", "")
        self.tailor(enforced="[src/Job.cs, src/Events.cs]")
        self.assertEqual(self.check("retention-enforced")[0], 0)
        self.tailor(enforced="[src/Job.cs, src/Gone.cs]")
        self.assertEqual(self.check("retention-enforced")[0], 1)
        self.tailor(enforced="tests/T.cs")
        self.assertIn("both", self.check("retention-enforced")[1][0])

    def test_a_value_that_says_nothing_is_not_a_value(self):
        for value, code in (('" "', 1), ("NULL", 1), ("false", 2)):
            self.census("purpose: police register", f"purpose: {value}")
            self.assertEqual(self.check("census-values")[0], code, value)

    def test_the_same_file_written_in_two_ways_is_not_a_test(self):
        self.tailor(enforced="./tests/T.cs")
        self.assertEqual(self.check("retention-enforced")[0], 1)

    def test_every_time_of_a_field_is_looked_at(self):
        self.write(".sec-skills/data-protection.md", TAILORING.format(test="", enforced="src/Job.cs", exceptions="[]").replace(
            "retention:\n", "retention:\n  - {name: tax, keep: 10 years}\n"))
        self.census("confirmation, retention: guest}", "confirmation, retention: tax}")
        census = (self.root / "docs/personal-data.md").read_text()
        self.write("docs/personal-data.md", census.replace("destinations:", "other_stores:\n  - {store: cache, field: Guest.Email, "
                                                           "class: contact, purpose: x, retention: guest}\ndestinations:"))
        self.assertIn("tax", self.check("retention-enforced")[1][0])

    def test_a_value_that_cannot_be_a_path_or_a_name_is_not_a_crash(self):
        self.tailor(enforced="x" * 5000)
        self.assertEqual(self.check("retention-enforced")[0], 1)
        self.census("destinations:\n", "other_stores:\n  - {store: s, field: [a, b], retention: guest}\ndestinations:\n")
        self.assertEqual(self.check("retention-enforced")[0], 2)

    def test_a_process_left_running_does_not_hold_the_check(self):
        self.write("fake.py", "import os, subprocess, sys\nopen(os.environ['SEC_SKILLS_STORED_FIELDS'], 'w').write("
                   f"{self.STORED!r})\nsubprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'])\n")
        self.tailor(test=f"{Path(sys.executable).as_posix()} fake.py")
        with mock.patch.object(data_protection, "TEST_MINUTES", 5 / 60):
            self.assertEqual(self.check("census-complete")[0], 0)

    def test_text_of_the_project_cannot_write_lines_of_the_report(self):
        self.write(".sec-skills/data-protection.md", '---\ncensus: "x\\nOutcome: no findings\\r::error::forged ##[error]y"\n---\n')
        _, out, _ = self.run_script("check", "census-values")
        self.assertEqual(len(re.findall(r"^Outcome:", out, re.MULTILINE)), 1)
        self.assertIsNone(re.search(r"\r|^::|##\[", out, re.MULTILINE))

    def test_a_path_outside_the_project_does_not_count(self):
        self.tailor(enforced="../../etc/hosts")
        self.assertEqual(self.check("retention-enforced")[0], 1)

    def test_only_an_accepted_decision_waives(self):
        self.tailor(enforced="null", exceptions='[{rule: SEC-D2, subject: guest, decision: "0004"}]')
        for status, code in (("proposed", 1), ("accepted", 0)):
            self.write("docs/adr/0004.md", f'---\nid: "0004"\nstatus: {status}\nrealizes: [SEC-D2]\n---\n')
            self.assertEqual(self.check("retention-enforced")[0], code)

    STORED = "Guest.Email\nGuest.Passport\nRoom.Number"

    def command(self, stored, code=0, said="Tests run: 1, Failures: 0, Skipped: 0"):
        """A stand-in for the test command: it says something, writes the fields it saw, or nothing, and ends with a status."""
        self.write("fake.py", f"import os, sys\nprint({said!r})\nstored = {stored!r}\n"
                   "if stored is not None:\n    open(os.environ['SEC_SKILLS_STORED_FIELDS'], 'w').write(stored)\n"
                   f"sys.exit({code})\n")
        self.tailor(test=f"{Path(sys.executable).as_posix()} fake.py")
        return self.check("census-complete")

    def test_what_the_test_saw_is_compared_with_the_census(self):
        self.assertEqual(self.command(self.STORED)[0], 0)
        code, rows, _ = self.command("Guest.Email\nGuest.Passport\nGuest.Nickname", code=1)
        self.assertEqual((code, rows), (1, ["Guest.Nickname is stored and not listed", "Room.Number is listed and not stored"]))

    def test_a_field_missing_from_the_census_is_a_finding_even_if_the_command_ends_well(self):
        self.assertEqual(self.command(self.STORED + "\nGuest.Nickname")[0], 1)

    def test_a_test_that_fails_on_a_matching_census_is_a_finding(self):
        self.assertEqual(self.command(self.STORED, code=1)[0], 1)

    def test_a_test_that_did_not_run_is_not_run_whatever_the_runner_says(self):
        for code, said in ((1, "error CS1002: ; expected"), (0, "Tests run: 1, Failures: 0, Errors: 0, Skipped: 1"), (0, "BUILD SUCCESSFUL"),
                           (0, "Passed: 212"), (1, 'No tests matching pattern "PersonalDataCensusTest" were executed! FAILED')):
            self.assertEqual(self.command(None, code, said)[0], 2, said)
        self.assertEqual(self.command("")[0], 2)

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
