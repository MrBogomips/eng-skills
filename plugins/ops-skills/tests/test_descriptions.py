"""Front matter of every skill and agent: valid YAML, the name of its file, a description short enough to load."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 600
# Descriptions still to be shortened, with their next change.
LONGER = {"delivery"}


def front_matter(path: Path) -> dict:
    match = re.match(r"\A---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.DOTALL)
    assert match, f"{path}: no front matter"
    return yaml.safe_load(match.group(1))


@unittest.skipIf(yaml is None, "PyYAML is not installed")
class DescriptionTest(unittest.TestCase):
    def test_front_matter(self) -> None:
        files = [(p, p.parent.name) for p in sorted(ROOT.glob("skills/*/SKILL.md"))]
        files += [(p, p.stem) for p in sorted(ROOT.glob("agents/*.md"))]
        self.assertTrue(files)
        for path, name in files:
            with self.subTest(file=str(path.relative_to(ROOT))):
                data = front_matter(path)
                self.assertEqual(data["name"], name)
                self.assertIsInstance(data["description"], str)
                if name not in LONGER:
                    self.assertLessEqual(len(data["description"]), LIMIT)


if __name__ == "__main__":
    unittest.main()
