"""The tailoring-file code shared by adr_index.py and api_contract.py: front matter, earlier form, migrate."""

import inspect
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "adr" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "api-design" / "scripts"))

import adr_index  # noqa: E402
import api_contract  # noqa: E402

SHARED = ("split_front_matter", "_unquote", "parse_front_matter", "yaml_scalar", "_fenced_block",
          "read_tailoring", "migrate_tailoring", "run_migrate")

OLD_FORM = """\
# Tailoring: adr

How this project keeps its ADRs.

```adr-config
# Where the register lives.
adr_dir: decisions
file_pattern: ^(\\d{3,5})-.+\\.md$
statuses: proposed|accepted|superseded by {id}
superseded_pattern: (?i)superat
labels: ADR|Titolo|Stato|Regola|Ambito
team_owner: platform  # a key the skill does not know
```

## Notes

Kept as it is.
"""


class SharedCodeTest(unittest.TestCase):
    def test_both_scripts_carry_the_same_code(self):
        for name in SHARED:
            with self.subTest(name=name):
                self.assertEqual(inspect.getsource(getattr(adr_index, name)),
                                 inspect.getsource(getattr(api_contract, name)))


class FrontMatterTest(unittest.TestCase):
    def test_reads_plain_and_quoted_values(self):
        front = "a: plain value  # comment\nb: 'it''s: quoted # not a comment'\nc: \"dq \\\"x\\\"\"\n# only a comment\n"
        values = adr_index.parse_front_matter(front)
        self.assertEqual(values, {"a": "plain value", "b": "it's: quoted # not a comment", "c": 'dq "x"'})

    def test_nested_lines_are_skipped(self):
        values = adr_index.parse_front_matter("modules:\n  - Billing: src/Billing\nlanguage: en\n")
        self.assertEqual(values["language"], "en")

    def test_a_line_that_is_not_a_key_is_an_error(self):
        with self.assertRaises(adr_index.ConfigError):
            adr_index.parse_front_matter("just text\n")

    def test_yaml_scalar_reads_back_the_same(self):
        for value in ("docs/adr", "^(\\d{3,5})-.+\\.md$", "(?i)superseded", "a|b {id}", "it's", "yes", "x: y",
                      "dotnet build src/{Api}", "100", "Positive|Negative, accepted"):
            with self.subTest(value=value):
                front = f"k: {adr_index.yaml_scalar(value)}\n"
                self.assertEqual(adr_index.parse_front_matter(front)["k"], value)

    def test_the_earlier_form_is_refused_with_the_way_out(self):
        with self.assertRaisesRegex(adr_index.ConfigError, "migrate"):
            adr_index.parse_config(OLD_FORM)


class MigrateTest(unittest.TestCase):
    def test_keeps_every_key_value_comment_and_the_body(self):
        new = adr_index.migrate_tailoring(OLD_FORM, "adr-config")
        self.assertTrue(new.startswith("---\n# Where the register lives.\nadr_dir: decisions\n"))
        self.assertNotIn("```adr-config", new)
        self.assertIn("# Tailoring: adr\n\nHow this project keeps its ADRs.\n\n## Notes\n\nKept as it is.\n", new)
        self.assertIn("team_owner: platform  # a key the skill does not know", new)
        cfg = adr_index.parse_config(new)
        self.assertEqual(cfg["file_pattern"], r"^(\d{3,5})-.+\.md$")
        self.assertEqual(cfg["statuses"], "proposed|accepted|superseded by {id}")
        self.assertEqual(cfg["superseded_pattern"], "(?i)superat")
        self.assertEqual(cfg["team_owner"], "platform")

    def test_valid_yaml_when_a_parser_is_installed(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed")
        front, _ = adr_index.split_front_matter(adr_index.migrate_tailoring(OLD_FORM, "adr-config"))
        self.assertEqual(yaml.safe_load(front)["file_pattern"], r"^(\d{3,5})-.+\.md$")

    def test_nothing_to_migrate(self):
        self.assertIsNone(adr_index.migrate_tailoring("---\nadr_dir: x\n---\n", "adr-config"))
        self.assertIsNone(adr_index.migrate_tailoring("# no block\n", "adr-config"))

    def test_command_rewrites_the_file_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".eng-skills" / "adr.md"
            config.parent.mkdir()
            config.write_text(OLD_FORM, encoding="utf-8")
            for expected in ("moved to the YAML front matter", "nothing to migrate"):
                out = io.StringIO()
                with redirect_stdout(out):
                    code = adr_index.main(["--root", tmp, "migrate"])
                self.assertEqual(code, 0)
                self.assertIn(expected, out.getvalue())
            self.assertEqual(adr_index.parse_config(config.read_text(encoding="utf-8"))["adr_dir"], "decisions")

    def test_api_contract_migrate_command(self):
        old = "```api-config\ncontract_source: code\ncontract_path: c.json\nbase_ref: main\n" \
              "version_policy: info-version\nerror_media_type: application/problem+json\n```\n"
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / ".eng-skills" / "api-design.md"
            config.parent.mkdir()
            config.write_text(old, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(api_contract.main(["--root", tmp, "migrate"]), 0)
            self.assertEqual(api_contract.parse_config(config.read_text(encoding="utf-8"))["base_ref"], "main")

    def test_missing_file_is_not_run(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            self.assertEqual(adr_index.main(["--root", tmp, "migrate"]), 2)


class TemplatesTest(unittest.TestCase):
    """Every shipped tailoring template has a front matter that is valid YAML, and no key block in its body."""

    TEMPLATES = sorted((ROOT / "skills").glob("*/assets/tailoring.md")) + [
        ROOT / "skills" / "cicd-pipelines" / "assets" / "cicd-pipelines.md"]

    def test_front_matter_and_no_body_block(self):
        try:
            import yaml
        except ImportError:
            yaml = None
        for path in self.TEMPLATES:
            with self.subTest(template=str(path.relative_to(ROOT))):
                front, body = adr_index.split_front_matter(path.read_text(encoding="utf-8"))
                self.assertIsNotNone(front)
                self.assertNotRegex(body, r"```[a-z]+-config")
                self.assertNotRegex(body, r"(?m)^- (Security policy|Cost context|Required checks|Platforms): ")
                if yaml:
                    self.assertIsInstance(yaml.safe_load(front), dict)

    def test_the_adr_template_parses(self):
        cfg = adr_index.parse_config((ROOT / "skills/adr/assets/tailoring.md").read_text(encoding="utf-8"))
        self.assertEqual(cfg["superseded_pattern"], "(?i)superseded|deprecated|rejected")


if __name__ == "__main__":
    unittest.main()
