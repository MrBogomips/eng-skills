"""Reads MSBuild files: which ones make up a project, the values of its properties, the versions its items give.

The files are read, not evaluated. A condition is not judged: what it guards counts together with what it would replace.
An import that cannot be followed is said, never dropped in silence.
"""

from __future__ import annotations

import fnmatch
import posixpath
import re
from typing import Iterator

from sec_common import NotRun
from supply_model import Node, Project, folder_of, folders_up, joined

MSBUILD_SUFFIXES = (".props", ".targets")
MAIN_SUFFIXES = (".csproj", ".fsproj", ".vbproj")
OTHER_SUFFIXES = (".proj", ".sqlproj", ".pyproj", ".njsproj", ".esproj", ".wixproj", ".dcproj", ".vcxproj", ".shproj", ".synproj", ".ccproj",
                  ".msbuildproj")
PROJECT_SUFFIXES = MAIN_SUFFIXES + OTHER_SUFFIXES
SHARED = ("directory.build.props", "directory.packages.props", "directory.build.targets")
TAGS = {t.lower(): t for t in (
    "Project", "Sdk", "Import", "PropertyGroup", "When", "Otherwise", "PackageReference", "GlobalPackageReference", "PackageVersion",
    "PackageDownload", "DotNetCliToolReference", "Version", "VersionOverride", "RestoreSources", "RestoreAdditionalProjectSources",
    "RestoreConfigFile")}
ROOT = "\0"                             # stands for the root of the project in a path being worked out
ABOVE = re.compile(r"\$\(\[MSBuild\]::(GetPathOfFileAbove|GetDirectoryNameOfFileAbove)\(([^()]*)\)\)", re.IGNORECASE)
NAME = re.compile(r"\$\((\w+)\)")


def walk(node: Node, maybe: bool = False) -> Iterator[tuple[Node, bool]]:
    """Every element, with whether a condition decides if it counts."""
    yield node, maybe
    for child in node.children:
        yield from walk(child, maybe or child.attr("Condition") is not None or child.tag in ("When", "Otherwise"))


def items(node: Node, *attributes: str) -> list[str]:
    """The names an item lists: `Include="A;B"` declares two."""
    text = next((node.attr(a) for a in attributes if node.attr(a)), "")
    return [name.strip() for name in text.split(";") if name.strip()]


def versions_of(node: Node) -> list[str]:
    """The versions an item writes, as attributes or as children: more than one when conditions choose."""
    for name in ("VersionOverride", "Version"):
        found = [node.attr(name)] if node.attr(name) else [c.text.strip() for c in node.children if c.tag == name and c.text.strip()]
        if found:
            return found
    return []


def expand(value: str | None, props: dict[str, list[str]], depth: int = 0) -> list[str | None]:
    """A text with its properties replaced, once for every value they can have. One without a value stays."""
    known = next((m for m in NAME.finditer(value or "") if m.group(1).lower() in props), None)
    if known is None or depth > 8:
        return [value]
    return list(dict.fromkeys(v for given in props[known.group(1).lower()]
                              for v in expand(value[:known.start()] + given + value[known.end():], props, depth + 1)))


class MsBuild:
    def __init__(self, project: Project):
        self.files = project
        self.skipped: list[str] = []            # they end like MSBuild files and are something else
        self.notes: dict[str, None] = {}        # imports nobody followed
        self._read: set[str] = set()
        self._chains: dict[str, dict[str, bool]] = {}
        self._lower = {n.lower(): n for n in project.names}
        self.projects = [n for n in project.matching(lambda n: n.endswith(PROJECT_SUFFIXES)) if self._is_project(n)]
        self.shared = [n for n in project.matching(lambda n: n.endswith(MSBUILD_SUFFIXES)) if self._is_msbuild(n)] if self.projects else []

    def load(self) -> None:
        """Follows the imports of every project: they lead to files with a name of their own."""
        for name in self.projects:
            self.chain(name)

    def xml(self, name: str) -> Node:
        """The file, with the names of its elements written one way: MSBuild does not look at their case."""
        root = self.files.xml(name)
        if name not in self._read:
            self._read.add(name)
            for node, _ in walk(root):
                node.tag = TAGS.get(node.tag.lower(), node.tag)
        return root

    def _is_msbuild(self, name: str) -> bool:
        try:
            if self.xml(name).tag == "Project":
                return True
        except NotRun:
            if posixpath.basename(name).lower().startswith("directory.") or name.lower().endswith(MAIN_SUFFIXES):
                raise
        self.skipped.append(name)
        return False

    def _is_project(self, name: str) -> bool:
        """The projects of the three languages, and any other that takes packages."""
        if name.lower().endswith(MAIN_SUFFIXES):
            return True
        return self._is_msbuild(name) and any(n.tag == "PackageReference" or n.attr("Sdk") for n, _ in walk(self.xml(name)))

    # ------------------------------------------------------------------------ the files of a project

    def chain(self, name: str) -> dict[str, bool]:
        """The files that make up a project, in the order MSBuild reads them, with whether a condition decides."""
        if name not in self._chains:
            self._chains[name] = {}
            before, after = [], []
            for base, out in zip(SHARED, (before, before, after)):
                nearest: list[str] = []
                for folder in folders_up(folder_of(name)):
                    hit = next((m for m in self.shared if folder_of(m) == folder and posixpath.basename(m).lower() == base), None)
                    if hit and hit != name:
                        nearest.insert(0, hit)
                    if hit and not self._imports_above(hit, base):
                        break
                out += nearest
            props: dict[str, str] = {}
            for file in [*before, name, *after]:
                self._follow(file, name, props, False, self._chains[name], set())
        return self._chains[name]

    def _imports_above(self, name: str, base: str) -> bool:
        return any(n.tag == "Import" and base in (n.attr("Project") or "").lower() for n, _ in walk(self.xml(name)))

    def _follow(self, name: str, project: str, props: dict, maybe: bool, out: dict, seen: set) -> None:
        """Adds the files this one imports, in place, then the file itself."""
        if name in seen or name in out:
            return
        seen.add(name)
        here = f"{ROOT}{folder_of(name)}/" if folder_of(name) else ROOT
        for node, perhaps in walk(self.xml(name)):
            if node.tag == "PropertyGroup":
                props.update({c.tag.lower(): re.sub(r"\$\(MSBuildThisFileDirectory\)", lambda _: here, c.text.strip(), flags=re.IGNORECASE)
                              for c in node.children})
            elif node.tag == "Import" and node.attr("Project") and not node.attr("Sdk"):
                for target in self._targets(node, name, project, props):
                    if target in self.skipped:
                        raise NotRun(f"{name}:{node.line} imports {target}, which is not an MSBuild file this check can read")
                    if target not in self.shared and target not in self.projects:
                        self.shared.append(target)
                    self._follow(target, project, props, maybe or perhaps, out, seen)
        out[name] = maybe

    def path(self, text: str, name: str, project: str, props: dict) -> str | None:
        """The path of a file as the project names it, from the root; None when it cannot be worked out."""
        here = f"{ROOT}{folder_of(name)}/" if folder_of(name) else ROOT
        known = {**props, "msbuildthisfiledirectory": here, "msbuildprojectdirectory": here if name == project else f"{ROOT}{folder_of(project)}/"}
        for _ in range(8):
            text = NAME.sub(lambda m: known.get(m.group(1).lower(), m.group(0)), text)
            text = ABOVE.sub(lambda m: self._above(m.group(1).lower(), m.group(2), here), text)
        text = text.strip().replace("\\", "/")
        if not text or "$(" in text or "@(" in text:
            return None
        path = joined("", text.rsplit(ROOT, 1)[1].lstrip("/")) if ROOT in text else joined(folder_of(name), text)
        return None if path.startswith("..") or posixpath.isabs(path) else path

    def _above(self, function: str, given: str, here: str) -> str:
        """What GetPathOfFileAbove and GetDirectoryNameOfFileAbove answer, within the project."""
        words = [w.strip().strip("'\"") for w in given.split(",")]
        file, start = (words[0], (words + [here])[1] or here) if function == "getpathoffileabove" else ((words + [""])[1], words[0])
        folder = joined("", start.replace("\\", "/").rsplit(ROOT, 1)[-1].lstrip("/"))
        if folder.startswith(".."):
            return ""
        for one in folders_up("" if folder == "." else folder):
            hit = self._lower.get(joined(one, file).lower())
            if hit:
                return ROOT + (hit if function == "getpathoffileabove" else one)
        return ""

    def _targets(self, node: Node, name: str, project: str, props: dict) -> list[str]:
        written = node.attr("Project")
        path = self.path(written, name, project, props)
        if path and "*" in path:
            found = [n for low, n in self._lower.items() if fnmatch.fnmatchcase(low, path.lower())]
        else:
            found = [self._lower[path.lower()]] if path and path.lower() in self._lower else []
        if not found and not (path and "exists(" in (node.attr("Condition") or "").lower()) and not ABOVE.search(written):
            self.notes[f"{name}:{node.line} imports {written}, which was not followed: what it declares was not read"] = None
        return found

    # ------------------------------------------------------------------------ what they give

    def values(self, project: str) -> dict[str, list[str]]:
        """The values each property can have: one a condition guards does not take the place of those before it."""
        props: dict[str, list[str]] = {}
        for file, maybe_file in self.chain(project).items():
            for node, maybe in walk(self.xml(file), maybe_file):
                for child in node.children if node.tag == "PropertyGroup" else []:
                    held = props.get(child.tag.lower(), []) if maybe or child.attr("Condition") is not None else []
                    props[child.tag.lower()] = [v for v in held if v != child.text.strip()] + [child.text.strip()]
        return props

    def given(self, project: str, package: str, tag: str, *attributes: str) -> list[tuple[str, str]]:
        """The versions other items give to a package, each with its place."""
        found: list[tuple[str, str]] = []
        for file, maybe_file in self.chain(project).items():
            for node, maybe in walk(self.xml(file), maybe_file):
                if node.tag == tag and package.lower() in (n.lower() for n in items(node, *attributes)):
                    here = [(v, f"{file}:{node.line}") for v in versions_of(node)]
                    found = (found if maybe or len(here) == 0 else []) + here
        return found
