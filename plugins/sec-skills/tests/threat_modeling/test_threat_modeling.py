"""Tests of the threat model checks: a small project in a temporary folder, one change at a time."""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "skills/threat-modeling/scripts"))
import threat_modeling as tm  # noqa: E402

TAILORING = """---
model: docs/threat-model.md
source: [src]
marks: ["MapPost(", HttpClient]
watch: [src/Agent/*.cs]
decisions_dir: docs/adr
exceptions: []
---
"""
MODEL = """---
boundaries:
  - {id: B1, boundary: booking site to service, verified: the site's key, unverified: the guest's text, agent_reads: true, enters: src/Hook.cs}
threats:
  - {id: T1, boundary: B1, threat: a stranger posts bookings, severity: high, status: controlled, invariants: [I1], decision: null}
  - {id: T2, boundary: B1, threat: a guest books twice, severity: low, status: accepted, invariants: [], decision: "0007"}
invariants:
  - {id: I1, invariant: no booking without a valid key, enforced_by: src/Key.cs, tested_by: tests/KeyTests.cs}
finding_classes:
  - {class: guest text reaches a tool, report: true, severity: high, why: ""}
  - {class: missing rate limit, report: false, why: the gateway limits calls}
seen: []
---

# Threat model

Body stays.
"""
DECISION = "---\nid: \"0007\"\nstatus: accepted\nrealizes: [SEC-T2]\n---\n"
FILES = {".sec-skills/threat-modeling.md": TAILORING, "docs/threat-model.md": MODEL, "docs/adr/0007.md": DECISION,
         "src/Hook.cs": "app.MapPost(\"/bookings\")", "src/Key.cs": "class Key", "src/Agent/Tools.cs": "class Tools",
         "src/Plain.cs": "class Plain", "tests/KeyTests.cs": "[Fact]"}


class Project(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root)
        for name, text in FILES.items():
            self.write(name, text)
        self.assertEqual(self.run_("seen", "--all")[0], 0)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def change(self, name, old, new):
        text = (self.root / name).read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.write(name, text.replace(old, new))

    def run_(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = tm.main([args[0], *args[1:], "--root", str(self.root)])
        return code, out.getvalue()

    def expect(self, check, code, *texts):
        got, out = self.run_("check", check)
        self.assertEqual(got, code, out)
        for text in texts:
            self.assertIn(text, out)
        return out


class CurrentTest(Project):
    def test_clean_after_recording(self):
        self.expect("model-current", 0, "no findings on the rules verified")

    def test_marked_named_and_watched_files_are_recorded_and_no_other(self):
        text = (self.root / "docs/threat-model.md").read_text()
        for name in ("src/Hook.cs", "src/Key.cs", "src/Agent/Tools.cs"):
            self.assertIn(f'file: "{name}"', text)
        self.assertNotIn("Plain", text)
        self.assertIn("Body stays.", text)

    def test_a_harmless_file_changes_nothing(self):
        self.write("src/Plain.cs", "class Plain { int x; }")
        self.expect("model-current", 0)

    def test_a_changed_file_is_found_until_it_is_recorded(self):
        self.write("src/Hook.cs", "app.MapPost(\"/bookings\"); // no key")
        self.expect("model-current", 1, "src/Hook.cs changed after the model was read")
        self.assertEqual(self.run_("seen", "--file", "src/Hook.cs")[0], 0)
        self.expect("model-current", 0)

    def test_recording_one_file_leaves_the_others_open(self):
        self.write("src/Hook.cs", "app.MapPost(\"/b\")")
        self.write("src/Key.cs", "class Key {}")
        self.run_("seen", "--file", "src/Key.cs")
        out = self.expect("model-current", 1, "src/Hook.cs changed")
        self.assertNotIn("Key.cs changed", out)

    def test_a_new_way_in_is_found_anywhere_in_the_source(self):
        self.write("src/Deep/Er/Feed.cs", "new HttpClient()")
        self.expect("model-current", 1, "never read against src/Deep/Er/Feed.cs: it contains HttpClient")

    def test_a_file_that_is_gone_is_found_and_dropped(self):
        (self.root / "src/Agent/Tools.cs").unlink()
        self.write("src/Agent/Other.cs", "class Other")
        self.expect("model-current", 1, "src/Agent/Tools.cs is recorded, and is gone", "src/Agent/Other.cs")
        self.assertEqual(self.run_("seen", "--file", "src/Agent/Tools.cs", "src/Agent/Other.cs")[0], 0)
        self.expect("model-current", 0)

    def test_line_ends_do_not_count(self):
        self.write("src/Key.cs", "a\nb\n")
        self.run_("seen", "--all")
        (self.root / "src/Key.cs").write_bytes(b"a\r\nb\r\n")
        self.expect("model-current", 0)

    def test_a_boundary_without_a_threat(self):
        self.change("docs/threat-model.md", "threats:\n", "  - {id: B2, boundary: feed, unverified: all, agent_reads: false, enters: src/Hook.cs}\nthreats:\n")
        self.expect("model-current", 1, "B2 has no threat")

    def test_a_boundary_that_enters_nowhere_or_in_a_missing_file(self):
        self.change("docs/threat-model.md", "enters: src/Hook.cs", "enters: src/No.cs")
        self.expect("model-current", 1, "src/No.cs, which is not a file")
        self.change("docs/threat-model.md", "enters: src/No.cs", "enters: null")
        self.expect("model-current", 1, "does not say in which file")

    def test_a_watch_that_matches_nothing(self):
        self.change(".sec-skills/threat-modeling.md", "src/Agent/*.cs", "src/Agents/**")
        self.expect("model-current", 1, "matches no file")

    def test_a_watched_file_in_a_hidden_folder(self):
        self.write(".github/agent.md", "x")
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", "[src/Agent/*.cs, .github/agent.md]")
        self.expect("model-current", 1, "never read against .github/agent.md")

    def test_settings_that_would_watch_nothing_do_not_run(self):
        for old, new in (("source: [src]", "source: []"), ("source: [src]", "source: [lib]"), ("source: [src]", "source: [../]"),
                         ("marks: [\"MapPost(\", HttpClient]", "marks: []"), ("marks: [\"MapPost(\", HttpClient]", "marks: [\"\"]")):
            with self.subTest(new):
                self.write(".sec-skills/threat-modeling.md", TAILORING.replace(old, new))
                self.expect("model-current", 2, "not run:")

    def test_an_exception_waives_one_file_only(self):
        self.write("docs/adr/0008.md", "---\nid: \"0008\"\nstatus: accepted\nrealizes: [SEC-T1]\n---\n")
        self.change(".sec-skills/threat-modeling.md", "exceptions: []", "exceptions:\n  - {rule: SEC-T1, subject: src/Key.cs, decision: \"0008\"}")
        self.write("src/Key.cs", "changed")
        self.expect("model-current", 0, "## Project exceptions")
        self.write("src/Hook.cs", "MapPost( changed")
        self.expect("model-current", 1)

    def test_recording_an_unknown_file_does_not_run(self):
        self.assertEqual(self.run_("seen", "--file", "src/Plain.cs")[0], 2)


class HandledTest(Project):
    def model(self, old, new):
        self.write("docs/threat-model.md", MODEL.replace(old, new))
        self.assertIn(new, MODEL.replace(old, new))
        self.assertIn(old, MODEL)

    def test_controlled_and_accepted_threats_are_clean(self):
        self.expect("threats-handled", 0, "| SEC-T2 | 0007 |")

    def test_an_open_threat(self):
        self.model("status: controlled", "status: open")
        self.expect("threats-handled", 1, "T1 (high, a stranger posts bookings) is open")

    def test_a_controlled_threat_without_an_invariant(self):
        self.model("invariants: [I1]", "invariants: []")
        self.expect("threats-handled", 1, "controlled by no invariant")

    def test_an_invariant_without_code_or_test(self):
        for old, new, text in (("enforced_by: src/Key.cs", "enforced_by: null", "names no code"),
                               ("tested_by: tests/KeyTests.cs", "tested_by: null", "names no test"),
                               ("tested_by: tests/KeyTests.cs", "tested_by: tests/No.cs", "is not a file"),
                               ("tested_by: tests/KeyTests.cs", "tested_by: src/Key.cs", "both as the code and as its test")):
            with self.subTest(new):
                self.model(old, new)
                self.expect("threats-handled", 1, text)

    def test_an_accepted_threat_needs_an_accepted_decision_on_the_rule(self):
        self.model('decision: "0007"', "decision: null")
        self.expect("threats-handled", 1, "names no decision, so nobody accepted it")
        self.write("docs/threat-model.md", MODEL)
        for old, new, text in (("accepted", "proposed", "is proposed, not accepted"), ("SEC-T2", "SEC-T1", "does not list SEC-T2")):
            self.write("docs/adr/0007.md", DECISION.replace(old, new))
            self.expect("threats-handled", 1, text)
        (self.root / "docs/adr/0007.md").unlink()
        self.expect("threats-handled", 1, "not found")

    def test_a_class_left_out_needs_a_reason(self):
        self.model("why: the gateway limits calls", "why: null")
        self.expect("threats-handled", 1, "SEC-T4", "does not say why")

    def test_values_it_cannot_use_do_not_run(self):
        for old, new in (("status: controlled", "status: mitigated"), ("severity: high, status", "severity: critical, status"),
                         ("invariants: [I1]", "invariants: [I9]"), ("T1, boundary: B1", "T1, boundary: B7"), ("report: false", "report: maybe"),
                         ("agent_reads: true", "agent_reads: null"), ("id: T2", "id: T1"), ("finding_classes:", "findings:"),
                         ("report: true, severity: high", "report: true")):
            with self.subTest(new):
                self.model(old, new)
                self.expect("threats-handled", 2, "not run:", "docs/threat-model.md:")


class CommandTest(Project):
    def test_config_lists_what_nobody_chose(self):
        self.change(".sec-skills/threat-modeling.md", "decisions_dir: docs/adr", "decisions_dir: null")
        code, out = self.run_("config")
        self.assertEqual(code, 0)
        self.assertIn("not chosen yet: decisions_dir", out)

    def test_without_a_tailoring(self):
        (self.root / ".sec-skills/threat-modeling.md").unlink()
        self.expect("model-current", 2, "tailoring file .sec-skills/threat-modeling.md not found")

    def test_glob(self):
        for glob, name, match in (("src/**", "src/a/b.cs", True), ("src/**/*.cs", "src/b.cs", True), ("src/*.cs", "src/a/b.cs", False),
                                  ("src/a.cs", "src/aXcs", False)):
            self.assertEqual(bool(tm.as_pattern(glob).match(name)), match, glob)

    def test_the_templates_are_readable(self):
        assets = PLUGIN / "skills/threat-modeling/assets"
        self.write(".sec-skills/threat-modeling.md", (assets / "threat-modeling.md").read_text(encoding="utf-8"))
        code, out = self.run_("config")
        self.assertEqual((code, "not chosen yet: marks" in out), (0, True), out)
        text = (assets / "threat-modeling.md").read_text(encoding="utf-8")
        for line in [part for part in text.split("`") if part.startswith("marks: [")]:
            self.write(".sec-skills/threat-modeling.md", TAILORING.replace('marks: ["MapPost(", HttpClient]', line))
            self.expect("model-current", *((0,) if "MapPost" in line else (1, "none of the marks is in src")))
        model = (assets / "threat-model.md").read_text(encoding="utf-8")
        self.write(".sec-skills/threat-modeling.md", TAILORING)
        self.write("docs/threat-model.md", model.replace("<path>", "src/Hook.cs"))
        self.expect("threats-handled", 1, "is open")

    def test_the_copies_of_the_common_file_are_identical(self):
        copies = {p.read_bytes() for p in PLUGIN.glob("skills/*/scripts/sec_common.py")}
        self.assertEqual(len(copies), 1)


if __name__ == "__main__":
    unittest.main()
