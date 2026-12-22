#!/usr/bin/env python3
"""Which plugins a change must be checked for.

Usage: changes.py [BASE HEAD]    (run at the repository root)

Prints a JSON list of plugin names, the folders under plugins/ that hold a plugin manifest. A change confined to
one plugin's folder selects that plugin; a change to site/ alone selects none, because the Pages workflow checks
the site. Any other path is shared by every plugin and selects them all, and so does whatever cannot be decided:
no BASE or HEAD (a push or a manual run), a diff that fails, an empty diff, a folder of plugins/ with no manifest.
"""

import json
import subprocess
import sys
from pathlib import Path

MANIFEST = ".claude-plugin/plugin.json"
PLUGINS_DIR = "plugins"
# Folders whose checks live in another workflow.
CHECKED_ELSEWHERE = ("site/",)


def known_plugins(root):
    """Names of the plugins in the working tree, sorted."""
    return sorted(p.parents[1].name for p in Path(root).glob(f"{PLUGINS_DIR}/*/{MANIFEST}"))


def select(paths, plugins):
    """The plugins to check for the changed paths; all of them when a path belongs to none."""
    if not paths:
        return list(plugins)
    selected = set()
    for path in paths:
        if path.startswith(CHECKED_ELSEWHERE):
            continue
        parts = path.split("/")
        if len(parts) < 3 or parts[0] != PLUGINS_DIR or parts[1] not in plugins:
            return list(plugins)
        selected.add(parts[1])
    return sorted(selected)


def changed_paths(base, head, root):
    """Paths changed from the merge base to HEAD, both sides of a move; None when git cannot tell."""
    result = subprocess.run(["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}"],
                            cwd=root, capture_output=True, text=True, encoding="utf-8", errors="surrogateescape")
    if result.returncode != 0:
        print(f"changes: every plugin is checked, git diff failed: {result.stderr.strip()}", file=sys.stderr)
        return None
    return [p for p in result.stdout.split("\0") if p]


def main(argv, root="."):
    plugins = known_plugins(root)
    if not plugins:
        print(f"changes: no plugin under {PLUGINS_DIR}/", file=sys.stderr)
        return 1
    base, head = (argv + ["", ""])[:2]
    paths = changed_paths(base, head, root) if base and head else None
    print(json.dumps(select(paths, plugins)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
