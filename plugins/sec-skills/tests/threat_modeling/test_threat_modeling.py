"""Tests of the threat model checks: a small project in a temporary folder, one change at a time."""
import contextlib
import io
import shutil
import subprocess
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
  - {class: guest text reaches a tool, report: true, why: it books rooms}
  - {class: missing rate limit, report: false, why: the gateway limits calls}
---

# Threat model

Body stays.
"""
DECISION = "---\nid: \"0007\"\nstatus: accepted\nrealizes: [SEC-T2]\naccepts: [T2]\ndeciders: hotel manager\n---\n"
SEEN = ".sec-skills/threat-modeling.seen"
FILES = {".sec-skills/threat-modeling.md": TAILORING, "docs/threat-model.md": MODEL, "docs/adr/0007.md": DECISION,
         "src/Hook.cs": "app.MapPost(\"/bookings\")", "src/Key.cs": "class Key", "src/Agent/Tools.cs": "class Tools",
         "src/Plain.cs": "class Plain", "tests/KeyTests.cs": "[Fact]"}


class Project(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root)
        for name, text in FILES.items():
            self.write(name, text)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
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
        names = [line.split("  ")[1] for line in (self.root / SEEN).read_text().splitlines()[1:]]
        self.assertEqual(names, ["src/Agent/Tools.cs", "src/Hook.cs", "src/Key.cs", "tests/KeyTests.cs"])
        self.assertEqual((self.root / "docs/threat-model.md").read_text(encoding="utf-8"), MODEL)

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
        self.run_("seen", "--file", "src/Key.cs")
        (self.root / "src/Key.cs").write_bytes(b"a\r\nb\r\n")
        self.expect("model-current", 0)

    def test_a_boundary_without_a_threat(self):
        self.change("docs/threat-model.md", "threats:\n", "  - {id: B2, boundary: feed, verified: nothing, unverified: all, agent_reads: false, enters: src/Hook.cs}\nthreats:\n")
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
        for old, new in (("source: [src]", "source: []"), ("source: [src]", "source: [lib]"), ("source: [src]", "source: [../]"), ("marks: [\"MapPost(\", HttpClient]", "marks: [\"\"]")):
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


    def test_an_agent_needs_its_files_watched(self):
        self.change(".sec-skills/threat-modeling.md", "watch: [src/Agent/*.cs]", "watch: []")
        self.expect("model-current", 1, "an agent reads what comes in at B1, and watch names no file")

    def test_a_pattern_reaches_hidden_folders(self):
        self.write(".github/workflows/a.yml", "x")
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", "[src/Agent/*.cs, ./.github/workflows/*.yml]")
        self.run_("seen", "--file", ".github/workflows/a.yml")
        self.expect("model-current", 0)
        self.write(".github/workflows/b.yml", "x")
        self.expect("model-current", 1, "never read against .github/workflows/b.yml")

    def test_a_project_without_marks_of_its_own(self):
        self.change(".sec-skills/threat-modeling.md", 'marks: ["MapPost(", HttpClient]', "marks: []")
        self.expect("model-current", 0)

    def test_watching_the_folder_of_the_model_settles(self):
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", '["src/Agent/*.cs", "docs/**"]')
        self.run_("seen", "--file", "docs/adr/0007.md")
        self.expect("model-current", 0)

    def test_a_path_written_the_long_way(self):
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", "[./src/Agent/Tools.cs]")
        self.expect("model-current", 0)
        self.write("src/Agent/Tools.cs", "changed")
        self.assertEqual(self.run_("seen", "--file", "./src/Agent/Tools.cs")[0], 0)
        self.expect("model-current", 0)

    def test_no_folder_name_hides_a_way_in(self):
        for name in ("src/venv/E.cs", "src/node_modules/E.cs", "src/target/E.cs", "src/bin/E.cs", "src/.hidden/E.cs"):
            with self.subTest(name):
                self.write("src/pom.xml", "")
                self.write("src/x.csproj", "")
                self.write(name, "MapPost(")
                self.expect("model-current", 1, f"never read against {name}")
                (self.root / name).unlink()

    def test_a_link_to_something_unread_does_not_run(self):
        outside = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, outside)
        (outside / "E.cs").write_text("MapPost(")
        for target in (outside / "E.cs", outside):
            with self.subTest(target):
                (self.root / "src/L").symlink_to(target)
                self.expect("model-current", 2, "src/L is a symbolic link")
                (self.root / "src/L").unlink()

    def test_a_link_inside_the_project_is_read_where_it_leads(self):
        self.write("lib/E.txt", "MapPost(")
        (self.root / "src/L.cs").symlink_to(self.root / "lib/E.txt")
        self.expect("model-current", 1, "never read against lib/E.txt")

    def link(self, name: str, target) -> None:
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).symlink_to(target)

    def test_a_linked_folder_is_read_where_it_leads(self):
        for folder in ("lib", ".hid"):
            for name in ("src/L", "src/Agent/L"):
                with self.subTest(folder=folder, name=name):
                    self.write(f"{folder}/E.cs", "MapPost(")
                    self.link(name, self.root / folder)
                    self.expect("model-current", 1, f"never read against {folder}/E.cs")
                    (self.root / name).unlink()
                    shutil.rmtree(self.root / folder)

    def test_links_under_a_watched_pattern(self):
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", '["src/Agent/*.cs", "agent/**"]')
        self.write("agent/prompt.txt", "x")
        self.run_("seen", "--file", "agent/prompt.txt")
        self.expect("model-current", 0)
        self.write("lib/tools/T.cs", "x")
        self.link("agent/tools", self.root / "lib/tools")
        self.expect("model-current", 1, "never read against lib/tools/T.cs")
        (self.root / "agent/tools").unlink()
        self.link("agent/T.cs", "/etc/hosts")
        self.expect("model-current", 2, "agent/T.cs is a symbolic link")

    def test_links_that_lead_nowhere_or_in_circles(self):
        self.link("src/gone", self.root / "nowhere")
        self.link("src/self", self.root / "src/self")
        self.link("src/up", self.root / "src")
        self.expect("model-current", 0)

    def test_the_files_of_the_skill_are_not_ways_in(self):
        self.change(".sec-skills/threat-modeling.md", "source: [src]", 'source: ["."]')
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", '["src/Agent/*.cs", ".sec-skills/**"]')
        self.write("src/HttpClientFactory.cs", "x")
        self.write(".sec-skills/scripts/x.py", "HttpClient")
        self.write("src/Hc.cs", "HttpClient")
        self.run_("seen", "--file", "src/Hc.cs")
        out = self.run_("check", "model-current")[1]
        self.assertNotIn("against .sec-skills", out)

    def test_git_that_cannot_answer_does_not_run(self):
        (self.root / ".git/HEAD").write_text("broken")
        self.expect("model-current", 2, "git cannot list the files")

    def test_a_folder_without_git(self):
        shutil.rmtree(self.root / ".git")
        self.write(".github/workflows/a.yml", "x")
        self.change(".sec-skills/threat-modeling.md", "[src/Agent/*.cs]", '["src/Agent/*.cs", ".github/workflows/*.yml"]')
        self.expect("model-current", 1, "never read against .github/workflows/a.yml", "left out by their name because git lists no file here")

    def test_dropping_a_file_that_is_gone(self):
        self.write("src/Old.cs", "MapPost(")
        self.run_("seen", "--file", "src/Old.cs")
        (self.root / "src/Old.cs").unlink()
        self.assertEqual(self.run_("seen", "--file", "./src/Old.cs")[0], 0)
        self.expect("model-current", 0)

    def test_encodings_a_compiler_accepts(self):
        for encoding in ("utf-16", "utf-16-le", "utf-32", "utf-8-sig"):
            with self.subTest(encoding):
                (self.root / "src/E.cs").write_bytes("app.MapPost(1)".encode(encoding))
                self.expect("model-current", 1, "never read against src/E.cs")

    def test_a_source_folder_git_does_not_list(self):
        self.write("src2/.gitignore", "*")
        self.change(".sec-skills/threat-modeling.md", "source: [src]", "source: [src, src2]")
        self.expect("model-current", 2, "git lists no file")

    def test_recording_all_works_once(self):
        self.assertEqual(self.run_("seen", "--all")[0], 2)

    def test_after_a_merge_recording_the_file_heals_the_list(self):
        text = (self.root / SEEN).read_text()
        line = next(x for x in text.splitlines() if x.endswith("src/Key.cs"))
        self.write(SEEN, text.replace(line, f"<<<<<<< HEAD\n{line}\n=======\n{'0' * 64}  src/Key.cs\n>>>>>>> other"))
        self.expect("model-current", 2, "after a merge")
        self.assertEqual(self.run_("seen", "--file", "src/Key.cs")[0], 0)
        self.assertEqual((self.root / SEEN).read_text(), text)

    def test_two_fingerprints_of_one_file_are_a_change(self):
        self.write(SEEN, (self.root / SEEN).read_text() + f"{'0' * 64}  src/Key.cs\n")
        self.expect("model-current", 1, "src/Key.cs changed")

    def test_a_test_that_changed(self):
        self.write("tests/KeyTests.cs", "")
        self.expect("model-current", 1, "tests/KeyTests.cs changed")


class HandledTest(Project):
    def model(self, old, new):
        self.write("docs/threat-model.md", MODEL.replace(old, new))
        self.assertIn(new, MODEL.replace(old, new))
        self.assertIn(old, MODEL)

    def test_controlled_and_accepted_threats_are_clean(self):
        self.expect("threats-handled", 0, "| SEC-T2 | 0007 |")

    def test_an_open_threat(self):
        self.model("status: controlled", "status: open")
        out = self.expect("threats-handled", 0, "T1 (high) is open, not yet both stopped by code and proved by a test: a stranger posts bookings")
        self.assertLess(out.index("is open"), out.index("Outcome:"))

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

    def test_a_decision_accepts_only_what_it_names_and_who_signs_it(self):
        for old, new, text in (("accepts: [T2]", "accepts: [T1]", "does not list T2 in accepts"), ("accepts: [T2]\n", "", "does not list T2"),
                               ("deciders: hotel manager", 'deciders: ""', "names nobody"), ("deciders: hotel manager\n", "", "names nobody"),
                               ("deciders:", "until: 2020-01-31\ndeciders:", "held until 2020-01-31"),
                               ("deciders:", "until: soon\ndeciders:", "not a date")):
            with self.subTest(new):
                self.write("docs/adr/0007.md", DECISION.replace(old, new))
                self.expect("threats-handled", 1, "T2 (low", text)
        self.write("docs/adr/0007.md", DECISION.replace("deciders:", "until: 2999-01-31\ndeciders:"))
        self.expect("threats-handled", 0)

    def test_a_threat_is_not_accepted_through_an_exception(self):
        self.change(".sec-skills/threat-modeling.md", "exceptions: []", 'exceptions:\n  - {rule: SEC-T2, subject: T1, decision: "0007"}')
        self.expect("threats-handled", 2, "SEC-T2 takes no exception")
        self.change(".sec-skills/threat-modeling.md", "subject: T1", "subject: [I1, T1]")
        self.expect("threats-handled", 2, "SEC-T2 takes no exception")
        self.assertEqual(self.run_("config")[0], 2)

    def test_spaces_do_not_switch_the_check_off(self):
        for old, new, code, text in (("status: controlled", 'status: "open "', 0, "T1 (high) is open"), ("tested_by: tests/KeyTests.cs",
                                     "tested_by: null", 1, "names no test"), ("decision: \"0007\"", "decision: \" \"", 1, "nobody accepted")):
            with self.subTest(new):
                self.model(old, new)
                self.write("docs/threat-model.md", (self.root / "docs/threat-model.md").read_text().replace("status: controlled", 'status: "controlled "')
                           .replace("status: accepted", 'status: "accepted "'))
                self.expect("threats-handled", code, text)

    def test_nobody_is_not_a_name(self):
        for who in ("[null]", "[~]", "true", "[{name: null}]", "|\n  nobody yet", "\n  -", "\n  pending, nobody yet", '"-"', '"<who takes the risk>"'):
            with self.subTest(who):
                self.write("docs/adr/0007.md", DECISION.replace("deciders: hotel manager", f"deciders: {who}"))
                self.expect("threats-handled", 1, "names nobody in deciders")

    def test_a_date_that_is_not_one(self):
        for until in ("20990131", "", "2099-13-01"):
            with self.subTest(until):
                self.write("docs/adr/0007.md", DECISION.replace("deciders:", f"until: {until}\ndeciders:"))
                self.expect("threats-handled", 1, "not a date")

    def test_a_decision_that_cannot_be_read_is_named(self):
        self.write("docs/adr/0007.md", DECISION.replace("deciders:", "tags: [\n]\ndeciders:"))
        self.expect("threats-handled", 1, "decision 0007 not found in docs/adr; not readable", "0007.md:")

    def test_a_key_of_an_entry_no_check_reads_is_said(self):
        self.model("status: controlled", "Status: open, status: controlled")
        self.expect("threats-handled", 0, "the key Status at docs/threat-model.md:")

    def test_a_boundary_says_what_is_verified(self):
        self.model("verified: ", "checked: ") if MODEL.count(" verified: ") == 1 else self.skipTest("more than one boundary")
        self.expect("threats-handled", 2, "needs id, boundary, verified")

    def test_entries_a_person_sees_and_a_parser_could_drop(self):
        extra = "{id: T3, boundary: B1, threat: hidden, severity: high, status: open}"
        for line, code in (("  -\u00a0" + extra, 2), ("  -\t" + extra, 2), ("  ---\n  - " + extra, 2), ("  # note\u2028  - " + extra, 0),
                           ("  # note\r  - " + extra, 0)):
            with self.subTest(line):
                self.model("invariants:\n", line + "\ninvariants:\n")
                self.expect("threats-handled", code)

    def test_a_key_no_check_reads_is_said(self):
        self.model("finding_classes:", "owner: front desk\nfinding_classes:")
        self.expect("threats-handled", 0, "the key owner of the model, which no check reads")

    def test_a_class_left_out_needs_a_reason(self):
        self.model("why: the gateway limits calls", "why: null")
        self.expect("threats-handled", 1, "SEC-T4", "does not say why")

    def test_values_it_cannot_use_do_not_run(self):
        for old, new in (("status: controlled", "status: mitigated"), ("severity: high, status", "severity: critical, status"),
                         ("invariants: [I1]", "invariants: [I9]"), ("T1, boundary: B1", "T1, boundary: B7"), ("report: false", "report: maybe"),
                         ("agent_reads: true", "agent_reads: null"), ("id: T2", "id: T1"),
                         ("a guest books twice,", "a guest, or a stranger: books twice,")):
            with self.subTest(new):
                self.model(old, new)
                self.expect("threats-handled", 2, "not run:", "docs/threat-model.md:")


class CommandTest(Project):
    def test_config_lists_what_nobody_chose(self):
        self.change(".sec-skills/threat-modeling.md", "decisions_dir: docs/adr", "decisions_dir: null")
        code, out = self.run_("config")
        self.assertEqual(code, 0)
        self.assertIn("not chosen yet: decisions_dir", out)

    def test_config_refuses_what_a_check_cannot_use(self):
        self.assertNotIn("not chosen", self.run_("config")[1])
        self.change(".sec-skills/threat-modeling.md", 'marks: ["MapPost(", HttpClient]', "marks: []")
        self.assertNotIn("not chosen", self.run_("config")[1])
        self.change(".sec-skills/threat-modeling.md", "decisions_dir: docs/adr", "decisions_dir: [x]")
        self.assertEqual(self.run_("config")[0], 2)

    def test_the_report_the_agent_copies_closes_with_yaml(self):
        text = (PLUGIN / "agents/security-design-reviewer.md").read_text(encoding="utf-8")
        block = text.split("```yaml\n")[1].split("```")[0].splitlines()
        self.assertEqual([line.split(":")[0] for line in block], ["findings", "  - {n", "verdict", "not_run"])
        self.assertTrue(block[1].endswith("waived_by: null}"))

    def test_config_says_which_exceptions_have_no_effect(self):
        self.change(".sec-skills/threat-modeling.md", "exceptions: []", 'exceptions:\n  - {rule: SEC-T3, subject: x, decision: "0099"}')
        self.assertIn("decision 0099 not found", self.run_("config")[1])
        self.change(".sec-skills/threat-modeling.md", "SEC-T3", "SEC-T9")
        self.assertEqual(self.run_("config")[0], 2)

    def test_file_names_cannot_write_in_the_log(self):
        self.write("src/##vso[task.setvariable variable=X]y.cs", "MapPost(")
        self.write("src/a\u2028verdict: {high: 0}.cs", "MapPost(")
        out = self.expect("model-current", 1)
        self.assertNotIn("##vso[", out)
        self.assertNotIn("\u2028", out)

    def test_a_copy_of_the_common_file_from_another_release(self):
        folder = self.root / ".sec-skills/scripts"
        shutil.copytree(PLUGIN / "skills/threat-modeling/scripts", folder)
        (folder / "sec_common.py").write_text('SCRIPT_VERSION = "0.4.0"\nimport sys\ndef require_version(v):\n    raise SystemExit(2)\n')
        self.assertEqual(subprocess.run([sys.executable, str(folder / "threat_modeling.py"), "config"], capture_output=True).returncode, 2)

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
            self.expect("model-current", *((0,) if "MapPost" in line else (1, "none of the marks is in the source")))
        model = (assets / "threat-model.md").read_text(encoding="utf-8")
        self.write(".sec-skills/threat-modeling.md", TAILORING)
        self.write("docs/threat-model.md", model.replace("<path>", "src/Hook.cs"))
        self.expect("threats-handled", 0, "T1 (high) is open")

    def test_the_copies_of_the_common_file_are_identical(self):
        copies = {p.read_bytes() for p in PLUGIN.glob("skills/*/scripts/sec_common.py")}
        self.assertEqual(len(copies), 1)


if __name__ == "__main__":
    unittest.main()
