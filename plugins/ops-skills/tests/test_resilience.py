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
         "enforced_by": "src/Gate/Cleanup.cs", "deletes_since": "2026-01-10",
         "copy": {"every_minutes": 15, "by": "ops/copy.sh", "away": "a second provider", "alert": "the duty phone",
                  "kept_days": 30}}
RESTORE = {"done_on": "2026-11-05", "of": ["stays"], "minutes": 50, "lost_minutes": 12, "evidence": "ops/copy.sh"}
TAILORING = {"services": [{"name": "gate", "path": "src/Gate", "stack": "dotnet"}], "mechanism": "library-policies",
             "dependencies": [CARD], "data": [STAYS], "restore_every_days": 90, "restore_steps": "ops/copy.sh",
             "restores": [RESTORE]}
LATER = "2027-02-01"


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
    extra_env: dict = {}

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
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, env={**env, **self.extra_env},
                              capture_output=True, text=True)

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
        output = self.assert_finds("dependencies", "OPS-R1 src/Gate/Plates.cs:http")
        self.assertIn("src/Gate/Plates.cs:2", output)

    def test_a_client_of_another_kind_in_a_covered_file(self):
        self.write("src/Gate/Card.cs", "class Card(HttpClient http, NpgsqlDataSource db);")
        self.assert_finds("dependencies", "OPS-R1 src/Gate/Card.cs:database")

    def test_a_folder_covers_a_database_and_not_the_folder_beside_it(self):
        self.write("src/Gate/Data/Stays.cs", "class Stays(NpgsqlDataSource db);")
        self.write("src/Gate/Data2/Rates.cs", "class Rates(NpgsqlDataSource db);")
        base = changed(CARD, name="postgres", kind="database", code=["./src/Gate/Data/"])
        self.tailor(dependencies=[CARD, base])
        self.assert_finds("dependencies", "OPS-R1 src/Gate/Data2/Rates.cs:database")

    def test_comments_strings_tests_and_builds_are_not_clients(self):
        self.write("src/Gate/Notes.cs", '// HttpClient\n/* SmtpClient */ var a = "HttpClient"; var b = @"c:\\"; var c = "RestClient";\n')
        self.write("src/Gate/obj/Made.cs", "class Made(HttpClient http);")
        self.write("src/Gate/Gate.Tests/Fake.cs", "class Fake(HttpClient http);")
        self.assert_finds("dependencies")

    def test_java_clients(self):
        self.write("billing/src/main/java/App.java", "class App { RestTemplate desk; }")
        self.write("billing/src/main/java/Listener.java", 'class L { @RabbitListener(queues = "stays") void on() {} }')
        self.tailor(services=[{"name": "billing", "path": "billing", "stack": "java"}])
        self.assert_finds("dependencies", "OPS-R1 billing/src/main/java/App.java:http", "OPS-R1 billing/src/main/java/Listener.java:broker")

    def test_every_known_client(self):
        def kinds(path: str, text: str, stack: str) -> set:
            self.write(path, text)
            self.tailor(services=[{"name": "s", "path": path.split("/")[0], "stack": stack}],
                        dependencies=[changed(CARD, kind="other")])
            return {name.rsplit(":", 1)[1] for name in self.check("dependencies")[1]}

        for text, kind in (
                ("class A(IHttpClientFactory f);", "http"), ("GrpcChannel c;", "http"), ("class Db : IdentityDbContext<User>;", "database"),
                ("class R(IDbContextFactory<Db> f);", "database"), ("class R(GateDbContext db);", "database"),
                ("class R(System.Data.IDbConnection c);", "database"), ("IConnectionFactory f;", "broker"),
                ("ServiceBusProcessor p;", "broker"), ("class C : IConsumer<Paid>;", "broker"), ("ISmtpClient s;", "mail"),
                ("BlobContainerClient b;", "storage"), ("IConnectionMultiplexer m;", "cache"), ("IDistributedCache c;", "cache"),
                ('var p = @$"c:\\"; var c = new SmtpClient("h");', "mail"),
                ('var s = """"a """ b""""; class A(SmtpClient s);', "mail"), ("var q = '\"'; SmtpClient s;", "mail"),
                ("using var c = new HttpClient();", "http"), ("using Http = System.Net.Http.HttpClient;\nclass M(Http h);", "http"),
                ("class U(UserDbContext db);", "database"), ("class U(AddressDbContext db);", "database")):
            with self.subTest(text=text):
                self.assertEqual({kind}, kinds("net/A.cs", text, "dotnet"))
        for text, kind in (
                ("WebClient c;", "http"), ("@FeignClient(name = \"x\") interface A {}", "http"), ("HttpURLConnection c;", "http"),
                ("interface R extends ReactiveCrudRepository<A, B> {}", "database"), ("EntityManagerFactory f;", "database"),
                ("@org.springframework.kafka.annotation.KafkaListener(topics = \"a\") void on() {}", "broker"),
                ("AmqpTemplate t;", "broker"), ("JavaMailSender m;", "mail"), ("S3Client s;", "storage"), ("StringRedisTemplate t;", "cache"),
                ('String s = """\na \\""" b\n"""; JavaMailSender m;', "mail"),
                ('String s = """\nGET /api/* \\\nRestClient\n"""; JavaMailSender m; /* end */', "mail")):
            with self.subTest(text=text):
                self.assertEqual({kind}, kinds("jvm/A.java", text, "java"))

    def test_names_that_are_not_clients(self):
        self.write("src/Gate/Notes.cs", """\
            using HttpClient = Other.Thing;
            using Mail.SmtpClient;
            #region SmtpClient helpers
            services.AddDbContext<Db>(); services.AddDeskDbContext(); class MyHttpClientish; var a = $@"HttpClient \"; var b = \"\"\"\"SmtpClient\"\"\"\";
            """)
        self.assertEqual([], [n for n in self.check("dependencies")[1] if "Db" not in n and "database" not in n])

    def test_folders_that_do_not_run_in_production(self):
        for folder in ("obj", "bin", "test", "tests", "Gate.Tests", "Gate.UnitTests", "GateTests", "Gate.Tests.Unit",
                       "gate.tests", "packages.test"):
            self.write(f"src/Gate/{folder}/A.cs", "SmtpClient s;")
        self.assert_finds("dependencies")
        for folder in ("Build", "Target", "Latest"):
            self.write(f"src/Gate/{folder}/A.cs", "SmtpClient s;")
        self.assert_finds("dependencies", *(f"OPS-R1 src/Gate/{f}/A.cs:mail" for f in ("Build", "Latest", "Target")))

    def test_java_source_sets(self):
        for folder in ("src/test/java/a", "src/integrationTest/java/a", "src/it/java", "target/generated", "build/x"):
            self.write(f"billing/{folder}/A.java", "JavaMailSender m;")
        self.write("billing/src/main/java/acme/target/A.java", "JavaMailSender m;")
        self.tailor(services=[{"name": "billing", "path": "billing", "stack": "java"}])
        self.assert_finds("dependencies", "OPS-R1 billing/src/main/java/acme/target/A.java:mail")

    def test_java_sources_that_are_generated(self):
        for folder in ("target/generated-sources/openapi/src/main/java/api", "build/generated/src/main/java", "node_modules/x/src/main/java",
                       "acme.tests/src/acme"):
            self.write(f"billing/{folder}/A.java", "RestTemplate t;")
        self.write("billing/src/main/java/A.java", "JavaMailSender m;")
        self.tailor(services=[{"name": "billing", "path": "billing", "stack": "java"}])
        self.assert_finds("dependencies", "OPS-R1 billing/src/main/java/A.java:mail")

    def test_a_production_folder_with_the_name_of_a_test(self):
        self.write("src/Gate/BloodTests/A.cs", "SmtpClient s;")
        self.write("src/Gate/DeskTests/A.cs", "SmtpClient s;")
        self.write("src/Gate/DeskTests/DeskTests.csproj", "")
        output = self.assert_finds("dependencies")
        self.assertIn("notice: service gate: src/Gate/BloodTests taken for test code", output)
        self.assertNotIn("DeskTests taken", output)
        self.tailor(services=[{**TAILORING["services"][0], "also": ["./src/Gate/BloodTests"]}])
        self.assertNotIn("taken for test code", self.assert_finds("dependencies", "OPS-R1 src/Gate/BloodTests/A.cs:mail"))

    def test_also_and_paths_written_another_way(self):
        self.write("src/Shared/Mail.cs", "SmtpClient s;")
        gate = {"name": "gate", "path": "src/../src/Gate", "stack": "dotnet", "also": ["src/Shared"]}
        self.tailor(services=[gate, {**gate, "name": "desk"}])
        self.assert_finds("dependencies", "OPS-R1 src/Shared/Mail.cs:mail")

    def test_the_file_that_sets_a_limit_is_not_covered_by_it(self):
        self.write("src/Gate/Program.cs", "var c = new HttpClient();")
        self.assert_finds("dependencies", "OPS-R1 src/Gate/Program.cs:http")

    def test_no_time_limit(self):
        for limit, what in (("absent", "seconds"), (None, "seconds"), ({"seconds": 0, "set_in": "src/Gate/Program.cs"}, "seconds"),
                            ({"seconds": True}, "seconds"), ({"seconds": 4}, "set_in"), ({"seconds": 4, "set_in": "src/Gone.cs"}, "set_in")):
            with self.subTest(limit=limit):
                self.declare(time_limit=limit)
                self.assertIn(" high ", self.assert_finds("dependencies", f"OPS-R2 card.time_limit.{what}"))

    def test_what_the_repository_does_not_hold_is_a_notice(self):
        self.declare(time_limit={"seconds": 4, "set_in": {"outside": "the mesh"}})
        self.assertIn("notice: card: `time_limit.set_in` is outside the repository: the mesh", self.assert_finds("dependencies"))
        self.declare(time_limit={"none": "the broker calls us"})
        self.assertIn("notice: card: no time limit: the broker calls us", self.assert_finds("dependencies"))

    def test_retries(self):
        for retry in ("none", changed(CARD["retry"], pause=1)):
            self.declare(retry=retry)
            self.assert_finds("dependencies")
        for retry, what in (("absent", "attempts"), ("yes", "attempts"), (changed(CARD["retry"], attempts="unlimited"), "attempts"),
                            (changed(CARD["retry"], attempts=1), "attempts"), (changed(CARD["retry"], attempts=2.5), "attempts"),
                            (changed(CARD["retry"], relies_on="absent"), "relies_on"), (changed(CARD["retry"], pause=""), "pause"),
                            (changed(CARD["retry"], then=""), "then")):
            with self.subTest(retry=retry):
                self.declare(retry=retry)
                self.assert_finds("dependencies", f"OPS-R3 card.retry.{what}")

    def test_what_users_get_and_its_test(self):
        self.declare(when_down="absent", tested_by="tests/Gone.cs")
        self.assert_finds("dependencies", "OPS-R1 card.when_down", "OPS-R1 card.tested_by")

    def test_an_open_entry_is_a_notice_until_its_date(self):
        entry = {"name": "card", "kind": "http", "code": ["src/Gate/Card.cs"], "open": "no limit today"}
        self.tailor(dependencies=[{**entry, "decide_by": TODAY}])
        self.assertIn(f"notice: card is open until {TODAY}: no limit today", self.assert_finds("dependencies"))
        for by, what in ((None, "decide_by"), ("2099-01-01", "decide_by"), ("2026-11-30", "decide_by.passed")):
            with self.subTest(by=by):
                self.tailor(dependencies=[{**entry, "decide_by": by}])
                self.assert_finds("dependencies", f"OPS-R1 card.{what}")

    def test_an_open_entry_still_names_its_code(self):
        self.tailor(dependencies=[CARD, {"name": "desk", "kind": "http", "open": "who answers", "decide_by": LATER}])
        self.assert_finds("dependencies", "OPS-R1 desk.code")

    def test_an_http_entry_with_a_folder_is_a_notice(self):
        self.declare(code=["src/Gate"])
        self.assertIn("a new HTTP client in it is not noticed", self.assert_finds("dependencies"))

    def test_the_mechanism(self):
        self.tailor(mechanism="absent")
        self.assertIn("notice: `mechanism` is not given", self.assert_finds("dependencies"))
        self.tailor(mechanism="luck")
        self.assert_not_run("dependencies", "`mechanism` is one of")

    def test_a_blind_service_does_not_hide_the_findings_of_another(self):
        self.write("empty/A.cs", "class A;")
        self.write("src/Gate/Mail.cs", "SmtpClient s;")
        self.tailor(services=[*TAILORING["services"], {"name": "desk", "path": "empty", "stack": "dotnet"}])
        self.assertIn("notice: service desk: no client", self.assert_finds("dependencies", "OPS-R1 src/Gate/Mail.cs:mail"))

    def test_known_findings_do_not_hide_a_blind_service(self):
        self.write("empty/A.cs", "class A;")
        self.write("src/Gate/Mail.cs", "SmtpClient s;")
        self.tailor(services=[*TAILORING["services"], {"name": "desk", "path": "empty", "stack": "dotnet"}],
                    known=[{"rule": "OPS-R1", "name": "src/Gate/Mail.cs:mail"}])
        self.assert_not_run("dependencies", "service desk: no client")

    def test_a_service_it_does_not_read_is_a_notice(self):
        self.tailor(services=[*TAILORING["services"], {"name": "kiosk", "stack": "other"}])
        self.assertIn("notice: service kiosk: its code is not read", self.assert_finds("dependencies"))

    def test_not_run(self):
        self.write("empty/A.cs", "class A;")
        for changes, reason in (({"services": "absent"}, "no `services`"), ({"dependencies": []}, "no `dependencies`"),
                                ({"services": [{"name": "gate", "path": "gone", "stack": "dotnet"}]}, "no folder gone"),
                                ({"services": [{"name": "gate", "stack": "dotnet"}]}, "no `path`"),
                                ({"services": [{"name": "gate", "path": "src/Gate", "stack": "csharp"}]}, "`stack` is"),
                                ({"services": [{"name": "gate", "path": "src/Gate", "stack": ["dotnet"]}]}, "`stack` is"),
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
        for changes, name in (({"copy__every_minutes": 31}, "copy.too_rare"), ({"copy__every_minutes": "absent"}, "copy.every_minutes"),
                              ({"copy__away": None}, "copy.away"), ({"copy__by": "ops/gone.sh"}, "copy.by"),
                              ({"lose_at_most_minutes": "absent"}, "lose_at_most_minutes")):
            with self.subTest(name=name):
                self.declare(**changes)
                self.assertIn(" high ", self.assert_finds("data", f"OPS-R7 stays.{name}"))
        self.declare(copy="absent")
        self.assert_finds("data", "OPS-R7 stays.copy")

    def test_a_provider_that_copies_every_change(self):
        self.tailor(data=[changed(STAYS, lose_at_most_minutes=0, copy__every_minutes=0, copy__by={"outside": "the provider's snapshots"})],
                    restores=[changed(RESTORE, lost_minutes=0)])
        self.assertIn("`copy.by` is outside the repository: the provider's snapshots", self.assert_finds("data"))

    def test_data_inside_the_copy_of_another(self):
        phones = {"name": "phones", "keep_days": 20, "enforced_by": "src/Gate/Cleanup.cs", "deletes_since": "2026-01-10", "copy": {"with": "stays"}}
        self.tailor(data=[STAYS, phones])
        self.assert_finds("data", "OPS-R10 phones.copy.kept_longer")
        self.tailor(data=[STAYS, changed(phones, copy__outlives="erased again after a restore")])
        self.assertIn("notice: phones: stays in the copies after its time", self.assert_finds("data"))
        self.tailor(data=[changed(STAYS, copy__kept_days="absent"), phones])
        self.assert_finds("data", "OPS-R10 stays.copy.kept_days", "OPS-R10 phones.copy.kept_days")
        for holder in ("gone", "phones", ["stays"]):
            self.tailor(data=[STAYS, changed(phones, copy__with=holder)])
            self.assert_not_run("data", "`copy.with` names an entry")

    def test_nobody_hears_that_it_failed(self):
        self.declare(copy__alert="absent")
        self.assert_finds("data", "OPS-R8 stays.copy.alert")

    def test_data_that_needs_no_copy(self):
        self.tailor(data=[{"name": "readings", "copy": {"none": "only the last is used"}, "keep_days": 2, "deletes_since": "2026-01-10",
                           "enforced_by": "src/Gate/Cleanup.cs"}], restores=[], restore_steps="absent")
        self.assertIn("notice: readings: no copy: only the last is used", self.assert_finds("data"))

    def test_never_restored(self):
        self.tailor(restores=[])
        self.assert_finds("data", "OPS-R9 stays.restore.missing")

    def test_the_steps_to_restore(self):
        self.tailor(restore_steps="absent")
        self.assert_finds("data", "OPS-R9 restore_steps")

    def test_the_last_restore_counts(self):
        old = changed(RESTORE, done_on="2026-08-01")
        self.tailor(restores=[old])
        self.assertIn("more than 90 days ago", self.assert_finds("data", "OPS-R9 stays.restore.old"))
        for restores in ([RESTORE, old], [old, RESTORE], [changed(RESTORE, minutes=500), RESTORE]):
            self.tailor(restores=restores)
            self.assert_finds("data")

    def test_the_restore_age_at_its_limit(self):
        self.tailor(restores=[changed(RESTORE, done_on="2026-09-02")])
        self.assert_finds("data")
        self.tailor(restores=[changed(RESTORE, done_on="2026-09-01")])
        self.assert_finds("data", "OPS-R9 stays.restore.old")

    def test_no_figure_for_the_age_of_a_restore(self):
        self.tailor(restore_every_days="absent", restores=[changed(RESTORE, done_on="2026-08-01")])
        self.assertIn("90 was used", self.assert_finds("data", "OPS-R9 stays.restore.old"))

    def test_a_restore_too_slow_or_that_lost_too_much(self):
        for changes, what in (({"minutes": 121}, "slow"), ({"lost_minutes": 31}, "lost")):
            with self.subTest(changes=changes):
                self.tailor(restores=[changed(RESTORE, **changes)])
                self.assert_finds("data", f"OPS-R9 stays.restore.{what}")
        self.tailor(restores=[changed(RESTORE, minutes=120, lost_minutes=30)])
        self.assert_finds("data")
        self.declare(back_within_minutes="absent")
        self.assert_finds("data", "OPS-R9 stays.back_within_minutes")

    def test_a_restore_that_does_not_count(self):
        for change, reason in (({"done_on": "2026-12-03"}, "in the future"), ({"of": ["stay"]}, "names stay, which is not"),
                               ({"evidence": "absent"}, "`evidence` is not given"), ({"evidence": "ops/gone.md"}, "does not exist"),
                               ({"minutes": 0}, "`minutes`"), ({"lost_minutes": -1}, "`lost_minutes`")):
            with self.subTest(reason=reason):
                self.tailor(restores=[changed(RESTORE, **change)])
                output = self.assert_finds("data", "OPS-R9 stays.restore.missing")
                self.assertRegex(output, "notice: .*resilience.md:[0-9]+: this restore is not counted: .*" + re.escape(reason))
        self.tailor(restores=[changed(RESTORE, evidence="https://tickets.example.org/7")])
        self.assert_finds("data")

    def test_how_long_it_is_kept(self):
        for changes, name in (({"keep_days": "absent"}, "keep_days"), ({"keep_days": "forever"}, "why"),
                              ({"enforced_by": "absent"}, "enforced_by"), ({"enforced_by": "src/Gone.cs"}, "enforced_by"),
                              ({"deletes_since": None}, "deletes_since"), ({"deletes_since": "2026-12-02"}, "deletes_since"),
                              ({"copy__kept_days": "absent"}, "copy.kept_days"), ({"keep_days": 29}, "copy.kept_longer")):
            with self.subTest(changes=changes):
                self.declare(**changes)
                self.assert_finds("data", f"OPS-R10 stays.{name}")
        for changes in ({"keep_days": "forever", "why": "the register of the owner"}, {"keep_days": 30},
                        {"keep_days": 7, "copy__outlives": "erased again after a restore"}):
            with self.subTest(changes=changes):
                self.declare(**changes)
                self.assert_finds("data")

    def test_a_deletion_not_due_yet(self):
        self.declare(enforced_by="absent", due_from="2031-11-29")
        self.assertIn("nothing deletes it yet, first due: 2031-11-29", self.assert_finds("data"))
        self.declare(enforced_by="absent", due_from="2099-01-01")
        self.assert_finds("data", "OPS-R10 stays.due_from")
        self.declare(enforced_by="absent", due_from=TODAY)
        self.assert_finds("data", "OPS-R10 stays.enforced_by")

    def test_an_open_entry_is_still_compared(self):
        self.tailor(data=[changed(STAYS, open="who hears", decide_by=LATER, copy__alert="absent", copy__every_minutes=60)], restores=[])
        output = self.assert_finds("data", "OPS-R7 stays.copy.too_rare", "OPS-R9 stays.restore.missing")
        self.assertIn(f"stays is open until {LATER}: who hears", output)

    def test_proposed_figures_are_a_notice(self):
        self.declare(proposed=["lose_at_most_minutes"])
        self.assertIn("for the owner to confirm: lose_at_most_minutes", self.assert_finds("data"))

    def test_an_open_entry_is_a_notice(self):
        self.tailor(data=[{"name": "stays", "open": "how much may be lost", "decide_by": LATER}])
        self.assertIn("notice: stays is open", self.assert_finds("data"))
        self.tailor(data=[{"name": "stays", "open": "how much may be lost"}])
        self.assert_finds("data", "OPS-R7 stays.decide_by")

    def test_not_run(self):
        for changes, reason in (({"data": "absent"}, "no `data`"), ({"restore_every_days": "often"}, "a number of days"),
                                ({"restores": "yes"}, "a list of entries")):
            with self.subTest(reason=reason):
                self.tailor(**changes)
                self.assert_not_run("data", reason)


class CommonTest(Project):
    def test_known_findings_are_printed_and_do_not_fail(self):
        self.tailor(restores=[], known=[{"rule": "OPS-R9", "name": "stays.restore.missing", "decision": "0007"}])
        status, found, output = self.check("data")
        self.assertEqual((0, ["OPS-R9 stays.restore.missing"]), (status, found))
        self.assertIn('waived_by: "0007"', output)
        self.assertIn("verdict: {high: 0,", output)

    def test_known_covers_only_its_own_finding(self):
        self.tailor(data=[changed(STAYS, copy__away=None, copy__every_minutes=60)], known=[{"rule": "OPS-R7", "name": "stays.copy.away"}])
        self.assertEqual(1, self.check("data")[0])
        self.write("src/Gate/Old.cs", "class Old(HttpClient h, SmtpClient m);")
        self.tailor(known=[{"rule": "OPS-R1", "name": "src/Gate/Old.cs:http"}])
        self.assertEqual(1, self.check("dependencies")[0])
        self.tailor(known=[{"rule": "OPS-R2", "name": "src/Gate/Old.cs:http"}, {"rule": "OPS-R1", "name": "src/Gate/Old.cs:mail"}])
        self.assertEqual(1, self.check("dependencies")[0])

    def test_what_comes_with_time_needs_a_decision(self):
        for restores, what in (([], "missing"), ([changed(RESTORE, done_on="2026-01-01")], "old")):
            self.tailor(restores=restores, known=[{"rule": "OPS-R9", "name": f"stays.restore.{what}"}])
            status, _, output = self.check("data")
            self.assertEqual(1, status)
            self.assertIn(f"`known` does not cover stays.restore.{what}", output)

    def test_a_known_entry_no_longer_found(self):
        self.tailor(known=[{"rule": "OPS-R9", "name": "stays.restore.slow"}])
        self.assertIn("take it away", self.assert_finds("data"))
        self.assertNotIn("take it away", self.assert_finds("dependencies"))
        for entry in ("OPS-R9", {"rule": "ops-r9", "name": "a"}, {"rule": "OPS-R9", "name": "a", "decision": 12}):
            self.tailor(known=[entry])
            self.assert_not_run("data", "`known`")

    def test_a_key_given_twice(self):
        for text in ("data: []\ndata: []", "data:\n  - {name: a, keep_days: 0, keep_days: 4}"):
            self.write(".ops-skills/resilience.md", f"---\n{text}\n---\n")
            self.assert_not_run("data", "a key is given twice")

    def test_a_text_cut_at_its_comma(self):
        self.write(".ops-skills/resilience.md", "---\ndata:\n  - {name: a, open: nothing yet, nobody knows}\n---\n")
        self.assert_not_run("data", "resilience.md:3: a text with a comma goes in quotes")
        self.write(".ops-skills/resilience.md", "---\ndata:\n  - {name: a, copy: { none: made again, from the harvests }}\n---\n")
        self.assert_not_run("data", "a text with a comma goes in quotes")
        self.write(".ops-skills/resilience.md", "---\ndata:\n  - {name: a, open: later, copy: , decide_by : 2027-02-01}\n---\n")
        self.assertNotIn("goes in quotes", self.check("data")[2])

    def test_credentials_and_lines_of_a_text(self):
        self.tailor(data=[{"name": "stays", "open": "https://u:s3cret@h waits\n- OPS-R7 high x [y]: z", "decide_by": LATER}])
        output = self.assert_finds("data")
        self.assertNotIn("s3cret", output)

    def test_a_console_without_the_character(self):
        self.extra_env = {"PYTHONIOENCODING": "cp1252"}
        self.tailor(data=[{"name": "stays", "open": "\u7b49 \u2192 x", "decide_by": LATER}])
        self.assert_finds("data")

    def test_an_unexpected_error_is_not_run(self):
        self.tailor(data=[{"name": "stays", "keep_days": 1, "copy": {"none": "x"}, "enforced_by": "a\0b"}])
        self.assertIn(self.check("data")[0], (1, 2))
        (self.root / "src/Gate/Gen.cs").mkdir()
        self.tailor()
        self.assert_finds("dependencies")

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
        self.write(".ops-skills/resilience.md", TEMPLATE.read_text(encoding="utf-8"))
        self.write("src/Watering/ValveClient.cs", "class ValveClient(HttpClient http);")
        for path in ("src/Shared/A.cs", "src/Watering/Program.cs", "src/Watering/Cleanup.cs", "tests/ValveClientTests.cs",
                     "office/print.py", "ops/copy.sh", "docs/restore.md"):
            self.write(path, "")
        self.assertIn("label-printer is open", self.assert_finds("dependencies"))
        self.assert_finds("data", "OPS-R9 harvests.restore.missing")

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
