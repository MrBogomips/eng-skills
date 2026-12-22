"""The module every script of the plugin shares: front matter, exceptions, reports, traces."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import PLUGIN, ProjectTest, sec_common
from sec_common import Finding, NotRun


class FrontMatterTest(ProjectTest):
    def read(self, text):
        self.write("f.md", text)
        return sec_common.read_front_matter(self.root / "f.md")

    def test_the_subset_the_skills_write(self):
        values, lines = self.read('''---
# a comment
protocol: oidc     # and another
empty: []
none: null
url: "https://x/#y"
apostrophe: the owner's   # note
rows:
  - {id: "GET /a/{id}, b", roles: [x, "y: z"]}
- {id: second}
nested:
  deep: ignored
---
''')
        self.assertEqual(values["protocol"], "oidc")
        self.assertEqual((values["empty"], values["none"], values["url"]), ([], None, "https://x/#y"))
        self.assertEqual(values["apostrophe"], "the owner's")
        self.assertEqual(values["rows"], [{"id": "GET /a/{id}, b", "roles": ["x", "y: z"]}, {"id": "second"}])
        self.assertEqual(lines[("rows", 1)], 10)

    def test_what_it_refuses(self):
        for text in ("no front matter", "---\nkey: 1\n", "---\n???\n---\n", "---\na: 1\na: 2\n---\n",
                     "---\nroles: []\n  - {role: x}\n---\n"):
            with self.subTest(text=text), self.assertRaises(NotRun):
                self.read(text)

    def test_an_apostrophe_is_not_a_quote_and_a_lost_comma_is_refused(self):
        values, _ = self.read("---\nrows:\n  - {a: the owner's x, b: y, c: 'q, r'}\n---\n")
        self.assertEqual(values["rows"], [{"a": "the owner's x", "b": "y", "c": "q, r"}])
        values, _ = self.read("---\nwhy: 'it''s # old'   # note\nrows:\n  - {a: 'it''s old, kept', b: x}\n---\n")
        self.assertEqual(values, {"why": "it's # old", "rows": [{"a": "it's old, kept", "b": "x"}]})

    def test_a_value_out_of_the_subset_stops_only_who_reads_it(self):
        for text in ("{a: one, two}", "{a: x {see, b: y}", "{a: 'open, b: y}", "{a: x, a: y}"):
            self.write("f.md", f"---\nrows:\n  - {text}\nteam: {{platform}}\nother: read\n---\n")
            tail = sec_common.load_tailoring(self.root, "f.md")
            self.assertEqual(tail.text("other"), "read")
            with self.subTest(text=text), self.assertRaises(NotRun):
                tail.items("rows")

    def test_the_template_of_every_skill_is_readable(self):
        for template in PLUGIN.glob("skills/*/assets/*.md"):
            if template.stem == template.parents[1].name:
                with self.subTest(template=template.stem):
                    values, _ = sec_common.read_front_matter(template)
                    self.assertTrue(values)


class ExceptionTest(ProjectTest):
    FOUND = [Finding("SEC-A1", "a.cs:1", "text", "fix", "GET /metrics"), Finding("SEC-A1", "a.cs:2", "text", "fix", "GET /b")]

    def waive(self, status="accepted", realizes='["SEC-A1"]', rule="SEC-A1", decision="0007"):
        self.write("docs/adr/0007-metrics.md", f'---\nid: "0007"\nstatus: "{status}"\nrealizes: {realizes}\n---\n')
        self.tailor(f'exceptions:\n  - {{rule: {rule}, subject: "GET /metrics", decision: "{decision}"}}\n')
        tail = sec_common.load_tailoring(self.root, ".sec-skills/access-control.md")
        return sec_common.apply_exceptions(self.root, tail, self.FOUND, ["SEC-A1"])

    def test_an_accepted_decision_waives_its_subject_only(self):
        self.assertEqual([f.waived_by for f in self.waive()], ["0007", None])

    def test_anything_else_waives_nothing_and_is_said(self):
        for case in ({"status": "proposed"}, {"realizes": '["SEC-A2"]'}, {"decision": "0009"}, {"realizes": '"not SEC-A1"'}):
            with self.subTest(case=case):
                out = self.waive(**case)
                self.assertEqual([f.waived_by for f in out], [None, None, None])
                self.assertIn("exception without effect", out[-1].text)

    def test_a_template_line_left_in_a_decision_does_not_hide_it(self):
        self.assertEqual(self.waive(realizes='["SEC-A1"]\ninformed: {list everyone, who is kept up-to-date}')[0].waived_by, "0007")

    def test_a_capital_letter_in_the_status_does_not_matter(self):
        self.assertEqual(self.waive(status="Accepted")[0].waived_by, "0007")

    def test_a_decision_in_two_files_stops_the_check(self):
        self.write("docs/adr/area/0007.md", '---\nid: "0007"\nstatus: accepted\nrealizes: [SEC-A1]\n---\n')
        with self.assertRaises(NotRun):
            self.waive()

    def test_an_exception_of_another_rule_is_left_to_its_check(self):
        self.assertEqual(self.waive(rule="SEC-A4"), self.FOUND)

    def test_an_incomplete_exception_stops_the_check(self):
        self.tailor("exceptions:\n  - {rule: SEC-A1, subject: x}\n")
        tail = sec_common.load_tailoring(self.root, ".sec-skills/access-control.md")
        with self.assertRaises(NotRun):
            sec_common.apply_exceptions(self.root, tail, self.FOUND, ["SEC-A1"])


class ReleaseTest(unittest.TestCase):
    def test_the_plugin_version_is_the_manifest_s(self):
        manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertEqual((sec_common.PLUGIN_NAME, sec_common.PLUGIN_VERSION), (manifest["name"], manifest["version"]))

    def test_the_shared_modules_are_the_same_in_every_skill(self):
        for name in ("sec_common.py", "sec_source.py"):
            copies = {p.read_bytes() for p in PLUGIN.glob(f"skills/*/scripts/{name}")}
            self.assertEqual(len(copies), 1, name)

    def test_a_copy_of_another_release_stops_the_script(self):
        with self.assertRaises(SystemExit) as stop:
            sec_common.require_version("9.9.9")
        self.assertEqual(stop.exception.code, 2)


class TraceTest(ProjectTest):
    def events(self, folder):
        path = Path(folder) / "sec-skills.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    def test_every_run_writes_its_event_with_its_outcome(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"HARNESS_TRACE_DIR": folder}):
            self.run_script("survey")                               # no code: not run
            self.tailor()
            self.write("A.cs", "using Microsoft.AspNetCore;\nvar app = builder.Build();\napp.MapGet(\"/a\", () => 1);")
            self.run_script("survey")
            self.run_script("check", "declared-permissions")
            events = self.events(folder)
        self.assertEqual([(e["command"], e.get("check"), e["outcome"]) for e in events],
                         [("survey", None, "not_run"), ("survey", None, "ok"), ("check", "declared-permissions", "failed")])
        self.assertNotIn(str(self.root), json.dumps(events))

    def test_the_skill_s_own_run_is_one_event(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"HARNESS_TRACE_DIR": folder}):
            stamp = sec_common.skill_run("access-control", None, "ok")
            self.assertEqual(self.events(folder), [])
            sec_common.skill_run("access-control", stamp, "failed")
            sec_common.skill_run("access-control", "yesterday", "ok")
            events = self.events(folder)
        self.assertEqual(len(events), 1)
        self.assertEqual((events[0]["skill"], events[0]["outcome"], events[0]["start"]), ("access-control", "failed", stamp))
        self.assertNotIn("script", events[0])

    def test_without_a_folder_nothing_is_written(self):
        with mock.patch.dict(os.environ, {"HARNESS_TRACE_DIR": ""}):
            self.assertIn("skip", sec_common.skill_run("access-control", None, "ok"))


if __name__ == "__main__":
    unittest.main()
