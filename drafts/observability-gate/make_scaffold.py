#!/usr/bin/env python3
"""Writes an eval scaffold.sh from a gate fixture. usage: python3 make_scaffold.py <fixture> <out/scaffold.sh>"""
import sys
from pathlib import Path

G = Path(__file__).resolve().parent / "fixtures"


def main(fixture: str, target: str) -> None:
    root, lines = G / fixture, ["#!/usr/bin/env bash", "set -euo pipefail", "git init -q -b main"]
    for path in sorted(p for p in root.rglob("*") if p.is_file() and not {"bin", "obj", "target"} & set(p.parts)):
        rel, text = path.relative_to(root).as_posix(), path.read_text(encoding="utf-8").rstrip("\n")
        assert "\nX\n" not in text
        lines += [f"mkdir -p '{Path(rel).parent}'", f"cat > '{rel}' <<'X'\n{text}\nX"]
    lines.append("git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm 'feat: first version'")
    Path(target).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
