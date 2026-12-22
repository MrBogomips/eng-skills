"""Tests of the change detector: python3 -m unittest discover .github/scripts"""

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import changes

ALL = ["eng-skills", "ops-skills", "sec-skills", "ui-skills"]


class SelectTest(unittest.TestCase):
    def check(self, paths, expected):
        self.assertEqual(changes.select(paths, ALL), expected)

    def test_a_plugin_selects_itself(self):
        for plugin in ALL:
            with self.subTest(plugin=plugin):
                self.check([f"plugins/{plugin}/skills/x/SKILL.md"], [plugin])

    def test_two_plugins_select_both(self):
        self.check(["plugins/ui-skills/README.md", "plugins/ops-skills/tests/a.py"], ["ops-skills", "ui-skills"])

    def test_the_site_alone_selects_none(self):
        self.check(["site/check.mjs"], [])

    def test_the_site_adds_nothing_to_a_plugin(self):
        self.check(["site/check.mjs", "plugins/sec-skills/README.md"], ["sec-skills"])

    def test_shared_files_select_every_plugin(self):
        for path in [".github/workflows/ci.yml", ".github/scripts/changes.py", "AGENTS.md", "README.md", ".gitignore"]:
            with self.subTest(path=path):
                self.check([path], ALL)

    def test_a_new_top_level_folder_selects_every_plugin(self):
        self.check(["tools/x.py"], ALL)

    def test_a_folder_of_plugins_that_is_not_a_plugin_selects_every_plugin(self):
        self.check(["plugins/gone-skills/README.md"], ALL)
        self.check(["plugins/README.md"], ALL)
        self.check(["plugins/ui-skills"], ALL)

    def test_a_name_that_starts_like_the_site_is_not_the_site(self):
        self.check(["site-old/x.md"], ALL)

    def test_an_empty_or_unknown_diff_selects_every_plugin(self):
        self.check([], ALL)
        self.check(None, ALL)


class MainTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q", "-b", "main")
        for plugin in ALL:
            self.write(f"plugins/{plugin}/.claude-plugin/plugin.json", "{}")
        self.write("plugins/ui-skills/a.txt", "a file long enough to be seen as moved\n" * 5)
        self.base = self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "c")
        return self.git("rev-parse", "HEAD")

    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = changes.main(list(argv), self.root)
        return code, json.loads(out.getvalue()) if out.getvalue() else None

    def test_one_plugin(self):
        self.write("plugins/sec-skills/perché.md", "x")
        self.assertEqual(self.run_main(self.base, self.commit()), (0, ["sec-skills"]))

    def test_a_file_moved_out_of_a_plugin_still_selects_it(self):
        (self.root / "site").mkdir()
        self.git("mv", "plugins/ui-skills/a.txt", "site/a.txt")
        self.assertEqual(self.run_main(self.base, self.commit()), (0, ["ui-skills"]))

    def test_no_refs_and_unknown_refs_select_every_plugin(self):
        self.assertEqual(self.run_main("", ""), (0, ALL))
        self.assertEqual(self.run_main("0" * 40, self.base), (0, ALL))

    def test_no_plugin_at_all_is_an_error(self):
        with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(changes.main([], empty), 1)


if __name__ == "__main__":
    unittest.main()
