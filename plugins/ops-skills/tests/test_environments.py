"""Scenarios for environments.py: settings against environments, platform choices and cost, the table of sources."""

from __future__ import annotations

import importlib.util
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
SCRIPT = ROOT / "skills/environments/scripts/environments.py"
MANIFEST = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
TAILORING = {
    "services": [{"name": "gate", "path": "src/Gate", "stack": "dotnet"},
                 {"name": "billing", "path": "billing", "stack": "java"}],
    "environments": [{"name": "trial", "runtime_name": "Trial", "files": ["deploy/trial.env"]},
                     {"name": "live", "runtime_name": "Live", "files": ["deploy/live.env"]}],
    "secrets": [], "isolated": [],
}
CHOICE = {"reason": "fits the team", "discarded": {"other": "dearer"}, "reopen_when": "traffic doubles", "decision": "ADR-1"}
OPTIONS = {"environments": "dev-production", "configuration": "secret-manager", "hosting": "cloud-containers",
           "iac": "bicep", "deployment_units": "single-unit", "broker": "none", "gateway": "none"}


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class Project(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.tailor()
        self.write("src/Gate/Program.cs", "class Program;\n")
        self.write("billing/src/main/java/Billing.java", "class Billing {}\n")
        self.write("deploy/trial.env", "")
        self.write("deploy/live.env", "")

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(textwrap.dedent(text), encoding="utf-8")

    def tailor(self, **changes) -> None:
        data = {k: v for k, v in {**TAILORING, **changes}.items() if v != "absent"}
        self.write(".ops-skills/environments.md", f"---\n{yaml.safe_dump(data)}---\n")

    def run_script(self, command: str, trace_dir: str = "") -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "HARNESS_TRACE_DIR"}
        if trace_dir:
            env["HARNESS_TRACE_DIR"] = trace_dir
        return subprocess.run([sys.executable, str(SCRIPT), command], capture_output=True, text=True, cwd=self.root, env=env)

    def findings(self, command: str = "settings", code: int | None = None) -> list[tuple[str, str]]:
        result = self.run_script(command)
        self.assertNotIn("Traceback", result.stderr)
        block = yaml.safe_load(result.stdout.split("```yaml\n")[1].split("```")[0])
        expected = code if code is not None else (1 if block["findings"] else 0)
        self.assertEqual(result.returncode, expected, result.stdout)
        self.assertEqual(block["not_run"], [command] if result.returncode == 2 else [])
        return [(f["rule"], f["where"]) for f in block["findings"]]


class SettingsTest(Project):
    def test_a_setting_without_value_in_one_environment(self) -> None:
        self.write("src/Gate/Card.cs", 'var m = configuration["Card:Merchant"];\n')
        self.write("deploy/trial.env", "Card__Merchant=trial\n")
        self.assertEqual(self.findings(), [("OPS-E1", "src/Gate/Card.cs:1")])
        self.assertIn("no value in live", self.run_script("settings").stdout)
        self.write("deploy/live.env", "Card__Merchant=live\n")
        self.assertEqual(self.findings(), [])

    def test_every_way_of_reading(self) -> None:
        for line in ('var a = builder.Configuration["Card:Merchant"]!;', 'var a = _config.GetValue<int>("Card:Merchant");',
                     'var a = config.GetConnectionString("Merchant");', 'Environment.GetEnvironmentVariable("CARD_MERCHANT");'):
            with self.subTest(line=line):
                self.write("src/Gate/Card.cs", line + "\n")
                self.assertEqual(self.findings(), [("OPS-E1", "src/Gate/Card.cs:1")])
        self.write("src/Gate/Card.cs", "")
        for line in ('@Value("${card.merchant}") String m;', 'System.getenv("CARD_MERCHANT");',
                     'environment.getRequiredProperty("card.merchant");', '@Value("https://${card.merchant}/x") String m;'):
            with self.subTest(line=line):
                self.write("billing/src/main/java/Card.java", line + "\n")
                self.assertEqual(self.findings(), [("OPS-E1", "billing/src/main/java/Card.java:1")])

    def test_comments_and_tests_are_not_read(self) -> None:
        self.write("src/Gate/Card.cs", '// configuration["A"]\n/* configuration["B"] */\nvar u = "http://x"; // config["C"]\n')
        self.write("billing/src/test/java/CardTest.java", 'System.getenv("X");\n')
        self.assertEqual(self.findings(), [])

    def test_default_in_the_code(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Limit"] ?? "5";\n')
        self.assertEqual(self.findings(), [("OPS-E5", "src/Gate/Card.cs:1")])
        self.write("deploy/trial.env", "Card__Limit=5\n")
        self.assertEqual(self.findings(), [("OPS-E1", "src/Gate/Card.cs:1")])
        self.write("src/Gate/appsettings.json", '{ // limits\n  "Card": { "Limit": 5 }\n}\n')
        self.assertEqual(self.findings(), [])

    def test_spelling_follows_the_stack(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Merchant"];\n')
        self.write("deploy/trial.env", "CARD_MERCHANT=x\n")
        self.write("deploy/live.env", "CARD_MERCHANT=x\n")
        self.assertEqual(self.findings(), [("OPS-E1", "src/Gate/Card.cs:1")])
        self.write("src/Gate/Card.cs", "")
        self.write("billing/src/main/java/Card.java", '@Value("${card.merchant-id}") String m;\n')
        self.write("deploy/trial.env", "CARD_MERCHANT_ID=x\n")
        self.write("deploy/live.env", "CARD_MERCHANTID=x\n")
        self.assertEqual(self.findings(), [])

    def test_files_of_the_framework(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Merchant"];\n')
        self.write("src/Gate/appsettings.Trial.json", '\ufeff{"Card": {"Merchant": "x"}}')
        self.write("src/Gate/appsettings.Live.json", '{"Card": {"Merchant": "y"}}')
        self.write("billing/src/main/resources/application.yml", "card:\n  url: ${CARD_URL}\n  retries: ${RETRIES:3}\n")
        self.write("billing/src/main/resources/application-Trial.properties", "RETRIES=4\n")
        self.assertEqual(self.findings(), [("OPS-E1", "billing/src/main/resources/application.yml:2")])

    def test_compose_and_kubernetes_files(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Merchant"]; var b = configuration["Card:Url"];\n')
        self.write("deploy/trial.yaml", """\
            services:
              gate:
                image: gate
                environment:
                  - Card__Merchant=x
                  - Card__Url
            """)
        self.write("deploy/live.yaml", """\
            apiVersion: v1
            kind: ConfigMap
            data:
              Card__Merchant: y
            ---
            apiVersion: apps/v1
            kind: Deployment
            spec:
              template:
                spec:
                  containers:
                    - name: gate
                      env:
                        - {name: Card__Url, valueFrom: {secretKeyRef: {name: card, key: url}}}
            """)
        self.tailor(environments=[{"name": "trial", "files": ["deploy/trial.yaml"]}, {"name": "live", "files": ["deploy/live.yaml"]}])
        self.assertEqual(self.findings(), [])

    def test_a_file_of_one_service_and_a_store(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Merchant"];\n')
        self.write("deploy/trial.env", "Card__Merchant=x\n")
        only = [{"name": "trial", "files": [{"path": "deploy/trial.env", "services": ["billing"]}]},
                {"name": "live", "store": ["Card:Merchant"]}]
        self.tailor(environments=only)
        self.assertEqual(self.findings(), [("OPS-E1", "src/Gate/Card.cs:1")])
        only[0]["files"][0]["services"] = ["gate"]
        self.tailor(environments=only)
        self.assertEqual(self.findings(), [])

    def test_a_section_bound_as_a_whole(self) -> None:
        self.write("src/Gate/Card.cs", 'services.Configure<Card>(configuration.GetSection("Card"));\n')
        self.write("deploy/trial.env", "Card__Merchant=x\n")
        self.assertEqual(self.findings(), [("OPS-E1", "deploy/trial.env:1")])

    def test_code_outside_the_folder_of_the_service(self) -> None:
        self.write("src/Shared/Card.cs", 'var a = configuration["Card:Merchant"];\n')
        services = [{**TAILORING["services"][0], "also": ["src/Shared"]}]
        self.tailor(services=services)
        self.assertEqual(self.findings(), [("OPS-E1", "src/Shared/Card.cs:1")])

    def test_secrets_in_files_without_printing_them(self) -> None:
        self.tailor(secrets=["Card:Pin"])
        self.write("deploy/live.env", "Card__Pin=zz-1\nSMTP_PASSWORD=zz-2\nBROKER=amqp://u:zz-3@h\nDB=Host=h;Password=zz-4\n"
                                      "API_TOKEN=${API_TOKEN}\nTOKEN_LIFETIME=60\nCARD_PASSWORD=\n")
        self.write("infra/main.tf", 'variable "db_password" {\n  type = string\n  default = "zz-5"\n}\n')
        self.assertEqual(self.findings(), [("OPS-E2", f"deploy/live.env:{n}") for n in (1, 2, 3, 4)]
                         + [("OPS-E2", "infra/main.tf:3")])
        self.assertNotIn("zz-", self.run_script("settings").stdout + self.run_script("table").stdout)

    def test_local_environment_and_file_outside_git(self) -> None:
        self.write("deploy/live.env", "SMTP_PASSWORD=zz\n")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.assertEqual(self.findings(), [])
        subprocess.run(["git", "add", "deploy/live.env"], cwd=self.root, check=True)
        self.assertEqual(self.findings(), [("OPS-E2", "deploy/live.env:1")])
        self.tailor(environments=[{"name": "live", "files": ["deploy/live.env"], "local": True}])
        self.assertEqual(self.findings(), [])

    def test_shared_state(self) -> None:
        self.tailor(isolated=["ConnectionStrings:Gate"])
        self.write("deploy/trial.env", "ConnectionStrings__Gate=Host=db;Database=gate;Username=a\n")
        self.write("deploy/live.env", "ConnectionStrings__Gate=Username=b;Database=gate;Host=DB\n")
        self.assertEqual(self.findings(), [("OPS-E3", "deploy/trial.env:1")])
        self.write("deploy/live.env", "ConnectionStrings__Gate=Host=db;Database=gate_live\n")
        self.assertEqual(self.findings(), [])
        self.write("deploy/live.env", "ConnectionStrings__Gate=${GATE}\n")
        self.assertIn("so it was not compared", self.run_script("settings").stdout)

    def test_name_of_the_environment_in_the_code(self) -> None:
        self.write("src/Gate/Price.cs", 'if (env.IsDevelopment()) { }\nif (env.IsProduction()) { }\nif (env.IsEnvironment("Trial")) { }\n')
        self.write("billing/src/main/java/A.java", '@Profile("local")\n@Profile("live")\n')
        self.assertEqual(self.findings(), [("OPS-E4", "src/Gate/Price.cs:2"), ("OPS-E4", "src/Gate/Price.cs:3"),
                                           ("OPS-E4", "billing/src/main/java/A.java:2")])

    def test_not_run(self) -> None:
        for change in ({"isolated": "absent"}, {"services": "absent"}, {"environments": []}, {"isolated": "x"},
                       {"environments": [{"name": "live", "files": ["none.env"]}]},
                       {"services": [{"name": "web", "path": "src/Gate", "stack": "node"}]}):
            with self.subTest(change=change):
                self.tailor(**change)
                self.assertEqual(self.findings(code=2), [])
        self.write(".ops-skills/environments.md", "no front matter\n")
        self.findings(code=2)
        self.tailor()
        self.write("deploy/live.yaml", "a: [\n")
        self.tailor(environments=[{"name": "live", "files": ["deploy/live.yaml"]}])
        self.findings(code=2)

    def test_what_was_not_read_is_said(self) -> None:
        self.tailor(services=[*TAILORING["services"], {"name": "web", "path": "web", "stack": "node"}])
        out = self.run_script("settings").stdout
        self.assertIn("service web: stack node is not covered", out)
        self.assertIn("service gate: no setting recognised", out)


class TableTest(Project):
    def test_sources_of_each_setting(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Merchant"];\nvar b = configuration["Card:Limit"] ?? "5";\n'
                                       'var c = configuration["Card:ApiKey"];\n')
        self.write("deploy/trial.env", "Card__Merchant=zz-1\nCard__ApiKey=zz-2\n")
        environments = [TAILORING["environments"][0], {"name": "live", "store": ["Card:ApiKey"]}]
        self.tailor(environments=environments)
        result = self.run_script("table")
        self.assertEqual(result.returncode, 0)
        self.assertIn("| `Card:Merchant` | gate | src/Gate/Card.cs:1 | — | deploy/trial.env:1 | no value found |", result.stdout)
        self.assertIn("| — | default in the code | default in the code |", result.stdout)
        self.assertIn("| yes | deploy/trial.env:2 | outside the repository |", result.stdout)
        self.assertNotRegex(result.stdout, r"zz-|OPS-E|severity")


class ChoicesTest(Project):
    COSTS = {"currency": "EUR", "monthly_limit": 100,
             "lines": [{"item": "containers", "monthly": 60, "basis": "estimate"},
                       {"item": "database", "monthly": 30, "basis": "list-price", "source": "price page",
                        "checked_on": __import__("datetime").date(2026, 1, 5)}]}

    def choose(self, costs=None, **changes) -> None:
        choices = {k: {**CHOICE, "option": v} for k, v in OPTIONS.items()}
        choices.update(changes)
        self.tailor(choices={k: v for k, v in choices.items() if v}, costs=costs or self.COSTS)

    def test_complete_choices_pass_and_the_total_is_said(self) -> None:
        self.choose()
        self.assertEqual(self.findings("choices"), [])
        self.assertIn("monthly cost 90 EUR (60 estimate, 30 list-price), limit 100", self.run_script("choices").stdout)

    def test_a_choice_left_out_or_incomplete(self) -> None:
        for change in ({"gateway": None}, {"gateway": {"option": "big-proxy"}}, {"gateway": {"option": "none"}},
                       {"gateway": {"option": "open"}}):
            with self.subTest(change=change):
                self.choose(**change)
                self.assertEqual([r for r, _ in self.findings("choices")], ["OPS-E8"])
        self.choose(gateway={"option": "open", "missing": "who else calls the API"})
        self.assertEqual(self.findings("choices"), [])
        self.assertIn("`gateway` is open", self.run_script("choices").stdout)

    def test_cost(self) -> None:
        line = self.COSTS["lines"][0]
        for costs in ({"lines": []}, {**self.COSTS, "monthly_limit": 80}, {"lines": [{**line, "monthly": "60"}]},
                      {"lines": [{**line, "monthly": float("nan")}]}, {"lines": [{**line, "basis": "list-price"}]},
                      {"lines": [{**line, "basis": "guess"}]}):
            with self.subTest(costs=costs):
                self.choose(costs=costs)
                self.assertEqual([r for r, _ in self.findings("choices")], ["OPS-E9"])
        self.choose(costs={"lines": [line]})
        self.assertIn("no `monthly_limit`", self.run_script("choices").stdout)

    def test_no_choices_is_not_run(self) -> None:
        self.findings("choices", code=2)


class CatalogTest(unittest.TestCase):
    def test_severities_match_the_catalog(self) -> None:
        catalog = (ROOT / "skills/environments/references/rules.md").read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| (OPS-E\d+) \| (high|medium|low) \|", catalog, re.MULTILINE))
        spec = importlib.util.spec_from_file_location("environments", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules["environments"] = module
        spec.loader.exec_module(module)
        self.assertEqual(module.SEVERITY, {rule: rows[rule] for rule in module.SEVERITY})
        self.assertEqual(module.VERSION, MANIFEST["version"])


class TraceTest(Project):
    def test_one_event_per_run(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            self.run_script("settings", folder)
            self.run_script("choices", folder)
            events = [json.loads(x) for x in (Path(folder) / "ops-skills.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(e["skill"], e["outcome"]) for e in events], [("environments", "ok"), ("environments", "not_run")])


if __name__ == "__main__":
    unittest.main()
