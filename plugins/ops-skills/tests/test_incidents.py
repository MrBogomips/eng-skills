"""Scenarios for incidents.py: alarms against runbooks, actions of the analyses, what is late."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/incident-readiness/scripts/incidents.py"
TEMPLATE = ROOT / "skills/incident-readiness/assets/incident-readiness.md"
ANALYSIS = ROOT / "skills/incident-readiness/assets/analysis.md"
MANIFEST = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
TODAY = "2026-12-01"
RULES = """groups:
  - name: shop
    rules:
      - alert: TillsDown
        expr: up == 0
        labels: {severity: page}
        annotations: {runbook: docs/runbooks/tills.md}
      - record: tills:up
        expr: sum(up)
      - alert: DiskFull
        expr: disk > 90
        labels: {severity: ticket}
"""
ACTIONS = """# 2026-10-02: no sales for an hour

| Time | What happened | Source |
|---|---|---|
| 10:02 | tills stop | log |

## Actions

| Action | Owner | By | Done when | State |
|---|---|---|---|---|
| Alert on failed sales | ada | 2026-12-20 | it fires in a test | open |
| Renew the key | ben | 2026-10-05 | a sale works | done |
"""
TAILORING = {
    "alarms": {"files": ["ops/alerts.yml"], "wakes": {"severity": ["page"]}, "runbook": "runbook", "others": []},
    "runbooks": {"tried": "Last tried:", "try_every_days": 180},
    "paging": {"way": "sms", "tried_on": "2026-11-20", "try_every_days": 31},
    "actions": {"files": "docs/incidents", "owner": "Owner", "by": "By", "state": "State", "closed": ["done"]},
}


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class Project(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = copy.deepcopy(TAILORING)
        self.write("ops/alerts.yml", RULES)
        self.write("docs/runbooks/tills.md", "# Tills\n\nLast tried: 2026-11-03, by ada, on the spare till.\n")
        self.write("docs/incidents/2026-10-02.md", ACTIONS)

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def run_script(self, *arguments: str, trace_dir: str = "") -> subprocess.CompletedProcess:
        environment = {**os.environ, "HARNESS_TRACE_DIR": trace_dir, "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, str(SCRIPT), *arguments], cwd=self.root, env=environment,
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def expect(self, check: str, *findings: str, code: int | None = None) -> str:
        self.write(".ops-skills/incident-readiness.md", f"---\n{yaml.safe_dump(self.data, sort_keys=False)}---\n")
        run = self.run_script(check, "--today", TODAY)
        found = [f"{rule} {name}" for rule, name in re.findall(r"(?m)^- (OPS-\w+) \w+ \S+ \[(.+?)\]:", run.stdout)]
        self.assertEqual(sorted(findings), sorted(found), run.stdout + run.stderr)
        self.assertEqual((1 if findings else 0) if code is None else code, run.returncode, run.stdout + run.stderr)
        return run.stdout


class RunbooksTest(Project):
    def test_all_there(self) -> None:
        self.assertNotIn("notice", self.expect("runbooks"))

    def test_an_alarm_without_a_runbook(self) -> None:
        self.write("ops/alerts.yml", RULES.replace("annotations: {runbook: docs/runbooks/tills.md}", "for: 5m"))
        self.assertIn("ops/alerts.yml:4", self.expect("runbooks", "OPS-I1 runbook.TillsDown"))

    def test_a_runbook_that_does_not_exist(self) -> None:
        (self.root / "docs/runbooks/tills.md").unlink()
        self.assertIn("docs/runbooks/tills.md", self.expect("runbooks", "OPS-I1 runbook.TillsDown"))

    def test_a_heading_of_a_runbook(self) -> None:
        self.write("ops/alerts.yml", RULES.replace("tills.md", "tills.md#down"))
        self.expect("runbooks")

    def test_an_address_is_a_notice(self) -> None:
        self.write("ops/alerts.yml", RULES.replace("docs/runbooks/tills.md", "'https://wiki.example.org/tills'"))
        self.assertIn("notice: TillsDown", self.expect("runbooks"))
        self.assertIn("notice: TillsDown", self.expect("due"))

    def test_a_file_outside_the_project_is_a_notice(self) -> None:
        self.write("ops/alerts.yml", RULES.replace("docs/runbooks/tills.md", "../../etc/hosts"))
        self.assertIn("notice: TillsDown", self.expect("runbooks"))

    def test_what_is_not_read_is_a_notice(self) -> None:
        for change in (RULES + "---\nkind: ConfigMap\ndata: {}\n", RULES.replace("- name: shop", "- name: shop\n    labels: {severity: page}"),
                       RULES.replace("severity: ticket", "severity: '{{ .Values.severity }}'")):
            with self.subTest(change=change):
                self.write("ops/alerts.yml", change)
                self.assertIn("read", self.expect("runbooks"))

    def test_the_line_of_the_second_alarm_of_a_name(self) -> None:
        self.write("ops/alerts.yml", RULES.replace("severity: ticket", "severity: page").replace("DiskFull", "TillsDown"))
        self.assertIn("ops/alerts.yml:10", self.expect("runbooks", "OPS-I1 runbook.TillsDown"))

    def test_a_kubernetes_resource(self) -> None:
        inner = "".join(f"  {line}\n" for line in RULES.splitlines())
        self.write("ops/alerts.yml", f"kind: PrometheusRule\nspec:\n{inner}".replace("tills.md", "gone.md"))
        self.expect("runbooks", "OPS-I1 runbook.TillsDown")

    def test_alarms_of_another_product(self) -> None:
        self.data["alarms"] = {"others": [{"name": "Door", "runbook": "docs/runbooks/tills.md"}, {"name": "Heat"}]}
        self.expect("runbooks", "OPS-I1 runbook.Heat")

    def test_nothing_wakes(self) -> None:
        self.data["alarms"]["wakes"] = {"severity": ["critical"]}
        self.assertIn("matches no rule", self.expect("runbooks"))
        self.data["paging"]["tried_on"] = None  # nobody is woken, so there is no way to try
        self.assertIn("matches no rule", self.expect("due"))

    def test_not_run(self) -> None:
        for change in ({"files": ["gone.yml"]}, {"files": []}, {"wakes": {}}, {"wakes": {"severity": "page"}},
                       {"files": ["docs/runbooks/tills.md"]}, {"others": ["Door"]}):
            with self.subTest(change=change):
                self.data["alarms"] = {**TAILORING["alarms"], **change}
                self.assertIn("not_run: [runbooks]", self.expect("runbooks", code=2))

    def test_known_needs_a_decision(self) -> None:
        (self.root / "docs/runbooks/tills.md").unlink()
        self.data["known"] = [{"rule": "OPS-I1", "name": "runbook.TillsDown"}]
        self.expect("runbooks", "OPS-I1 runbook.TillsDown")
        self.data["known"][0]["decision"] = "0004"
        self.assertIn('waived_by: "0004"', self.expect("runbooks", "OPS-I1 runbook.TillsDown", code=0))


class ActionsTest(Project):
    def row(self, old: str, new: str) -> None:
        self.write("docs/incidents/2026-10-02.md", ACTIONS.replace(old, new))

    def test_complete(self) -> None:
        self.assertNotIn("notice", self.expect("actions"))

    def test_no_owner(self) -> None:
        for owner in ("", " - ", "—", "**TBD**", "TBD?", "?", "`-`", "unassigned"):
            with self.subTest(owner=owner):
                self.row("| ada |", f"| {owner} |")
                self.assertIn(":11", self.expect("actions", "OPS-I3 owner.docs/incidents/2026-10-02.md.alert-on-failed-sales"))

    def test_no_date(self) -> None:
        for by in ("", "soon", "20 December", "2026-02-31"):
            with self.subTest(by=by):
                self.row("2026-12-20", by)
                self.expect("actions", "OPS-I3 by.docs/incidents/2026-10-02.md.alert-on-failed-sales")

    def test_a_closed_action_needs_no_date(self) -> None:
        self.row("2026-10-05", "")
        self.expect("actions")

    def test_proposed_is_a_notice(self) -> None:
        self.row("| ada |", "| ada (proposed) |")
        self.assertIn("only proposed", self.expect("actions"))

    def test_no_table_is_a_notice(self) -> None:
        self.write("docs/incidents/2026-06-01.md", "## Actions\n\n- Be careful.\n")
        self.assertIn("2026-06-01.md: no table", self.expect("actions"))

    def test_other_titles(self) -> None:
        self.row("| Owner | By |", "| Chi | Entro |")
        self.data["actions"].update(owner="Chi", by="Entro")
        self.assertNotIn("notice", self.expect("actions"))

    def test_the_template_has_the_columns(self) -> None:
        self.write("docs/incidents/2026-10-02.md", ANALYSIS.read_text(encoding="utf-8"))
        self.assertNotIn("notice", self.expect("actions"))

    def test_not_run(self) -> None:
        self.write("docs/empty/a.txt", "")
        for folder in ("gone", "docs/empty"):
            self.data["actions"]["files"] = folder
            self.expect("actions", code=2)

    def test_a_password_is_not_printed(self) -> None:
        self.row("| Alert on failed sales | ada |", "| https://bob:Hunter2@example.org | |")
        self.assertNotIn("unter2", self.expect("actions", "OPS-I3 owner.docs/incidents/2026-10-02.md.httpsexampleorg"))


class DueTest(Project):
    def test_nothing_late(self) -> None:
        self.assertNotIn("notice", self.expect("due"))

    def test_a_runbook_never_tried(self) -> None:
        for line in ("Last tried: never", "Tried by nobody", "**Last tried:** 2027-01-01", "last tried: 2026-05-01",
                     "Last tried: never (written 2026-11-10)", "Last tried: never. Next trial by 2026-11-30",
                     "| Last tried: | | 2026-11-01 | written |"):
            with self.subTest(line=line):
                self.write("docs/runbooks/tills.md", f"# Tills\n\n{line}\n")
                self.expect("due", "OPS-I2 late.docs/runbooks/tills.md")

    def test_the_mark_without_its_colon(self) -> None:
        self.data["runbooks"]["tried"] = "Last tried"
        self.expect("due")
        self.write("docs/runbooks/tills.md", "| Last tried: | 2026-11-03 |\n")
        self.expect("due")

    def test_a_missing_runbook_is_left_to_the_other_check(self) -> None:
        (self.root / "docs/runbooks/tills.md").unlink()
        self.expect("due")

    def test_the_way_of_a_page(self) -> None:
        for tried in (None, "2026-10-01", "2027-01-01"):
            with self.subTest(tried=tried):
                self.data["paging"]["tried_on"] = tried
                self.expect("due", "OPS-I4 late.paging")
        del self.data["paging"]
        self.assertIn("31 was used", self.expect("due", "OPS-I4 late.paging"))

    def test_an_action_past_its_date(self) -> None:
        self.write("docs/incidents/2026-10-02.md", ACTIONS.replace("2026-12-20", "2026-11-30"))
        self.expect("due", "OPS-I3 late.docs/incidents/2026-10-02.md.alert-on-failed-sales")

    def test_the_state_is_compared_whole(self) -> None:
        late = ACTIONS.replace("2026-12-20", "2026-11-30")
        for closed in ("done", ["done"]):
            self.data["actions"]["closed"] = closed
            for state, code in (("**Done**", 0), ("done 2026-11-29", 0), ("open", 1), ("done? no, half", 1), ("", 1)):
                with self.subTest(closed=closed, state=state):
                    self.write("docs/incidents/2026-10-02.md", late.replace("| open |", f"| {state} |"))
                    self.expect("due", *["OPS-I3 late.docs/incidents/2026-10-02.md.alert-on-failed-sales"] * code)

    def test_a_state_that_closes_is_a_word(self) -> None:
        for closed in (["\u2705"], ["done", "100%"]):
            self.data["actions"]["closed"] = closed
            self.expect("actions", code=2)
            self.expect("due", code=2)

    def test_a_new_date_replaces_the_old_one(self) -> None:
        self.write("docs/incidents/2026-10-02.md", ACTIONS.replace("2026-12-20", "~~2026-11-01~~ 2026-12-20"))
        self.expect("due")

    def test_no_column_of_the_state_is_a_notice(self) -> None:
        self.write("docs/incidents/2026-10-02.md", ACTIONS.replace("| State |", "| Status |"))
        self.assertIn("no column of the state", self.expect("due", "OPS-I3 late.docs/incidents/2026-10-02.md.renew-the-key"))

    def test_known_belongs_to_one_check(self) -> None:
        self.data["known"] = [{"rule": "OPS-I3", "name": "late.gone", "decision": "0004"}]
        self.assertNotIn("take it away", self.expect("actions"))
        self.assertIn("take it away", self.expect("due"))

    def test_no_incident_yet(self) -> None:
        self.data["paging"]["tried_on"] = None
        self.data["actions"]["files"] = "docs/none"
        self.assertIn("no action was compared", self.expect("due", "OPS-I4 late.paging"))

    def test_only_one_part(self) -> None:
        del self.data["alarms"]
        self.assertIn("no `alarms`", self.expect("due"))
        self.data["actions"]["files"] = "docs/none"
        self.expect("due", code=2)
        del self.data["actions"]
        self.expect("due", code=2)


class ScriptTest(Project):
    def test_no_tailoring_is_not_run(self) -> None:
        run = self.run_script("due")
        self.assertEqual(2, run.returncode)
        self.assertIn("not_run: [due]", run.stdout)

    def test_the_template_is_complete(self) -> None:
        text = TEMPLATE.read_text(encoding="utf-8")
        self.data = yaml.safe_load(text.split("---\n")[1])
        self.write(self.data["alarms"]["files"][0], RULES.replace("severity: page", "urgency: night"))
        self.write(self.data["actions"]["files"] + "/a.md", ACTIONS)
        self.assertNotIn("notice", self.expect("runbooks") + self.expect("actions"))
        self.expect("due", "OPS-I4 late.paging")

    def test_trace_and_constants(self) -> None:
        traces = self.root / "traces"
        self.run_script("due", trace_dir=str(traces))
        event = json.loads((traces / "ops-skills.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((MANIFEST["name"], MANIFEST["version"], "incident-readiness", "not_run"),
                         (event["plugin"], event["version"], event["skill"], event["outcome"]))
        self.assertTrue((ROOT / event["script"]).is_file())


if __name__ == "__main__":
    unittest.main()
