"""The strings a Gradle build gives to names: properties, variables, constants, maps, and the versions of a catalog.

Every value a name is given counts, because the reader does not know which one the build takes. A name with a value
that is not a string it can read keeps a `$`, and what uses it is reported.
"""

from __future__ import annotations

import re

from supply_model import folder_of, folders_up
from supply_code import STRING
from supply_text import Script, arguments, closing, strings

UNKNOWN = "${?}"
PREFIXES = re.compile(r"^(?:(?:rootProject|project|settings|gradle|this|ext|extra|properties)\.)+(?=\w)")
BY_NAME = re.compile(r"""^(?:[\w.]+\.)?(?:findProperty|property|gradleProperty|get|getValue|getProperty)\(\s*["']([\w.-]+)["']\s*\)""")
ENDING = re.compile(r"(?:\.(?:get|getOrNull|toString|trim)\(\)|\.(?:get|toString)|\s*as\s+String|!!)+$")
ASSIGNED = re.compile(r"(?<![\w.$])((?:\w+\.)*\w+)\s*(?::\s*String\??\s*)?\+?=(?!=)[ \t]*")
BY_EXTRA = re.compile(r"\bval\s+(\w+)\s*(?::\s*String\s*)?by\s+extra\s*[({]\s*")
SET = re.compile(r"""\b(?:extra|ext)(?:\.set\s*\(\s*["']([\w.-]+)["']\s*,|\s*\[\s*["']([\w.-]+)["']\s*\]\s*=)\s*""")


def plain_name(expression: str) -> str:
    """The name an expression reads: `rootProject.ext.v`, `versions["v"]` and `findProperty("v")` all lose their wrapping."""
    text = ENDING.sub("", expression.strip())
    named = BY_NAME.match(text)
    if named:
        return named.group(1)
    text = re.sub(r"""\[\s*["']([\w.-]+)["']\s*\]""", r".\1", text)
    return PREFIXES.sub("", ENDING.sub("", text))


READABLE = re.compile(r"""[A-Za-z_][\w.]*(?:\(\s*(?:["'][\w.-]+["'])?\s*\)|\[\s*["'][\w.-]+["']\s*\])?(?:\s*as\s+String\??|!!|\.(?:get|toString)\(\))?""")
LOCAL_WORD = re.compile(r"\b(?:def|val|var|String)\s+$")


class Values:
    def __init__(self) -> None:
        self.by_file: dict[str, dict[str, list[str]]] = {}
        self.local: set[tuple[str, str]] = set()        # (file, name): variables other files do not see

    def _add(self, file: str, name: str, value: str) -> None:
        held = self.by_file.setdefault(file, {}).setdefault(PREFIXES.sub("", name), [])
        if value not in held:
            held.append(value)

    def read_properties(self, file: str, values: dict[str, str]) -> None:
        self.by_file.setdefault(file, {})
        for name, value in values.items():
            self._add(file, name, value)

    def read_script(self, script: Script) -> None:
        self.by_file.setdefault(script.name, {})
        code = script.code
        for pattern in (ASSIGNED, BY_EXTRA, SET):
            for match in pattern.finditer(script.mask if pattern is ASSIGNED else code):
                name = next(g for g in match.groups() if g)
                owner = self._owner(script, match.start())
                if pattern is ASSIGNED and not owner and script.name.endswith((".gradle", ".kts")) and LOCAL_WORD.search(script.mask, 0, match.start()):
                    self.local.add((script.name, name))
                self._assigned(script.name, ".".join([*owner, name]), code[match.end():], pattern is ASSIGNED)

    @staticmethod
    def _owner(script: Script, offset: int) -> list[str]:
        """The objects the name belongs to: `object Versions { object Test { ... } }`."""
        out, block = [], script.top
        while True:
            block = next((c for c in block.children if c.start <= offset < c.end), None)
            if block is None:
                return out
            named = re.search(r"\b(?:object|class|interface)\s+(\w+)", block.header)
            if named and named.group(1) != "Companion":
                out.append(named.group(1))

    def _assigned(self, file: str, name: str, rest: str, whole_line: bool) -> None:
        found = re.match(r"\[|mapOf\(|mutableMapOf\(", rest)
        if found:
            end = closing(rest, found.end() - 1)
            for part in arguments(rest[found.end():end - 1]):
                entry = re.match(r"""["']?([\w.-]+)["']?\s*(?::|\bto\b)\s*(.*)$""", part, re.DOTALL)
                if entry:
                    self._add(file, f"{name}.{entry.group(1)}", self._text(entry.group(2)))
            return
        line = re.split(r"\n|;", rest, maxsplit=1)[0]
        self._add(file, name, self._text(line if whole_line else (STRING.match(rest) or [""])[0]))

    @staticmethod
    def _text(expression: str) -> str:
        """A string, or a name that stands for one; anything else is a value nobody can read here."""
        expression = expression.strip().rstrip(",)}").strip()
        if STRING.match(expression):
            text = next(strings(expression))[1]
            after = expression[STRING.match(expression).end():].strip()
            return text if not after or after.startswith("+") else UNKNOWN
        return f"${{{expression}}}" if READABLE.fullmatch(expression) else UNKNOWN

    def lookup(self, expression: str, file: str) -> list[str]:
        """The values of a name as a file sees it: those written there, or else in the folders above, or else anywhere."""
        name = plain_name(expression)
        if not re.fullmatch(r"[\w.-]+", name):
            return []
        up = folders_up(folder_of(file))
        for group in ([file], [f for f in self.by_file if folder_of(f) in up and f != file], list(self.by_file)):
            hits = [v for f in group for key, values in self.by_file.get(f, {}).items()
                    if (key == name or ("." in name and key.endswith("." + name))) and (f == file or (f, key.split(".")[0]) not in self.local)
                    for v in values]
            if hits:
                return list(dict.fromkeys(hits))
        return []
