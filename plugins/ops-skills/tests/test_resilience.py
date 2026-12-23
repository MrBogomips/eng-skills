"""Scenarios for resilience.py: clients against declared dependencies; copies, restores and times of the data."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/resilience/scripts/resilience.py"
TEMPLATE = ROOT / "skills/resilience/assets/resilience.md"
MANIFEST = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
TODAY = "2026-12-01"
CARD = {"name": "card", "kind": "http", "code": ["src/Gate/Card.cs"],
        "time_limit": {"seconds": 4, "set_in": "src/Gate/Program.cs"},
        "retry": {"attempts": 2, "pause": "1 s", "relies_on": "the same key", "then": "pay at the desk"},
        "when_down": "the barrier opens", "tested_by": "tests/CardTests.cs"}
STAYS = {"name": "stays", "lose_at_most_minutes": 30, "back_within_minutes": 120, "keep_days": 1825,
         "enforced_by": "src/Gate/Cleanup.cs",
         "copy": {"every_minutes": 15, "by": "ops/copy.sh", "away": "a second provider", "alert": "the duty phone",
                  "kept_days": 30}}
RESTORE = {"done_on": "2026-11-05", "of": ["stays"], "minutes": 50, "lost_minutes": 12, "evidence": "ops/log.md"}
TAILORING = {"services": [{"name": "gate", "path": "src/Gate", "stack": "dotnet"}], "mechanism": "library-policies",
             "dependencies": [CARD], "data": [STAYS], "restore_every_days": 90, "restores": [RESTORE]}


def changed(entry: dict, **changes) -> dict:
    """A copy of an entry. `copy__away` changes a key of `copy`; "absent" takes the key away."""
    result = copy.deepcopy(entry)
    for key, value in changes.items():
        target, _, inner = key.partition("__")
        holder = result[target] if inner else result
        if value == "absent":
            holder.pop(inner or target)
        else:
            holder[inner or target] = value
    return result


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class Project(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for path in ("src/Gate/Program.cs", "src/Gate/Cleanup.cs", "tests/CardTests.cs", "ops/copy.sh"):
            self.write(path, "")
        self.write("src/Gate/Card.cs", "public class Card(HttpClient http);\n")
        self.tailor()

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(textwrap.dedent(text), encoding="utf-8")

    def tailor(self, **changes) -> None:
        self.write(".ops-skills/resilience.md", f"---\n{yaml.safe_dump(changed(TAILORING, **changes))}---\n")

    def run_script(self, *args: str, trace_dir: str = "") -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "HARNESS_TRACE_DIR"}
        if trace_dir:
            env["HARNESS_TRACE_DIR"] = trace_dir
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, env=env, capture_output=True, text=True)

    def check(self, name: str) -> tuple[int, list[str], str]:
        """Exit status, `rule name` of each finding, output."""
        run = self.run_script(name, "--today", TODAY)
        self.assertEqual("", run.stderr)
        block = yaml.safe_load(run.stdout.split("```yaml\n")[1].split("```")[0])
        found = re.findall(r"^- (OPS-R\d+) \w+ \S+ \[(.+?)\]:", run.stdout, re.M)
        self.assertEqual([f["rule"] for f in block["findings"]], [rule for rule, _ in found])
        return run.returncode, [" ".join(f) for f in found], run.stdout

    def assert_finds(self, check: str, *expected: str) -> str:
        status, found, output = self.check(check)
        self.assertEqual(list(expected), found, output)
        self.assertEqual(1 if expected else 0, status)
        return output

    def assert_not_run(self, check: str, reason: str) -> None:
        status, found, output = self.check(check)
        self.assertEqual((2, []), (status, found), output)
        self.assertIn(reason, output)
        self.assertIn(f"not_run: [{check}]", output)


class DependenciesTest(Project):
    def declare(self, **changes) -> None:
        self.tailor(dependencies=[changed(CARD, **changes)])

    def test_a_complete_entry_passes(self):
        self.assert_finds("dependencies")

    def test_a_client_no_entry_covers(self):
        self.write("src/Gate/Plates.cs", "\npublic class Plates(HttpClient http);\n")
        output = self.assert_finds("dependencies", "OPS-R1 src/Gate/Plates.cs")
        self.assertIn("src/Gate/Plates.cs:2", output)

    def test_a_client_of_another_kind_in_a_covered_file(self):
        self.write("src/Gate/Card.cs", "class Card(HttpClient http, NpgsqlDataSource db);")
        self.assert_finds("dependencies", "OPS-R1 src/Gate/Card.cs")

    def test_a_folder_covers_a_database_and_not_the_folder_beside_it(self):
        self.write("src/Gate/Data/Stays.cs", "class Stays(NpgsqlDataSource db);")
        self.write("src/Gate/Data2/Rates.cs", "class Rates(NpgsqlDataSource db);")
        base = changed(CARD, name="postgres", kind="database", code=["./src/Gate/Data/"])
        self.tailor(dependencies=[CARD, base])
        self.assert_finds("dependencies", "OPS-R1 src/Gate/Data2/Rates.cs")

    def test_comments_strings_tests_and_builds_are_not_clients(self):
        self.write("src/Gate/Notes.cs", '// HttpClient\n/* SmtpClient */ var a = "HttpClient"; var b = @"c:\\"; var c = "RestClient";\n')
        self.write("src/Gate/obj/Made.cs", "class Made(HttpClient http);")
        self.write("src/Gate/Gate.Tests/Fake.cs", "class Fake(HttpClient http);")
        self.assert_finds("dependencies")

    def test_java_clients(self):
        self.write("billing/src/main/java/App.java", "class App { RestTemplate desk; }")
        self.write("billing/src/main/java/Listener.java", 'class L { @RabbitListener(queues = "stays") void on() {} }')
        self.tailor(services=[{"name": "billing", "path": "billing", "stack": "java"}])
        self.assert_finds("dependencies", "OPS-R1 billing/src/main/java/App.java", "OPS-R1 billing/src/main/java/Listener.java")

    def test_no_time_limit(self):
        for limit in ("absent", None, {"seconds": 0, "set_in": "src/Gate/Program.cs"}, {"seconds": True}, {"seconds": 4},
                      {"seconds": 4, "set_in": "src/Gate/Gone.cs"}):
            with self.subTest(limit=limit):
                self.declare(time_limit=limit)
                self.assert_finds("dependencies", "OPS-R2 card.time_limit")

    def test_retries(self):
        self.declare(retry="none")
        self.assert_finds("dependencies")
        for retry in ("absent", "yes", {"attempts": "unlimited"}, changed(CARD["retry"], attempts=1),
                      changed(CARD["retry"], relies_on="absent"), changed(CARD["retry"], then="")):
            with self.subTest(retry=retry):
                self.declare(retry=retry)
                self.assert_finds("dependencies", "OPS-R3 card.retry")

    def test_what_users_get_and_its_test(self):
        self.declare(when_down="absent", tested_by="tests/Gone.cs")
        self.assert_finds("dependencies", "OPS-R1 card.when_down", "OPS-R1 card.tested_by")

    def test_an_open_entry_is_a_notice(self):
        self.tailor(dependencies=[{"name": "card", "kind": "http", "code": ["src/Gate/Card.cs"], "open": "no limit today"}])
        self.assertIn("notice: card is open: no limit today", self.assert_finds("dependencies"))

    def test_an_open_entry_still_names_its_code(self):
        self.tailor(dependencies=[CARD, {"name": "desk", "kind": "http", "open": "who answers"}])
        self.assert_finds("dependencies", "OPS-R1 desk.code")

    def test_an_http_entry_with_a_folder_is_a_notice(self):
        self.declare(code=["src/Gate"])
        self.assertIn("a new HTTP client in it is not noticed", self.assert_finds("dependencies"))

    def test_the_mechanism(self):
        self.tailor(mechanism="absent")
        self.assert_finds("dependencies", "OPS-R1 mechanism")

    def test_a_service_it_does_not_read_is_a_notice(self):
        self.tailor(services=[*TAILORING["services"], {"name": "kiosk", "stack": "other"}])
        self.assertIn("notice: service kiosk: its code is not read", self.assert_finds("dependencies"))

    def test_not_run(self):
        self.write("empty/A.cs", "class A;")
        for changes, reason in (({"services": "absent"}, "no `services`"), ({"dependencies": []}, "no `dependencies`"),
                                ({"services": [{"name": "gate", "path": "gone", "stack": "dotnet"}]}, "no folder gone"),
                                ({"services": [{"name": "gate", "stack": "dotnet"}]}, "no `path`"),
                                ({"services": [{"name": "gate", "path": "empty", "stack": "dotnet"}]}, "no client recognised"),
                                ({"dependencies": [CARD, CARD]}, "same name"), ({"dependencies": [{"kind": "http"}]}, "has a name"),
                                ({"dependencies": [changed(CARD, kind="soap")]}, "`kind` is one of")):
            with self.subTest(reason=reason):
                self.tailor(**changes)
                self.assert_not_run("dependencies", reason)


class DataTest(Project):
    def declare(self, **changes) -> None:
        self.tailor(data=[changed(STAYS, **changes)])

    def test_a_complete_entry_passes(self):
        self.assert_finds("data")

    def test_the_copy(self):
        for changes, name in (({"copy__every_minutes": 1440}, "copy.every_minutes"), ({"copy__every_minutes": "absent"}, "copy.every_minutes"),
                              ({"copy__away": None}, "copy.away"), ({"copy__by": "ops/gone.sh"}, "copy.by"),
                              ({"lose_at_most_minutes": "absent"}, "lose_at_most_minutes")):
            with self.subTest(name=name):
                self.declare(**changes)
                self.assert_finds("data", f"OPS-R7 stays.{name}")
        self.declare(copy="absent")
        self.assert_finds("data", "OPS-R7 stays.copy")

    def test_nobody_hears_that_it_failed(self):
        self.declare(copy__alert="absent")
        self.assert_finds("data", "OPS-R8 stays.copy.alert")

    def test_data_that_needs_no_copy(self):
        self.tailor(data=[{"name": "readings", "copy": {"none": "only the last is used"}, "keep_days": 2,
                           "enforced_by": "src/Gate/Cleanup.cs"}], restores=[])
        self.assert_finds("data")

    def test_never_restored(self):
        self.tailor(restores=[])
        self.assert_finds("data", "OPS-R9 stays.restore")

    def test_the_last_restore_counts(self):
        old = changed(RESTORE, done_on="2026-08-01")
        self.tailor(restores=[old])
        self.assertIn("more than 90 days ago", self.assert_finds("data", "OPS-R9 stays.restore"))
        self.tailor(restores=[RESTORE, old])
        self.assert_finds("data")

    def test_the_restore_age_at_its_limit(self):
        self.tailor(restores=[changed(RESTORE, done_on="2026-09-02")])
        self.assert_finds("data")
        self.tailor(restores=[changed(RESTORE, done_on="2026-09-01")])
        self.assert_finds("data", "OPS-R9 stays.restore")

    def test_a_restore_too_slow_or_that_lost_too_much(self):
        for changes in ({"minutes": 121}, {"lost_minutes": 31}):
            with self.subTest(changes=changes):
                self.tailor(restores=[changed(RESTORE, **changes)])
                self.assert_finds("data", "OPS-R9 stays.restore")
        self.declare(back_within_minutes="absent")
        self.assert_finds("data", "OPS-R9 stays.back_within_minutes")

    def test_how_long_it_is_kept(self):
        for changes, name in (({"keep_days": "absent"}, "keep_days"), ({"keep_days": "forever"}, "keep_days"),
                              ({"enforced_by": "absent"}, "enforced_by"), ({"enforced_by": "src/Gone.cs"}, "enforced_by"),
                              ({"copy__kept_days": "absent"}, "copy.kept_days"), ({"keep_days": 7}, "copy.kept_days")):
            with self.subTest(changes=changes):
                self.declare(**changes)
                self.assert_finds("data", f"OPS-R10 stays.{name}")
        for changes in ({"keep_days": "forever", "why": "the register of the owner"}, {"keep_days": 7, "copy__outlives": "erased again after a restore"},
                        {"enforced_by": "absent", "due_from": "2036-01-01"}):
            with self.subTest(changes=changes):
                self.declare(**changes)
                self.assert_finds("data")

    def test_a_deletion_already_due_needs_its_code(self):
        self.declare(enforced_by="absent", due_from="2026-11-30")
        self.assert_finds("data", "OPS-R10 stays.enforced_by")

    def test_an_open_entry_is_a_notice(self):
        self.tailor(data=[{"name": "stays", "open": "how much may be lost"}])
        self.assertIn("notice: stays is open", self.assert_finds("data"))

    def test_not_run(self):
        for changes, reason in (({"data": "absent"}, "no `data`"), ({"restore_every_days": "absent"}, "no `restore_every_days`"),
                                ({"restores": [changed(RESTORE, done_on="2026-12-02")]}, "not in the future"),
                                ({"restores": [changed(RESTORE, of=["stay"])]}, "names of `data`"),
                                ({"restores": [changed(RESTORE, evidence="absent")]}, "`evidence`"),
                                ({"restores": "yes"}, "a list of entries")):
            with self.subTest(reason=reason):
                self.tailor(**changes)
                self.assert_not_run("data", reason)


class CommonTest(Project):
    def test_known_findings_are_printed_and_do_not_fail(self):
        self.tailor(restores=[], known=[{"rule": "OPS-R9", "name": "stays.restore", "decision": "0007"}])
        status, found, output = self.check("data")
        self.assertEqual((0, ["OPS-R9 stays.restore"]), (status, found))
        self.assertIn('waived_by: "0007"', output)
        self.assertIn("verdict: {high: 0,", output)

    def test_known_covers_only_its_own_finding(self):
        self.tailor(data=[changed(STAYS, copy__away=None, copy__every_minutes=60)], known=[{"rule": "OPS-R7", "name": "stays.copy.away"}])
        self.assertEqual(1, self.check("data")[0])

    def test_a_known_entry_no_longer_found(self):
        self.tailor(known=[{"rule": "OPS-R9", "name": "stays.restore"}])
        self.assertIn("take it away", self.assert_finds("data"))
        self.assertNotIn("take it away", self.assert_finds("dependencies"))
        self.tailor(known=["OPS-R9"])
        self.assert_not_run("data", "`known`")

    def test_tailoring_that_cannot_be_read(self):
        path = ".ops-skills/resilience.md"
        for text, reason in (("no front matter", "no front matter"), ("---\na: [s3cret\n---\n", "not valid YAML"),
                             ("---\n- a\n---\n", "no front matter")):
            with self.subTest(text=text):
                self.write(path, text)
                self.assert_not_run("data", reason)
                self.assertNotIn("s3cret", self.check("data")[2])
        (self.root / path).write_bytes(b"\xff\xfe\x00")
        self.assert_not_run("data", "cannot be read")
        (self.root / path).unlink()
        self.assert_not_run("data", "no tailoring file")

    def test_the_template_is_valid_in_its_own_project(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        self.write(".ops-skills/resilience.md", text)
        for path in ("src/Shared/A.cs", "tests/Gate.Tests/CardClientTests.cs"):
            self.write(path, "")
        self.write("src/Gate/CardClient.cs", "class CardClient(HttpClient http);")
        self.write("src/Gate/PlateClient.cs", "class PlateClient(HttpClient http);")
        self.write("billing/App.java", "class App {}")
        self.assert_not_run("dependencies", "service billing: no client recognised")
        self.write("src/Gate/Card.cs", "")
        self.write(".ops-skills/resilience.md", text.replace("  - {name: billing, path: billing, stack: java}\n", ""))
        self.assertIn("plate-reader is open", self.assert_finds("dependencies"))
        self.assertIn("take it away", self.assert_finds("data"))

    def test_trace(self):
        folder = self.root / "traces"
        self.run_script("data", "--today", TODAY, trace_dir=str(folder))
        self.run_script("nothing", trace_dir=str(folder))
        self.run_script("--help", trace_dir=str(folder))
        events = [json.loads(line) for line in (folder / "ops-skills.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(["ok", "not_run", "ok"], [e["outcome"] for e in events])
        self.assertEqual({(MANIFEST["name"], MANIFEST["version"], "resilience")}, {(e["plugin"], e["version"], e["skill"]) for e in events})


if __name__ == "__main__":
    unittest.main()
