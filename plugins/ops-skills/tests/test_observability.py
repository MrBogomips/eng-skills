"""The checks of the observability skill: log-source, log-trail and objectives."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "observability" / "scripts" / "observability.py"
MANIFEST = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))

try:
    import yaml  # noqa: F401
except ImportError:
    yaml = None

TAILORING = """\
    ---
    telemetry: opentelemetry
    log_format: structured
    fields: [timestamp, level, message, trace_id]
    services:
      - name: gate
        path: src/Gate
        stack: dotnet
        fields: {timestamp: Timestamp, level: LogLevel, message: Message, trace_id: Scopes.*.TraceId}
      - name: billing
        path: billing
        stack: java
        fields: {timestamp: "@timestamp", trace_id: traceId}
    flows:
      - name: exit
        steps:
          - {service: gate, message: "Exit recorded"}
          - {service: billing, message: "Receipt sent"}
    sensitive: [plate, cardNumber, api_key]
    canaries: ["ZZ999ZZ"]
    objectives_file: docs/slo.md
    ---
    """


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class Project(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.write(".ops-skills/observability.md", TAILORING)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")

    def run_check(self, *args: str, trace_dir: str = "") -> subprocess.CompletedProcess:
        env = {k: v for k, v in os.environ.items() if k != "HARNESS_TRACE_DIR"}
        if trace_dir:
            env["HARNESS_TRACE_DIR"] = trace_dir
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, cwd=self.root,
                              env=env)

    def findings(self, *args: str, code: int = 1) -> list[tuple[str, str]]:
        """(rule, where) of the closing block; the block parses and agrees with the exit status."""
        result = self.run_check(*args)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        block = re.search(r"```yaml\n(.*?)```", result.stdout, re.DOTALL)
        self.assertIsNotNone(block, result.stdout)
        data = yaml.safe_load(block.group(1))
        self.assertEqual(sum(data["verdict"].values()), len(data["findings"]))
        self.assertTrue(all(f["source"] == "check" for f in data["findings"]))
        self.assertEqual(bool(data["not_run"]), code == 2)
        return [(f["rule"], f["where"]) for f in data["findings"]]


class SourceTest(Project):
    def setUp(self) -> None:
        super().setUp()
        self.dotnet("class Exits;\n")
        self.java("class Receipts {}\n")

    def dotnet(self, body: str) -> None:
        self.write("src/Gate/Exits.cs", body)

    def java(self, body: str) -> None:
        self.write("billing/src/Receipts.java", body)

    def test_clean_source_passes(self) -> None:
        self.dotnet('logger.LogInformation("Exit {ExitId} recorded", exit.Id);\n')
        self.java('log.info("Receipt sent for {}", event.id());\n')
        self.assertEqual(self.findings("source", code=0), [])

    def test_sensitive_argument_and_placeholder(self) -> None:
        self.dotnet('logger.LogInformation(\n    "Exit of {Plate}",\n    exit.Plate);\n'
                    'logger.LogError("Payment refused with {Key}", options.ApiKey);\n')
        self.java('log.warn("Refused {}", payment.cardNumber());\n')
        self.assertEqual(self.findings("source"), [("OPS-O3", "src/Gate/Exits.cs:1"), ("OPS-O3", "src/Gate/Exits.cs:4"),
                                                   ("OPS-O3", "billing/src/Receipts.java:1")])

    def test_sensitive_name_inside_a_longer_name(self) -> None:
        self.dotnet('logger.LogInformation("Exit {Id}", customerPlate);\n'
                    'logger.LogInformation("Template {Id}", templateId);\n')
        self.assertEqual(self.findings("source"), [("OPS-O3", "src/Gate/Exits.cs:1")])

    def test_words_of_the_message_and_comments_are_not_names(self) -> None:
        self.dotnet('// logger.LogInformation("{Plate}", plate);\n'
                    '/* logger.LogInformation("{Plate}", plate); */\n'
                    'logger.LogInformation("The plate was read for {ExitId}", id);\n')
        self.java('log.info("api key loaded, // plate next: {}", count);\n')
        self.assertEqual(self.findings("source", code=0), [])

    def test_sensitive_metric_label_and_span_attribute(self) -> None:
        self.java('meters.counter("receipts.sent", "plate", event.plate()).increment();\n')
        self.dotnet('activity?.SetTag("plate", exit.Plate);\n'
                    'exits.Add(1, new KeyValuePair<string, object?>("plate", exit.Plate));\n')
        self.assertEqual(self.findings("source"), [("OPS-O3", "src/Gate/Exits.cs:1"), ("OPS-O3", "src/Gate/Exits.cs:2"),
                                                   ("OPS-O3", "billing/src/Receipts.java:1")])

    def test_sensitive_logging_context(self) -> None:
        self.java('MDC.put("plate", event.plate());\n')
        self.dotnet('using var _ = logger.BeginScope(new Dictionary<string, object> { ["Plate"] = exit.Plate });\n')
        self.assertEqual([r for r, _ in self.findings("source")], ["OPS-O3", "OPS-O3"])

    def test_values_built_into_the_message(self) -> None:
        self.dotnet('logger.LogWarning($"Barrier {id} stuck");\n')
        self.java('log.warn("Barrier " + id + " stuck");\nlog.warn(String.format("Barrier %s", id));\n'
                  'log.info("a long message, "\n    + "on two lines {}", id);\n')
        self.assertEqual(self.findings("source"), [("OPS-O4", "src/Gate/Exits.cs:1"),
                                                   ("OPS-O4", "billing/src/Receipts.java:1"),
                                                   ("OPS-O4", "billing/src/Receipts.java:2")])

    def test_source_generated_and_serilog(self) -> None:
        self.dotnet('[LoggerMessage(Level = LogLevel.Information, Message = "Exit of {Plate}")]\n'
                    'partial void ExitRecorded(string plate);\nLog.Information("Exit {Plate}", p);\n')
        self.assertEqual([r for r, _ in self.findings("source")], ["OPS-O3", "OPS-O3"])

    def test_build_output_and_tests_are_skipped(self) -> None:
        self.write("src/Gate/obj/Gen.cs", 'logger.LogInformation("{Plate}", plate);\n')
        self.write("billing/src/test/java/ATest.java", 'log.info("{}", plate);\n')
        self.assertEqual(self.findings("source", code=0), [])

    def test_every_name_of_a_call_is_reported(self) -> None:
        self.dotnet('logger.LogInformation("Exit", plate, cardNumber);\n')
        self.assertRegex(self.run_check("source").stdout, "`plate`, `cardNumber`")

    def test_a_redactor_clears_its_arguments(self) -> None:
        self.write(".ops-skills/observability.md",
                   textwrap.dedent(TAILORING).replace("canaries:", "redactors: [Hash]\ncanaries:"))
        self.dotnet('logger.LogInformation("Exit {PlateHash} {Name}", Hash(exit.Plate), nameof(exit.Plate));\n')
        self.assertEqual(self.findings("source", code=0), [])
        self.dotnet('logger.LogInformation("Exit {A} {B}", Hash(exit.Id), exit.Plate);\n')
        self.assertEqual([x for x, _ in self.findings("source")], ["OPS-O3"])

    def test_a_service_without_log_calls_is_said(self) -> None:
        self.assertIn("service gate: no log call recognised", self.run_check("source").stdout)

    def test_an_uncovered_service_does_not_stop_the_others(self) -> None:
        self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace("stack: java", "stack: python"))
        self.dotnet('logger.LogInformation("Exit {Id}", plate);\n')
        result = self.run_check("source")
        self.assertEqual(result.returncode, 1)
        self.assertIn("service billing: stack python is not covered", result.stdout)

    def rules(self, dotnet: str = "", java: str = "") -> list[str]:
        self.dotnet(dotnet or "class Exits;\n")
        self.java(java or "class Receipts {}\n")
        result = self.run_check("source")
        self.assertNotIn("Traceback", result.stderr)
        return re.findall(r"rule: (OPS-O\d)", result.stdout)

    def test_names_inside_interpolated_strings(self) -> None:
        for line in ('Console.WriteLine($"Exit {exit.Plate}");', 'activity?.SetTag("dest", $"to:{exit.Car.Plate:X}");',
                     'Console.WriteLine($$"""{{exit.Plate}}""");', 'logger.LogInformation($@"Exit {exit.Plate}");'):
            with self.subTest(line=line):
                self.assertIn("OPS-O3", self.rules(dotnet=line + "\n"))
        self.assertEqual(self.rules(dotnet='Console.WriteLine($"{{plate}} {exit.Id}");\n'), [])

    def test_holes_with_quotes_and_braces(self) -> None:
        for hole in ('exit.Plate ?? "none"', '(ok ? "yes" : "no")} {exit.Plate', 'string.Join(",", plates)', "new { exit.Plate }",
                     '$"{exit.Plate}"'):
            with self.subTest(hole=hole):
                self.assertEqual(self.rules(dotnet=f'logger.LogInformation($"Exit {{{hole}}}");\nlogger.LogInformation("Done");\n'),
                                 ["OPS-O3", "OPS-O4"])
        self.assertEqual(self.rules(dotnet='logger.LogInformation($"Exit }} {{ done");\n'), [])

    def test_words_that_keep_the_value(self) -> None:
        self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace("api_key]", "api_key, phone, email]"))
        for name in ("user.GetPhoneNumber()", "customer.EmailAddress", "exit.PlateNumber", "apiKeyValue", "plates"):
            with self.subTest(name=name):
                self.assertEqual(self.rules(dotnet=f'logger.LogInformation("Exit {{A}}", {name});\n'), ["OPS-O3"])
        self.assertEqual(self.rules(dotnet='activity?.SetTag("phoneNumber", p);\n'), ["OPS-O3"])
        for name in ("phoneId", "emailHash", "emailSender.Name", "phoneVerified", "plateCount"):
            with self.subTest(name=name):
                self.assertEqual(self.rules(dotnet=f'logger.LogInformation("Exit {{A}}", {name});\n'), [])

    def test_a_count_of_tokens_is_no_token(self) -> None:
        self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace("api_key]", "api_key, token]"))
        self.assertEqual(self.rules(dotnet='logger.LogInformation("Used {TotalTokens} of {MaxTokens}", a, b);\n'), [])
        self.assertEqual(self.rules(dotnet='logger.LogInformation("Used {A}", accessToken);\n'), ["OPS-O3"])

    def test_scopes(self) -> None:
        for line in ('logger.BeginScope("Exit {Plate}", p);', 'logger.BeginScope(("plate", p));'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), ["OPS-O3"])
        self.assertEqual(self.rules(dotnet='logger.BeginScope("the plate of {Id}", id);\n'), [])

    def test_a_redacted_value_under_a_sensitive_key(self) -> None:
        self.write(".ops-skills/observability.md",
                   textwrap.dedent(TAILORING).replace("canaries:", "redactors: [Hash, mask]\ncanaries:"))
        for line in ('activity?.SetTag("plate", Hash(p));', 'LogContext.PushProperty("plate", Hash(p));',
                     'logger.BeginScope(new Dictionary<string, object> { ["Plate"] = Hash(p), ["Id"] = id });',
                     'exits.Add(1, new KeyValuePair<string, object?>("plate", Hash(p)));', 'exits.Add(1, new("plate", Hash(p)));',
                     'logger.LogInformation("Exit {Id}, " + "car {Plate}", exit.Id, Hash(exit.Plate));',
                     'logger.LogInformation("{A} {Plate}", f<int, int>(x), Hash(p));', 'logger.LogInformation("{Plate}", exit.Plate().mask());'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), [])
        for line in ('MDC.put("plate", mask(p));', 'log.atInfo().addKeyValue("plate", mask(p)).log("x");',
                     'meters.counter("x", "plate", mask(p));'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(java=line + "\n"), [])
        for line in ('new TagList { { "plate", p }, { "id", Hash(x) } };', 'activity?.SetTag("plate", p); activity?.SetTag("id", Hash(p));'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), ["OPS-O3"])
        self.assertEqual(self.rules(java='meters.counter("x", "plate", p, "id", mask(x));\n'), ["OPS-O3"])

    def test_methods_with_the_name_of_a_log_call(self) -> None:
        self.assertEqual(self.rules(java="f(a).log(plate);\n"), [])
        self.assertIn("Receipts.java:1: `plate` goes to a call named", self.run_check("source").stdout)
        self.assertEqual(self.rules(dotnet="return Result.Fail(x).Error(plate);\n"), [])
        self.assertIn("Exits.cs:1: `plate` goes to a call named", self.run_check("source").stdout)

    def test_comparisons_in_a_chain(self) -> None:
        for condition in ("delay < max", "delay > max", "list.Count(x => x.Age <= 3)", "1 << 3", "f<A, List<B>>(x)"):
            with self.subTest(condition=condition):
                self.assertEqual(self.rules(dotnet=f'_logger.ForContext("late", {condition}).Error("R {{Plate}}", p);\n'), ["OPS-O3"])
        self.assertEqual(self.rules(java='log.atInfo().addKeyValue("late", delay < max).log("P {}", plate);\n'), ["OPS-O3"])
        self.assertEqual(self.rules(dotnet='_logger.For<A, List<B>>().Error("R {Plate}", p);\n'), ["OPS-O3"])
        self.assertEqual(self.rules(dotnet='_logger.LogInformation("x");\nvar r = Result.Check(age > 3).Error("R {Plate}", plate);\n'), [])
        self.assertEqual(self.rules(dotnet='blogs.First().Error("R {Plate}", plate);\n'), [])
        self.dotnet(("Work(a, b);\n" * 16 + '_logger.ForContext("a", o.Age > 3).Error("x {Id}", o.Id);\n') * 400)
        started = time.monotonic()
        self.findings("source", code=0)
        self.assertLess(time.monotonic() - started, 6)

    def test_the_last_word_of_a_name_tells_a_logger(self) -> None:
        for receiver in ("_changeLogService.Find(id)", "logEntries.First()", "Result.Fail(logId)", "_auth.LogIn(user)", "_catalog.Find(id)",
                         "Blogs.First()"):
            with self.subTest(receiver=receiver):
                self.assertEqual(self.rules(dotnet=f'{receiver}.Error("R {{Plate}}", plate);\n'), [])
        for receiver in ("_serilog", "_nlog", "_auditlog", "auditLog", "AUDITLOG", "_logger1", "Logs", "my_log_2"):
            with self.subTest(receiver=receiver):
                self.assertEqual(self.rules(dotnet=f'{receiver}.With("a", 1).Error("R {{Plate}}", plate);\n'), ["OPS-O3"])

    def test_fluent_calls_on_any_logger(self) -> None:
        for line in ('AUDIT_LOG.atInfo().log("Paid {}", plate);', 'SECURITY_LOGGER.atWarn().setCause(e).log("No {}", plate);',
                     'AUDIT.atInfo().setMessage(() -> { f(); return "x"; }).log("No {}", plate);'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(java=line + "\n"), ["OPS-O3"])
        for line in ('AUDIT_LOG.ForContext("a", 1).Error("No {A}", plate);', '_audit.ForContext("a", 1).Error("No {A}", plate);',
                     'Logs.For<P>().Error("No {A}", plate);', '_log\n  .With(x => { f(); return x; })\n  .Error("No {A}", plate);'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), ["OPS-O3"])

    def test_a_verbatim_string_does_not_hide_what_follows(self) -> None:
        self.assertEqual(self.rules(dotnet='var q = @"""Cars"" WHERE id = 1";\nlogger.LogInformation("{A}", plate);\n'
                                           'var p = @"C:\\";\nlogger.LogInformation("{A}", plate);\n'),
                         ["OPS-O3", "OPS-O3"])

    def test_other_logging_and_metric_apis(self) -> None:
        for line in ('Log.ForContext<Gate>().Information("Exit {Plate}", p);',
                     'LoggerMessage.Define<string>(LogLevel.Information, 1, "Exit {Plate}");',
                     'exits.Add(1, new("plate", exit.Plate));', 'var t = new TagList() { { "plate", exit.Plate } };',
                     'var t = new TagList { { "plate", p } };'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), ["OPS-O3"])
        for line in ('log.atInfo().log("Exit {}", exit.getPlate());', 'log.atInfo().addArgument(exit.getPlate()).log("x");',
                     'Attributes.of(AttributeKey.stringKey("plate"), exit.getPlate());',
                     'Attributes.builder().put("plate", p);', 'LOGGER.log(Level.INFO, "Exit {0}", exit.getPlate());',
                     'log.fatal("Exit {}", plate);', 'span.setAttribute("plate", p);'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(java=line + "\n"), ["OPS-O3"])

    def test_ordinary_code_is_not_a_finding(self) -> None:
        for line in ('registry.counter("plate.read", "status", "ok");', 'Timer.builder("plate.read");',
                     'Counter.builder("x").tag("channel", "plate");', 'request.setAttribute("plate", plate);',
                     'httpSession.setAttribute("plate", exit.getPlate());', 'log.info("Queued {}", plateId);',
                     'log.info("Queued {}", plate.getId());', 'double x = Math.log(plate);'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(java=line + "\n"), [])
        for line in ('meter.CreateCounter<long>("plate.read");', 'plates.Add(exit.Plate);',
                     'activity?.SetTag("notification.channel", "plate");'):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), [])

    def test_a_redactor_clears_only_its_own_argument(self) -> None:
        self.write(".ops-skills/observability.md",
                   textwrap.dedent(TAILORING).replace("canaries:", "redactors: [Mask]\ncanaries:"))
        for line, found in (('logger.LogInformation("{Plate} {CardNumber}", Mask(a), other.Value);', ["OPS-O3"]),
                            ('logger.LogInformation("{Method} {Plate}", nameof(Send), to);', ["OPS-O3"]),
                            ('logger.LogInformation("{Plate}", exit.Plate.Mask());', []),
                            ('Console.WriteLine($"{Mask(exit.Plate)}");', [])):
            with self.subTest(line=line):
                self.assertEqual(self.rules(dotnet=line + "\n"), found)

    def test_malformed_tailoring_is_not_run_without_a_traceback(self) -> None:
        for old, new in (("services:\n", "services: 3\nx:\n"), ("stack: dotnet", "stack: [dotnet]"),
                         ("flows:", "since: 2026-11-31\nflows:")):
            with self.subTest(new=new):
                self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace(old, new, 1))
                result = self.run_check("source")
                self.assertEqual((result.returncode, "Traceback" in result.stderr), (2, False), result.stderr)

    def test_no_sensitive_list_is_not_a_pass(self) -> None:
        self.dotnet('logger.LogInformation("Exit {Id}", id);\n')
        text = textwrap.dedent(TAILORING)
        self.write(".ops-skills/observability.md", re.sub(r"(?m)^sensitive:.*\n", "", text))
        self.findings("source", code=2)
        self.write(".ops-skills/observability.md", re.sub(r"(?m)^sensitive:.*$", "sensitive: []", text))
        self.findings("source", code=0)

    def test_uncovered_stack_is_said_and_not_passed(self) -> None:
        self.write(".ops-skills/observability.md",
                   "---\nservices:\n  - {name: w, path: worker, stack: python}\nsensitive: [plate]\n---\n")
        self.write("worker/main.py", "log.info(plate)\n")
        result = self.run_check("source")
        self.assertEqual(result.returncode, 2)
        self.assertIn("python", result.stdout)

    def test_missing_folder_is_not_run(self) -> None:
        shutil.rmtree(self.root / "billing")
        result = self.run_check("source")
        self.assertEqual(result.returncode, 2)
        self.assertIn("billing", result.stdout)

    def test_no_tailoring_is_not_run(self) -> None:
        (self.root / ".ops-skills/observability.md").unlink()
        self.assertEqual(self.run_check("source").returncode, 2)


class TrailTest(Project):
    GATE = {"Timestamp": "2026-01-05T08:00:00Z", "LogLevel": "Information", "Message": "Exit recorded",
            "Scopes": [{"Message": "x"}, {"TraceId": "t1"}]}
    BILLING = {"@timestamp": "2026-01-05T08:00:01Z", "level": "INFO", "message": "Receipt sent for 7", "traceId": "t1"}

    def logs(self, gate: list, billing: list) -> None:
        for name, lines in (("gate", gate), ("billing", billing)):
            self.write(f"logs/{name}.log", "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines))

    def trail(self, code: int = 1) -> list[tuple[str, str]]:
        return self.findings("trail", "--logs", "logs", code=code)

    def test_one_identifier_through_every_step(self) -> None:
        self.logs([self.GATE], [self.BILLING])
        self.assertEqual(self.trail(code=0), [])

    def test_a_new_identifier_in_the_consumer_breaks_the_trail(self) -> None:
        self.logs([self.GATE], [{**self.BILLING, "traceId": "t2"}])
        self.assertEqual([r for r, _ in self.trail()], ["OPS-O1"])

    def test_the_last_step_without_identifier_breaks_the_trail(self) -> None:
        """The consumer continues the trace, and the thread that sends the receipt loses it."""
        received = {**self.BILLING, "message": "Received"}
        sent = {k: v for k, v in self.BILLING.items() if k != "traceId"}
        self.logs([self.GATE], [received, sent])
        self.assertEqual(self.trail(), [("OPS-O1", "logs/billing.log:2")])

    def test_one_good_request_does_not_hide_a_lost_one(self) -> None:
        second = {**self.GATE, "Scopes": [{"TraceId": "t2"}]}
        sent = {k: v for k, v in self.BILLING.items() if k != "traceId"}
        for lines in ([self.BILLING], [self.BILLING, sent], [self.BILLING, {**self.BILLING, "traceId": "t9"}]):
            with self.subTest(lines=len(lines)):
                self.logs([self.GATE, second], lines)
                self.assertEqual([r for r, _ in self.trail()], ["OPS-O1"])

    def test_an_all_zero_identifier_is_none(self) -> None:
        self.logs([{**self.GATE, "Scopes": [{"TraceId": "0" * 32}]}], [{**self.BILLING, "traceId": "0" * 32}])
        self.assertEqual([r for r, _ in self.trail()], ["OPS-O1"])

    def test_a_scalar_where_a_list_belongs_is_not_read(self) -> None:
        self.logs([self.GATE], [self.BILLING])
        self.write(".ops-skills/observability.md",
                   textwrap.dedent(TAILORING).replace("[plate, cardNumber, api_key]", "plate"))
        for command in (["source"], ["trail", "--logs", "logs"]):
            result = self.run_check(*command)
            self.assertEqual(result.returncode, 2)
            self.assertIn("`sensitive` is a list", result.stdout)

    def test_a_step_never_logged_is_a_finding(self) -> None:
        self.logs([self.GATE], [{**self.BILLING, "message": "Received"}])
        self.assertEqual([r for r, _ in self.trail()], ["OPS-O1"])

    def test_missing_field_and_text_line(self) -> None:
        no_time = {k: v for k, v in self.BILLING.items() if k != "@timestamp"}
        self.logs([self.GATE], ["  :: Spring Boot ::", self.BILLING, no_time, no_time])
        self.assertEqual(self.trail(), [("OPS-O2", "logs/billing.log:1"), ("OPS-O2", "logs/billing.log:3")])

    def test_canary_value_is_reported_without_being_printed(self) -> None:
        self.logs([{**self.GATE, "State": {"Uri": "/plates/ZZ999ZZ"}}], [self.BILLING])
        result = self.run_check("trail", "--logs", "logs")
        self.assertEqual(result.returncode, 1)
        self.assertIn("OPS-O3", result.stdout)
        self.assertNotIn("ZZ999ZZ", result.stdout)

    def test_sensitive_field_in_a_log(self) -> None:
        self.logs([{**self.GATE, "State": {"Plate": "AB123CD"}}], [self.BILLING])
        result = self.run_check("trail", "--logs", "logs")
        self.assertIn("OPS-O3", result.stdout)
        self.assertNotIn("AB123CD", result.stdout)

    def test_sensitive_fields_with_other_names(self) -> None:
        for key in ("exit.plate", "labels.plate", "@plate", "{Plate}", "plateNumber"):
            with self.subTest(key=key):
                self.logs([{**self.GATE, key: "x"}], [self.BILLING])
                self.assertEqual([r for r, _ in self.trail()], ["OPS-O3"])
        self.logs([{**self.GATE, "Exit of {Plate}": "x"}], [self.BILLING])
        self.trail(code=0)

    def test_a_record_nested_without_end(self) -> None:
        self.logs([self.GATE, '{"a":' * 5000 + "1" + "}" * 5000], [self.BILLING])
        self.assertNotIn("Traceback", self.run_check("trail", "--logs", "logs").stderr)

    def test_missing_or_empty_log_is_not_run(self) -> None:
        self.write("logs/gate.log", json.dumps(self.GATE) + "\n")
        self.trail(code=2)
        self.write("logs/billing.log", "")
        self.trail(code=2)

    def test_a_service_outside_every_flow_is_read_too(self) -> None:
        self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace(
            "flows:", "  - {name: audit, path: audit, stack: java, fields: {timestamp: t, level: l, message: m}}\nflows:"))
        self.logs([self.GATE], [self.BILLING])
        self.trail(code=2)
        self.write("logs/audit.log", '{"t": "2026-01-05T08:00:00Z", "l": "INFO", "m": "plate zz999zz"}\n')
        self.assertEqual(self.trail(), [("OPS-O3", "logs/audit.log:1")])

    def test_time_not_in_utc_and_undeclared_level(self) -> None:
        self.write(".ops-skills/observability.md",
                   textwrap.dedent(TAILORING).replace("flows:", "levels: [info, warn, error]\nflows:"))
        for change in ({"@timestamp": "2026-01-05T08:00:01+01:00"}, {"@timestamp": "08:00"}, {"level": "DEBUG"}):
            with self.subTest(change=change):
                self.logs([self.GATE], [{**self.BILLING, **change}])
                self.assertEqual(self.trail(), [("OPS-O2", "logs/billing.log:1")])

    def test_escaped_canary_and_values_never_printed(self) -> None:
        self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace(
            '["ZZ999ZZ"]', '["+39055", "z@car.plate"]\nlevels: [info]'))
        self.logs([self.GATE], [])
        escaped = json.dumps({**self.BILLING, "to": "+39055"}).replace("+", "\\u002B")
        self.write("logs/billing.log", escaped + "\n")
        self.assertEqual(self.trail(), [("OPS-O3", "logs/billing.log:1")])
        self.logs([self.GATE], [{**self.BILLING, "level": "z@car.plate", "to": {"z@car.plate": 1}}])
        self.assertNotIn("z@car", self.run_check("trail", "--logs", "logs").stdout)

    def test_a_canary_without_quotes_is_refused(self) -> None:
        self.logs([self.GATE], [self.BILLING])
        self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace('"ZZ999ZZ"', "0551234567"))
        self.trail(code=2)

    def test_byte_order_mark_and_line_separator(self) -> None:
        self.logs([self.GATE], [])
        line = json.dumps({**self.BILLING, "note": "a\u2028b"}, ensure_ascii=False)
        self.write("logs/billing.log", "\ufeff" + line + "\n")
        self.assertEqual(self.trail(code=0), [])

    def test_no_flow_or_plain_text_is_not_run(self) -> None:
        self.logs([self.GATE], [self.BILLING])
        for old, new in (("log_format: structured", "log_format: plain-text"), ("flows:", "other:")):
            with self.subTest(new=new):
                self.write(".ops-skills/observability.md", textwrap.dedent(TAILORING).replace(old, new))
                self.trail(code=2)


class ObjectivesTest(Project):
    GOOD = {"id": "exit-availability", "service": "gate", "good": "answered without a 5xx", "valid": "POST /exits",
            "source": "http.server.request.duration", "target": 99.9, "window_days": 30, "basis": "provisional",
            "state": "pending"}

    def objectives(self, *entries: dict, **top) -> None:
        data = {"budget_policy": "Only reliability fixes ship until the budget is positive again.",
                "alerts": [{"id": "fast-burn", "burn": 14.4, "long_hours": 1, "short_minutes": 5, "severity": "page"}],
                "objectives": list(entries), **top}
        self.write("docs/slo.md", "---\n" + yaml.safe_dump(data) + "---\n\n# Service objectives\n")

    def test_complete_objective_passes_and_prints_thresholds(self) -> None:
        self.objectives(self.GOOD)
        result = self.run_check("objectives")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("1.44%", result.stdout)
        self.assertIn("2%", result.stdout)
        self.assertIn("pending", result.stdout)

    def test_each_missing_part_is_a_finding(self) -> None:
        for key in ("good", "valid", "source", "target", "window_days", "basis", "state", "service"):
            with self.subTest(key=key):
                self.objectives({k: v for k, v in self.GOOD.items() if k != key})
                self.assertEqual({r for r, _ in self.findings("objectives")}, {"OPS-O8"})

    def test_no_budget_policy_or_alerts(self) -> None:
        self.objectives(self.GOOD, budget_policy="")
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O8"])
        self.objectives(self.GOOD, alerts=[])
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O9"])

    def test_measured_needs_its_date_and_live_a_place_in_the_code(self) -> None:
        self.objectives({**self.GOOD, "basis": "measured"})
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O8"])
        self.objectives({**self.GOOD, "basis": "measured", "measured_on": "2026-01-31"})
        self.findings("objectives", code=0)
        self.objectives({**self.GOOD, "state": "live"})
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O7"])
        self.write("src/Gate/Program.cs", "a\nb\n")
        self.objectives({**self.GOOD, "state": "live", "emitted_at": "src/Gate/Program.cs:2",
                          "emitted_commit": "4f2a9c1"})
        self.findings("objectives", code=0)
        self.objectives({**self.GOOD, "state": "live", "emitted_at": "src/Gate/Program.cs:9",
                          "emitted_commit": "4f2a9c1"})
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O7"])

    def test_live_without_telemetry_same_id_and_impossible_windows(self) -> None:
        self.write("src/Gate/Program.cs", "a\n\n")
        live = {**self.GOOD, "state": "live", "emitted_at": "src/Gate/Program.cs:1", "emitted_commit": "4f2a9c1"}
        self.objectives(live)
        self.findings("objectives", code=0)
        self.objectives({**live, "emitted_at": "src/Gate/Program.cs:2"})
        self.assertEqual([x for x, _ in self.findings("objectives")], ["OPS-O7"])
        self.objectives(self.GOOD, self.GOOD)
        self.assertEqual([x for x, _ in self.findings("objectives")], ["OPS-O8"])
        for change in ({"burn": -1}, {"short_minutes": 90}, {"id": ""}):
            alert = {"id": "fast", "burn": 14.4, "long_hours": 1, "short_minutes": 5, "severity": "page", **change}
            self.objectives(self.GOOD, alerts=[alert])
            self.assertEqual([x for x, _ in self.findings("objectives")], ["OPS-O9"])
        self.write(".ops-skills/observability.md",
                   textwrap.dedent(TAILORING).replace("opentelemetry", "none"))
        self.objectives(live)
        self.assertEqual([x for x, _ in self.findings("objectives")], ["OPS-O7"])

    def test_numbers_that_are_not(self) -> None:
        for change in ({"window_days": float("inf")}, {"window_days": float("nan")}, {"target": 10 ** 400}):
            self.objectives({**self.GOOD, **change})
            self.assertEqual([x for x, _ in self.findings("objectives")], ["OPS-O8"])
        for change in ({"burn": float("nan")}, {"long_hours": 9000}):
            alert = {"id": "fast", "burn": 1, "long_hours": 1, "short_minutes": 5, "severity": "page", **change}
            self.objectives(self.GOOD, alerts=[alert])
            self.assertEqual([x for x, _ in self.findings("objectives")], ["OPS-O9"])
        (self.root / "docs/slo.md").write_bytes("---\na: fermé\n---\n".encode("latin-1"))
        self.assertNotIn("Traceback", self.run_check("objectives").stderr)

    def test_an_alert_that_can_never_fire(self) -> None:
        self.objectives({**self.GOOD, "target": 90})
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O9"])

    def test_target_out_of_range(self) -> None:
        for target in (100, 0, "high", 0.999, True):
            with self.subTest(target=target):
                self.objectives({**self.GOOD, "target": target})
                self.assertEqual({r for r, _ in self.findings("objectives")}, {"OPS-O8"})

    def test_file_without_front_matter_and_missing_file(self) -> None:
        self.write("docs/slo.md", "# Service objectives\n\n- 99.9% available\n")
        self.assertEqual([r for r, _ in self.findings("objectives")], ["OPS-O8"])
        (self.root / "docs/slo.md").unlink()
        self.findings("objectives", code=2)

    def test_broken_yaml_fails_without_a_traceback(self) -> None:
        self.write("docs/slo.md", "---\nobjectives: [\n---\n")
        result = self.run_check("objectives")
        self.assertEqual((result.returncode, "Traceback" in result.stderr), (1, False))


class CatalogTest(unittest.TestCase):
    def test_severities_match_the_catalog(self) -> None:
        catalog = (ROOT / "skills/observability/references/rules.md").read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| (OPS-O\d+) \| (high|medium|low) \|", catalog, re.MULTILINE))
        spec = importlib.util.spec_from_file_location("observability", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        sys.modules["observability"] = module
        spec.loader.exec_module(module)
        self.assertEqual(module.SEVERITY, {rule: rows[rule] for rule in module.SEVERITY})
        self.assertEqual(module.VERSION, MANIFEST["version"])


class TraceTest(Project):
    def test_events(self) -> None:
        folder = self.root / "traces"
        self.run_check("objectives", trace_dir=str(folder))
        self.run_check("nonsense", trace_dir=str(folder))
        events = [json.loads(x) for x in (folder / "ops-skills.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([e["outcome"] for e in events], ["not_run", "not_run"])
        self.assertEqual({(e["version"], e["skill"], e["script"]) for e in events},
                         {(MANIFEST["version"], "observability", "skills/observability/scripts/observability.py")})

    def test_no_event_without_the_variable(self) -> None:
        self.run_check("objectives")
        self.assertEqual(list(self.root.rglob("*.jsonl")), [])


if __name__ == "__main__":
    unittest.main()
