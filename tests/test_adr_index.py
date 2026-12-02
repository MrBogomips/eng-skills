"""Tests for skills/adr/scripts/adr_index.py."""

import io
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "adr" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import adr_index  # noqa: E402

FRONTMATTER_ADR = """\
---
id: "0003"
title: Cache in memory for quotes
status: accepted
rule: Quotes are cached in process for 15 minutes.
scope: [backend]
---

## Stato

**Accepted** - 2026-01-10 - architecture team
"""

BULLET_ADR = """\
# 0001. Modular monolith

- **Stato:** accettato
- **Data:** 2026-01-12

## Contesto

One team.

## Decisione

One process, one module per business area.
"""

INLINE_ADR = """\
# 0002 - One service per area

Data: 2026-03-02. Stato: accettato.

Each area becomes a service.
"""

SUPERSEDED_ADR = """\
# 0004. Redis cache

- **Stato:** superato da 0005
- **Data:** 2026-02-15

## Decisione

Quotes go to Redis.
"""

CONFIG_FRONTMATTER = """\
# Tailoring: adr

```adr-config
adr_dir: docs/adr
archive_dir: docs/adr/archive
index_file: README.md
status_field: status
rule_field: rule
scope_field: scope
```
"""

CONFIG_BULLETS = """\
# Tailoring: adr

```adr-config
adr_dir: docs/adr
archive_dir: docs/adr/archive
index_file: README.md
status_field: Stato
superseded_pattern: (?i)superat
rule_field: none
labels: ADR|Titolo|Stato|Regola|Ambito
```
"""


class Repo:
    """A temporary project with an ADR register."""

    def __init__(self, config, files):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        cfg = self.root / ".eng-skills" / "adr.md"
        cfg.parent.mkdir(parents=True)
        cfg.write_text(config)
        for rel, text in files.items():
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text))

    def path(self, rel):
        return self.root / rel

    def run(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = adr_index.main(["--root", str(self.root), *args])
        return code, out.getvalue()

    def close(self):
        self._tmp.cleanup()


SECTION_STATUS_ADR = """\
# 0011. Tracing with OpenTelemetry

## Status

**Accepted** — 2026-05-02 — platform team

## Context

Logs alone do not show cross-service latency.
"""

CONFIG_SECTION = """\
```adr-config
adr_dir: docs/adr
status_field: Status
rule_field: none
template: docs/adr/0000-template.md
```
"""


class ConfigTest(unittest.TestCase):
    def test_reads_fenced_block(self):
        cfg = adr_index.parse_config(CONFIG_BULLETS)
        self.assertEqual(cfg["adr_dir"], "docs/adr")
        self.assertEqual(cfg["rule_field"], "none")
        self.assertEqual(cfg["labels"], ["ADR", "Titolo", "Stato", "Regola", "Ambito"])

    def test_defaults_fill_missing_keys(self):
        cfg = adr_index.parse_config("```adr-config\nadr_dir: decisions\n```\n")
        self.assertEqual(cfg["archive_dir"], "decisions/archive")
        self.assertEqual(cfg["index_file"], "README.md")

    def test_missing_block_is_an_error(self):
        with self.assertRaises(adr_index.ConfigError):
            adr_index.parse_config("# no block here\n")


class ParseTest(unittest.TestCase):
    def test_frontmatter_fields(self):
        adr = adr_index.parse_adr("0003-cache.md", FRONTMATTER_ADR, adr_index.parse_config(CONFIG_FRONTMATTER))
        self.assertEqual((adr.id, adr.title, adr.status), ("0003", "Cache in memory for quotes", "accepted"))
        self.assertEqual(adr.rule, "Quotes are cached in process for 15 minutes.")
        self.assertEqual(adr.scope, "backend")

    def test_bullet_fields_and_title_from_heading(self):
        adr = adr_index.parse_adr("0001-monolite.md", BULLET_ADR, adr_index.parse_config(CONFIG_BULLETS))
        self.assertEqual((adr.id, adr.title, adr.status), ("0001", "Modular monolith", "accettato"))
        self.assertIsNone(adr.rule)

    def test_inline_fields(self):
        adr = adr_index.parse_adr("0002-servizi.md", INLINE_ADR, adr_index.parse_config(CONFIG_BULLETS))
        self.assertEqual((adr.title, adr.status), ("One service per area", "accettato"))

    def test_missing_status_is_unparsed(self):
        adr = adr_index.parse_adr("0009-x.md", "# 0009. X\n\nNo status.\n", adr_index.parse_config(CONFIG_BULLETS))
        self.assertIsNone(adr.status)

    def test_hash_ignores_status_line(self):
        cfg = adr_index.parse_config(CONFIG_BULLETS)
        before = adr_index.parse_adr("0004-redis.md", SUPERSEDED_ADR.replace("superato da 0005", "accettato"), cfg)
        after = adr_index.parse_adr("0004-redis.md", SUPERSEDED_ADR, cfg)
        self.assertEqual(before.digest, after.digest)


class RobustnessTest(unittest.TestCase):
    def make(self, config, files):
        repo = Repo(config, files)
        self.addCleanup(repo.close)
        return repo

    def test_status_in_its_own_section(self):
        adr = adr_index.parse_adr("0011-tracing.md", SECTION_STATUS_ADR, adr_index.parse_config(CONFIG_SECTION))
        self.assertEqual(adr.status, "Accepted")
        self.assertEqual(adr.status_line, 5)

    def test_template_file_is_indexed_but_not_checked(self):
        repo = self.make(CONFIG_SECTION, {
            "docs/adr/0000-template.md": "# 0000. Template\n\nNo status here.\n",
            "docs/adr/0011-tracing.md": SECTION_STATUS_ADR,
        })
        repo.run("build")
        self.assertIn("[0000](0000-template.md)", repo.path("docs/adr/README.md").read_text())
        _, out = repo.run("check")
        self.assertNotIn("0000-template.md", out)

    def test_build_creates_missing_register_folder(self):
        repo = self.make(CONFIG_BULLETS, {})
        code, _ = repo.run("build")
        self.assertEqual(code, 0)
        self.assertTrue(repo.path("docs/adr/README.md").exists())

    def test_bad_regex_exits_2(self):
        repo = self.make("```adr-config\nfile_pattern: ([\n```\n", {})
        code, out = repo.run("check")
        self.assertEqual(code, 2)
        self.assertIn("adr.md", out)

    def test_unclosed_frontmatter_is_ignored(self):
        self.assertEqual(adr_index._frontmatter("---\nstatus: accepted\n# no closing line\n"), {})

    def test_pipe_in_title_is_escaped(self):
        adr = adr_index.Adr("0001-a.md", "0001", "Read | write split", "accepted", 3, None, "", "abcd1234")
        row = adr_index._row(adr, {}, adr_index.parse_config(CONFIG_BULLETS))
        self.assertIn("Read \\| write split", row)

    def test_link_rewrite_does_not_make_rule_stale(self):
        cfg = adr_index.parse_config(CONFIG_BULLETS)
        before = adr_index.parse_adr("0001-m.md", BULLET_ADR + "\nSee [0004](0004-redis.md).\n", cfg)
        after = adr_index.parse_adr("0001-m.md", BULLET_ADR + "\nSee [0004](archive/0004-redis.md).\n", cfg)
        self.assertEqual(before.digest, after.digest)


class BuildTest(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(CONFIG_BULLETS, {
            "docs/adr/README.md": "# Registro\n\nIntro kept.\n",
            "docs/adr/0001-monolite.md": BULLET_ADR,
            "docs/adr/0002-servizi.md": INLINE_ADR,
        })

    def tearDown(self):
        self.repo.close()

    def test_build_writes_marked_block_and_keeps_prose(self):
        code, _ = self.repo.run("build")
        text = self.repo.path("docs/adr/README.md").read_text()
        self.assertEqual(code, 0)
        self.assertIn("Intro kept.", text)
        self.assertIn(adr_index.START, text)
        self.assertIn("| ADR | Titolo | Stato | Regola | Ambito |", text)
        self.assertIn("[0001](0001-monolite.md)", text)

    def test_second_build_is_byte_identical(self):
        self.repo.run("build")
        first = self.repo.path("docs/adr/README.md").read_text()
        self.repo.run("build")
        self.assertEqual(first, self.repo.path("docs/adr/README.md").read_text())

    def test_rule_column_is_kept_when_template_has_no_field(self):
        self.repo.run("build")
        index = self.repo.path("docs/adr/README.md")
        text = index.read_text().replace(
            "| [0001](0001-monolite.md) | Modular monolith | accettato |  |",
            "| [0001](0001-monolite.md) | Modular monolith | accettato | Un solo processo. |",
        )
        index.write_text(text)
        self.repo.run("build")
        self.assertIn("Un solo processo.", index.read_text())

    def test_first_build_replaces_hand_written_table(self):
        index = self.repo.path("docs/adr/README.md")
        index.write_text(
            "# Registro\n\nIntro kept.\n\n| ADR | Titolo |\n|---|---|\n"
            "| [0001](0001-monolite.md) | Monolite |\n\nOutro kept.\n")
        self.repo.run("build")
        text = index.read_text()
        self.assertEqual(text.count("[0001](0001-monolite.md)"), 1)
        self.assertIn("Outro kept.", text)
        self.assertLess(text.index(adr_index.START), text.index("Outro kept."))

    def test_refresh_clears_a_stale_rule(self):
        self.repo.run("build")
        index = self.repo.path("docs/adr/README.md")
        index.write_text(index.read_text().replace("accettato |  |", "accettato | Un solo processo. |", 1))
        self.repo.run("build")
        adr = self.repo.path("docs/adr/0001-monolite.md")
        adr.write_text(adr.read_text().replace("One process", "Two processes"))
        code, out = self.repo.run("check")
        self.assertIn("build --refresh docs/adr/0001-monolite.md", out)
        self.repo.run("build", "--refresh", "docs/adr/0001-monolite.md")
        code, out = self.repo.run("check")
        self.assertNotIn("older than the ADR", out)

    def test_archived_adr_keeps_its_rule(self):
        self.repo.run("build")
        index = self.repo.path("docs/adr/README.md")
        index.write_text(index.read_text().replace("accettato |  |", "accettato | Un solo processo. |", 1))
        self.repo.run("build")
        self.repo.path("docs/adr/archive").mkdir()
        self.repo.path("docs/adr/0001-monolite.md").rename(self.repo.path("docs/adr/archive/0001-monolite.md"))
        self.repo.run("build")
        self.assertIn("Un solo processo.", self.repo.path("docs/adr/archive/README.md").read_text())

    def test_replaced_hand_table_is_reported(self):
        index = self.repo.path("docs/adr/README.md")
        index.write_text("| ADR | Titolo |\n|---|---|\n| [0001](0001-monolite.md) | Monolite |\n")
        _, out = self.repo.run("build")
        self.assertIn("replaced the hand-written table (1 rows)", out)

    def test_archive_index_is_built(self):
        self.repo.path("docs/adr/archive").mkdir()
        self.repo.path("docs/adr/archive/0004-redis.md").write_text(SUPERSEDED_ADR)
        self.repo.run("build")
        archive = self.repo.path("docs/adr/archive/README.md").read_text()
        self.assertIn("[0004](0004-redis.md)", archive)
        self.assertNotIn("0004", self.repo.path("docs/adr/README.md").read_text())


class CheckTest(unittest.TestCase):
    def make(self, files):
        repo = Repo(CONFIG_BULLETS, files)
        self.addCleanup(repo.close)
        return repo

    def test_clean_register_passes(self):
        repo = self.make({"docs/adr/0001-monolite.md": BULLET_ADR})
        repo.run("build")
        index = repo.path("docs/adr/README.md")
        index.write_text(index.read_text().replace("accettato |  |", "accettato | Un solo processo. |"))
        repo.run("build")
        code, out = repo.run("check")
        self.assertEqual(code, 0, out)

    def test_index_out_of_date_fails(self):
        repo = self.make({"docs/adr/0001-monolite.md": BULLET_ADR})
        repo.run("build")
        repo.path("docs/adr/0002-servizi.md").write_text(INLINE_ADR)
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("index out of date", out)

    def test_missing_rule_is_reported(self):
        repo = self.make({"docs/adr/0001-monolite.md": BULLET_ADR})
        repo.run("build")
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("0001-monolite.md:1: no rule sentence", out)

    def test_stale_rule_is_reported(self):
        repo = self.make({"docs/adr/0001-monolite.md": BULLET_ADR})
        repo.run("build")
        index = repo.path("docs/adr/README.md")
        index.write_text(index.read_text().replace("accettato |  |", "accettato | Un solo processo. |"))
        repo.run("build")
        adr = repo.path("docs/adr/0001-monolite.md")
        adr.write_text(adr.read_text().replace("One process", "Two processes"))
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("rule sentence older than the ADR", out)

    def test_superseded_in_active_register_is_reported(self):
        repo = self.make({"docs/adr/0004-redis.md": SUPERSEDED_ADR})
        repo.run("build")
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("0004-redis.md:3: ADR out of force in the active register (superato da 0005)", out)

    def test_unparsed_adr_is_reported_not_skipped(self):
        repo = self.make({"docs/adr/0009-x.md": "# 0009. X\n\nNo status.\n"})
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("0009-x.md:1: status not found", out)

    def test_broken_link_to_moved_adr_is_reported(self):
        repo = self.make({
            "docs/adr/0001-monolite.md": BULLET_ADR + "\nSee [0004](0004-redis.md).\n",
            "docs/adr/archive/0004-redis.md": SUPERSEDED_ADR,
        })
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("0001-monolite.md:14: broken link 0004-redis.md", out)

    def test_frontmatter_and_status_line_must_agree(self):
        repo = Repo(CONFIG_FRONTMATTER, {
            "docs/adr/0003-cache.md": FRONTMATTER_ADR.replace("status: accepted", "status: superseded by 0004"),
        })
        self.addCleanup(repo.close)
        code, out = repo.run("check")
        self.assertEqual(code, 1)
        self.assertIn("0003-cache.md:11: status line says 'Accepted', frontmatter says 'superseded by 0004'", out)

    def test_matching_status_line_is_clean(self):
        repo = Repo(CONFIG_FRONTMATTER, {"docs/adr/0003-cache.md": FRONTMATTER_ADR})
        self.addCleanup(repo.close)
        repo.run("build")
        code, out = repo.run("check")
        self.assertEqual(code, 0, out)

    def test_missing_config_exits_2(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = io.StringIO()
        with redirect_stdout(out):
            code = adr_index.main(["--root", tmp.name, "check"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()


AREA_CONFIG = CONFIG_FRONTMATTER.replace("scope_field: scope\n", "scope_field: scope\narea_indexes: by-scope\n")


def area_adr(adr_id, title, scope, rule="One rule."):
    return f'---\nid: "{adr_id}"\ntitle: {title}\nstatus: accepted\nrule: {rule}\nscope: {scope}\n---\n\nText.\n'


class AreaIndexTest(unittest.TestCase):
    def make(self, config=AREA_CONFIG):
        repo = Repo(config, {
            "docs/adr/0001-shop-orders.md": area_adr("0001", "Orders as aggregates", "[shop]"),
            "docs/adr/0002-routing-solver.md": area_adr("0002", "OR-Tools solver", "routing"),
            "docs/adr/0003-shared-ci.md": area_adr("0003", "One CI pipeline", "[shop, routing]"),
        })
        self.addCleanup(repo.close)
        return repo

    def test_master_and_area_indexes_are_built(self):
        repo = self.make()
        repo.run("build")
        master = repo.path("docs/adr/README.md").read_text()
        shop = repo.path("docs/adr/index-shop.md").read_text()
        routing = repo.path("docs/adr/index-routing.md").read_text()
        self.assertIn("0002-routing-solver.md", master)
        self.assertIn("0001-shop-orders.md", shop)
        self.assertIn("0003-shared-ci.md", shop)
        self.assertNotIn("0002-routing-solver.md", shop)
        self.assertIn("0003-shared-ci.md", routing)

    def test_area_indexes_check_clean_and_report_drift(self):
        repo = self.make()
        repo.run("build")
        code, out = repo.run("check")
        self.assertEqual(code, 0, out)
        repo.path("docs/adr/0004-shop-search.md").write_text(area_adr("0004", "Search", "shop"))
        code, out = repo.run("check")
        self.assertIn("docs/adr/index-shop.md:1: index out of date", out)
        self.assertEqual(out.count("0004-shop-search.md"), 0, out)

    def test_no_area_indexes_by_default(self):
        repo = self.make(CONFIG_FRONTMATTER)
        repo.run("build")
        self.assertFalse(repo.path("docs/adr/index-shop.md").exists())
