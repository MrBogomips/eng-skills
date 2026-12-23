"""What the readers of the supply-chain skill share: the project's files, dependencies, sources, versions.

One reader per ecosystem (supply_nuget, supply_maven, supply_gradle) fills these types; supply_chain.py writes the
reports. Standard library only, Python 3.9 or later.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import xml.parsers.expat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

import sec_common as common
from sec_common import Finding, NotRun

OWN_FOLDER, OWN_SUFFIXES = ".sec-skills/", (".py", ".pyc", ".md", ".seen")
MACHINE = "(machine-level sources)"
PINNED_FORMS = ("exact", "plain", "managed")
FORM_REASONS = {"none": "no version", "property": "version from a property this check cannot resolve ({0})",
                "floating": "floating version {0}", "range": "version range {0}"}


# ---------------------------------------------------------------------------- XML with line numbers

@dataclass
class Node:
    tag: str
    attrs: dict
    line: int
    text: str = ""
    children: list = field(default_factory=list)

    def iter(self) -> Iterator["Node"]:
        yield self
        for child in self.children:
            yield from child.iter()

    def attr(self, name: str) -> str | None:
        return next((value for key, value in self.attrs.items() if key.lower() == name.lower()), None)

    def child(self, tag: str) -> "Node | None":
        return next((c for c in self.children if c.tag == tag), None)

    def value(self, tag: str) -> str | None:
        """The text of a child element, None when it is missing or empty."""
        found = self.child(tag)
        return (found.text.strip() or None) if found else None

    def below(self, *tags: str) -> list["Node"]:
        """The elements at the end of a path of tags."""
        nodes = [self]
        for tag in tags:
            nodes = [c for n in nodes for c in n.children if c.tag == tag]
        return nodes


def parse_xml(data: bytes, label: str) -> Node:
    stack: list[Node] = []
    top: list[Node] = []
    parser = xml.parsers.expat.ParserCreate()

    def start(tag, attrs):
        node = Node(tag.split(":")[-1], dict(attrs), parser.CurrentLineNumber)
        (stack[-1].children if stack else top).append(node)
        stack.append(node)

    def chars(text):
        if stack:
            stack[-1].text += text

    parser.StartElementHandler, parser.CharacterDataHandler = start, chars
    parser.EndElementHandler = lambda _tag: stack.pop()
    try:
        parser.Parse(data, True)
    except (xml.parsers.expat.ExpatError, ValueError, LookupError) as exc:
        raise NotRun(f"{label}: not well-formed XML ({exc})") from exc
    return top[0]


# ---------------------------------------------------------------------------- the project's files

class Project:
    """The files of the project, each read once. `opened` holds the names read, for the coverage and the selection."""

    def __init__(self, root: Path):
        self.root = root
        self.names = [n for n in common.project_files(root) if not (n.startswith(OWN_FOLDER) and n.endswith(OWN_SUFFIXES))]
        self._known = set(self.names)
        self.opened: set[str] = set()
        self._parsed: dict = {}

    def matching(self, wanted: Callable[[str], bool], refuse: bool = True) -> list[str]:
        """The files whose lower-case base name is wanted. A link to one outside the project stops the reading, or is left out."""
        out = []
        for name in self.names:
            path = self.root / name
            if path.is_symlink():
                out += [name] if self._through_link(name, wanted, refuse) else []
            elif wanted(posixpath.basename(name).lower()):
                out.append(name)
        return out

    def _through_link(self, name: str, wanted: Callable[[str], bool], refuse: bool) -> bool:
        target, label = common.link_target(self.root, name)
        if target is None or label is None and not refuse:
            return False
        if target.is_file():
            if label is None and wanted(posixpath.basename(name).lower()):
                raise common.unread_link(name)
            return label is not None and wanted(posixpath.basename(name).lower())
        if label is None and any(wanted(f.lower()) for _, _, files in os.walk(target) for f in files):
            raise common.unread_link(name)
        return False

    def has(self, name: str) -> bool:
        """Whether the project holds the file. A link that leads nowhere is none, and one that leads outside stops the reading."""
        if name not in self._known:
            return False
        if (self.root / name).is_symlink():
            target, label = common.link_target(self.root, name)
            if target is not None and label is None:
                raise common.unread_link(name)
            return target is not None and target.is_file()
        return True

    def text(self, name: str) -> str:
        self.opened.add(name)
        return common.read_source(self.root / name)

    def _once(self, kind: str, name: str, parse: Callable[[], object]):
        self.opened.add(name)
        if (kind, name) not in self._parsed:
            self._parsed[(kind, name)] = parse()
        return self._parsed[(kind, name)]

    def xml(self, name: str) -> Node:
        def parse():
            try:
                data = (self.root / name).read_bytes()
            except OSError as exc:
                raise NotRun(f"{name}: not readable ({exc.strerror})") from exc
            return parse_xml(data, name)
        return self._once("xml", name, parse)

    def json(self, name: str) -> dict:
        def parse():
            try:
                value = json.loads(plain_json(self.text(name)))
            except (ValueError, RecursionError) as exc:
                raise NotRun(f"{name}: not valid JSON ({exc})") from exc
            if not isinstance(value, dict):
                raise NotRun(f"{name}: not a JSON object")
            return value
        return self._once("json", name, parse)

    def properties(self, name: str) -> dict[str, str]:
        """A Java properties file, read as Java reads it: escapes, lines that go on, the last value of a name."""
        out = {}
        text = re.sub(r"(?<!\\)((?:\\\\)*)\\\n[ \t]*", r"\1", self.text(name).replace("\r\n", "\n"))
        for line in text.splitlines():
            match = re.match(r"\s*(?![#!])((?:\\.|[^=:\s\\])+)\s*[=:\s]\s*(.*?)\s*$", line)
            if match:
                key, value = (re.sub(r"\\(?:u([0-9a-fA-F]{4})|(.))", lambda m: chr(int(m.group(1), 16)) if m.group(1) else m.group(2), part)
                              for part in match.groups())
                out[key] = value
        return out

    def line_of(self, name: str, needle: str) -> int:
        lines = self.text(name).splitlines()
        return next((n for n, line in enumerate(lines, start=1) if needle in line), 1)


def plain_json(text: str) -> str:
    """JSON without the comments and the trailing commas the .NET tools accept."""
    token = r'"(?:\\.|[^"\\])*"'
    text = re.sub(rf"({token})|//[^\n]*|/\*.*?\*/", lambda m: m.group(1) or re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.DOTALL)
    return re.sub(rf"({token})|,(?=\s*[\]}}])", lambda m: m.group(1) or " ", text)


def mapping(value, label: str) -> dict:
    """A table of a file somebody else wrote: empty when missing, and nothing else than a table."""
    if value is not None and not isinstance(value, dict):
        raise NotRun(f"{label}: a table is expected, found {str(value)[:40]}")
    return value or {}


def written(value, label: str) -> str | None:
    if value is not None and not isinstance(value, str):
        raise NotRun(f"{label}: a string is expected, found {str(value)[:40]}")
    return value


def folder_of(name: str) -> str:
    return posixpath.dirname(name)


def folders_up(folder: str) -> list[str]:
    """The folder and every one above it, up to the root, which is the empty string."""
    out = [folder]
    while folder:
        folder = posixpath.dirname(folder)
        out.append(folder)
    return out


def joined(folder: str, name: str) -> str:
    return posixpath.normpath(posixpath.join(folder, name.replace("\\", "/")))


# ---------------------------------------------------------------------------- dependencies and sources

@dataclass
class Dependency:
    kind: str
    name: str
    version: str | None
    form: str              # exact, plain, floating, range, property, none, or managed: set by a file that is not read
    where: str
    sources: list = field(default_factory=list)
    license: str = "not read"
    reason: str = ""       # why the version is not fixed, when the form does not say it


# The one definition of a name that goes with a secret, wherever it is written. In doubt it is one: `design` and `author` are not.
SECRET = re.compile(r"pass|pwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key|sig(?!n(?!at))|credential|bearer|auth(?!or(?!i[sz]))|user",
                    re.IGNORECASE)
IN_ADDRESS = re.compile(r"""(\w://)[^\s/?#\\"'`|<>]*@""")          # `?`, `#` and `\` end the host: what follows is no user
IN_QUERY = re.compile(r"""([?&;#])([\w.-]+)=(?!\*\*\*(?:[^\w]|$))[^&\s"'`|<>#]+""")


def without_secrets(text: str) -> str:
    """The text without the user, the password and the tokens an address can carry: reports are read by more people."""
    return IN_QUERY.sub(lambda m: f"{m.group(1)}{m.group(2)}=***" if SECRET.search(m.group(2)) else m.group(0), IN_ADDRESS.sub(r"\1", text))


@dataclass(frozen=True)
class Source:
    key: str
    url: str
    where: str

    def __post_init__(self) -> None:
        for name in ("key", "url"):
            object.__setattr__(self, name, without_secrets(getattr(self, name)))


SAME_PLACE = {"https://repo1.maven.org/maven2": "https://repo.maven.apache.org/maven2"}


def norm(url: str) -> str:
    url = without_secrets(url).strip().rstrip("/").lower()
    return SAME_PLACE.get(url, url)


def not_fixed(dep: Dependency, fix: str) -> Finding:
    reason = dep.reason or FORM_REASONS.get(dep.form, "version {0} not fixed").format(dep.version)
    return Finding("SEC-S1", dep.where, f"{dep.name}: {reason}", fix, dep.name)


def unique(findings: list[Finding]) -> list[Finding]:
    return list(dict.fromkeys(findings))


def licenses_in(node: Node) -> str | None:
    """The licenses a package description declares, as it writes them."""
    for item in node.iter():
        if item.tag == "license" and item.text.strip() and not item.children:
            kind = item.attr("type") or "expression"
            return item.text.strip() if kind == "expression" else f"{kind}: {item.text.strip()}"
    names = [lic.value("name") or lic.value("url") for lic in node.below("licenses", "license")]
    if any(names):
        return ", ".join(n for n in names if n)
    url = next((i.text.strip() for i in node.iter() if i.tag == "licenseUrl" and i.text.strip()), None)
    return f"url: {url}" if url else None
