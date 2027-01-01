"""Tests of the frontmatter of the plugins' agents: python3 -m unittest discover .github/scripts

The color says what an agent can do, so it follows from its tools; an agent that fixes its model fixes its effort too,
because the session's effort does not reach an agent on another model.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRITES = {"Write", "Edit", "NotebookEdit"}


def frontmatter(text):
    """The one-line fields between the first two --- lines."""
    block = text.split("---\n", 2)[1]
    return dict(re.findall(r"^(\w+): *(.+)$", block, re.MULTILINE))


def color_for(tools):
    """green writes files, yellow runs commands, blue only reads."""
    if tools & WRITES:
        return "green"
    return "yellow" if "Bash" in tools else "blue"


class AgentsTest(unittest.TestCase):
    def setUp(self):
        self.agents = {path: frontmatter(path.read_text(encoding="utf-8"))
                       for path in sorted(ROOT.glob("plugins/*/agents/*.md"))}
        self.assertTrue(self.agents)

    def test_the_color_says_what_the_agent_can_do(self):
        for path, fields in self.agents.items():
            with self.subTest(agent=path.stem):
                self.assertIn("tools", fields, "without tools an agent gets them all")
                tools = {tool.strip() for tool in fields["tools"].split(",")}
                self.assertEqual(fields.get("color"), color_for(tools))

    def test_an_agent_that_fixes_its_model_fixes_its_effort(self):
        for path, fields in self.agents.items():
            with self.subTest(agent=path.stem):
                if fields.get("model", "inherit") != "inherit":
                    self.assertIn("effort", fields)


if __name__ == "__main__":
    unittest.main()
