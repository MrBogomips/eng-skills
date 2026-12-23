"""Reads Gradle build files as text, and the TOML of a version catalog.

A build file is a program: this module finds its blocks, statements and strings, it does not run it. What it cannot
make out is for the caller to report, never to skip in silence.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Iterator

from sec_common import NotRun
from supply_code import STRING, readable
from supply_model import without_secrets

OPEN, CLOSE = "([{", ")]}"


def _blank(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def without_strings(code: str) -> str:
    """The same code, at the same offsets, with the content of its strings blanked: brackets and words left are code."""
    return STRING.sub(lambda m: m.group(0)[0] + _blank(m.group(0)[1:-1]) + m.group(0)[-1], code)


def strings(code: str) -> Iterator[tuple[int, str]]:
    """Every string with its offset. Strings and names joined with `+` are one string, with the names as `${name}`."""
    at = 0
    while match := STRING.search(code, at):
        text, at = _content(match), match.end()
        while plus := re.compile(r"\s*\+\s*").match(code, at):
            more = STRING.match(code, plus.end())
            word = re.compile(r"[A-Za-z_][\w.]*").match(code, plus.end())
            if more:
                text, at = text + _content(more), more.end()
            elif word:
                at = closing(code, word.end()) if code[word.end():word.end() + 1] == "(" else word.end()
                at = (tail.end() if (tail := re.compile(r"(?:\.\w+(?:\(\))?)+").match(code, at)) else at)
                text += "${" + code[word.start():at] + "}"
            else:
                text, at = text + "${?}", plus.end()
        yield match.start(), text


def unescaped(text: str) -> str:
    """The text a string stands for: `\\u002b` is a plus. An escaped `$` is one that names nothing."""
    def character(match: re.Match) -> str:
        code, long, octal, other = match.groups()
        code = code or (long if long and int(long, 16) < 0x110000 else None)
        if long and not code:
            return match.group(0)
        if other is not None:
            return {"\n": "", "$": "\0", "n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "s": " "}.get(other, other)
        return (chr(int(code, 16)) if code else chr(int(octal, 8))).replace("$", "\0")
    return re.sub(r"\\(?:u+([0-9a-fA-F]{4})|U([0-9a-fA-F]{8})|([0-3]?[0-7]{1,2})|(.))", character, text, flags=re.DOTALL)


def _content(match: re.Match) -> str:
    text = unescaped(next(g for g in match.groups() if g is not None))
    return text.replace("$", "\0") if match.group(0).startswith("'") else text


def closing(code: str, at: int) -> int:
    """The offset after the bracket that closes the one at this offset, or the end of the code."""
    mask, depth = without_strings(code), 0
    for i in range(at, len(mask)):
        depth += (mask[i] in OPEN) - (mask[i] in CLOSE)
        if depth == 0:
            return i + 1
    return len(code)


SECRET_NAME = "(?:Password|Passwd|Passphrase|Pwd|Secret|Token|Api_?Key|Access_?Key|Private_?Key|User(?:_?[Nn]ame)?)"
SECRETS = re.compile(rf"\b(?:\w*[cC]redentials|\w*{SECRET_NAME}|(?i:(?:\w*_)?{SECRET_NAME}))\b")


SECRET_ITSELF = re.compile(rf"(?:set)?{SECRET_NAME}", re.IGNORECASE)
GIVEN = re.compile(r"""["']?\s*\]?\s*(?:[:=,]|to\b)\s*""")


def _hidden(code: str, everywhere: bool) -> str:
    """The code without the strings that go with a password, a user or a token, up to the end of their statement.

    Not everywhere: those given to one. `libToken('a')` and `libToken('b')` stay two declarations.
    """
    mask, out, at = without_strings(code), "", 0
    while found := SECRETS.search(code, at):
        given = GIVEN.match(code, found.end())
        if not (everywhere or given or SECRET_ITSELF.fullmatch(found.group(0))):
            out, at = out + code[at:found.end()], found.end()
            continue
        end, depth = given.end() if given else found.end(), 0
        while end < len(mask) and depth >= 0:
            depth += (mask[end] in OPEN) - (mask[end] in CLOSE)
            carries_on = mask[:end].rstrip().endswith(("+", "=", ",", ":")) or mask[end:].lstrip().startswith((".", "+", "?", "{"))
            if depth == 0 and (mask[end] in "\n;" and not carries_on or mask[end] == "," and not everywhere):
                break
            end += 1
        value = given.end() if given else found.end()
        out += code[at:value] + STRING.sub("'***'", code[value:end])
        at = end
    return out + code[at:]


def short(code: str, secrets: bool = False) -> str:
    """A piece of a build file on one line, whole when it is short: an exception is given to this text and no other."""
    text = without_secrets(" ".join(_hidden(code, secrets).split()))
    return text if len(text) <= 160 else f"{text[:140]}... #{hashlib.sha256(text.encode('utf-8', 'replace')).hexdigest()[:8]}"


def arguments(code: str) -> list[str]:
    """The parts of a list of arguments, split at its own commas."""
    mask, out, depth, begin = without_strings(code), [], 0, 0
    for i, ch in enumerate(mask + ","):
        depth += (ch in OPEN) - (ch in CLOSE)
        if ch == "," and (depth <= 0 or i == len(mask)):
            out.append(code[begin:i].strip())
            begin = i + 1
    return [part for part in out if part]


@dataclass
class Block:
    """A block of a build file: `header { body }`. The file itself is the block with no header."""
    source: "Script"
    header: str
    start: int                      # offset of the body
    end: int
    line: int
    parent: "Block | None" = None
    children: list = field(default_factory=list)

    @property
    def name(self) -> str:
        """The word the block answers to: `maven`, `dependencies`, `commonMain.dependencies`."""
        words = re.findall(r"[A-Za-z_][\w.]*", without_strings(re.sub(r"^\s*(?:val|var|def)\s+\w+\s*(?::[^=]*)?(?:=|\bby\b)\s*", "", self.header)))
        return words[0] if words else ""

    def path(self) -> list[str]:
        return ([] if self.parent is None else self.parent.path() + [self.name])

    def iter(self) -> Iterator["Block"]:
        yield self
        for child in self.children:
            yield from child.iter()

    def statements(self) -> list["Statement"]:
        """The statements of the body: a line, or more when a bracket, a comma or a dot carries on."""
        mask, code, out, depth, begin = self.source.mask, self.source.code, [], 0, self.start
        for i in range(self.start, self.end + 1):
            ch = mask[i] if i < self.end else "\n"
            if ch in OPEN:
                depth += 1
            elif ch in CLOSE:
                depth -= 1
            elif ch in "\n;" and depth <= 0 or i == self.end:
                before, after = mask[begin:i].rstrip(), mask[i + 1:self.end].lstrip()
                if i < self.end and ch == "\n" and (before.endswith((",", "=", "+")) or after.startswith((".", "+", "?:"))):
                    continue
                text = code[begin:i]
                if text.strip():
                    start = begin + len(text) - len(text.lstrip())
                    out.append(Statement(self, start, text.strip()))
                begin = i + 1
        return out


@dataclass
class Statement:
    block: Block
    start: int
    text: str

    @property
    def line(self) -> int:
        return self.block.source.line_at(self.start)

    @property
    def head(self) -> str:
        """The statement without the block that configures it."""
        inner = self.inner()
        return self.text if inner is None else self.block.source.code[self.start:inner.start - 1].strip()

    def inners(self) -> list[Block]:
        """The blocks of the statement: more than one for `if { } else { }`."""
        return [c for c in self.block.children if self.start <= c.start <= self.start + len(self.text)]

    def inner(self) -> Block | None:
        return next(iter(self.inners()), None)

    @property
    def word(self) -> str:
        match = re.match(r"[A-Za-z_][\w.]*", self.text)
        return match.group(0) if match else ""


class Script:
    def __init__(self, name: str, text: str):
        self.name, self.code = name, readable(name, text)
        self.mask = without_strings(self.code)
        self.top = Block(self, "", 0, len(self.code), 1)
        self._nest()

    def line_at(self, offset: int) -> int:
        return self.code.count("\n", 0, offset) + 1

    def where(self, offset: int) -> str:
        return f"{self.name}:{self.line_at(offset)}"

    def _nest(self) -> None:
        current = self.top
        for match in re.finditer(r"[{}]", self.mask):
            at = match.start()
            if match.group(0) == "{":
                block = Block(self, self._header(current, at), at + 1, len(self.code), self.line_at(at), current)
                current.children.append(block)
                current = block
            elif current.parent is None:
                raise NotRun(f"{self.where(at)}: a closing brace without its opening one: the file cannot be read")
            else:
                current.end, current = at, current.parent
        if current.parent is not None:
            raise NotRun(f"{self.name}:{current.line}: a block is not closed: the file cannot be read")

    def _header(self, parent: Block, at: int) -> str:
        begin, depth = at - 1, 0
        while begin >= parent.start:
            ch = self.mask[begin]
            if depth == 0 and (ch in "}{" or (ch in "\n;" and self.mask[begin + 1:at].strip())):
                break
            depth += (ch in CLOSE) - (ch in OPEN)
            if depth < 0:
                if ch != "(" or self.mask[begin + 1:at].strip():
                    break
                depth = 0                           # `dependencies({ ... })`
            begin -= 1
        return self.code[begin + 1:at].strip()


# ---------------------------------------------------------------------------- version catalog

class Toml:
    """The part of TOML a version catalog uses: tables, strings, arrays and inline tables."""

    def __init__(self, name: str, text: str):
        self.name, self.text, self.at = name, text.replace("\r\n", "\n"), 0
        self.tables: dict[str, dict] = {}
        self.lines: dict[tuple[str, str], int] = {}
        table = ""
        while self._space(newlines=True):
            if self.text[self.at] == "[":
                match = re.compile(r"\[\s*([\w-]+)\s*\][ \t]*(?:#[^\n]*)?(?=\n|$)").match(self.text, self.at)
                table = match.group(1) if match else self._stop()
                self.at = match.end()
                self.tables.setdefault(table, {})
                continue
            line = self._line()
            keys = self._pair(self.tables.setdefault(table, {}))
            self.lines.setdefault((table, keys[0]), line)
            if self._space() and self.text[self.at] != "\n":
                self._stop()

    def _line(self) -> int:
        return self.text.count("\n", 0, self.at) + 1

    def _stop(self):
        raise NotRun(f"{self.name}:{self._line()}: line not understood: {self.text[self.at:].splitlines()[0].strip()[:80]}")

    def _space(self, newlines: bool = False) -> bool:
        pattern = r"(?:[ \t\n]|#[^\n]*)*" if newlines else r"[ \t]*(?:#[^\n]*)?"
        self.at = re.compile(pattern).match(self.text, self.at).end()
        return self.at < len(self.text)

    def _take(self, pattern: str) -> str | None:
        match = re.compile(pattern).match(self.text, self.at)
        if match:
            self.at = match.end()
        return match.group(0) if match else None

    def _pair(self, into: dict) -> list[str]:
        """`a.b = value`, stored as nested tables."""
        text = self._take(r"""(?:[\w-]+|"[^"\n]*"|'[^'\n]*')(?:[ \t]*\.[ \t]*(?:[\w-]+|"[^"\n]*"|'[^'\n]*'))*[ \t]*=[ \t]*""") or self._stop()
        keys = [a or b or c for a, b, c in re.findall(r"""([\w-]+)|"([^"]*)"|'([^']*)'""", text.rsplit("=", 1)[0])]
        value = self._value()
        for key in keys[:-1]:
            into = into.setdefault(key, {})
            if not isinstance(into, dict):
                self._stop()
        into[keys[-1]] = value
        return keys

    def _value(self):
        text = self._take(r"""\"\"\".*?\"\"\"|"(?:\\.|[^"\\\n])*"|'[^'\n]*'""")
        if text is not None:
            plain = text.strip("\"'")
            return plain if text[0] == "'" else unescaped(plain).replace("\0", "$")
        if self._take(r"\["):
            out = []
            while self._space(newlines=True) and not self._take(r"\]"):
                out.append(self._value())
                self._space(newlines=True)
                if not self._take(",") and self.text[self.at:self.at + 1] != "]":
                    self._stop()
            return out
        if self._take(r"\{"):
            table: dict = {}
            while self._space(newlines=True) and not self._take(r"\}"):
                self._pair(table)
                self._space(newlines=True)
                if not self._take(",") and self.text[self.at:self.at + 1] != "}":
                    self._stop()
            return table
        word = self._take(r"[\w.+-]+")
        return {"true": True, "false": False}.get(word, word) if word else self._stop()
