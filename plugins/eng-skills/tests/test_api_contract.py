"""Tests for skills/api-design/scripts/api_contract.py."""

import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "api-design" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import api_contract  # noqa: E402

os.environ.pop("HARNESS_TRACE_DIR", None)  # scripts run by these tests record no trace

TAILORING = """\
---
style: rest
contract_source: code
contract_path: contract/openapi.json
generate: python3 gen.py
base_ref: main
version_policy: info-version
error_media_type: application/problem+json
error_schema: ProblemDetails
error_code_field: code
pagination: page
max_page_size: 100
idempotency: none
pattern_refs: docs/patterns
adr_dir: docs/adr
language: en
---

# Tailoring: api-design
"""


def contract(version="1.0.0", seats=True, error_content=True, paths=None):
    props = {"id": {"type": "string"}, "name": {"type": "string"}}
    if seats:
        props["seatsLeft"] = {"type": "integer"}
    not_found = {"description": "Not Found"}
    if error_content:
        not_found["content"] = {
            "application/problem+json": {"schema": {"$ref": "#/components/schemas/ProblemDetails"}}
        }
    doc = {
        "openapi": "3.1.1",
        "info": {"title": "Tickets", "version": version},
        "paths": paths
        or {
            "/v1/events": {
                "get": {
                    "operationId": "ListEvents",
                    "parameters": [{"name": "page", "in": "query"}],
                    "responses": {"200": {"description": "OK"}},
                },
                "post": {"operationId": "CreateEvent", "responses": {"201": {"description": "Created"}}},
            },
            "/v1/events/{id}": {
                "get": {
                    "operationId": "GetEvent",
                    "responses": {"200": {"description": "OK"}, "404": not_found},
                },
                "delete": {"operationId": "DeleteEvent", "deprecated": True, "responses": {"204": {"description": "No Content"}}},
            },
        },
        "components": {
            "schemas": {
                "EventDto": {"type": "object", "properties": props},
                "ProblemDetails": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "code": {"type": "string", "enum": ["event.not_found", "event.sold_out"]},
                    },
                },
            }
        },
    }
    return doc


def dump(doc):
    return json.dumps(doc, indent=2) + "\n"


def git(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


class ProjectCase(unittest.TestCase):
    """A throwaway git repository with a tailoring file and a contract on `main`."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / ".eng-skills").mkdir()
        (self.root / ".eng-skills" / "api-design.md").write_text(TAILORING, encoding="utf-8")
        (self.root / "contract").mkdir()
        self.write_contract(contract())
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "add", ".")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "base")
        git(self.root, "checkout", "-q", "-b", "feature")

    def tearDown(self):
        self.tmp.cleanup()

    def write_contract(self, doc):
        (self.root / "contract" / "openapi.json").write_text(dump(doc), encoding="utf-8")

    def run_main(self, *args, env=None):
        out = io.StringIO()
        old = dict(os.environ)
        if env:
            os.environ.update(env)
        try:
            with redirect_stdout(out):
                code = api_contract.main(["--root", str(self.root), *args])
        finally:
            os.environ.clear()
            os.environ.update(old)
        return code, out.getvalue()

    def fake_oasdiff(self, changes):
        """Put on PATH an `oasdiff` that prints the given changes as JSON."""
        bin_dir = self.root / "_bin"
        bin_dir.mkdir(exist_ok=True)
        tool = bin_dir / "oasdiff"
        tool.write_text(
            "#!/bin/sh\ncat <<'EOF'\n" + json.dumps(changes) + "\nEOF\n", encoding="utf-8"
        )
        tool.chmod(tool.stat().st_mode | stat.S_IEXEC)
        return {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}


class ConfigTest(unittest.TestCase):
    def test_reads_every_key(self):
        cfg = api_contract.parse_config(TAILORING)
        self.assertEqual(cfg["contract_path"], "contract/openapi.json")
        self.assertEqual(cfg["version_policy"], "info-version")
        self.assertEqual(cfg["max_page_size"], "100")

    def test_missing_block_is_an_error(self):
        with self.assertRaises(api_contract.ConfigError):
            api_contract.parse_config("# no block")

    def test_unknown_policy_is_an_error(self):
        with self.assertRaises(api_contract.ConfigError):
            api_contract.parse_config(TAILORING.replace("info-version", "whatever"))

    def test_comments_and_blank_lines_are_ignored(self):
        cfg = api_contract.parse_config(TAILORING.replace("style: rest", "# a comment\n\nstyle: rest  # inline"))
        self.assertEqual(cfg["style"], "rest")


class ClassifyTest(unittest.TestCase):
    BREAK = {"id": "response-required-property-removed", "level": 3, "operation": "GET", "path": "/v1/events",
             "text": "removed seatsLeft", "baseSource": {"line": 12}}
    WARN = {"id": "response-optional-property-removed", "level": 2, "operation": "GET", "path": "/v1/events",
            "text": "maybe", "revisionSource": {"line": 3}}

    def test_breaking_without_major_bump_blocks(self):
        blocking, allowed = api_contract.classify([self.BREAK], contract("1.2.0"), contract("1.3.0"), "info-version")
        self.assertEqual([c["id"] for c in blocking], ["response-required-property-removed"])
        self.assertEqual(allowed, [])

    def test_breaking_with_major_bump_is_allowed(self):
        blocking, allowed = api_contract.classify([self.BREAK], contract("1.2.0"), contract("2.0.0"), "info-version")
        self.assertEqual(blocking, [])
        self.assertEqual(len(allowed), 1)

    def test_warnings_never_block(self):
        blocking, _ = api_contract.classify([self.WARN], contract(), contract(), "info-version")
        self.assertEqual(blocking, [])

    def test_unparseable_version_blocks(self):
        blocking, _ = api_contract.classify([self.BREAK], contract("one"), contract("two"), "info-version")
        self.assertEqual(len(blocking), 1)

    def test_url_path_blocks_breaking_change_on_live_version(self):
        blocking, _ = api_contract.classify([self.BREAK], contract(), contract(), "url-path")
        self.assertEqual(len(blocking), 1)

    def test_url_path_allows_retiring_an_older_version(self):
        removed = {"id": "api-removed-without-deprecation", "level": 3, "operation": "GET", "path": "/v1/events",
                   "text": "api removed"}
        head = contract(paths={"/v2/events": {"get": {"operationId": "ListEvents2", "responses": {}}}})
        blocking, allowed = api_contract.classify([removed], contract(), head, "url-path")
        self.assertEqual(blocking, [])
        self.assertEqual(len(allowed), 1)

    def test_url_path_blocks_removal_when_no_newer_version(self):
        removed = {"id": "api-removed-without-deprecation", "level": 3, "operation": "GET", "path": "/v1/events",
                   "text": "api removed"}
        head = contract(paths={"/v1/other": {"get": {"operationId": "Other", "responses": {}}}})
        blocking, _ = api_contract.classify([removed], contract(), head, "url-path")
        self.assertEqual(len(blocking), 1)


class CompatTest(ProjectCase):
    def test_no_change_passes(self):
        code, out = self.run_main("compat", env=self.fake_oasdiff([]))
        self.assertEqual(code, 0, out)
        self.assertIn("verdict: {high: 0, medium: 0, low: 0}", out)

    def test_removed_response_field_fails(self):
        self.write_contract(contract(seats=False))
        change = dict(ClassifyTest.BREAK)
        code, out = self.run_main("compat", env=self.fake_oasdiff([change]))
        self.assertEqual(code, 1, out)
        self.assertIn("rule: API-C2", out)
        text = (self.root / "contract" / "openapi.json").read_text().splitlines()
        line = next(i for i, l in enumerate(text, 1) if '"/v1/events":' in l)
        self.assertIn(f'where: "contract/openapi.json:{line}"', out)
        self.assertIn("source: check", out)

    def test_removed_field_with_major_bump_passes(self):
        self.write_contract(contract(version="2.0.0", seats=False))
        code, out = self.run_main("compat", env=self.fake_oasdiff([ClassifyTest.BREAK]))
        self.assertEqual(code, 0, out)
        self.assertIn("allowed by the version policy", out)

    def test_missing_oasdiff_is_not_run(self):
        git_dir = os.path.dirname(shutil.which("git"))
        code, out = self.run_main("compat", env={"PATH": git_dir})
        self.assertEqual(code, 2, out)
        self.assertIn("NOT RUN", out)
        self.assertIn("not_run: [contract-compat]", out)

    def test_unknown_base_ref_is_not_run(self):
        text = TAILORING.replace("base_ref: main", "base_ref: origin/nowhere")
        (self.root / ".eng-skills" / "api-design.md").write_text(text, encoding="utf-8")
        code, out = self.run_main("compat", env=self.fake_oasdiff([]))
        self.assertEqual(code, 2, out)
        self.assertIn("fetch-depth", out)

    def test_base_option_overrides_the_tailoring(self):
        code, out = self.run_main("--base", "origin/nowhere", "compat", env=self.fake_oasdiff([]))
        self.assertEqual(code, 2, out)
        self.assertIn("origin/nowhere", out)

    def test_no_contract_on_base_passes(self):
        git(self.root, "checkout", "-q", "--orphan", "empty")
        git(self.root, "rm", "-rq", "--cached", "contract")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "e",
            "--allow-empty")
        text = TAILORING.replace("base_ref: main", "base_ref: empty")
        (self.root / ".eng-skills" / "api-design.md").write_text(text, encoding="utf-8")
        code, out = self.run_main("compat", env=self.fake_oasdiff([ClassifyTest.BREAK]))
        self.assertEqual(code, 0, out)
        self.assertIn("no contract", out)

    def test_missing_contract_on_head_fails(self):
        (self.root / "contract" / "openapi.json").unlink()
        code, out = self.run_main("compat", env=self.fake_oasdiff([]))
        self.assertEqual(code, 1, out)


class MessagesTest(unittest.TestCase):
    """An example of a message, once on the integration branch, stays as it is until it is retired."""

    OLD = "contract/messages/loan.due.v1.json"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "service"  # the project is a folder of the repository
        self.root.mkdir()
        git(tmp.name, "init", "-q", "-b", "main")
        self.tailoring()
        self.write(self.OLD, '{"loanId": "a", "days": 3}')
        self.commit()
        git(self.root, "switch", "-qc", "topic")

    def tailoring(self, extra=""):
        self.write(".eng-skills/api-design.md",
                   f"---\nmessages_path: contract/messages\nbase_ref: main\n{extra}---\n")

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self):
        git(self.root, "add", ".")
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "c")

    def check(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = api_contract.main(["--root", str(self.root), *args, "messages"])
        return code, out.getvalue()

    def test_a_new_example_beside_the_old_one_passes_without_an_http_contract(self):
        self.write("contract/messages/loan.due.v2.json", '{"loanId": "a", "dueOn": "2027-01-12"}')
        self.assertEqual(self.check()[0], 0, self.check()[1])

    def test_layout_and_key_order_may_change(self):
        self.write(self.OLD, '{\n  "days": 3,\n  "loanId": "a"\n}\n')
        self.assertEqual(self.check()[0], 0, self.check()[1])

    def test_an_edited_example_fails(self):
        self.write(self.OLD, '{"loanId": "a", "dueOn": "2027-01-12"}')
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn(f'severity: high, rule: API-M2, where: "{self.OLD}:1"', out)

    def test_a_removed_example_fails_until_it_is_retired(self):
        (self.root / self.OLD).unlink()
        self.assertEqual(self.check()[0], 1)
        self.tailoring("messages_retired: [other.v1.json, loan.due.v1.json]  # nobody sends it since March\n")
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("retired", out)

    def test_a_retired_example_still_there_may_not_change(self):
        self.tailoring("messages_retired: [loan.due.v1.json]\n")
        self.write(self.OLD, '{"loanId": "a"}')
        self.assertEqual(self.check()[0], 1)

    def test_an_example_added_on_main_after_the_branch_is_not_missing(self):
        self.write("note.txt", "x")
        self.commit()
        self.commit_on_main("contract/messages/loan.closed.v1.json")
        self.assertEqual(self.check()[0], 0, self.check()[1])

    def commit_on_main(self, rel):
        git(self.root, "switch", "-q", "main")
        self.write(rel, "{}")
        self.commit()
        git(self.root, "switch", "-q", "topic")

    def test_a_changed_type_fails(self):
        for before, after in (('{"n": 3}', '{"n": 3.0}'), ('{"n": 1}', '{"n": true}')):
            with self.subTest(after=after):
                git(self.root, "switch", "-q", "main")
                self.write(self.OLD, before)
                self.commit()
                git(self.root, "switch", "-qC", "topic")
                self.write(self.OLD, after)
                self.assertEqual(self.check()[0], 1)

    def test_moving_the_folder_hides_nothing(self):
        text = (self.root / self.OLD).read_text(encoding="utf-8")
        (self.root / self.OLD).unlink()
        self.write(".eng-skills/api-design.md", "---\nmessages_path: ./messages/\nbase_ref: main\n---\n")
        self.write("messages/loan.due.v1.json", text)
        self.assertEqual(self.check()[0], 0, self.check()[1])
        self.write("messages/loan.due.v1.json", "{}")
        self.assertEqual(self.check()[0], 1)

    def test_on_the_integration_branch_it_needs_the_commit_before(self):
        before = subprocess.run(["git", "rev-parse", "main"], cwd=self.root, capture_output=True, text=True).stdout
        git(self.root, "switch", "-q", "main")
        self.write(self.OLD, "{}")
        self.commit()
        self.assertEqual(self.check()[0], 2)
        self.assertEqual(self.check("--base", before.strip())[0], 1)
        self.write("build.log", "a file that has nothing to do with the messages")
        self.assertEqual(self.check()[0], 2)

    def test_a_new_example_that_is_not_json_fails(self):
        self.write("contract/messages/loan.due.v2.json", "{loanId: a}")
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("rule: API-M1", out)

    def test_a_published_example_that_is_not_json_can_be_repaired_or_retired(self):
        for broken in (b'{"a": "\xe8"}', b'{"a": 1,}'):
            with self.subTest(broken=broken):
                git(self.root, "switch", "-q", "main")
                (self.root / self.OLD).write_bytes(broken)
                self.commit()
                git(self.root, "switch", "-qC", "topic")
                self.write("note.txt", str(broken))
                self.assertEqual(self.check()[0], 1)
                self.write(self.OLD, '{"a": 1}')
                code, out = self.check()
                self.assertEqual(code, 0, out)
                self.assertIn("0 compared, 1 not compared", out)
                self.assertIn("not_run: [message-contract]", out)
                (self.root / self.OLD).unlink()
                self.tailoring("messages_retired: [loan.due.v1.json]\n")
                self.assertEqual(self.check()[0], 0, self.check()[1])
                self.tailoring()

    def test_a_byte_order_mark_does_not_count(self):
        (self.root / self.OLD).write_bytes(b'\xef\xbb\xbf{"loanId": "a", "days": 3}')
        self.assertEqual(self.check()[0], 0, self.check()[1])

    def test_what_is_there_is_judged_even_when_nothing_can_be_compared(self):
        git(self.root, "switch", "-q", "main")
        (self.root / self.OLD).unlink()
        self.commit()
        code, out = self.check()
        self.assertEqual(code, 1, out)
        self.assertIn("rule: API-M1", out)
        self.assertIn("not_run: [message-contract]", out)

    def test_a_tailoring_outside_the_repository(self):
        with tempfile.TemporaryDirectory() as other:
            draft = Path(other) / "draft.md"
            draft.write_text("---\nmessages_path: contract/messages\nbase_ref: main\n---\n", encoding="utf-8")
            self.write(self.OLD, "{}")
            self.assertEqual(self.check("--config", str(draft))[0], 1)

    def test_the_last_example_can_be_retired(self):
        (self.root / self.OLD).unlink()
        self.tailoring("messages_retired: [loan.due.v1.json]\n")
        self.commit()
        self.assertEqual(self.check()[0], 0, self.check()[1])
        git(self.root, "branch", "-qf", "main")
        self.write("contract/other.txt", "x")
        self.tailoring("messages_retired: [loan.due.v1.json]  # all gone\n")
        self.assertEqual(self.check()[0], 0, self.check()[1])

    def test_config_reads_a_tailoring_with_messages_only(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(api_contract.main(["--root", str(self.root), "config"]), 0)

    def test_not_run(self):
        for text in ("---\nbase_ref: main\n---\n", "---\nmessages_path: m\n---\n",
                     "---\nmessages_path: contract/messages\nbase_ref: origin/nowhere\n---\n"):
            with self.subTest(tailoring=text):
                self.write(".eng-skills/api-design.md", text)
                code, out = self.check()
                self.assertEqual(code, 2, out)
                self.assertIn("not_run: [message-contract]", out)

    def test_no_example_at_all_fails(self):
        git(self.root, "rm", "-q", self.OLD)
        self.commit()
        git(self.root, "branch", "-qf", "main")
        self.tailoring("language: en\n")
        self.assertEqual(self.check()[0], 1)


class DriftTest(ProjectCase):
    def write_generator(self, doc):
        (self.root / "gen.py").write_text(
            "import pathlib\npathlib.Path('contract/openapi.json').write_text(" + repr(dump(doc)) + ")\n",
            encoding="utf-8",
        )

    def test_generated_contract_equal_to_committed_passes(self):
        self.write_generator(contract())
        code, out = self.run_main("drift")
        self.assertEqual(code, 0, out)

    def test_code_ahead_of_committed_contract_fails(self):
        self.write_generator(contract(seats=False))
        code, out = self.run_main("drift")
        self.assertEqual(code, 1, out)
        self.assertIn("rule: API-C1", out)
        self.assertIn("seatsLeft", out)

    def test_failing_generator_is_not_run(self):
        (self.root / "gen.py").write_text("raise SystemExit(3)\n", encoding="utf-8")
        code, out = self.run_main("drift")
        self.assertEqual(code, 2, out)
        self.assertIn("not_run: [contract-drift]", out)

    def test_generator_that_writes_nothing_fails(self):
        (self.root / "contract" / "openapi.json").unlink()
        git(self.root, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qam", "rm")
        (self.root / "gen.py").write_text("pass\n", encoding="utf-8")
        code, out = self.run_main("drift")
        self.assertEqual(code, 1, out)

    def test_restore_puts_back_the_file_as_it_was(self):
        before = (self.root / "contract" / "openapi.json").read_bytes()
        self.write_generator(contract(seats=False))
        code, out = self.run_main("--restore", "drift")
        self.assertEqual(code, 1, out)
        self.assertEqual((self.root / "contract" / "openapi.json").read_bytes(), before)

    def test_without_git_is_not_run(self):
        self.write_generator(contract())
        code, out = self.run_main("drift", env={"PATH": "/nonexistent"})
        self.assertEqual(code, 2, out)
        self.assertIn("git", out)

    def test_outside_a_work_tree_is_not_run(self):
        self.write_generator(contract())
        shutil.rmtree(self.root / ".git")
        code, out = self.run_main("drift")
        self.assertEqual(code, 2, out)

    def test_file_source_is_not_supported_yet(self):
        text = TAILORING.replace("contract_source: code", "contract_source: file")
        (self.root / ".eng-skills" / "api-design.md").write_text(text, encoding="utf-8")
        code, out = self.run_main("drift")
        self.assertEqual(code, 2, out)
        self.assertIn("contract_source: file", out)


class ErrorsTest(ProjectCase):
    def test_declared_problem_responses_pass(self):
        code, out = self.run_main("errors")
        self.assertEqual(code, 0, out)

    def test_error_response_without_error_format_fails(self):
        self.write_contract(contract(error_content=False))
        code, out = self.run_main("errors")
        self.assertEqual(code, 1, out)
        self.assertIn("rule: API-S2", out)
        self.assertIn("GET /v1/events/{id} 404", out)

    def test_error_schema_without_code_list_fails(self):
        doc = contract()
        del doc["components"]["schemas"]["ProblemDetails"]["properties"]["code"]["enum"]
        self.write_contract(doc)
        code, out = self.run_main("errors")
        self.assertEqual(code, 1, out)
        self.assertIn("rule: API-S3", out)

    def test_where_points_at_the_line_of_the_path(self):
        self.write_contract(contract(error_content=False))
        _, out = self.run_main("errors")
        text = (self.root / "contract" / "openapi.json").read_text().splitlines()
        line = next(i for i, l in enumerate(text, 1) if '"/v1/events/{id}"' in l)
        self.assertIn(f'where: "contract/openapi.json:{line}"', out)


class InventoryTest(ProjectCase):
    def test_lists_every_operation_with_errors_and_version(self):
        code, out = self.run_main("inventory")
        self.assertEqual(code, 0, out)
        self.assertIn("| GET | /v1/events/{id} | GetEvent |", out)
        self.assertIn("404 application/problem+json", out)
        self.assertIn("contract version: 1.0.0", out)
        self.assertIn("deprecated", out)
        self.assertEqual(out.count("\n| "), 1 + 4)  # header + four operations; separator starts with |-

    def test_runs_without_tailoring_on_a_given_contract(self):
        (self.root / ".eng-skills" / "api-design.md").unlink()
        code, out = self.run_main("--contract", "contract/openapi.json", "inventory")
        self.assertEqual(code, 0, out)
        self.assertIn("| GET | /v1/events/{id} | GetEvent |", out)

    def test_without_tailoring_or_contract_option_is_not_run(self):
        (self.root / ".eng-skills" / "api-design.md").unlink()
        code, out = self.run_main("inventory")
        self.assertEqual(code, 2)
        self.assertIn("--contract", out)

    def test_unreadable_contract_is_not_run(self):
        (self.root / "contract" / "openapi.json").write_text("openapi: 3.1.0\n", encoding="utf-8")
        code, out = self.run_main("inventory")
        self.assertEqual(code, 2, out)
        self.assertIn("JSON", out)

    def test_config_prints_json(self):
        code, out = self.run_main("config")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["base_ref"], "main")


class TailoringAssetTest(unittest.TestCase):
    def test_the_shipped_template_parses(self):
        asset = SCRIPTS.parent / "assets" / "tailoring.md"
        cfg = api_contract.parse_config(asset.read_text(encoding="utf-8"))
        self.assertEqual(cfg["contract_source"], "code")


class MissingTailoringTest(unittest.TestCase):
    def test_missing_tailoring_is_not_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = io.StringIO()
            with redirect_stdout(out):
                code = api_contract.main(["--root", tmp, "errors"])
            self.assertEqual(code, 2)
            self.assertIn("NOT RUN", out.getvalue())


if __name__ == "__main__":
    unittest.main()
