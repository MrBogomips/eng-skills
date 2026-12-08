#!/usr/bin/env python3
"""Writes an eval scaffold.sh from a gate fixture: `tickets` (one commit) or `tickets-contract` (main + branch).

usage: python3 make_scaffold.py <fixture> <out/scaffold.sh>
"""
import sys
from pathlib import Path

G = Path(__file__).resolve().parent / "fixtures"
COMMIT = "git add -A && git -c user.name=dev -c user.email=dev@example.com commit -qm {msg!r}"


def files(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not {"bin", "obj"} & set(p.parts):
            yield p.relative_to(root).as_posix(), p.read_text(encoding="utf-8")


def emit(root: Path) -> list[str]:
    out = []
    for rel, text in files(root):
        parent = str(Path(rel).parent)
        out.append(f"mkdir -p '{parent}'")
        assert "\nX\n" not in text
        out.append(f"cat > '{rel}' <<'X'\n{text.rstrip(chr(10))}\nX")
    return out


def main(fixture: str, target: str) -> None:
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "git init -q -b main"]
    if fixture == "tickets-contract":
        lines += emit(G / fixture / "main")
        lines.append(COMMIT.format(msg="feat: tickets API with its OpenAPI contract"))
        lines.append("git checkout -qb feature/reschedule")
        lines += emit(G / fixture / "feature")
        lines.append(COMMIT.format(msg="feat: reschedule events, attendee list, slimmer event payload"))
    else:
        lines += emit(G / fixture)
        lines.append(COMMIT.format(msg="feat: tickets API"))
    Path(target).write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
