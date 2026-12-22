#!/usr/bin/env python3
"""Which filierai-hub release checks a plugin: the one that carries the contract the plugin declares.

Usage: hub_release.py PLUGIN_FOLDER

A hub release fails a plugin that declares another contract, so plugins that move to a new contract at different
times need different releases. Prints the release, or fails when the plugin's filierai.yml declares no contract, more
than one, or one with no release here. The workflow has one conformance step per release: add both together.
"""

import re
import sys
from pathlib import Path

DECLARATION = "filierai.yml"
RELEASES = {"0.4": "v0.3.1", "0.5": "v0.4.0"}
CONTRACT = re.compile(r"""^contract:[ \t]*(["'])([0-9.]+)\1[ \t]*(?:#.*)?$""", re.MULTILINE)


def declared_contract(folder):
    """The contract version in the plugin's declaration; ValueError when it cannot be told."""
    path = Path(folder) / DECLARATION
    try:
        found = [match[1] for match in CONTRACT.findall(path.read_text(encoding="utf-8"))]
    except OSError as error:
        raise ValueError(f"no contract read, {path}: {error.strerror}") from error
    if len(found) != 1:
        raise ValueError(f"{path}: one quoted `contract` expected, {len(found)} found")
    return found[0]


def main(argv):
    if len(argv) != 1:
        print("usage: hub_release.py PLUGIN_FOLDER", file=sys.stderr)
        return 2
    try:
        contract = declared_contract(argv[0])
        if contract not in RELEASES:
            raise ValueError(f"no hub release known for contract {contract} (known: {', '.join(RELEASES)})")
    except ValueError as error:
        print(f"::error::hub_release: {error}", file=sys.stderr)
        return 1
    print(RELEASES[contract])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
