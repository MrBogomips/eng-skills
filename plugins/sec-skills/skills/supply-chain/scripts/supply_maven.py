"""Maven: what the POM files declare, from which repositories, and the Maven that builds them."""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from sec_common import Finding, NotRun, Tailoring
from supply_commands import IMAGE_NAMES, VARIABLE, Command, maven_options, subject
from supply_model import (PINNED_FORMS, Dependency, Node, Project, Source, folder_of, folders_up, joined, licenses_in, norm,
                          not_fixed, parse_xml, unique)

CENTRAL = Source("central", "https://repo.maven.apache.org/maven2", "")
PLUGIN_GROUP = "org.apache.maven.plugins"
MOVING = ("RELEASE", "LATEST")
FIX = "write one exact version, e.g. 1.2.3"
FILTER = "-Daether.remoteRepositoryFilter.groupId"
WRAPPER = "maven-wrapper.properties"
COMMAND_FINDING = ("a command gives Maven repositories, settings or a POM that the build files do not declare",
                   "declare the repository in the POM and the tailoring, or name the settings file in .mvn/maven.config")


def _filter_file(name: str) -> bool:
    return name.startswith("groupid-") and name.endswith(".txt")


def reads(check: str, name: str, _path: str = "") -> bool:
    if check == "toolchain":
        return name in (WRAPPER, "mvnw", "mvnw.cmd", "pom.xml")
    return name.endswith((".xml", ".pom")) or name in ("maven.config", WRAPPER) or _filter_file(name)     # a module can name any file


def _open(version: str | None) -> bool:
    """A version Maven looks up in the repositories, also when a module of the project has the same text."""
    return version_form(version) == "range" or (version or "").upper() in MOVING


def version_form(version: str | None) -> str:
    """How a Maven version is written. A bare version is one version: Maven never looks for a later one."""
    if not version:
        return "none"
    if "${" in version:
        return "property"
    if version.upper() in MOVING or version.upper().endswith("-SNAPSHOT"):
        return "floating"
    if version[0] in "[(":
        return "exact" if re.fullmatch(r"\[[^,\[\]()]+\]", version) else "range"
    return "plain"


@dataclass(frozen=True)
class Managed:
    version: str | None
    where: str


class Maven:
    name = "maven"

    def __init__(self, project: Project, commands: Iterable[Command] = ()):
        self.files = project
        self.poms = project.matching(lambda n: n == "pom.xml")
        self._roots = [p for p in self.poms if not any(joined(f, "pom.xml") in self.poms for f in folders_up(folder_of(p))[1:])]
        self._notes: list[str] = []
        self.not_held: set[Command] = set()                 # commands that build a POM the project does not hold
        self._add_from_commands(commands)
        self.extensions = [n for n in project.matching(lambda n: n == "extensions.xml") if n.endswith(".mvn/extensions.xml")]
        self.wrappers = project.matching(lambda n: n == WRAPPER)
        self.configs = [n for n in project.matching(lambda n: n == "maven.config") if n.endswith(".mvn/maven.config")]
        self.filters = project.matching(_filter_file)
        self.settings = project.matching(lambda n: n == "settings.xml") if self.poms else []
        self.settings = [n for n in self.settings if project.xml(n).tag == "settings"]
        self._deps: list | None = None
        self._modules: dict | None = None
        self._together: dict | None = None
        self._unread: list[Finding] = []
        self._add_named_poms()

    def _add_from_commands(self, commands: Iterable[Command]) -> None:
        """The POMs a command names with `-f`, from a folder nobody knows here: every one the path can be."""
        known: dict[str, list[str]] = {}
        for command in commands:
            for given in maven_options(command) if command.tool == "maven" else ():
                if not given.file:
                    continue
                path = re.sub(r"^(?:\.\.?/)+", "", posixpath.normpath(given.file.replace("\\", "/")) + "/").rstrip("/")
                if path not in known:
                    ends = (path, f"{path}/pom.xml") if path else ("pom.xml",)
                    known[path] = [n for n in self.files.names if any(n == e or n.endswith(f"/{e}") for e in ends) and self._is_pom(n)]
                    self._start_from(known[path])
                if known[path]:
                    continue
                if VARIABLE.search(given.file) or posixpath.basename(command.file).lower().startswith(IMAGE_NAMES):
                    self._notes.append(f"{command.file}:{command.line}: not followed, so the POM it builds may be one not read: {subject(command, [given])}")
                else:
                    self.not_held.add(command)

    def _start_from(self, poms: list[str]) -> None:
        """Reads these POMs. A build starts from the nearest to the root: `-f pom.xml` says no more than that."""
        self.poms += [p for p in poms if p not in self.poms]
        self._roots += [p for p in poms if p not in self._roots and p.count("/") == min(n.count("/") for n in poms)]

    def _is_pom(self, name: str) -> bool:
        try:
            return self.files.has(name) and self.files.xml(name).tag == "project"
        except NotRun:
            return False

    def _add_named_poms(self) -> None:
        """POM files with a name of their own, which a module or a parent path names."""
        for config in self.configs:                         # `-f`: the POM the command builds
            words = self.files.text(config).split()
            for word, after in zip(words, [*words[1:], ""]):
                given = re.fullmatch(r"(?:-f(?!ae$|f$|n$|ail-)|--file)=?(.+)?", word)
                if not given:
                    continue
                named = given.group(1) or after
                paths = [p for p in (joined(folder_of(folder_of(config)), n) for n in (named, f"{named}/pom.xml")) if self.files.has(p)]
                self._start_from([p for p in paths if self.files.xml(p).tag == "project"])
                if not paths:
                    self._not_found(config, 1, named)
        todo = list(self.poms)
        while todo:
            pom = todo.pop()
            parent = self.files.xml(pom).child("parent")
            named = self._module_paths(pom)
            named += [joined(folder_of(pom), parent.value("relativePath"))] if parent is not None and parent.value("relativePath") else []
            for path in named:
                if path not in self.poms and self.files.has(path) and self.files.xml(path).tag == "project":
                    self.poms.append(path)
                    todo.append(path)
                    self._modules = self._together = None
        links = {p: [m for m in self._module_paths(p) if m in self.poms] for p in self.poms}
        built = {p for top in self._roots for p in self._reached(top, links)}
        for pom in self.poms:
            for part in self._parts(pom):
                for node in part.below("modules", "module"):
                    for name in self._module_names(pom, node):
                        path = joined(folder_of(pom), name)
                        if "$" in name or not {path, joined(path, "pom.xml")} & set(self.poms):
                            if pom in built:
                                self._not_found(pom, node.line, name)
                            else:
                                self._notes.append(f"{pom}:{node.line}: module {name} not read, in a POM that no other names")

    def _not_found(self, file: str, line: int, name: str) -> None:
        shown = f"{name} of {file}"
        self._unread += [Finding(rule, f"{file}:{line}", f"module not read: {shown}", "write the path of a POM the project holds, or give its "
                                 "property a value in the POM", shown) for rule in ("SEC-S1", "SEC-S2")]

    def _module_names(self, pom: str, node: Node) -> list[str]:
        written = re.sub(r"\$\{(?:project\.|pom\.)?basedir\}/?", "", node.text.strip())
        return [n for n in self._expand(written, self._properties(pom)) if n] if "$" in written else [written]

    def _module_paths(self, pom: str, profile: str | None = "") -> list[str]:
        """The files a POM names as its modules: a file, or the pom.xml of a folder. With a profile, or None, those of that build alone."""
        parts = [p for p in self._parts(pom) if profile == "" or p.tag == "project" or p.value("id") == profile
                 or any(a.text.strip() == "true" for a in p.below("activation", "activeByDefault"))]
        names = [joined(folder_of(pom), n) for part in parts for m in part.below("modules", "module")
                 for n in self._module_names(pom, m) if "$" not in n]
        return [path for n in names for path in (n, joined(n, "pom.xml"))]

    def _built_with(self, pom: str) -> set[str]:
        """The POMs Maven builds together with this one: those an aggregator above it, or its parent, reaches through its modules."""
        if self._together is None:
            self._together = {p: {p} for p in self.poms}
            profiles = {part.value("id") for p in self.poms for part in self._parts(p)[1:] if part.child("modules")}
            tops = [p for p in self.poms if not any(p in self._module_paths(up) and self._over(up, p) for up in self.poms if up != p)]
            made: dict[str, list[set[str]]] = {}
            for profile in [None, *sorted(p for p in profiles if p)]:
                links = {p: [m for m in self._module_paths(p, profile) if m in self._together] for p in self.poms}
                here: dict[str, set[str]] = {}
                for top in tops:
                    reached = self._reached(top, links)
                    for one in reached:
                        if self._over(top, one):
                            here.setdefault(one, set()).update(reached)
                for one, others in here.items():
                    made.setdefault(one, []).append(others)
            for one, builds in made.items():                # what every build that makes this POM makes too
                self._together[one] |= set.intersection(*builds)
        return self._together[pom]

    def _over(self, top: str, one: str) -> bool:
        return folder_of(top) in folders_up(folder_of(one)) or top in self._parents_by_path(one)

    @staticmethod
    def _reached(top: str, links: dict[str, list[str]]) -> set[str]:
        out, todo = {top}, [top]
        while todo:
            more = [m for m in links[todo.pop()] if m not in out]
            out.update(more)
            todo += more
        return out

    def _parents_by_path(self, pom: str) -> list[str]:
        out = [pom]
        while (above := self._parent_by_path(out[-1])) and above not in out:
            out.append(above)
        return out

    def present(self) -> bool:
        return bool(self.poms)

    # ------------------------------------------------------------------------ the POM and its parents

    def _coordinates(self, pom: str) -> tuple[str | None, str | None]:
        root = self.files.xml(pom)
        parent = root.child("parent")
        return root.value("groupId") or (parent.value("groupId") if parent else None), root.value("artifactId")

    def modules(self) -> dict[tuple, list[str]]:
        """The POMs of the project by group and artifact: more than one when a fixture repeats a name."""
        if self._modules is None:
            self._modules = {}
            for pom in self.poms:
                self._modules.setdefault(self._coordinates(pom), []).append(pom)
        return self._modules

    def _is_version_of(self, pom: str, version: str | None) -> bool:
        """Maven takes a POM of the project only when its version is the one asked for. One made of properties may be."""
        root = self.files.xml(pom)
        parent = root.child("parent")
        own = root.value("version") or (parent.value("version") if parent else None)
        return (own == version and not _open(version)) or "${" in f"{own}{version}"

    def _parent_by_path(self, pom: str) -> str | None:
        """The parent where `relativePath` says, when it is the one asked for."""
        parent = self.files.xml(pom).child("parent")
        if parent is None:
            return None
        wanted = (parent.value("groupId"), parent.value("artifactId"))
        link = parent.child("relativePath")
        if link is None or link.text.strip():
            path = joined(folder_of(pom), link.text.strip() if link is not None else "../pom.xml")
            for candidate in (path, joined(path, "pom.xml")):
                if candidate in self.poms and self._coordinates(candidate) == wanted and self._is_version_of(candidate, parent.value("version")):
                    return candidate
        return None

    def _parent(self, pom: str) -> str | None:
        """The parent when it is a POM of the project: where Maven looks for it, or among those it builds together."""
        parent, found = self.files.xml(pom).child("parent"), self._parent_by_path(pom)
        if parent is None or found:
            return found
        return next((p for p in self.modules().get((parent.value("groupId"), parent.value("artifactId")), [])
                     if p != pom and p in self._built_with(pom) and self._is_version_of(p, parent.value("version"))), None)

    def lineage(self, pom: str) -> list[str]:
        """The POM, its parent, the parent's parent, as far as the project holds them."""
        out = [pom]
        while (above := self._parent(out[-1])) and above not in out:
            out.append(above)
        return out

    def outside_parent(self, pom: str) -> Node | None:
        """The first ancestor the project does not hold."""
        return self.files.xml(self.lineage(pom)[-1]).child("parent")

    def _parts(self, pom: str) -> list[Node]:
        """The project element and its profiles: a profile can add everything this reader looks for."""
        root = self.files.xml(pom)
        return [root, *root.below("profiles", "profile")]

    def _properties(self, pom: str) -> dict[str, list[str]]:
        """Every value each property can take: the nearest POM wins, and a profile can change it."""
        out: dict[str, list[str]] = {}
        for file in self.lineage(pom):
            root, *profiles = self._parts(file)
            for part in (root, *profiles):
                for node in (n for p in part.below("properties") for n in p.children):
                    if part is root and node.tag in out:
                        continue
                    out.setdefault(node.tag, [])
                    out[node.tag] += [node.text.strip()] if node.text.strip() not in out[node.tag] else []
        root = self.files.xml(pom)
        for key, tag in (("project.version", "version"), ("project.groupId", "groupId"), ("project.parent.version", None)):
            parent = root.child("parent")
            value = (root.value(tag) if tag else None) or (parent.value(tag or "version") if parent else None)
            if value:
                out[key] = out[key.replace("project.", "pom.")] = [value]
        words = self._arguments(pom)
        for word, after in zip(words, [*words[1:], ""]):
            given = re.fullmatch(r"(?:-D|--define=)([\w.-]+)=(.*)", word) or (re.fullmatch(r"([\w.-]+)=(.*)", after) if word in ("-D", "--define") else None)
            if given:
                out[given.group(1)] = [given.group(2).strip("\"'")]       # it wins over every POM
        return out

    def _expand(self, text: str | None, props: dict[str, list[str]], depth: int = 0) -> list[str | None]:
        match = re.search(r"\$\{([^}]+)\}", text or "")
        if not match or match.group(1) not in props or depth > 8:
            return [text]
        out: list = []
        for value in props[match.group(1)]:
            out += self._expand(text.replace(match.group(0), value), props, depth + 1)
        return list(dict.fromkeys(out))

    # ------------------------------------------------------------------------ dependencies

    def dependencies(self) -> list[Dependency]:
        if self._deps is None:
            self._deps = [d for pom in self.poms for d in self._declared(pom)]
            for name in self.extensions:
                self._deps += [Dependency("maven-extension", f"{e.value('groupId')}:{e.value('artifactId')}", e.value("version"),
                                          version_form(e.value("version")), f"{name}:{e.line}", [CENTRAL.key])
                               for e in self.files.xml(name).below("extension")]
        return self._deps

    def _declared(self, pom: str) -> list[Dependency]:
        props = self._properties(pom)
        libraries, plugins = ([s.key for s in self.effective(pom, tag)] for tag in ("repositories", "pluginRepositories"))
        managed = self._managed(pom, props, ("dependencyManagement", "dependencies", "dependency"))
        managed_plugins = self._managed(pom, props, ("build", "pluginManagement", "plugins", "plugin"), ("build", "plugins", "plugin"))
        out = []
        parent = self.files.xml(pom).child("parent")
        if parent is not None and self._parent(pom) is None:
            out += self._rows("parent", parent, pom, props, {}, libraries)
        for part in self._parts(pom):
            for node in part.below("dependencies", "dependency"):
                out += self._rows("package", node, pom, props, managed, libraries)
            for node in part.below("dependencyManagement", "dependencies", "dependency"):
                bom = node.value("scope") == "import"
                out += self._rows("bom" if bom else "managed-package", node, pom, props, {}, libraries)
            for path in (("build",), ("build", "pluginManagement"), ("reporting",)):
                for node in part.below(*path, "plugins", "plugin"):
                    pinned_here = {} if path[-1] == "pluginManagement" else managed_plugins
                    out += self._rows("plugin", node, pom, props, pinned_here, plugins)
                    for inner in node.below("dependencies", "dependency"):
                        out += self._rows("plugin-package", inner, pom, props, {}, plugins)
                    for inner in (n for n in node.iter() if n.tag == "annotationProcessorPaths"):
                        for processor in inner.children:
                            out += self._rows("annotation-processor", processor, pom, props, managed, libraries)
                    for inner in (n for n in node.iter() if n.tag == "artifactItem"):
                        out += self._rows("package", inner, pom, props, managed, libraries)
            for node in part.below("build", "extensions", "extension"):
                out += self._rows("maven-extension", node, pom, props, {}, plugins)
        return out

    def _managed(self, pom: str, props: dict, *paths: tuple[str, ...]) -> dict[str, list[Managed]]:
        """Versions the POM and its parents give to the declarations that write none: the nearest one that gives any."""
        out: dict[str, list[Managed]] = {}
        for file in self.lineage(pom):
            here = {}
            for part in self._parts(file):
                for node in (n for path in paths for n in part.below(*path) if n.value("version")):
                    here.setdefault(self._name(node, props), []).append(Managed(node.value("version"), f"{file}:{node.line}"))
            out.update({k: v for k, v in here.items() if k not in out})
        return out

    def _name(self, node: Node, props: dict) -> str:
        group = node.value("groupId") or (PLUGIN_GROUP if node.tag == "plugin" else None)
        return ":".join(self._expand(part, props)[0] or "?" for part in (group, node.value("artifactId")))

    def _rows(self, kind: str, node: Node, pom: str, props: dict, managed: dict, sources: list[str]) -> list[Dependency]:
        name = self._name(node, props)
        own = [p for p in self.modules().get(tuple(name.split(":")), []) if p in self._built_with(pom)]
        where = f"{pom}:{node.line}"
        written = [(v, where) for v in self._expand(node.value("version"), props) if v]
        if not written:
            written = [(v, f"{where} (version at {m.where})") for m in managed.get(name, []) if m.version
                       for v in self._expand(m.version, props)]
        if own:                                         # another module of this project, unless the version is another one
            versions = {v for p in own for v in self._expand("${project.version}", self._properties(p))}
            written = [(v, place) for v, place in written if v not in versions or _open(v)]
            if not written:
                return []
        if written:
            return [Dependency(kind, name, v, version_form(v), place, list(sources)) for v, place in written]
        if kind == "plugin":
            return [self._plugin_without_version(name, node, pom, where, sources)]
        return [Dependency(kind, name, None, "managed", where, list(sources))]      # without a BOM or a parent, Maven refuses the POM

    def _plugin_without_version(self, name: str, node: Node, pom: str, where: str, sources: list[str]) -> Dependency:
        parent = self.outside_parent(pom)
        if parent is not None:
            return Dependency("plugin", name, None, "managed", where, list(sources), reason="unsure")
        return Dependency("plugin", name, None, "none", where, list(sources),
                          reason="no version: Maven takes the one of its own release, or the latest one")

    def not_followed(self) -> list[str]:
        return list(dict.fromkeys(self._notes))

    def unsure(self) -> list[str]:
        """Plugins that write no version under a parent the project does not hold."""
        return [f"{d.name} at {d.where} writes no version: whether the parent of the project fixes it was not read"
                for d in self.dependencies() if d.reason == "unsure"]

    def pinned(self, _variant: str) -> list[Finding]:
        """Maven has no lock file and never upgrades a bare version: every variant asks for one exact version."""
        fixes = {"parent": "name one released parent"}
        out, managed = [], {(d.name, d.version, d.where) for d in self.dependencies()}
        for dep in self.dependencies():
            if dep.form not in PINNED_FORMS:
                place = re.search(r"\(version at (.+)\)$", dep.where)
                if place and (dep.name, dep.version, place.group(1)) in managed:
                    continue                            # reported once, where the version is managed
                out.append(not_fixed(dep, fixes.get(dep.kind, FIX)))
        return unique(out + [f for f in self._unread if f.rule == "SEC-S1"])

    # ------------------------------------------------------------------------ repositories

    def _repositories(self, pom: str, tag: str, props: dict) -> list[Source]:
        out = []
        for part in self._parts(pom):
            for node in part.below(tag, "repository" if tag == "repositories" else "pluginRepository"):
                url = self._expand(node.value("url"), props)
                out += [Source(node.value("id") or "?", u or "", f"{pom}:{node.line}") for u in url]
        return out

    def effective(self, pom: str, tag: str) -> list[Source]:
        """Where Maven looks for this POM, in order. Central comes last, unless a POM declares its identifier."""
        props, out, settings = self._properties(pom), [], self._named_settings(pom)[0]
        for file in ([settings] if settings else []) + self.lineage(pom):
            out += [s for s in self._repositories(file, tag, props) if s.key not in {o.key for o in out}]
        if CENTRAL.key not in {s.key for s in out}:
            out.append(Source(CENTRAL.key, CENTRAL.url, f"{pom}:1"))
        return self._mirror(pom) or out

    def _arguments(self, pom: str) -> list[str]:
        config = next((joined(f, ".mvn/maven.config") for f in folders_up(folder_of(pom)) if joined(f, ".mvn/maven.config") in self.configs), None)
        return [] if config is None else [w for line in self.files.text(config).splitlines() for w in line.split()]

    def _named_settings(self, pom: str) -> tuple[str | None, list[str]]:
        """The settings file of the project that .mvn/maven.config names, and those it names that this reader does not hold."""
        words, held, others = self._arguments(pom), None, []
        for word, after in zip(words, [*words[1:], ""]):
            match = re.fullmatch(r"(?:-s|--settings|-gs|--global-settings)(?:=(.+))?", word) or re.fullmatch(r"-s(.+)", word)
            if match:
                written = re.sub(r"^\$\{(?:session\.rootDirectory|maven\.multiModuleProjectDirectory)\}/?", "", (match.group(1) or after).strip("\"'"))
                path = joined("", written)
                if path not in self.settings and self.files.has(path) and self.files.xml(path).tag == "settings":
                    self.settings.append(path)
                held, others = (held or path, others) if path in self.settings else (held, [*others, written])
        return held, others

    def _mirror(self, pom: str) -> list[Source] | None:
        """The one mirror of everything, when the named settings file has it."""
        settings = self._named_settings(pom)[0]
        return [s for s, of in self._mirrors(settings) if of == "*"][:1] or None if settings else None

    def _mirrors(self, settings: str) -> list[tuple[Source, str]]:
        return [(Source(m.value("id") or "?", m.value("url") or "", f"{settings}:{m.line}"), m.value("mirrorOf") or "")
                for m in self.files.xml(settings).below("mirrors", "mirror")]

    def sources(self) -> list[Source]:
        out = [s for pom in self.poms for tag in ("repositories", "pluginRepositories") for s in self._repositories(pom, tag, self._properties(pom))]
        for settings in self.settings:
            out += [s for s, _ in self._mirrors(settings)] + [s for tag in ("repositories", "pluginRepositories")
                                                             for s in self._repositories(settings, tag, {})]
        central = next((s for pom in self.poms for tag in ("repositories", "pluginRepositories") for s in self.effective(pom, tag)
                        if s.url == CENTRAL.url and s.where == f"{pom}:1"), None)
        return list(dict.fromkeys(out + ([central] if central else []) + self._distributions()))

    def _distributions(self) -> list[Source]:
        """Where a wrapper downloads Maven from, when it is not Central."""
        out = []
        for name in self.wrappers:
            for key, what in (("distributionUrl", "Maven distribution"), ("wrapperUrl", "Maven wrapper")):
                url = self.files.properties(name).get(key, "")
                if url and not norm(url).startswith((f"{CENTRAL.url}/", "https://repo1.maven.org/maven2/")):
                    out.append(Source(what, url, f"{name}:{self.files.line_of(name, key)}"))
        return out

    def _filtered(self, pom: str, sources: list[Source]) -> bool:
        """Every repository but the last one asked has its list of groups, and Maven reads the lists."""
        words = self._arguments(pom)
        folder = next((w.split("=", 1)[1] for w in words if w.startswith(f"{FILTER}.basedir=")), None)
        if f"{FILTER}=true" not in words or not folder:
            return False
        folder = joined("", re.sub(r"^\$\{(?:session\.rootDirectory|maven\.multiModuleProjectDirectory)\}/?", "", folder))
        return all(self._groups(joined(folder, f"groupId-{s.key}.txt")) for s in sources[:-1])

    def _groups(self, name: str) -> bool:
        return name in self.filters and any(line.strip() and not line.startswith("#") for line in self.files.text(name).splitlines())

    def source_findings(self) -> list[Finding]:
        out = [f for f in self._unread if f.rule == "SEC-S2"]
        for pom in self.poms:
            out += [Finding("SEC-S2", f"{pom}:1", f".mvn/maven.config names a settings file the project does not hold: {named}",
                            "commit the settings file, without credentials", named) for named in self._named_settings(pom)[1]]
            for tag in ("repositories", "pluginRepositories"):
                sources = self.effective(pom, tag)
                if len({norm(s.url) for s in sources}) > 1 and not self._filtered(pom, sources):
                    extra = next(s for s in sources if s.key != CENTRAL.key)
                    names = ", ".join(s.key for s in sources)
                    out.append(Finding("SEC-S4", extra.where, f"{len(sources)} repositories ({names}) and no list of the groups each one serves",
                                       "use one repository, or turn on Maven's groupId filter in .mvn/maven.config with a list for every "
                                       "repository but the last", names))
        return unique(out)

    # ------------------------------------------------------------------------ SEC-S5

    def toolchain(self, _tail: Tailoring) -> list[Finding]:
        return wrapper_findings(self.files, self.wrappers, self.poms, "Maven", "mvnw", "mvn wrapper:wrapper")

    # ------------------------------------------------------------------------ licenses

    def cache(self, given: str | None) -> Path:
        return Path(given or Path.home() / ".m2" / "repository")

    def license(self, dep: Dependency, cache: Path) -> str:
        if dep.form not in ("plain", "exact"):
            return "not read (version not in the project)" if dep.form == "managed" else "not read (version not fixed)"
        group, artifact = dep.name.split(":", 1)
        return pom_license(lambda g, a, v: cache.joinpath(*g.split("."), a, v, f"{a}-{v}.pom"), group, artifact, dep.version.strip("[]"))


def pom_license(place, group: str, artifact: str, version: str) -> str:
    """The licenses of a published POM, or of the nearest parent that declares some, as far as the local cache holds them."""
    for depth in range(8):
        path = place(group, artifact, version)
        if path is None or not path.is_file():
            return "not read (not in the local package cache)" if depth == 0 else "not read (its parent is not in the local package cache)"
        try:
            root = parse_xml(path.read_bytes(), path.name)
        except NotRun:
            return "not read (POM not readable)"
        found = licenses_in(root) if root.child("licenses") else None
        if found:
            return found
        parent = root.child("parent")
        parts = [parent.value(t) if parent else None for t in ("groupId", "artifactId", "version")]
        if not all(parts) or any(re.search(r"[/\\]|^\.+$", p) for p in parts):
            break
        group, artifact, version = parts
    return "none declared"


def wrapper_findings(files: Project, wrappers: list[str], builds: list[str], tool: str, script: str, command: str) -> list[Finding]:
    """The build tool comes from a wrapper that names one release and its checksum."""
    folders, reported, out = {folder_of(b) for b in builds}, set(), []
    homes = {"" if top == "." else top for top in (joined(folder_of(n), "../..") for n in wrappers)}
    for build in sorted(builds, key=lambda n: (n.count("/"), n)):
        folder = folder_of(build)
        above = folders_up(folder)
        if folder in reported or folders & set(above[1:]) or homes & set(above):
            continue                                    # part of a build that starts higher up, or one with its wrapper
        reported.add(folder)
        out.append(Finding("SEC-S5", f"{build}:1", f"no {tool} wrapper: the build runs with whatever {tool} is installed",
                           f"add the wrapper ({command}) with distributionSha256Sum", f"{tool}: {folder}" if folder else tool))
    for name in wrappers:
        top = joined(folder_of(name), "../..")
        top = "" if top == "." else top
        subject = f"{tool}: {top}" if top else tool
        if not any(files.has(joined(top, s)) for s in (script, f"{script}.cmd", f"{script}.bat")):
            out.append(Finding("SEC-S5", f"{name}:1", f"{script} is missing: nothing uses these settings, and the build runs with whatever {tool} "
                               "is installed", f"add the wrapper's scripts ({command}) and call them in CI", subject))
        values = files.properties(name)
        url, line = values.get("distributionUrl", ""), files.line_of(name, "distributionUrl")
        if not re.search(r"\d+\.\d+", posixpath.basename(url)) or "SNAPSHOT" in url or "latest" in url:
            out.append(Finding("SEC-S5", f"{name}:{line}", f"distributionUrl does not name one {tool} release", "name one release", subject))
        elif not re.fullmatch(r"[0-9a-fA-F]{64}", values.get("distributionSha256Sum", "")):
            out.append(Finding("SEC-S5", f"{name}:{line}", f"the wrapper downloads {tool} without a checksum",
                               "add distributionSha256Sum with the checksum published for that release", subject))
    return out
