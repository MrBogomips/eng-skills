"""Scenarios for rollout.py: flags in the code against their register; stop signals and way back of a release."""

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
SCRIPT = ROOT / "skills/release-rollout/scripts/rollout.py"
TEMPLATE = ROOT / "skills/release-rollout/assets/release-rollout.md"
MANIFEST = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
TODAY = "2026-12-01"
STOP = {"name": "failed-sales", "measure": "percentage of sales that fail, new tills",
        "read_from": "ops/alerts.yml", "usual": 0.2, "stop_above": 1, "over_minutes": 10}
BACK = {"by": "ops/back.sh", "data": "4.1 only adds a column", "tried_on": "2026-11-03",
        "tried_with": "two spare tills", "evidence": "ops/back.sh"}
FLAGS = {"register": "config/flags.yml", "list": "flags", "name": "name", "owner": "owner", "expires": "expires",
         "kind": "kind", "temporary": ["release"], "permanent": ["operations"], "read_in": ["src"], "calls": ["IsOn"]}
TAILORING = {"strategy": "gradual", "steps": [{"to": "one till of six", "hold": "a day"}, {"to": "all", "hold": "-"}],
             "decides": "the shop lead", "stop": [STOP], "way_back": BACK, "try_every_days": 180, "flags": FLAGS}
REGISTER = {"flags": [{"name": "new-basket", "kind": "release", "owner": "ada", "expires": "2027-02-01"},
                      {"name": "quiet-hours", "kind": "operations", "owner": "ada"}]}
CODE = 'if (flags.IsOn("new-basket")) { }\nif (flags.IsOn("quiet-hours")) { }\n'


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class Project(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = copy.deepcopy(TAILORING)
        self.register = copy.deepcopy(REGISTER)
        for path in ("ops/alerts.yml", "ops/back.sh"):
            self.write(path, "")
        self.write("src/Basket.cs", CODE)

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(textwrap.dedent(text), encoding="utf-8")

    def run_script(self, *args: str, trace_dir: str = "") -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "HARNESS_TRACE_DIR"}
        if trace_dir:
            env["HARNESS_TRACE_DIR"] = trace_dir
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, env=env, capture_output=True,
                              text=True)

    def check(self, name: str) -> tuple[int, list[str], str]:
        """Exit status, `rule name` of each finding, output."""
        self.write(".ops-skills/release-rollout.md", f"---\n{yaml.safe_dump(self.data)}---\n")
        if self.register is not None:
            self.write("config/flags.yml", yaml.safe_dump(self.register))
        run = self.run_script(name, "--today", TODAY)
        self.assertEqual("", run.stderr)
        block = yaml.safe_load(run.stdout.split("```yaml\n")[1].split("```")[0])
        found = re.findall(r"^- (OPS-L\d+) \w+ \S+ \[(.+?)\]:", run.stdout, re.M)
        self.assertEqual([f["rule"] for f in block["findings"]], [rule for rule, _ in found])
        return run.returncode, [" ".join(f) for f in found], run.stdout


class FlagsTest(Project):
    def expect(self, *names: str, code: int | None = None, check: str = "flags") -> str:
        status, found, out = self.check(check)
        self.assertEqual(sorted(names), sorted(found), out)
        self.assertEqual((1 if names else 0) if code is None else code, status, out)
        return out

    def test_register_and_code_agree(self) -> None:
        self.expect()
        self.expect(check="expired")

    def test_a_date_that_passes_fails_only_its_own_check(self) -> None:
        self.register["flags"][0]["expires"] = "2026-11-30"
        self.expect()
        self.assertIn("ada", self.expect("OPS-L5 expired.new-basket", check="expired"))

    def test_last_day_is_not_expired(self) -> None:
        self.register["flags"][0]["expires"] = TODAY
        self.expect(check="expired")

    def test_temporary_without_a_date_or_an_owner(self) -> None:
        self.register["flags"][0] = {"name": "new-basket", "kind": "release"}
        self.expect("OPS-L5 expires.new-basket", "OPS-L5 owner.new-basket")
        self.assertIn("new-basket", self.expect(check="expired"))

    def test_unknown_kind(self) -> None:
        self.register["flags"][0]["kind"] = "relese"
        self.expect("OPS-L5 kind.new-basket")

    def test_a_permanent_flag_with_an_old_date_is_not_expired(self) -> None:
        self.register["flags"][1]["expires"] = "2020-01-01"
        self.expect(check="expired")

    def test_without_kinds_every_flag_says_until_when(self) -> None:
        del self.data["flags"]["kind"]
        self.expect("OPS-L5 expires.quiet-hours")
        self.register["flags"][1]["expires"] = "never"
        self.expect()
        self.expect(check="expired")

    def test_read_and_not_declared(self) -> None:
        self.write("src/Gift.cs", 'class Gift {\n  bool Wrap() => flags.IsOn(\n    "gift-wrap");\n}\n')
        self.assertIn("src/Gift.cs:2", self.expect("OPS-L6 undeclared.gift-wrap"))

    def test_declared_and_never_read(self) -> None:
        self.write("src/Basket.cs", 'flags.IsOn("new-basket");')
        self.expect("OPS-L6 unread.quiet-hours")

    def test_a_constant_is_followed(self) -> None:
        self.write("src/Basket.cs", 'flags.IsOn(Names.NewBasket);\nflags.IsOn(name: QUIET)\n')
        self.write("src/Names.cs", 'public const string NewBasket = "new-basket";\nQUIET = "quiet-hours"\n')
        self.expect()

    def test_constants_on_following_lines_without_semicolons(self) -> None:
        self.write("src/Basket.cs", "")
        self.write("src/Names.kt", 'object Names {\n    const val NEW = "new-basket"\n    const val QUIET = "quiet-hours"\n'
                                   '    const val LOST = "lost"\n}\n')
        self.write("src/Use.kt", "IsOn(Names.NEW)\nIsOn(Names.QUIET)\nIsOn(Names.LOST)\n")
        self.expect("OPS-L6 undeclared.lost")

    def test_a_constant_with_its_text_on_the_next_line(self) -> None:
        self.write("src/Names.java", 'static final String LOST =\n      "lost";\n')
        self.write("src/Use.java", "IsOn(Names.LOST);\n")
        self.expect("OPS-L6 undeclared.lost")

    def test_a_constant_of_a_lower_case_module(self) -> None:
        self.write("src/names.py", 'GONE = "gone"\n')
        self.write("src/use.py", "IsOn(names.GONE)\n")
        self.expect("OPS-L6 undeclared.gone")

    def test_what_cannot_be_told_is_a_notice_and_silences_unread(self) -> None:
        for argument in ('prefix + "x"', '$"a-{b}"', "flag as FlagName", '"new-"\n + region', "a if x else b",
                         "await Name()", "Missing", "f.Name", "key satisfies FlagKey", "key instanceof String",
                         "try await key", "a getOrElse b", "this as FlagName", "params or fallback"):
            with self.subTest(argument=argument):
                self.write("src/Basket.cs", f'flags.IsOn("new-basket");\nflags.IsOn({argument});\n')
                out = self.expect()
                self.assertIn("notice: src/Basket.cs:2", out)
                self.assertIn("quiet-hours", out)

    def test_a_variable_never_becomes_a_constant_of_another_file(self) -> None:
        self.write("src/pay.ts", 'const key = "sk_live";\nconst name = "Ada";\n')
        self.write("src/flags.ts", "const get = (key: string) => client.IsOn(key);\nclient.IsOn(f.name);\n")
        out = self.expect()
        self.assertNotIn("sk_live", out)
        self.assertIn("notice: src/flags.ts:1", out)

    def test_two_constants_with_one_name_are_not_guessed(self) -> None:
        self.write("src/Basket.cs", CODE + "flags.IsOn(A.Name);\n")
        self.write("src/A.cs", 'const string Name = "a";')
        self.write("src/B.cs", 'const string Name = "b";')
        self.assertIn("notice: src/Basket.cs:3", self.expect())

    def test_a_joined_constant_is_not_a_name(self) -> None:
        self.write("src/Basket.cs", CODE + 'const string Region = "new-" + region;\nflags.IsOn(Region);\n')
        self.assertIn("notice: src/Basket.cs:4", self.expect())

    def test_declarations_comments_and_tests_are_not_reads(self) -> None:
        self.write("src/Flags.cs", 'public bool IsOn(string name) => true;\n// flags.IsOn("old")\n')
        self.write("src/flags.ts", "IsOn(name: string): boolean { }\nfunction IsOn(name) { }\n")
        self.write("src/Flags.java", "boolean IsOn(final String name)\nboolean IsOn(@NonNull String name)\n")
        self.write("src/Guard.cs", "bool IsOn([NotNull] string name) => true;\n")
        self.write("src/flags.py", 'def IsOn(self, name):\n    # IsOn("old")\n')
        self.write("src/Shop.Tests/T.cs", 'flags.IsOn("only-in-a-test");')
        for name in ("a.test.ts", "a.spec.js", "test_a.py", "a_test.go"):
            self.write(f"src/{name}", 'IsOn("only-in-a-test")')
        self.write("src/bin/G.cs", 'flags.IsOn("built");')
        self.assertNotIn("notice", self.expect())

    def test_a_product_file_that_ends_in_spec_is_read(self) -> None:
        self.write("src/tech_spec.cs", 'flags.IsOn("lost");')
        for name in ("flags_spec.rb", "flags_spec.ts", "flags_spec.jsx"):
            self.write(f"src/{name}", 'IsOn("only-in-a-test")')
        self.expect("OPS-L6 undeclared.lost")

    def test_a_private_field_is_not_a_comment(self) -> None:
        self.write("src/Basket.cs", 'flags.IsOn("quiet-hours");')
        self.write("src/a.ts", "#basket = IsOn('new-basket');")
        self.expect()

    def test_a_longer_name_is_another_call(self) -> None:
        self.write("src/Lamp.cs", 'lamp.LightIsOn("kitchen");')
        self.expect()

    def test_quotes_and_type_arguments(self) -> None:
        self.write("src/a.ts", "flags.IsOn<boolean>('new-basket', user);\nflags.IsOn(`quiet-hours`);")
        (self.root / "src/Basket.cs").unlink()
        self.expect()

    def test_a_call_name_that_matches_nothing_is_named(self) -> None:
        self.data["flags"]["calls"] = ["IsOn", "isOnn"]
        self.assertIn("isOnn", self.expect())

    def test_a_register_keyed_by_name(self) -> None:
        self.register = {"app": {"flags": {"new-basket": {"kind": "release", "owner": "ada", "expires": "2026-01-01"},
                                           "quiet-hours": {"kind": "operations", "owner": "ada"}}}}
        self.data["flags"]["list"] = "app.flags"
        self.expect("OPS-L5 expired.new-basket", check="expired")

    def test_a_register_in_the_tailoring(self) -> None:
        self.data["flags"].update(register=".ops-skills/release-rollout.md", list="flag_register")
        self.data["flag_register"] = [*self.register["flags"], {"name": "gone", "kind": "operations", "owner": "ada"}]
        self.register = None
        self.expect("OPS-L6 unread.gone")
        draft = self.root / "draft.md"
        (self.root / ".ops-skills/release-rollout.md").rename(draft)
        run = self.run_script("flags", "--tailoring", "draft.md", "--today", TODAY)
        self.assertRegex(run.stdout, r"draft\.md:\d+ \[unread\.gone\]")

    def test_a_json_register(self) -> None:
        self.write("config/flags.json", json.dumps(REGISTER, indent="\t"))
        self.data["flags"]["register"] = "config/flags.json"
        self.expect()

    def test_a_flag_given_twice_is_not_run(self) -> None:
        self.register = None
        self.write("config/flags.yml", "flags:\n  a: {owner: x}\n  a: {owner: y}\n")
        self.assertEqual(2, self.check("flags")[0])

    def test_known(self) -> None:
        self.write("src/Gift.cs", 'flags.IsOn("gift-wrap");')
        self.data["known"] = [{"rule": "OPS-L6", "name": "undeclared.gift-wrap"}]
        self.expect("OPS-L6 undeclared.gift-wrap", code=0)

    def test_known_covers_an_expired_flag_only_with_a_decision(self) -> None:
        self.register["flags"][0]["expires"] = "2026-01-01"
        self.data["known"] = [{"rule": "OPS-L5", "name": "expired.new-basket"}]
        self.expect("OPS-L5 expired.new-basket", check="expired")
        self.data["known"][0]["decision"] = "0007"
        self.assertIn('waived_by: "0007"', self.expect("OPS-L5 expired.new-basket", code=0, check="expired"))
        self.assertNotIn("take it away", self.expect())  # it belongs to the other check

    def test_known_that_matches_nothing(self) -> None:
        self.data["known"] = [{"rule": "OPS-L6", "name": "unread.gone"}]
        self.assertIn("unread.gone", self.expect())

    def test_not_run(self) -> None:
        for change in ({"register": "missing.yml"}, {"list": "other"}, {"calls": []}, {"read_in": ["nowhere"]},
                       {"calls": ["Enabled"]}, {"temporary": "release"}):
            with self.subTest(change=change):
                self.data["flags"] = {**FLAGS, **change}
                status, found, out = self.check("flags")
                self.assertEqual((2, []), (status, found), out)
                self.assertIn("not_run: [flags]", out)

    def test_no_flags(self) -> None:
        self.data["flags"] = "none"
        self.assertIn("no flags", self.expect())
        self.data["flags"], self.register = FLAGS, {"flags": []}
        self.write("src/Basket.cs", "")
        self.assertIn("flags: none", self.expect())


class ReleaseTest(Project):
    def expect(self, *names: str, code: int | None = None) -> str:
        status, found, out = self.check("release")
        self.assertEqual(sorted(names), sorted(found), out)
        self.assertEqual((1 if names else 0) if code is None else code, status, out)
        return out

    def test_complete(self) -> None:
        self.expect()

    def test_no_strategy(self) -> None:
        self.data["strategy"] = "big-bang"
        self.expect("OPS-L3 strategy")

    def test_direct_says_why_and_needs_no_signal(self) -> None:
        self.data = {"strategy": "direct", "way_back": BACK}
        self.expect("OPS-L3 why")
        self.data["why"] = "one server, used by two people"
        self.expect()

    def test_gradual_without_steps_signal_or_person(self) -> None:
        self.data = {"strategy": "canary", "way_back": BACK}
        self.expect("OPS-L3 steps", "OPS-L1 stop", "OPS-L1 decides")

    def test_a_signal_without_its_number(self) -> None:
        self.data["stop"][0].update(stop_above="a lot", over_minutes=None)
        self.expect("OPS-L1 stop.failed-sales")
        self.data["stop"] = [{**STOP, "stop_below": 0}]
        self.expect("OPS-L1 stop.failed-sales")

    def test_a_signal_may_stop_below(self) -> None:
        del self.data["stop"][0]["stop_above"]
        self.data["stop"][0]["stop_below"] = 0
        self.expect()

    def test_a_signal_read_from_a_missing_file(self) -> None:
        self.data["stop"][0]["read_from"] = "ops/none.yml"
        self.expect("OPS-L1 stop.failed-sales")

    def test_a_signal_already_above_its_number(self) -> None:
        self.data["stop"][0]["usual"] = 3
        self.expect("OPS-L1 stop.failed-sales")

    def test_outside_is_a_notice(self) -> None:
        self.data["stop"][0]["read_from"] = {"outside": "the hosted dashboards"}
        self.data["way_back"]["by"] = {"outside": "the platform's console"}
        out = self.expect()
        self.assertIn("the hosted dashboards", out)
        self.assertIn("the platform's console", out)

    def test_way_back_never_tried(self) -> None:
        self.data["way_back"]["tried_on"] = None
        self.expect("OPS-L2 way_back.untried")

    def test_way_back_tried_too_long_ago_or_in_the_future(self) -> None:
        for day in ("2026-01-02", "2027-01-02"):
            with self.subTest(day=day):
                self.data["way_back"]["tried_on"] = day
                self.expect("OPS-L2 way_back.untried")

    def test_a_trial_without_evidence_does_not_count(self) -> None:
        del self.data["way_back"]["evidence"]
        self.expect("OPS-L2 way_back.untried")

    def test_way_back_incomplete(self) -> None:
        self.data["way_back"].update(by="ops/gone.sh", data="")
        self.expect("OPS-L2 way_back.by", "OPS-L2 way_back.data")

    def test_no_way_back(self) -> None:
        del self.data["way_back"]
        self.expect("OPS-L2 way_back")

    def test_known_hides_nothing_high_without_a_decision(self) -> None:
        del self.data["way_back"], self.data["stop"]
        self.data["known"] = [{"rule": "OPS-L2", "name": "way_back"}, {"rule": "OPS-L1", "name": "stop"}]
        self.expect("OPS-L2 way_back", "OPS-L1 stop")
        for entry in self.data["known"]:
            entry["decision"] = "0009"
        self.expect("OPS-L2 way_back", "OPS-L1 stop", code=0)

    def test_steps_say_who_and_how_long(self) -> None:
        self.data["steps"] = [{"to": 10, "hold": 30}, {"to": "every till"}]
        self.expect()
        for steps in ([{"to": "one till"}, {"to": "every till"}], [{"to": "every till"}],
                      [{"to": "1", "hold": " "}, {"to": "all"}], [{"to": " ", "hold": 5}, {"to": "all"}],
                      [{"to": "1", "hold": True}, {"to": "all"}]):
            with self.subTest(steps=steps):
                self.data["steps"] = steps
                self.expect("OPS-L3 steps")

    def test_what_was_not_compared_is_a_notice(self) -> None:
        self.data["stop"][0]["usual"] = "3 percent"
        self.data["way_back"]["evidence"] = "docs/none.md"
        out = self.expect()
        self.assertIn("`usual`", out)
        self.assertIn("docs/none.md", out)

    def test_nothing_about_releases_is_not_run(self) -> None:
        self.data = {"flags": "none"}
        self.assertEqual(2, self.check("release")[0])

    def test_large_numbers(self) -> None:
        self.data["stop"][0].update(stop_above=2_000_000_000, usual=1_500_000_000)
        self.expect()

    def test_proposed_is_a_notice(self) -> None:
        self.data["proposed"] = ["stop.failed-sales"]
        self.assertIn("proposed", self.expect())


class ScriptTest(Project):
    def test_no_tailoring_is_not_run(self) -> None:
        run = self.run_script("flags")
        self.assertEqual(2, run.returncode)
        self.assertIn("not_run: [flags]", run.stdout)

    def test_a_key_given_twice_is_not_run(self) -> None:
        self.write(".ops-skills/release-rollout.md", "---\nstrategy: direct\nstrategy: canary\n---\n")
        self.assertEqual(2, self.run_script("release").returncode)

    def test_the_template_is_complete(self) -> None:
        self.write(".ops-skills/release-rollout.md", TEMPLATE.read_text(encoding="utf-8"))
        data = yaml.safe_load(TEMPLATE.read_text(encoding="utf-8").split("---\n")[1])
        self.write(data["way_back"]["by"], "")
        self.write(data["stop"][0]["read_from"], "")
        run = self.run_script("release", "--today", TODAY)
        self.assertEqual(["way_back.untried"], re.findall(r"\[([\w.-]+)\]:", run.stdout), run.stdout)

    def test_trace_and_constants(self) -> None:
        traces = self.root / "traces"
        self.run_script("flags", trace_dir=str(traces))
        event = json.loads((traces / "ops-skills.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((MANIFEST["name"], MANIFEST["version"], "release-rollout", "not_run"),
                         (event["plugin"], event["version"], event["skill"], event["outcome"]))
        self.assertTrue((ROOT / event["script"]).is_file())


if __name__ == "__main__":
    unittest.main()
