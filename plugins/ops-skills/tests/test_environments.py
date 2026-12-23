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
import time
import unittest
from datetime import date, timedelta
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/environments/scripts/environments.py"
MANIFEST = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
TAILORING = {
    "services": [{"name": "gate", "path": "src/Gate", "stack": "dotnet", "reads": []},
                 {"name": "billing", "path": "billing", "stack": "java", "reads": []}],
    "environments": [{"name": "trial", "runtime_name": "Trial", "files": ["deploy/trial.env"]},
                     {"name": "live", "runtime_name": "Live", "files": ["deploy/live.env"], "production": True}],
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
              billing:
                environment: {CARD_OTHER: z}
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
        self.tailor(environments=[{"name": "trial", "files": ["deploy/trial.yaml"], "store": ["Card__Url"]}, {"name": "live", "files": ["deploy/live.yaml"]}])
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
        web = {"name": "web", "path": "web", "stack": "node"}
        gate = {"name": "gate", "path": "src/Gate", "stack": "dotnet"}
        self.tailor(services=[gate, web])
        self.findings(code=2)
        out = self.run_script("settings").stdout
        self.assertIn("service web: stack node is not covered", out)
        self.assertIn("service gate: no setting recognised", out)
        self.assertEqual(self.run_script("table").returncode, 0)
        self.tailor(services=[{**web, "reads": ["API_URL"]}])
        self.write("deploy/trial.env", "API_URL=x\n")
        self.assertEqual(self.findings(), [("OPS-E1", "declared in the tailoring")])


class CodeTest(Project):
    """Ways of reading a setting, each found missing in both environments."""

    def missing(self, path: str, code: str) -> set[str]:
        self.write(path, code)
        out = self.run_script("settings")
        self.assertNotIn("Traceback", out.stderr)
        return set(re.findall(r"OPS-E1 high \S+: `([^`]+)`", out.stdout))

    def test_options_classes(self) -> None:
        code = """\
            public class Card {
                public const string Section = "Pay:Card";
                public required string Merchant { get; init; }
                public string? Note { get; set; }
                public int Limit { get; set; } = 5;
                public string Url { get; set; } = "";
                public List<string> Kinds { get; set; } = new();
                public Retry Retry { get; set; } = new();
                public string Label => Merchant;
            }
            public class Retry { public int Times { get; set; } }
            """
        want = {"Pay:Card:Merchant", "Pay:Card:Url", "Pay:Card:Retry:Times"}
        for binding in ('services.AddOptions<Card>().BindConfiguration(Card.Section).ValidateOnStart();',
                        'services.AddOptions<Card>()\n  .Bind(builder.Configuration.GetSection("Pay:Card"));',
                        'services.Configure<Card>(config.GetSection("Pay").GetSection("Card"));',
                        'var c = builder.Configuration.GetSection("Pay:Card").Get<Card>();'):
            with self.subTest(binding=binding):
                self.assertEqual(self.missing("src/Gate/Card.cs", textwrap.dedent(code) + binding + "\n"), want)
        self.assertIn(("OPS-E5", "src/Gate/Card.cs:5"), self.findings())
        self.assertEqual(self.missing("src/Gate/Card.cs", 'record Card(string Merchant, int Limit = 5);\n'
                                      'services.AddOptions<Card>().BindConfiguration("Card");'), {"Card:Merchant"})

    def test_configuration_properties(self) -> None:
        java = "billing/src/main/java/Card.java"
        self.assertEqual(self.missing(java, '@ConfigurationProperties("card")\npublic record Card(String merchantId, '
                                      '@DefaultValue("5") int limit, Retry retry) {\n  record Retry(int times) {}\n}\n'),
                         {"card.merchantId", "card.retry.times"})
        self.assertEqual(self.missing(java, '@Component\n@ConfigurationProperties(prefix = "card")\nclass Card {\n'
                                      '  private static final int MAX = 3;\n  private String url;\n  private int limit = 5;\n}\n'),
                         {"card.url"})
        self.write("deploy/trial.env", "CARD_URL=x\n")
        self.write("deploy/live.env", "CARD_URL=x\n")
        self.assertEqual(self.findings(), [("OPS-E5", f"{java}:6")])

    def test_types_nested_twice(self) -> None:
        self.assertEqual(self.missing("billing/src/main/java/App.java", '@ConfigurationProperties("app")\npublic class App {\n'
                                      '  private Sec sec = new Sec();\n  public static class Sec {\n    private Jwt jwt = new Jwt();\n'
                                      '    public static class Jwt { private String issuer; enum Kind { A } }\n  }\n}\n'),
                         {"app.sec.jwt.issuer"})

    def test_a_type_is_looked_for_near_its_use(self) -> None:
        self.write("src/Gate/Domain.cs", "namespace Domain; public class Card { public string Holder { get; set; } }\n")
        here = 'public class Card { public string Url { get; set; } }\nservices.Configure<Card>(configuration.GetSection("Card"));\n'
        self.assertEqual(self.missing("src/Gate/Card.cs", here), {"Card:Url"})
        self.write("src/Gate/Options.cs", "namespace Options; public class Card { public string Url { get; set; } }\n")
        self.assertEqual(self.missing("src/Gate/Card.cs", 'services.Configure<Card>(configuration.GetSection("Card"));\n'), set())
        self.assertIn("`Card` is bound to a type", self.run_script("settings").stdout)
        self.write("src/Gate/Domain.cs", "public partial class Card { public string Holder { get; set; } }\n")
        self.write("src/Gate/Options.cs", "public partial class Card { public string Url { get; set; } }\n")
        self.assertEqual(self.missing("src/Gate/Card.cs", 'services.Configure<Card>(configuration.GetSection("Card"));\n'),
                         {"Card:Holder", "Card:Url"})
        self.assertNotIn("is bound to a type", self.run_script("settings").stdout)

    def test_a_type_that_holds_itself(self) -> None:
        self.assertEqual(self.missing("src/Gate/Card.cs", "public class Card { public Card Child { get; set; } public string Url { get; set; } }\n"
                                      'services.Configure<Card>(configuration.GetSection("Card"));\n'), {"Card:Url"})

    def test_a_member_with_a_name_of_its_own(self) -> None:
        self.assertEqual(self.missing("src/Gate/Card.cs", 'public class Card {\n  [Required]\n  [ConfigurationKeyName("merchant-id")]\n'
                                      '  public string Merchant { get; set; }\n  public string Url { get; set; }\n}\n'
                                      'services.Configure<Card>(configuration.GetSection("Card"));\n'), {"Card:merchant-id", "Card:Url"})
        for between in (" public required ", "\n  public virtual ", '\n  [RegularExpression("^[a-z]+$")]\n  public '):
            with self.subTest(between=between):
                self.assertEqual(self.missing("src/Gate/Card.cs", 'public class Card {\n  [ConfigurationKeyName("merchant-id")]' + between
                                              + 'string Merchant { get; set; }\n  public string Url { get; set; }\n}\n'
                                              'services.Configure<Card>(configuration.GetSection("Card"));\n'),
                                 {"Card:merchant-id", "Card:Url"})
        self.write("src/Gate/Card.cs", "")
        self.assertEqual(self.missing("billing/src/main/java/Card.java", '@ConfigurationProperties("card")\n'
                                      'public record Card(@Name("import") String imp) {}\n'), {"card.import"})

    def test_a_generic_type_of_the_same_name(self) -> None:
        self.assertEqual(self.missing("src/Gate/Card.cs", "public class Card<T> { public T Value { get; set; } }\n"
                                      "public class Card { public string Url { get; set; } }\n"
                                      'services.Configure<Card>(configuration.GetSection("Card"));\n'), {"Card:Url"})

    def test_a_generic_type_alone(self) -> None:
        self.assertEqual(self.missing("billing/src/main/java/A.java", '@ConfigurationProperties("card")\npublic class Card<T> { private String url; }\n'),
                         {"card.url"})

    def test_many_types_take_no_time(self) -> None:
        for i in range(200):
            self.write(f"src/Gate/Part{i}.cs", f"public class Part{i} {{ public string Url {{ get; set; }} }}\n" + "class Filler { void F() { } }\n" * 200)
        self.write("src/Gate/Card.cs", "".join(f'services.Configure<Part{i}>(configuration.GetSection("P{i}"));\n' for i in range(100)))
        related = "".join(f"  private T{j} t{j};\n" for j in range(9))
        self.write("billing/src/main/java/A.java", '@ConfigurationProperties("a")\nclass A { private T0 t; }\n'
                   + "".join(f"class T{i} {{\n{related}}}\n" for i in range(9)))
        started = time.monotonic()
        self.assertEqual(len(self.findings()), 100)
        self.assertLess(time.monotonic() - started, 20)

    def test_a_long_comment_takes_no_time(self) -> None:
        self.write("src/Gate/Card.cs", "/*" + "x y\n" * 20000 + "*/\n" + "// old line of code (); \n" * 4000 + 'var a = configuration["Card:Url"];\n')
        started = time.monotonic()
        self.assertEqual(self.findings(), [("OPS-E1", "src/Gate/Card.cs:24002")])
        self.assertLess(time.monotonic() - started, 10)

    def test_receivers(self) -> None:
        for code in ('configurationRoot["Card:Url"]', '_configRoot["Card:Url"]', 'configurationManager["Card:Url"]', 'myConfig["Card:Url"]',
                     'hostConfig["Card:Url"]', 'config?.GetValue<string>("Card:Url")', 'config?["Card:Url"]',
                     'ctx.Configuration!.GetValue<string>("Card:Url")', 'ctx.Configuration\n  .GetValue<string>("Card:Url")',
                     'sp.GetRequiredService<IConfiguration>().GetValue<string>("Card:Url")'):
            with self.subTest(code=code):
                self.assertEqual(self.missing("src/Gate/Card.cs", f"var a = {code};\n"), {"Card:Url"})
        self.missing("src/Gate/Card.cs", 'var a = section.GetValue<string>("Url");\n')
        self.assertIn("src/Gate/Card.cs:1: `Url` is read from an object", self.run_script("settings").stdout)
        self.write("src/Gate/Card.cs", "")
        self.assertEqual(self.missing("billing/src/main/java/A.java", 'String a = ctx.getEnvironment().getProperty("card.url");\n'),
                         {"card.url"})
        for code in ('props.getProperty("card.url")', 'System.getProperty("card.url", "x")'):
            with self.subTest(code=code):
                self.assertEqual(self.missing("billing/src/main/java/A.java", f"String a = {code};\n"), set())
                self.assertIn("A.java:1: `card.url` is read from an object", self.run_script("settings").stdout)
        self.assertEqual(self.missing("billing/src/main/java/A.java", 'env.getProperty("user.home");\nSystem.getProperty("file.upload-dir");\n'), set())
        self.assertIn("A.java:2: `file.upload-dir` is read from an object", self.run_script("settings").stdout)
        for name in ("user.timezone", "javax.net.ssl.trustStore", "http.proxyHost", "catalina.base"):
            with self.subTest(name=name):
                self.assertEqual(self.missing("billing/src/main/java/A.java", f'System.getProperty("{name}");\n'), set())
                self.assertNotIn("is read from an object", self.run_script("settings").stdout)

    def test_the_line_of_a_read_with_a_default_below(self) -> None:
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Url"]\n\n    ?? "x";\n')
        self.assertEqual(self.findings(), [("OPS-E5", "src/Gate/Card.cs:1")])

    def test_names_that_begin_like_those_of_the_runtime(self) -> None:
        for name in ("file.upload-dir", "path.prefix", "os.bucket", "line.token"):
            with self.subTest(name=name):
                self.assertEqual(self.missing("billing/src/main/java/A.java", f'@Value("${{{name}}}") String u;\n'), {name})
        self.assertEqual(self.missing("billing/src/main/java/A.java", '@Value("${file.separator}${os.name}") String u;\n'), set())

    def test_section_chains_and_variables(self) -> None:
        for code in ('var x = configuration.GetSection("Card")["Merchant"];',
                     'var x = configuration.GetSection("Card").GetValue<string>("Merchant");',
                     'var card = builder.Configuration.GetSection("Card");\nvar x = card["Merchant"];',
                     'const string Key = "Card:Merchant";\nvar x = configuration[Key];'):
            with self.subTest(code=code):
                self.assertEqual(self.missing("src/Gate/Card.cs", code + "\n"), {"Card:Merchant"})

    def test_throw_is_not_a_default(self) -> None:
        self.assertEqual(self.missing("src/Gate/Card.cs", 'var c = builder.Configuration.GetConnectionString("Gate") '
                                      '?? throw new InvalidOperationException("x");\n'), {"ConnectionStrings:Gate"})

    def test_what_is_not_a_setting(self) -> None:
        self.assertEqual(self.missing("src/Gate/Card.cs", 'var a = jObject.GetValue("id");\nproducerConfig["acks"] = h;\n'
                                      'configuration["Card:Url"] = "x";\nvar b = row["id"];\n'), set())
        self.assertEqual(self.missing("billing/src/main/java/A.java", 'System.getProperty("java.io.tmpdir");\n'), set())
        self.write("billing/src/main/resources/application.yml", "id: ${random.uuid}\nhome: ${user.home}\n")
        self.assertEqual(self.findings(), [])

    def test_a_name_built_by_the_code_is_said(self) -> None:
        self.write("src/Gate/Card.cs", "var a = configuration[key];\n")
        self.assertIn("src/Gate/Card.cs:1: the name of the setting is not a literal", self.run_script("settings").stdout)

    def test_nested_placeholder(self) -> None:
        self.write("deploy/trial.env", "CARD_HOST=x\n")
        self.write("deploy/live.env", "CARD_HOST=x\n")
        self.assertEqual(self.missing("billing/src/main/java/A.java", '@Value("${card.url:${card.host}}") String u;\n'), set())
        self.assertEqual(self.missing("billing/src/main/java/A.java", '@Value("${card.url:${card.port}}") String u;\n'), {"card.url"})


class FilesTest(Project):
    """Forms of the files, and what counts as a value."""

    def setUp(self) -> None:
        super().setUp()
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Url"];\n')
        self.missing = ("OPS-E1", "src/Gate/Card.cs:1")

    def both(self, suffix: str, text: str, code: int | None = None, **more) -> list:
        self.write(f"deploy/trial{suffix}", text)
        self.write(f"deploy/live{suffix}", text)
        self.tailor(environments=[{"name": "trial", "files": [f"deploy/trial{suffix}"]},
                                  {"name": "live", "files": [f"deploy/live{suffix}"], "production": True}], **more)
        return self.findings(code=code)

    def test_an_empty_value_is_none(self) -> None:
        for value in ("", '""', "# from the vault", "<set by the operator>", "${CARD_URL}"):
            with self.subTest(value=value):
                self.assertEqual(self.both(".env", f"Card__Url={value}\n"), [self.missing])
        self.assertEqual(self.both(".env", "Card__Url=${CARD_ADDRESS}\nCARD_ADDRESS=x\n"), [])
        self.write("src/Gate/appsettings.json", '{"Card": {"Url": ""}}')
        self.assertEqual(self.both(".env", ""), [self.missing])

    def test_compose_gives_to_one_service(self) -> None:
        text = "x-env: &e {Card__Url: x}\nservices:\n  %s:\n    environment:\n      <<: *e\n"
        self.assertEqual(self.both(".yml", text % "gate"), [])
        self.assertEqual(self.both(".yml", text % "billing"), [self.missing])
        self.assertEqual(self.both(".yml", text % "gate-api"), [self.missing])
        self.assertIn("no container named gate; set `container`", self.run_script("settings").stdout)
        services = [{**TAILORING["services"][0], "container": "gate-api"}]
        self.assertEqual(self.both(".yml", text % "gate-api", services=services), [])

    def test_kubernetes_lists_and_dotted_names(self) -> None:
        self.assertEqual(self.both(".yaml", """\
            apiVersion: v1
            kind: List
            items:
              - {apiVersion: v1, kind: ConfigMap, data: {Card__Url: x}}
              - {apiVersion: v1, kind: Secret, stringData: {DB_PASSWORD: zz-1}}
            """), [("OPS-E2", "deploy/live.yaml:5"), ("OPS-E2", "deploy/trial.yaml:5")])
        self.assertEqual(self.both(".yaml", """\
            apiVersion: apps/v1
            kind: Deployment
            metadata: {name: gate}
            spec: {template: {spec: {containers: [{name: app, env: [
              {name: card.url, value: x},
              {name: db.password, value: zz-1}]}]}}}
            """), [("OPS-E2", "deploy/live.yaml:6"), ("OPS-E2", "deploy/trial.yaml:6")])

    def test_spring_documents_and_services_block(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.write("billing/src/main/java/A.java", '@Value("${card.url}") String u;\n')
        yml = "billing/src/main/resources/application.yml"
        self.write(yml, "a: b\n---\nspring.config.activate.on-profile: Live\ncard.url: https://x\n")
        self.assertEqual(self.findings(), [("OPS-E1", "billing/src/main/java/A.java:1")])
        self.write(yml, "card:\n  url: ${services.billing.url}\nservices:\n  billing: {url: x, password: zz}\n")
        self.assertEqual(self.findings(), [("OPS-E2", f"{yml}:4")])
        self.write(yml, "")
        self.write("billing/src/main/resources/application.properties", "card.url: https://x\n")
        self.assertEqual(self.findings(), [])
        self.write("billing/src/main/resources/application-Live.yml", "card.url: ${CARD_ADDRESS}\n")
        self.assertEqual(self.findings(), [("OPS-E1", "billing/src/main/resources/application-Live.yml:1")])

    def test_a_spring_file_among_those_of_an_environment(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.write("billing/src/main/java/A.java", '@Value("${card.url}") String u;\n')
        self.assertEqual(self.both(".yml", 'card: {url: "${CARD_URL:http://x}"}\n'), [])
        self.assertEqual(self.both(".properties", "card.url=${db.host}\ndb.host=x\n"), [])
        self.assertEqual({r for r, _ in self.both(".properties", "card.url=${db.host}\n")}, {"OPS-E1"})

    def test_a_placeholder_that_falls_back_on_another(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.write("billing/src/main/java/A.java", '@Value("${card.url}") String u;\n')
        self.write("billing/src/main/resources/application.yml", "card.url: ${CARD_URL:${PAY_URL}}\n")
        self.assertEqual(self.both(".env", "PAY_URL=x\n"), [])
        self.assertEqual(self.both(".env", "CARD_URL=x\n"), [])
        self.assertIn(("OPS-E1", "billing/src/main/java/A.java:1"), self.both(".env", ""))

    def test_a_listed_file_for_other_profiles(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.write("billing/src/main/java/A.java", '@Value("${card.url}") String u;\n')
        text = "spring.config.activate.on-profile: prod\ncard.url: x\n"
        self.assertEqual({r for r, _ in self.both(".yml", text)}, {"OPS-E1"})
        self.assertIn("deploy/live.yml: its parts are for other profiles than live; set `runtime_name`", self.run_script("settings").stdout)

    def test_a_listed_file_with_a_common_part(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.both(".yml", "card.url: x\n---\nspring.config.activate.on-profile: prod\ncard.url: y\n")
        self.assertNotIn("other profiles", self.run_script("settings").stdout)
        self.both(".yml", "card.url: ${CARD_URL}\n---\nspring.config.activate.on-profile: prod\ncard.url: y\n")
        self.assertNotIn("other profiles", self.run_script("settings").stdout)

    def test_a_password_that_begins_with_a_dollar(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.write("src/Gate/appsettings.json", '{"Mq": "amqp://app:$ummer24@mq/x"}')
        self.assertEqual([r for r, _ in self.findings()], ["OPS-E2"])

    def test_a_decision_covers_only_its_places(self) -> None:
        known = [{"rule": "OPS-E1", "name": "Card:Url", "in": ["trial"], "decision": "ADR-7"},
                 {"rule": "OPS-E1", "name": "Card:Url", "in": ["live"]}]
        self.assertEqual(self.both(".env", "", code=0, known=known), [self.missing])
        self.assertNotIn("ADR-7", self.run_script("settings").stdout)
        self.both(".env", "", code=0, known=[{**k, "decision": "ADR-7"} for k in known])
        self.assertIn('waived_by: "ADR-7"', self.run_script("settings").stdout)

    def test_two_secrets_on_a_line(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.assertEqual(self.both(".yml", "{DB_PASSWORD: zz-1, SMTP_PASSWORD: zz-2}\n"),
                         [("OPS-E2", "deploy/live.yml:1")] * 2 + [("OPS-E2", "deploy/trial.yml:1")] * 2)

    def test_known_names_one_finding(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.both(".env", "DB_PASSWORD=zz\n")
        known = [{"rule": "OPS-E2", "name": "DB_PASSWORD", "in": [f"deploy/{e}.env"]} for e in ("trial", "live")]
        self.both(".env", "DB_PASSWORD=zz\n", code=0, known=known)
        both = [{**TAILORING["services"][0]}, {**TAILORING["services"][0], "name": "desk", "path": "src/Desk"}]
        self.write("src/Gate/Card.cs", 'var a = configuration["Url"];\n')
        self.write("src/Desk/Card.cs", 'var a = configuration["Url"];\n')
        entry = {"rule": "OPS-E1", "name": "Url", "in": ["trial", "live"]}
        self.both(".env", "", code=1, services=both, known=[entry])
        self.assertIn("name its `service`", self.run_script("settings").stdout)
        self.both(".env", "", code=1, services=both, known=[{**entry, "service": "gate"}])
        self.both(".env", "", code=0, services=both, known=[{**entry, "service": s} for s in ("gate", "desk")])

    def test_secrets_inside_values(self) -> None:
        self.write("src/Gate/Card.cs", "")
        bad = ("DB_PASSWORD=${PW:-zz}", "DB=postgres://a:zz@h/d", "Stripe__SecretKey=zz")
        good = ("DB=postgres://a:${PW}@h/d", "DB=Host=${H};Password=${PW}", "SaveToken=true", "DB_PASSWORD= # vault",
                "DB_PASSWORD=${PW:?missing}", "DB=postgres://a:$(PW)@h/d",
                "DB=postgres://a:$PW@h/d")
        for line in bad:
            with self.subTest(line=line):
                self.assertEqual({r for r, _ in self.both(".env", line + "\n")}, {"OPS-E2"})
        for line in good:
            with self.subTest(line=line):
                self.assertEqual(self.both(".env", line + "\n"), [])
        self.write("billing/src/main/resources/application.yml", "password: ${DB_PASSWORD:zz}\n")
        self.assertEqual([r for r, _ in self.findings()], ["OPS-E2"])

    def test_an_invalid_file_does_not_print_its_values(self) -> None:
        self.write("deploy/live.yml", "services:\n  gate:\n    environment:\n      DB_PASSWORD: *zz-Hunter2\n")
        self.tailor(environments=[{"name": "live", "files": ["deploy/live.yml"]}])
        self.findings(code=2)
        self.assertNotIn("zz-", self.run_script("settings").stdout)
        self.assertIn("line 4", self.run_script("settings").stdout)

    def test_terraform_blocks(self) -> None:
        self.write("src/Gate/Card.cs", "")
        self.write("infra/a.tf", 'variable "db_password" {}\nvariable "region" {\n  default = "eu"\n}\n')
        self.assertEqual(self.findings(), [])
        self.write("infra/a.tf", 'variable "db_password" { default = "zz-1" }\n')
        self.write("infra/live.tfvars", 'region = "eu"\ndb_password = "zz-2"\n')
        self.assertEqual(self.findings(), [("OPS-E2", "infra/a.tf:1"), ("OPS-E2", "infra/live.tfvars:2")])

    def test_where_a_value_leads(self) -> None:
        self.write("src/Gate/Card.cs", "")
        same = (("jdbc:sqlserver://db:1433;databaseName=g;user=a", "jdbc:sqlserver://db;databaseName=g;user=b"),
                ("Server=tcp:db,1433;Database=g", "Server=db;Database=g"),
                ("AccountName=acme;BlobEndpoint=a", "AccountName=acme;BlobEndpoint=b"), ('"Host=db;Database=g" # shared', "Host=db;Database=g"),
                ("amqp://u@mq:5672/live", "amqp://v@mq/live"))
        apart = (("Host=db;Port=5432;Database=g", "Host=db;Port=5433;Database=g"), ("Host=${A};Database=g", "Host=${B};Database=g"),
                 ("redis://a:6379/0", "redis://a:6379/1"), ("http://h:5432", "http://h:6379"))
        self.tailor(isolated=["Gate"])
        for pairs, want in ((same, [("OPS-E3", "deploy/trial.env:1")]), (apart, [])):
            for one, two in pairs:
                with self.subTest(one=one):
                    self.write("deploy/trial.env", f"Gate={one}\n")
                    self.write("deploy/live.env", f"Gate={two}\n")
                    self.assertEqual(self.findings(), want)

    def test_only_production_is_kept_apart_and_a_store_overrides(self) -> None:
        three = [{"name": n, "files": [f"deploy/{n}.env"], "production": n == "live"} for n in ("dev", "trial", "live")]
        self.write("src/Gate/Card.cs", "")
        for name, value in (("dev", "a"), ("trial", "a"), ("live", "b")):
            self.write(f"deploy/{name}.env", f"Gate={value}\n")
        self.tailor(environments=three, isolated=["Gate"])
        self.assertEqual(self.findings(), [])
        self.tailor(environments=[{**e, "production": False} for e in three], isolated=["Gate"])
        self.findings(code=2)
        self.write("src/Gate/appsettings.json", '{"Gate": "localhost"}')
        self.tailor(environments=[{"name": "trial", "store": ["Gate"]}, {"name": "live", "store": ["Gate"], "production": True}],
                    isolated=["Gate"])
        self.assertEqual(self.findings(), [])

    def test_store_of_one_service(self) -> None:
        for services, want in ((["billing"], [self.missing]), (["gate"], [])):
            store = [{"name": "Card:Url", "services": services}]
            self.tailor(environments=[{"name": "live", "store": store}])
            self.assertEqual(self.findings(), want)

    def test_section_boundary_and_lists(self) -> None:
        self.write("src/Gate/Card.cs", 'services.AddCard(configuration.GetSection("Card"));\n')
        self.write("deploy/trial.env", "CardReader__Port=1\nCard__Kinds__0=a\nCard__Kinds__1=b\nCard__Address_1=x\n")
        self.write("deploy/live.env", "Card__Kinds__0=a\nCard__Address_1=x\n")
        self.assertEqual(self.findings(), [])

    def test_optional_and_known(self) -> None:
        self.tailor(optional=["Card:Url"])
        self.assertEqual(self.findings(), [])
        known = {"rule": "OPS-E1", "name": "Card:Url", "in": ["trial", "live"]}
        self.tailor(known=[known])
        self.assertEqual(self.findings(code=0), [self.missing])
        self.assertIn("passed, 1 listed in `known`", self.run_script("settings").stdout)
        self.tailor(known=[{**known, "in": ["trial"]}])
        self.assertEqual(self.findings(code=1), [self.missing])
        self.tailor(known=[{**known, "decision": "ADR-7"}])
        self.assertIn('waived_by: "ADR-7"', self.run_script("settings").stdout)
        self.assertIn("verdict: {high: 0,", self.run_script("settings").stdout)
        self.write("src/Gate/Card.cs", 'var a = configuration["Card:Pin"];\n')
        self.findings(code=1)
        self.assertIn("`known` lists OPS-E1 Card:Url, which is no longer found", self.run_script("settings").stdout)

    def test_malformed_tailoring_is_not_run(self) -> None:
        for environments in ([{"name": "live", "files": [None]}], [{"name": "live", "files": [3]}], [{"name": "live", "files": "a"}],
                             [{"name": "live", "store": [{"services": ["gate"]}]}]):
            with self.subTest(environments=environments):
                self.tailor(environments=environments)
                self.findings(code=2)
        self.write("deploy/live.yml", "{{ x }}: 1\nb: &r [*r]\n")
        self.tailor(environments=[{"name": "live", "files": ["deploy/live.yml"]}], known=["x"])
        self.findings(code=2)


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
             "lines": [{"item": "containers", "environment": ["trial", "live"], "monthly": 60, "basis": "estimate"},
                       {"item": "database", "environment": "live", "monthly": 30, "basis": "list-price",
                        "source": "price page", "checked_on": date.today()}]}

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
                       {"iac": {**CHOICE, "option": "other"}},
                       {"gateway": {"option": "open"}}):
            with self.subTest(change=change):
                self.choose(**change)
                self.assertEqual([r for r, _ in self.findings("choices")], ["OPS-E8"])
        self.choose(gateway={"option": "open", "missing": "who else calls the API"})
        self.assertEqual(self.findings("choices"), [])
        self.assertIn("`gateway` is open", self.run_script("choices").stdout)
        self.choose(iac={**CHOICE, "option": "other", "product": "OpenTofu"}, environments={
            "option": "production-only", "decision": "ADR-2", "reopen_when": "a second team"})
        self.assertEqual(self.findings("choices"), [])
        self.assertIn("`iac` names a product and no `reference`", self.run_script("choices").stdout)

    def test_cost(self) -> None:
        line = self.COSTS["lines"][0]
        for costs in ({"lines": []}, {**self.COSTS, "monthly_limit": 80}, {"lines": [{**line, "monthly": "60"}]},
                      {"lines": [{**line, "monthly": float("nan")}]}, {"lines": [{**line, "basis": "list-price"}]},
                      {"lines": [{**line, "basis": "guess"}]},
                      {"lines": [{**line, "environment": "live"}]}, {**self.COSTS, "monthly_limit": "250"}):
            with self.subTest(costs=costs):
                self.choose(costs=costs)
                self.assertEqual([r for r, _ in self.findings("choices")], ["OPS-E9"])
        self.choose(costs={"lines": [line]})
        self.assertIn("no `monthly_limit`", self.run_script("choices").stdout)
        self.choose(costs={"lines": [line, {**self.COSTS["lines"][1], "checked_on": date.today() - timedelta(days=200)}]})
        self.assertIn("read more than 180 days ago", self.run_script("choices").stdout)

    def test_where_is_the_line_of_the_choice(self) -> None:
        self.choose(gateway={"option": "none"})
        (_, where), = self.findings("choices")
        lines = (self.root / ".ops-skills/environments.md").read_text(encoding="utf-8").split("\n")
        self.assertEqual(lines[int(where.rpartition(":")[2]) - 1], "  gateway:")

    def test_no_choices_is_not_run(self) -> None:
        self.findings("choices", code=2)


class CatalogTest(unittest.TestCase):
    def test_severities_match_the_catalog(self) -> None:
        catalog = (ROOT / "skills/environments/references/rules.md").read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| (OPS-E\d+) \| (high|medium|low) \|", catalog, re.MULTILINE))
        sys.path.insert(0, str(SCRIPT.parent))
        self.addCleanup(sys.path.remove, str(SCRIPT.parent))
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
