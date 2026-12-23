"""Finds the comments and the strings of Groovy, Kotlin and Java code, as each language delimits them.

Where a comment begins decides what is code: a `/*` inside a string, or inside `/a pattern/`, begins none. The rest of
the reader looks for strings with one simple pattern, so every string it would delimit in another way is rewritten
here, at the same offsets, as one with an unknown value.
"""

from __future__ import annotations

import re

from sec_common import NotRun

STRING = re.compile(r'"""(.*?)"""|\'\'\'(.*?)\'\'\'|"((?:\\.|\$\{[^{}\n]*\}|[^"\\\n])*)"|\'((?:\\.|[^\'\\\n])*)\'', re.DOTALL)
NEXT = re.compile(r"[\"'`/(){}\[\]]")
BEFORE_PATTERN = {"return", "in", "case", "assert", "else", "throw", "do", "instanceof", "as", "new"}
ESCAPED_MARK = re.compile(r"\\u+00(?:0[aAdD]|2[27aAfF]|5[bBcCdD]|7[bBdD])")


def readable(name: str, text: str) -> str:
    """The code at the same offsets, with spaces for the comments and only strings that STRING delimits as the language does."""
    return _Reader(name, text).read()


class _Reader:
    def __init__(self, name: str, text: str):
        self.name, self.text, self.out = name, text, list(text)
        self.kotlin = name.lower().endswith((".kt", ".kts"))
        self.groovy = name.lower().endswith((".gradle", ".groovy"))

    def _stop(self, at: int, what: str):
        raise NotRun(f"{self.name}:{self.text.count(chr(10), 0, at) + 1}: {what}: the file cannot be read")

    def read(self) -> str:
        if self.name.lower().endswith(".gradle") and (escape := ESCAPED_MARK.search(self.text)):
            self._stop(escape.start(), "a quote, a bracket or a slash written as a Unicode escape")
        begin = self._comment(0, self._line_end(0)) if self.text.startswith("#!") else 0
        self._code(begin, False)
        return "".join(self.out)

    def _line_end(self, at: int) -> int:
        end = self.text.find("\n", at)
        return len(self.text) if end < 0 else end

    def _blank(self, start: int, end: int, marks: str = "") -> None:
        for i in range(start, end):
            if self.out[i] != "\n" and (not marks or self.out[i] in marks):
                self.out[i] = "_" if marks else " "

    def _comment(self, start: int, end: int) -> int:
        self._blank(start, end)
        return end

    def _code(self, at: int, inside: bool) -> int:
        """Reads code to its end, or, inside a string, to the bracket that closes the expression."""
        opened: list[str] = []
        text, size = self.text, len(self.text)
        while match := NEXT.search(text, at):
            at, ch = match.start(), match.group(0)
            if ch in "([{":
                opened.append(ch)
            elif ch in ")]}":
                if inside and not opened:
                    return at + 1
                if opened:
                    opened.pop()
            elif ch in "\"'":
                at = self._string(at)
                continue
            elif ch == "`":
                end = text.find("`", at + 1)
                if self.kotlin and 0 <= end < self._line_end(at):
                    self._blank(at + 1, end, "\"'(){}[]/")
                    at = end
            elif text.startswith("//", at):
                at = self._comment(at, self._line_end(at))
                continue
            elif text.startswith("/*", at):
                at = self._comment(at, self._comment_end(at))
                continue
            elif self.groovy and (end := self._pattern_end(at, bool(opened) and opened[-1] in "([")):
                at = end
                continue
            at += 1
        if inside:
            self._stop(size - 1, "a string is not closed")
        return size

    def _comment_end(self, at: int) -> int:
        if not self.kotlin:                                 # only Kotlin nests its comments
            end = self.text.find("*/", at + 2)
            return end + 2 if end >= 0 else self._stop(at, "a comment is not closed")
        depth = 0
        for mark in re.compile(r"/\*|\*/").finditer(self.text, at):
            depth += 1 if mark.group(0) == "/*" else -1
            if depth == 0:
                return mark.end()
        return self._stop(at, "a comment is not closed")

    # ------------------------------------------------------------------------ strings

    def _string(self, at: int) -> int:
        quote = self.text[at] * 3 if self.text.startswith(self.text[at] * 3, at) else self.text[at]
        raw = self.kotlin and len(quote) == 3
        dollars = 1
        while self.kotlin and at - dollars >= 0 and self.text[at - dollars] == "$":
            dollars += 1
        dollars = max(dollars - 1, 1)
        opens = "$" * dollars + "{" if quote[0] == '"' and (self.kotlin or self.groovy) else ""
        end, templates = self._to(at + len(quote), quote, opens, not raw, len(quote) == 1)
        while raw and self.text.startswith('"', end):       # the last three quotes close it
            end += 1
        self._rewrite(at, end, templates)
        return end

    def _to(self, at: int, quote: str, opens: str, escapes: bool, one_line: bool, escape: str = "\\") -> tuple[int, list]:
        """The offset after the closing quote, and the `${ }` on the way."""
        start, templates = at, []
        tick = opens[:-1] + "`" if self.kotlin and opens else ""
        marks = re.compile("|".join(re.escape(m) for m in (quote, opens, "\n" if one_line else "", escape if escapes else "",
                                                           tick) if m))
        while mark := marks.search(self.text, at):
            found = mark.group(0)
            if found == quote:
                return mark.end(), templates
            if found == "\n":
                break
            if found == opens:
                at = self._code(mark.end(), True)
                templates.append((mark.start(), at))
            elif found == tick:
                name = re.compile(r"[^`\n]+`").match(self.text, mark.end())
                at = name.end() if name else mark.end()
            else:
                at = mark.end() + 1
        return self._stop(start, "a string is not closed")

    def _pattern_end(self, at: int, in_brackets: bool) -> int:
        """The offset after a Groovy `/ /` or `$/ /$` string, which begins only where a value can; 0 when it is a division."""
        dollar = at > 0 and self.text[at - 1] == "$" and not re.match(r"[\w$]", self.text[at - 2:at - 1])
        start = at - 1 if dollar else at
        before = start - 1
        while before >= 0 and self.out[before] in (" \t\r\n" if in_brackets else " \t\r"):
            before -= 1
        last = self.out[before] if before >= 0 else "\n"
        if re.match(r"[\w$)\]}\"']", last):
            word = re.search(r"[\w$.]*$", "".join(self.out[max(0, before - 40):before + 1])).group(0)
            if word not in BEFORE_PATTERN:
                return 0
        elif "".join(self.out[max(0, before - 1):before + 1]) in ("++", "--"):
            return 0
        if dollar:
            end, _ = self._to(at + 1, "/$", "${", True, False, "$")
        elif "/" not in self.text[at + 1:]:
            return 0
        else:
            end, _ = self._to(at + 1, "/", "${", True, False)
        self._unknown(start, end, self.text[at + 1:end - (2 if dollar else 1)])
        return end

    def _rewrite(self, start: int, end: int, templates: list) -> None:
        """Leaves a string that STRING delimits in the same way; hides what makes it look different in the others."""
        if self._agrees(start, end):
            return
        for begin, stop in templates:
            self._blank(begin, stop)
            self.out[begin:begin + 3] = "${?"
            self.out[stop - 1] = "}"
        if not self._agrees(start, end) or "\n" in self.text[start:end]:
            self._unknown(start, end, None)

    def _agrees(self, start: int, end: int) -> bool:
        match = STRING.match("".join(self.out[start:end]))
        return bool(match) and match.end() == end - start

    def _unknown(self, start: int, end: int, content: str | None) -> None:
        """One string in the place of another: the same content when it is plain, a name without a value otherwise."""
        size, lines = end - start, "\n" in self.text[start:end]
        quote = '"""' if lines else '"'
        room = size - 2 * len(quote)
        if content is not None and len(content) == size - 2 and not re.search(r"[\\\"$\n]", content):
            self.out[start] = self.out[end - 1] = '"'
            return
        if room < 0 or (lines and room < 4):
            self._stop(start, "a short string over two lines")
        self._blank(start, end)
        self.out[start:start + len(quote)] = quote
        self.out[end - len(quote):end] = quote
        inner = "${?" + " " * (room - 4) + "}" if room >= 4 else ("$" + "_" * (room - 1) if room else "")
        for i, ch in enumerate(inner, start + len(quote)):
            if self.out[i] != "\n":
                self.out[i] = ch
