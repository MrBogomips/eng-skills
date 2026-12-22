"""Reading C# and Java source text without compiling it: masking, brackets, constants, annotated declarations.

The readers built on it never guess: a value that is not a literal, a constant or a concatenation of the two is
returned as None, and the caller reports it as not resolved. Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass, field

FILL = "\x01"           # stands for the content of a string in masked text
PAIRS = {"(": ")", "[": "]", "{": "}"}
CLOSERS = {v: k for k, v in PAIRS.items()}
IDENTIFIER = r"[A-Za-z_]\w*"


def _string_end(text: str, i: int, csharp: bool) -> tuple[int, int, int] | None:
    """(start of content, end of content, width of the quotes) of the string literal that starts at i, or None.

    The end is negative when the literal is never closed: the reading lost its place.
    """
    prefix = re.compile(r'(\$+@?|@\$?)?("{3,}|")' if csharp else r'()("""|")').match(text, i)
    if not prefix:
        return None
    marks, width, j = prefix.group(1) or "", len(prefix.group(2)), prefix.end()
    begin, verbatim, n = j, "@" in marks, len(text)
    if width >= 3 and csharp:
        return begin, text.find(prefix.group(2), begin), width
    while j < n:
        ch = text[j]
        if ch == '"':
            if width == 3 and text[j:j + 3] != '"""':
                j += 1
            elif verbatim and text[j:j + 2] == '""':
                j += 2
            else:
                return begin, j, width
        elif ch == "\\" and not verbatim:
            j += 2
        elif ch == "{" and "$" in marks:
            j = j + 2 if text[j:j + 2] == "{{" else _hole_end(text, j)
        elif ch == "\n" and width == 1 and not verbatim:
            return begin, -j, width
        else:
            j += 1
    return begin, -n, width


def _hole_end(text: str, i: int) -> int:
    """Index after the brace that closes the interpolation hole opened at i; strings inside it are skipped."""
    depth = 0
    while i < len(text):
        ch = text[i]
        if ch in "{}":
            depth += 1 if ch == "{" else -1
            if depth == 0:
                return i + 1
        elif ch in '"$@':
            span = _string_end(text, i, True)
            if span and span[1] >= 0:
                i = span[1] + span[2]
                continue
        elif ch == "'":
            char = CHARACTER.match(text, i)
            if char:
                i = char.end()
                continue
        i += 1
    return i


CHARACTER = re.compile(r"'(\\.[^'\n]{0,8}|[^'\\\n])'")


def mask(text: str, csharp: bool, lost: list | None = None) -> str:
    """The same text, offsets kept: comments become spaces, the content of strings and characters becomes FILL.

    The places where a comment, a string or a character is never closed go to `lost`: what follows is not reliable.
    """
    out, i, n, lost = [], 0, len(text), lost if lost is not None else []

    def blank(a: int, b: int, char: str) -> None:
        out.append("".join("\n" if c == "\n" else char for c in text[a:b]))

    def line_end(a: int) -> int:
        end = text.find("\n", a)
        return n if end < 0 else end

    while i < n:
        two = text[i:i + 2]
        if two == "//" or (csharp and text[i] == "#" and not text[text.rfind("\n", 0, i) + 1:i].strip()):
            end = line_end(i)
            blank(i, end, " ")
            i = end
        elif two == "/*":
            end = text.find("*/", i + 2)
            if end < 0:
                lost.append(i)
            end = n if end < 0 else end + 2
            blank(i, end, " ")
            i = end
        elif text[i] == "'":
            char = CHARACTER.match(text, i)
            if not char:
                lost.append(i)
            end = char.end() if char else i + 1
            out.append(text[i] if not char else "'" + FILL * (end - i - 2) + "'")
            i = end
        elif text[i] == '"' or (csharp and text[i] in "$@"):
            span = _string_end(text, i, csharp)
            if not span:
                out.append(text[i])
                i += 1
                continue
            begin, end, width = span
            closed = end >= 0
            if not closed:
                lost.append(i)
                end = n if width >= 3 else -end
            out.append(text[i:begin])
            blank(begin, end, FILL)
            i = end
            if closed:
                out.append(text[i:i + width])
                i += width
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


@dataclass
class Source:
    rel: str
    text: str
    code: str               # masked text, same offsets
    _starts: list = field(default_factory=list)
    lost: int | None = None     # where the reading lost its place, None when it did not

    @classmethod
    def of(cls, rel: str, text: str) -> "Source":
        starts = [0] + [m.end() for m in re.finditer("\n", text)]
        lost: list = []
        code = mask(text, rel.endswith(".cs"), lost)
        if not lost and sum((c in PAIRS) - (c in CLOSERS) for c in code):
            lost.append(len(text) - 1)
        return cls(rel, text, code, starts, lost[0] if lost else None)

    def at(self, index: int) -> str:
        return f"{self.rel}:{bisect_right(self._starts, index)}"


def close_of(code: str, start: int) -> int:
    """Index of the bracket that closes the one at start; the end of the text when it is never closed."""
    depth = 0
    for i in range(start, len(code)):
        if code[i] in PAIRS:
            depth += 1
        elif code[i] in CLOSERS:
            depth -= 1
            if depth == 0:
                return i
    return len(code)


def open_of(code: str, end: int) -> int:
    """Index of the bracket that opens the one closed at end; -1 when it is never opened."""
    depth = 0
    for i in range(end, -1, -1):
        if code[i] in CLOSERS:
            depth += 1
        elif code[i] in PAIRS:
            depth -= 1
            if depth == 0:
                return i
    return -1


def block_end(code: str, index: int) -> int:
    """Index of the brace that closes the block index is in; the end of the text at top level."""
    depth = 0
    for i in range(index, len(code)):
        if code[i] in PAIRS:
            depth += 1
        elif code[i] in CLOSERS:
            depth -= 1
            if depth < 0 and code[i] == "}":
                return i
            depth = max(depth, 0)
    return len(code)


def split_top(code: str, start: int, end: int, separator: str = ",") -> list[tuple[int, int]]:
    """Spans between top-level separators, blanks trimmed, empty ones dropped."""
    spans, depth, begin = [], 0, start
    for i in range(start, end):
        if code[i] in PAIRS:
            depth += 1
        elif code[i] in CLOSERS:
            depth -= 1
        elif code[i] == separator and depth == 0:
            spans.append((begin, i))
            begin = i + 1
    spans.append((begin, end))
    return [t for t in (trim(code, a, b) for a, b in spans) if t[0] < t[1]]


def trim(code: str, start: int, end: int) -> tuple[int, int]:
    while start < end and code[start].isspace():
        start += 1
    while end > start and code[end - 1].isspace():
        end -= 1
    return start, end


def flatten(code: str, start: int, end: int) -> str:
    """The body between start and end, offsets kept, with everything inside nested braces blanked."""
    out, depth = [], 0
    for ch in code[start:end]:
        if ch == "}":
            depth -= 1
        out.append(ch if depth <= 0 or ch == "\n" else " ")
        if ch == "{":
            depth += 1
    return "".join(out)


# ---------------------------------------------------------------------------- types and constants

@dataclass
class TypeDecl:
    source: Source
    kind: str
    name: str
    start: int              # of the keyword
    header: str             # masked text between the name and the body: bases, interfaces
    body: tuple[int, int]
    scope: str = ""         # namespace or package, and the types around it

    @property
    def abstract(self) -> bool:
        before = self.source.code[max(0, self.start - 80):self.start]
        return bool(re.search(r"\babstract\b[\s\w]*$", before))

    @property
    def bases(self) -> list[str]:
        """Names after `:`, `extends` or `implements`, without namespaces and type arguments."""
        text = re.sub(r"\bwhere\b.*", "", self.header, flags=re.DOTALL)
        while re.search(r"<[^<>]*>", text):
            text = re.sub(r"<[^<>]*>", "", text)
        text = re.sub(r"\([^()]*\)", "", text)
        if self.source.rel.endswith(".cs"):
            text = text.partition(":")[2]
        else:
            text = " ".join(re.findall(r"(?:extends|implements)\s+([\w.,\s]+?)(?=extends|implements|permits|$)", text))
            text = re.sub(r"\s+", " ", text)
        return [b.strip().rpartition(".")[2] for b in text.split(",") if b.strip()]


TYPE = re.compile(rf"(?<![\w.@])(@interface|class|interface|struct|enum|record(?:\s+(?:class|struct))?)\s+({IDENTIFIER})")


def types(source: Source) -> list[TypeDecl]:
    out = []
    for match in TYPE.finditer(source.code):
        i, depth = match.end(), 0
        while i < len(source.code):         # the header may hold a primary constructor
            ch = source.code[i]
            if ch in "([":
                depth += 1
            elif ch in ")]":
                depth -= 1
            elif depth == 0 and ch in "{;":
                break
            i += 1
        if i < len(source.code) and source.code[i] == "{":
            body = (i + 1, close_of(source.code, i))
        elif i < len(source.code):
            body = (i, i)
        else:
            continue
        out.append(TypeDecl(source, match.group(1).split()[0], match.group(2), match.start(),
                            source.code[match.end():i], body))
    spaces = _namespaces(source)
    for decl in out:
        around = [n for n, a, b in spaces if a <= decl.start < b]
        around += [d.name for d in out if d.body[0] <= decl.start < d.body[1]]
        decl.scope = ".".join(around)
    return out


def _namespaces(source: Source) -> list[tuple[str, int, int]]:
    out = []
    for match in re.finditer(r"\b(?:namespace|package)\s+([\w.]+)\s*([;{])", source.code):
        end = close_of(source.code, match.end() - 1) if match.group(2) == "{" else len(source.code)
        out.append((match.group(1), match.end(), end))
    return out


class TypeIndex:
    """Types by name, told apart by namespace: two classes with one name never lend each other a declaration."""

    def __init__(self, decls: list[TypeDecl]):
        self._groups: dict[str, dict[str, list]] = {}
        for decl in decls:
            self._groups.setdefault(decl.name, {}).setdefault(decl.scope, []).append(decl)

    def known(self, name: str) -> bool:
        return name in self._groups

    def resolve(self, name: str, source: Source, scope: str) -> list[TypeDecl] | None:
        """The declarations (parts of one type) a name means where it is written; [] unknown, None ambiguous."""
        groups = self._groups.get(name, {})
        if len(groups) <= 1:
            return next(iter(groups.values()), [])
        while True:
            if scope in groups:
                return groups[scope]
            if not scope:
                break
            scope = scope.rpartition(".")[0]
        imported = set(re.findall(r"\b(?:using|import)\s+([\w.]+?)(?:\.\*)?\s*;", source.code))
        named = [g for s, g in groups.items() if s in imported or f"{s}.{name}" in imported]
        return named[0] if len(named) == 1 else None


def enclosing(decls: list[TypeDecl], source: Source, index: int) -> TypeDecl | None:
    inside = [d for d in decls if d.source is source and d.body[0] <= index < d.body[1]]
    return max(inside, key=lambda d: d.body[0]) if inside else None


CONSTANT = {
    True: re.compile(rf"\b(?:const|static\s+readonly|readonly\s+static)\s+(?:string|String)\s+({IDENTIFIER})\s*="),
    False: re.compile(rf"(?:\bstatic\s+final|\bfinal\s+static|(?<=[;{{}}])\s*(?:public\s+)?)\s*String\s+({IDENTIFIER})\s*="),
}


class Constants:
    """String constants of the project, resolved by class and name, and expressions built on them."""

    def __init__(self, sources: list[Source], decls: list[TypeDecl]):
        self._raw: dict[tuple[str, str], list] = {}
        self._decls = decls
        for source in sources:
            for match in CONSTANT[source.rel.endswith(".cs")].finditer(source.code):
                owner = enclosing(decls, source, match.start(1))
                end = source.code.find(";", match.end())
                self._raw.setdefault((owner.name if owner else "", match.group(1)), []).append(
                    (source, match.end(), len(source.code) if end < 0 else end))

    def _constant(self, owner: str | None, name: str, seen: frozenset) -> str | None:
        entries = [(key, e) for key, group in self._raw.items() for e in group
                   if key[1] == name and (owner is None or key[0] == owner)]
        values = {None if (key, e[1]) in seen else self.evaluate(e[0], e[1], e[2], key[0], seen | {(key, e[1])})
                  for key, e in entries}
        return values.pop() if len(values) == 1 else None

    def evaluate(self, source: Source, start: int, end: int, owner: str = "", seen: frozenset = frozenset()) -> str | None:
        """The value of a string expression, or None when it is not made of literals and constants alone."""
        parts = [self._term(source, a, b, owner, seen) for a, b in split_top(source.code, start, end, "+")]
        return "".join(parts) if parts and None not in parts else None

    def array(self, source: Source, name: str) -> list | None:
        """Values of an array of strings written in the same file; None when it is not found once, or not resolved."""
        found = list(re.finditer(rf"\b(?:String|string)\s*\[\s*\]\s*{name}\s*=\s*(?:new\s+(?:String|string)?\s*\[\s*\]\s*)?([{{\[])", source.code))
        if len(found) != 1:
            return None
        begin = found[0].start(1)
        values = [self.evaluate(source, a, b) for a, b in split_top(source.code, begin + 1, close_of(source.code, begin))]
        return None if None in values else values

    def _term(self, source: Source, start: int, end: int, owner: str, seen: frozenset) -> str | None:
        code, text = source.code[start:end], source.text[start:end]
        literal = re.fullmatch(rf'(@?)"([{FILL}\n]*)"|(""")([{FILL}\n]*)"""', code)
        if literal:
            if literal.group(3):
                return text[3:-3].strip()
            body = text[len(literal.group(1)) + 1:-1]
            return body.replace('""', '"') if literal.group(1) else re.sub(r"\\(.)", r"\1", body)
        name_of = re.fullmatch(rf"nameof\s*\(\s*(?:[\w.]+\.)?({IDENTIFIER})\s*\)", code)
        if name_of:
            return name_of.group(1)
        chain = re.fullmatch(rf"(?:{IDENTIFIER}\s*\.\s*)*{IDENTIFIER}", code)
        if not chain:
            return None
        names = re.findall(IDENTIFIER, code)
        if len(names) > 1:
            return self._constant(names[-2], names[-1], seen)
        own = self._constant(owner, names[0], seen) if owner else None
        return own if own is not None else self._constant(None, names[0], seen)


# ---------------------------------------------------------------------------- attributes and annotations

@dataclass
class Mark:
    """A C# attribute or a Java annotation: its short name and its arguments."""
    source: Source
    name: str
    start: int
    args: tuple[int, int] | None

    def spans(self) -> list[tuple[str | None, int, int]]:
        """(argument name or None, start, end) of each argument."""
        out = []
        for a, b in split_top(self.source.code, *self.args) if self.args else []:
            named = re.compile(rf"({IDENTIFIER})\s*(?:=(?!=)|:(?!:))\s*").match(self.source.code, a, b)
            out.append((named.group(1), named.end(), b) if named else (None, a, b))
        return out

    def raw(self) -> str:
        return self.source.text[self.args[0]:self.args[1]] if self.args else ""


MODIFIERS = {"public", "private", "protected", "internal", "static", "abstract", "sealed", "partial", "final", "file",
             "async", "virtual", "override", "new", "unsafe", "readonly", "default", "synchronized", "strictfp", "extern"}


def marks_before(source: Source, index: int) -> list[Mark]:
    """Attributes or annotations written just before the declaration whose first word, after modifiers, is at index."""
    code, out, i = source.code, [], index
    csharp = source.rel.endswith(".cs")
    while True:
        while i > 0 and code[i - 1].isspace():
            i -= 1
        if i == 0:
            break
        if csharp and code[i - 1] == "]":
            begin = open_of(code, i - 1)
            before = code[:begin].rstrip()[-1:] if begin > 0 else ""
            if begin < 0 or before not in ("", "{", "}", ";", "]"):
                break
            out = attributes_in(source, begin, i - 1) + out
            i = begin
            continue
        args, j = None, i
        if not csharp and code[i - 1] == ")":
            begin = open_of(code, i - 1)
            if begin < 0:
                break
            args, j = (begin + 1, i - 1), begin
            while j > 0 and code[j - 1].isspace():
                j -= 1
        if not csharp and args is None and code[i - 1] == ">":      # type parameters of a generic method
            depth, j = 0, i - 1
            while j >= 0:
                depth += (code[j] == ">") - (code[j] == "<")
                if depth == 0:
                    break
                j -= 1
            if j < 0 or re.search(r"[\w]\s*$", code[max(0, j - 40):j]) and not re.search(
                    rf"\b(?:{'|'.join(MODIFIERS)})\s*$", code[max(0, j - 40):j]):
                break
            i = j
            continue
        word = re.search(rf"(@\s*)?((?:{IDENTIFIER}\.)*{IDENTIFIER})$", code[max(0, j - 200):j])
        if not word:
            break
        begin = j - len(word.group(0))
        if word.group(1) and not csharp:
            out.insert(0, Mark(source, word.group(2).rpartition(".")[2], begin, args))
        elif args or word.group(0) not in MODIFIERS:
            break
        i = begin
    return out


def attributes_in(source: Source, begin: int, end: int) -> list[Mark]:
    """The C# attributes written in the square brackets at begin and end."""
    out = []
    for a, b in split_top(source.code, begin + 1, end):
        match = re.compile(rf"(?:\w+\s*:\s*)?((?:{IDENTIFIER}(?:\.|::))*{IDENTIFIER})(?:\s*<[^()]*>)?\s*(\()?").match(source.code, a, b)
        if match:
            name = re.split(r"\.|::", match.group(1))[-1]
            name = name[:-9] if name.endswith("Attribute") and len(name) > 9 else name
            args = (match.end(), close_of(source.code, match.end() - 1)) if match.group(2) else None
            out.append(Mark(source, name, a, args))
    return out


@dataclass
class Method:
    source: Source
    name: str
    start: int              # of the name
    marks: list
    body: tuple[int, int]
    owner: TypeDecl
    public: bool
    signature: str          # name and parameter types: tells overloads apart
    override: bool = False

    def replaces(self, other: "Method") -> bool:
        """Whether this method takes the place of one of a base type; type parameters there may have become real types."""
        if self.signature == other.signature:
            return True
        generic = "<" in other.owner.header.split(":")[0].split("extends")[0]
        return generic and self.override and self.name == other.name and self.signature.count(",") == other.signature.count(",") \
            and self.signature.endswith("()") == other.signature.endswith("()")


def methods(decl: TypeDecl) -> list[Method]:
    """Methods written directly in a type, with their marks. A constructor is not one: it has no return type."""
    source, (start, end) = decl.source, decl.body
    flat, out = flatten(source.code, start, end), []
    for match in re.finditer(rf"({IDENTIFIER})\s*(?:<[^<>()]*>\s*)?\(", flat):
        first = _declaration_start(flat, match.start())
        if first is None or match.group(1) in ("if", "for", "while", "switch", "catch", "using", "lock", "return"):
            continue
        kind = re.sub(r"\s+", "", flat[first:match.start()])
        before = flat[max(0, first - 400):first]
        lead = re.sub(r"\[[^\]]*\]", " ", before[max(before.rfind(c) for c in ";{}()=") + 1:])
        words = re.findall(r"\w+", lead)
        if kind in MODIFIERS or kind in ("return", "await", "throw", "else", "class", "record", "interface", "enum", "struct",
                                         "yield", "in", "is", "as", "not", "case", "extends", "implements") or kind.startswith("."):
            continue
        close = close_of(flat, match.end() - 1)
        tail = re.compile(r"[^;{]*").match(flat, close + 1).end() if close < len(flat) else len(flat)
        if tail < len(flat) and flat[tail] == "{":
            body = (start + tail + 1, close_of(source.code, start + tail))
        else:
            stop = source.code.find(";", start + close)
            body = (start + close, end if stop < 0 else stop)
        modifiers = {w for w in words if w in MODIFIERS}
        public = "public" in modifiers or (decl.kind == "interface" and "private" not in modifiers)
        marks = marks_before(source, start + first)
        out.append(Method(source, match.group(1), start + match.start(), marks, body, decl, public,
                          _signature(match.group(1), flat[match.end():close]),
                          "override" in words or any(m.name == "Override" for m in marks)))
    return out


def _signature(name: str, parameters: str) -> str:
    while re.search(r"<[^<>]*>|\([^()]*\)|\[[^\[\]]+\]", parameters):       # type arguments, and arguments of attributes
        parameters = re.sub(r"<[^<>]*>|\([^()]*\)|\[[^\[\]]+\]", " ", parameters)
    out = []
    for part in parameters.split(","):
        words = re.findall(r"[\w.\[\]?]+", re.sub(r"@\s*[\w.]+", " ", part.partition("=")[0]))
        words = [w for w in words if w not in ("final", "this", "in", "ref", "out", "params")]
        out.append(words[0].rpartition(".")[2] if words else "")
    return f"{name}({','.join(out)})"


def _declaration_start(flat: str, name_at: int) -> int | None:
    """Start of the return type before a method name; None when the name is not preceded by a type."""
    i = name_at
    while i > 0 and flat[i - 1].isspace():
        i -= 1
    end = i
    while i > 0:
        ch = flat[i - 1]
        if ch in ">)]":
            pair, depth, j = {">": "<", ")": "(", "]": "["}[ch], 0, i - 1
            while j >= 0:
                depth += (flat[j] == ch) - (flat[j] == pair)
                if depth == 0:
                    break
                j -= 1
            i = max(j, 0)
        elif ch.isalnum() or ch in "_.?":
            i -= 1
        else:
            break
    return i if i < end else None
