"""Builds small projects in a temporary folder and runs the script on them."""

import contextlib
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2]
SCRIPTS = PLUGIN / "skills" / "access-control" / "scripts"
FIXTURES = PLUGIN / "evals" / "fixtures"
sys.path.insert(0, str(SCRIPTS))

import access_control  # noqa: E402
import sec_common  # noqa: E402

TAILORING = """---
protocol: oidc
identity_provider: self-hosted
permission_model: role-based
data_rules_layer: application
service_calls: none
inventory: docs/access-inventory.md
decisions_dir: docs/adr
refusal_tag: refuses
{more}---
"""


class ProjectTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def tailor(self, more=""):
        self.write(".sec-skills/access-control.md", TAILORING.format(more=more))

    def run_script(self, *args):
        """(exit status, standard output, standard error)."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = access_control.main([*args, "--root", str(self.root)])
        return code, out.getvalue(), err.getvalue()

    def operations(self):
        """Operation id to (permission, whether it is a finding of SEC-A1)."""
        tail = sec_common.Tailoring("t", {}, {})
        path = self.root / ".sec-skills/access-control.md"
        if path.is_file():
            tail = sec_common.load_tailoring(self.root, ".sec-skills/access-control.md")
        readings, _ = access_control.read_project(self.root, tail)
        return {o.id: (o.permission, bool(o.problem)) for r in readings for o in r.operations}

    def findings(self, check):
        """(exit status, [(rule, where, text)]) of a check."""
        code, out, _ = self.run_script("check", check)
        rows = re.findall(r"^\| \d+ \| \w+ \| (SEC-A\d) \| `([^`]*)` \| (.*?) \| ", out, re.MULTILINE)
        return code, rows
