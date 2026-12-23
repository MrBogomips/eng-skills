"""Front matter of every skill and agent: the name of its file, a quoted description short enough to load."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 600


def field(path: Path, name: str) -> str:
    text = path.read_text(encoding="utf-8")
    front = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
    assert front, f"{path}: no front matter"
    found = re.findall(rf"^{name}: (.*)$", front.group(1), re.MULTILINE)
    assert len(found) == 1, f"{path}: one `{name}` expected, {len(found)} found"
    return found[0]


class DescriptionTest(unittest.TestCase):
    def test_front_matter(self):
        files = [(p, p.parent.name) for p in sorted(ROOT.glob("skills/*/SKILL.md"))]
        files += [(p, p.stem) for p in sorted(ROOT.glob("agents/*.md"))]
        self.assertTrue(files)
        for path, name in files:
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(field(path, "name"), name)
                raw = field(path, "description")
                # Quoted: a colon followed by a space would otherwise break the YAML. A JSON string is valid YAML.
                self.assertTrue(raw.startswith('"'), "the description is not in double quotes")
                self.assertLessEqual(len(json.loads(raw)), LIMIT)


if __name__ == "__main__":
    unittest.main()
