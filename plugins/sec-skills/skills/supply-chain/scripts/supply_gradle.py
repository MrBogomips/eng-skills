"""Gradle: what the build files and the version catalogs declare, from which repositories, and the Gradle that builds them.

The build files are read, not run. A declaration that cannot be read is reported as such by the checks.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass
from pathlib import Path

from sec_common import Finding, Tailoring
from supply_maven import pom_license, wrapper_findings
from supply_model import PINNED_FORMS, Dependency, Project, Source, folder_of, folders_up, joined, norm, not_fixed, unique
from supply_text import Block, Script, Statement, Toml, strings

WRAPPER = "gradle-wrapper.properties"
BUILD_SUFFIXES = (".gradle", ".gradle.kts")
SETTINGS = ("settings.gradle", "settings.gradle.kts")
CATALOG_SUFFIX = ".versions.toml"
LOCK_FILE = "gradle.lockfile"
LOCAL = "mavenLocal()"
BUILT_IN = {"mavenCentral": "https://repo.maven.apache.org/maven2", "google": "https://dl.google.com/dl/android/maven2",
            "gradlePluginPortal": "https://plugins.gradle.org/m2", "jcenter": "https://jcenter.bintray.com", "mavenLocal": LOCAL}
DISTRIBUTIONS = "https://services.gradle.org/distributions"
COORDINATES = re.compile(r"([A-Za-z][\w.-]*):([\w.-]+)(?::([^:@\s]*))?(?::[\w.-]*)?(?:@\w+)?")
OF_THE_PROJECT = re.compile(r"\b(?:project|files|fileTree|gradleApi|gradleTestKit|gradleKotlinDsl|localGroovy|testFixtures)\s*\(|\bprojects\.")
UPLOADS = {"publishing", "uploadArchives", "publications"}
FIX = "write one exact version, e.g. 1.2.3"
FIX_UNREAD = ("write the package and one version where the check can read them: a string, a property, the version catalog, "
              "or have a person accept it in a decision")
COMMAND = re.compile(r"\bgradlew?\b.*\s(?:-I|--init-script)[\s=]+[\"']?(?P<file>[^\s\"']+)")
COMMAND_FINDING = ("a command runs Gradle with a script the project does not hold, which can add repositories",
                   "commit the script, or declare the repository in the settings file and the tailoring")


def _of_the_build(name: str) -> bool:
    """Kotlin code that belongs to the build, and may hold the versions."""
    return name.endswith(".kt") and any(f"/{folder}/" in f"/{name}" for folder in ("buildSrc", "build-logic"))


def reads(check: str, name: str, path: str = "") -> bool:
    if check == "toolchain":
        return name == WRAPPER
    return (name.endswith(BUILD_SUFFIXES + (CATALOG_SUFFIX,)) or _of_the_build(path) or name in ("gradle.properties", WRAPPER)
            or (check == "pinned-versions" and name == LOCK_FILE))


def version_form(version: str | None) -> str:
    """How a Gradle version is written. A bare one can only move when another package of the build asks for more."""
    if not version:
        return "none"
    if "$" in version:
        return "property"
    version = version.split("!!", 1)[0]
    if version.endswith("+") or version.startswith("latest.") or version.upper().endswith("-SNAPSHOT"):
        return "floating"
    if version[0] in "[(]":
        return "exact" if re.fullmatch(r"\[[^,\[\]()]+\]", version) else "range"
    return "plain"


@dataclass(frozen=True)
class Repository:
    source: Source
    filtered: bool
    exclusive: bool
    scope: str              # settings, plugins, buildscript, all or project
    file: str


class Gradle:
    name = "gradle"

    def __init__(self, project: Project):
        self.files = project
        self.builds = project.matching(lambda n: n.endswith(BUILD_SUFFIXES))
        self.settings = [n for n in self.builds if posixpath.basename(n) in SETTINGS]
        self.catalogs = project.matching(lambda n: n.endswith(CATALOG_SUFFIX)) if self.builds else []
        self.wrappers = project.matching(lambda n: n == WRAPPER)
        self.values_files = project.matching(lambda n: n == "gradle.properties") if self.builds else []
        self.constants = [n for n in project.matching(lambda n: n.endswith(".kt")) if _of_the_build(n)] if self.builds else []
        self._scripts: dict = {}
        self._tomls: dict = {}
        self._values: dict | None = None
        self._deps: list | None = None
        self._repositories: list | None = None
        self._unread: list = []
        self._uses: dict[str, set] = {}         # package -> build files that use it

    def present(self) -> bool:
        return bool(self.builds)

    def script(self, name: str) -> Script:
        if name not in self._scripts:
            self._scripts[name] = Script(name, self.files.text(name))
        return self._scripts[name]

    def toml(self, name: str) -> Toml:
        if name not in self._tomls:
            self._tomls[name] = Toml(name, self.files.text(name))
        return self._tomls[name]

    # ------------------------------------------------------------------------ values of names

    def values(self) -> dict[str, dict[str, list[str]]]:
        """Every string given to a name, by file. Names are compared by their last part."""
        if self._values is None:
            self._values = {name: {k.rsplit(".", 1)[-1]: [v] for k, v in self.files.properties(name).items()} for name in self.values_files}
            for name in self.builds + self.constants:
                code = Script(name, self.files.text(name)).code if name in self.constants else self.script(name).code
                found: dict[str, list[str]] = {}
                quoted = r"""\s*\(?\s*(?:"([^"\n]*)"|'([^'\n]*)')"""
                for pattern in (r"\b(\w+)\s*(?::\s*String\s*)?=(?!=)" + quoted, r"""\b(?!group\b|name\b|version\b|module\b)(\w+)\s*:""" + quoted,
                                r"""\b(?:extra|ext|set)\s*[\[(]\s*["'](\w+)["']\s*(?:\]\s*=|,)""" + quoted, r"\bval\s+(\w+)\s+by\s+extra" + quoted):
                    for key, double, single in re.findall(pattern, code):
                        text = double or single
                        if text not in found.setdefault(key, []):
                            found[key].append(text)
                self._values[name] = found
        return self._values

    def lookup(self, name: str, file: str) -> list[str]:
        """The values a name can have in a file: those written there, or else above it, or else anywhere."""
        last = re.sub(r"\.(?:get|toString)$", "", name).rsplit(".", 1)[-1]
        values, up = self.values(), folders_up(folder_of(file))
        groups = [[file], [f for f in values if folder_of(f) in up and f != file], list(values)]
        for group in groups:
            hits = [v for f in group for v in values.get(f, {}).get(last, [])]
            if hits:
                return list(dict.fromkeys(hits))
        return []

    def expand(self, text: str, file: str, depth: int = 0) -> list[str]:
        """A string with its names replaced, once for every value they can have. A name without a value stays."""
        match = re.search(r"\$\{([\w.]+)(?:\(\))?\}|\$(\w+)", text)
        values = self.lookup(match.group(1) or match.group(2), file) if match and depth < 6 else []
        if not values:
            return [text.replace("\0", "$")]
        return list(dict.fromkeys(v for value in values for v in self.expand(text.replace(match.group(0), value), file, depth + 1)))

    # ------------------------------------------------------------------------ version catalogs

    def _catalog_for(self, accessor: str, file: str) -> str | None:
        """The catalog an accessor such as `libs` names: by its file name, the nearest one above."""
        hits = [c for c in self.catalogs if posixpath.basename(c)[:-len(CATALOG_SUFFIX)] == accessor]
        near = [c for f in folders_up(folder_of(file)) for c in hits if folder_of(c) in (f, joined(f, "gradle"))]
        return next(iter(near + hits), None)

    @staticmethod
    def _dotted(alias: str) -> str:
        return re.sub(r"[-_]", ".", alias).lower()

    def _entry(self, catalog: str, table: str, accessor: str) -> tuple[str, object] | None:
        entries = self.toml(catalog).tables.get(table, {})
        return next(((k, v) for k, v in entries.items() if self._dotted(k) == self._dotted(accessor)), None)

    def _from_catalog(self, catalog: str, table: str, alias: str, entry) -> Dependency:
        toml = self.toml(catalog)
        where = f"{catalog}:{toml.lines.get((table, alias), 1)}"
        if isinstance(entry, str):
            name, _, version = entry.rpartition(":") if table == "plugins" or entry.count(":") > 1 else (entry, "", None)
        else:
            name = entry.get("id") or entry.get("module") or f"{entry.get('group')}:{entry.get('name')}"
            version = entry.get("version")
        if isinstance(version, dict) and version.get("ref"):
            ref = version["ref"]
            version = toml.tables.get("versions", {}).get(ref) or f"${{{ref}}}"
            where = f"{where} (version at {catalog}:{toml.lines.get(('versions', ref), 1)})"
        if isinstance(version, dict):
            version = next((version[k] for k in ("strictly", "require", "prefer") if version.get(k)), None)
        form = version_form(version)
        return Dependency("plugin" if table == "plugins" else "package", str(name), version, "managed" if form == "none" else form, where)

    def _used(self, accessor: str, file: str) -> list[Dependency] | None:
        """The declarations behind `libs.x`, `libs.bundles.x` or `libs.plugins.x`; None when it is not one of them."""
        first, _, rest = accessor.partition(".")
        catalog = self._catalog_for(first, file)
        if not catalog or not rest:
            return None
        rest = re.sub(r"\.(?:get|asProvider|asLibraryDependency)$", "", rest)
        table, alias = "libraries", rest
        for prefix in ("bundles", "plugins"):
            if rest.startswith(prefix + "."):
                table, alias = prefix, rest[len(prefix) + 1:]
        hit = self._entry(catalog, table, alias)
        if hit is None:
            return None
        if table != "bundles":
            return [self._from_catalog(catalog, table, *hit)]
        members = [self._entry(catalog, "libraries", str(name)) for name in hit[1] if isinstance(hit[1], list)]
        return [self._from_catalog(catalog, "libraries", *m) for m in members] if members and all(members) else None

    # ------------------------------------------------------------------------ dependencies

    def dependencies(self) -> list[Dependency]:
        if self._deps is None:
            found: list[Dependency] = []
            for name in self.builds:
                read_in = []
                for block in self.script(name).top.iter():
                    if block.name.rsplit(".", 1)[-1] in ("dependencies", "constraints") and not UPLOADS & set(block.path()):
                        read_in.append((block.start, block.end))
                        found += self._in_dependencies(block, "plugin-package" if "buildscript" in block.path() else "package")
                    elif block.name == "plugins":
                        read_in.append((block.start, block.end))
                        found += self._in_plugins(block)
                found += self._elsewhere(name, read_in)
            merged: dict = {}
            for dep in found:
                merged.setdefault((dep.kind, dep.name, dep.version, dep.where), dep)
            self._deps = list(merged.values())
        return self._deps

    def _note(self, dep: Dependency, file: str) -> Dependency:
        self._uses.setdefault(dep.name, set()).add(file)
        scope = {"plugin": "plugins", "plugin-package": "buildscript"}.get(dep.kind, "project")
        dep.sources = [r.source.key for r in self.effective(file, scope)]
        return dep

    def _in_dependencies(self, block: Block, kind: str) -> list[Dependency]:
        out, file = [], block.source.name
        for st in block.statements():
            inner = st.inner()
            if st.word in ("constraints", "modules", "components", "attributesSchema", "artifactTypes", "registerTransform"):
                continue                    # constraints is read as a block of its own, the others add no package
            if st.word in ("if", "else") and inner is not None:
                out += self._in_dependencies(inner, kind)
                continue
            if re.match(r"(?:val|var|def|import)\b", st.text):
                continue                    # its value is read where it is used
            found = self._packages(st, kind)
            if found is None and not OF_THE_PROJECT.search(st.head):
                self._unread.append(Finding("SEC-S1", f"{file}:{st.line}", f"declaration not read: {st.shown()}", FIX_UNREAD, st.shown()))
            out += [self._note(d, file) for d in found or []]
        return out

    def _packages(self, st: Statement, kind: str) -> list[Dependency] | None:
        """The packages a statement declares, or None when it holds none this reader can make out."""
        file, head, found = st.block.source.name, st.head, []
        rich = self._rich(st)
        for offset, text in strings(head):
            for value in self.expand(text, file):
                match = COORDINATES.fullmatch(value)
                if match:
                    line = st.line + head.count("\n", 0, offset)
                    found.append(self._package(kind, f"{match.group(1)}:{match.group(2)}", rich or match.group(3), f"{file}:{line}"))
        found += self._named(st, kind, rich)
        mask = re.sub(r"""(["']).*?\1""", '""', head)
        for name in re.findall(r"(?<![\w.])([A-Za-z_]\w*(?:\.\w+)+)", mask):
            found += self._used(name, file) or []
            for value in (v for raw in self.lookup(name, file) for v in self.expand(raw, file)):
                match = COORDINATES.fullmatch(value)
                if match and match.group(3):
                    found.append(self._package(kind, f"{match.group(1)}:{match.group(2)}", match.group(3), f"{file}:{st.line}"))
        kotlin = re.search(r"""\bkotlin\(\s*["']([\w-]+)["']\s*(?:,\s*["']([^"']+)["'])?""", head)
        if kotlin:
            found.append(self._package(kind, f"org.jetbrains.kotlin:kotlin-{kotlin.group(1)}", kotlin.group(2), f"{file}:{st.line}"))
        return found or None

    @staticmethod
    def _package(kind: str, name: str, version: str | None, where: str) -> Dependency:
        """Without a version a platform or a constraint gives it: Gradle refuses the build otherwise."""
        form = version_form(version)
        return Dependency(kind, name, version or None, "managed" if form == "none" else form, where)

    def _named(self, st: Statement, kind: str, rich: str | None) -> list[Dependency]:
        """`group: 'a', name: 'b', version: 'c'`, in Groovy or Kotlin, one or more in a statement."""
        file, out, parts = st.block.source.name, [], {}
        for key, double, single, word in re.findall(r"""\b(group|name|version)\s*[:=]\s*(?:"([^"]*)"|'([^']*)'|([\w.]+))""", st.head):
            if key in parts:
                out.append(parts)
                parts = {}
            parts[key] = double or single or f"${{{word}}}"
        out.append(parts)
        return [self._package(kind, f"{p['group']}:{p['name']}", version, f"{file}:{st.line}") for p in out if "group" in p and "name" in p
                for version in (self.expand(rich or p["version"], file) if rich or p.get("version") else [None])]

    def _rich(self, st: Statement) -> str | None:
        """The version a block gives: `version { strictly("1.2") }`, or a package marked as changing."""
        inner = st.inner()
        if inner is None:
            return None
        code = st.block.source.code[inner.start:inner.end]
        if re.search(r"\b(?:isChanging|changing)\s*=\s*true", code):
            return "latest.changing"
        for word in ("strictly", "require", "prefer"):
            match = re.search(rf"""\b{word}\s*\(?\s*["']([^"']+)["']""", code)
            if match:
                return self.expand(match.group(1), st.block.source.name)[0]
        return None

    def _in_plugins(self, block: Block) -> list[Dependency]:
        out, file = [], block.source.name
        for st in block.statements():
            accessor = re.search(r"\balias\s*\(?\s*([\w.]+)", st.text)
            named = re.search(r"""\b(id|kotlin)\s*\(?\s*["']([\w.-]+)["']\s*\)?(?:\s*\.?version\s*\(?\s*(?:["']([^"']+)["']|([\w.]+)))?""", st.text)
            if accessor:
                found = self._used(accessor.group(1), file)
            elif named:
                name = ("org.jetbrains.kotlin." if named.group(1) == "kotlin" else "") + named.group(2)
                written = named.group(3) or (f"${{{named.group(4)}}}" if named.group(4) else None)
                found = [self._package("plugin", name, v, f"{file}:{st.line}") for v in (self.expand(written, file) if written else [None])]
                found = [d for d in found if d.version or "." in d.name and not d.name.startswith("org.gradle.")]
            elif re.fullmatch(r"`?[\w-]+`?(?:\s*\(\s*\))?", st.text):
                found = []                  # a plugin of Gradle itself
            else:
                found = None
            if found is None:
                self._unread.append(Finding("SEC-S1", f"{file}:{st.line}", f"plugin not read: {st.shown()}", FIX_UNREAD, st.shown()))
            out += [self._note(d, file) for d in found or []]
        return out

    def _elsewhere(self, name: str, read_in: list[tuple[int, int]]) -> list[Dependency]:
        """Packages with a version written outside those blocks: forced versions, catalogs written in code."""
        script, out = self.script(name), []
        for offset, text in strings(script.code):
            if any(start <= offset < end for start, end in read_in):
                continue
            for value in self.expand(text, name):
                match = COORDINATES.fullmatch(value)
                if match and match.group(3) and "/" not in value:
                    out.append(self._note(self._package("package", f"{match.group(1)}:{match.group(2)}", match.group(3), script.where(offset)), name))
        return out

    def unused(self) -> list[str]:
        """Entries of the catalogs no build file uses."""
        used = {re.sub(r" \(version at .*", "", d.where) for d in self.dependencies()}
        return [f"{alias} at {catalog}:{line}" for catalog in self.catalogs for (table, alias), line in self.toml(catalog).lines.items()
                if table in ("libraries", "plugins") and f"{catalog}:{line}" not in used]

    def unread(self) -> list[Finding]:
        """Declarations of packages, plugins and repositories this reader could not make out."""
        self.dependencies(), self.repositories()
        return unique(self._unread)

    # ------------------------------------------------------------------------ SEC-S1

    def pinned(self, variant: str) -> list[Finding]:
        locked = self._lock_problems() if variant == "lock-file" else {}
        out = []
        for dep in self.dependencies():
            if variant == "lock-file" and dep.kind == "package":
                if dep.name in locked:
                    out.append(Finding("SEC-S1", dep.where, f"{dep.name}: {locked[dep.name]}",
                                       "turn on lockAllConfigurations(), run gradle dependencies --write-locks and commit the lock files", dep.name))
            elif dep.form not in PINNED_FORMS:
                out.append(not_fixed(dep, FIX))
        return unique(out + [f for f in self.unread() if f.rule == "SEC-S1"])

    def _lock_problems(self) -> dict[str, str]:
        """The packages without a line in the lock file of a module that uses them."""
        on = any(re.search(r"\b(?:lockAllConfigurations|activateDependencyLocking)\s*\(", self.script(b).mask) for b in self.builds)
        self.dependencies()
        out = {}
        for name, users in self._uses.items():
            if not on:
                out[name] = "no build file turns on dependency locking"
                continue
            for file in sorted(users):
                lock = joined(folder_of(file), LOCK_FILE)
                if posixpath.basename(file).startswith("build.gradle") and name not in self._held(lock):
                    out[name] = f"{lock} holds no version for it"
        return out

    def _held(self, lock: str) -> set[str]:
        if not self.files.has(lock):
            return set()
        lines = [line for line in self.files.text(lock).splitlines() if "=" in line and not line.startswith(("#", "empty="))]
        return {":".join(line.split("=")[0].split(":")[:2]) for line in lines if line.split("=")[0].count(":") == 2}

    # ------------------------------------------------------------------------ repositories

    def repositories(self) -> list[Repository]:
        if self._repositories is None:
            self._repositories = []
            for name in self.builds:
                for block in self.script(name).top.iter():
                    if block.name.rsplit(".", 1)[-1] == "repositories" and not UPLOADS & set(block.path()):
                        self._repositories += self._in_repositories(block, self._scope(block), False)
        return self._repositories

    @staticmethod
    def _scope(block: Block) -> str:
        path = block.path()
        for name, scope in (("pluginManagement", "plugins"), ("buildscript", "buildscript"), ("dependencyResolutionManagement", "settings"),
                            ("allprojects", "all"), ("subprojects", "all"), ("configure", "all")):
            if name in path:
                return scope
        return "project"

    def _in_repositories(self, block: Block, scope: str, exclusive: bool) -> list[Repository]:
        out, file = [], block.source.name
        for st in block.statements():
            inner, word = st.inner(), st.word
            code = st.text
            if word == "exclusiveContent" and inner is not None:
                for child in inner.children:
                    if child.name in ("forRepository", "forRepositories"):
                        out += self._in_repositories(child, scope, True)
                continue
            if word in ("if", "else") and inner is not None:
                out += self._in_repositories(inner, scope, exclusive)
                continue
            urls = self._urls(st)
            if not urls:
                self._unread.append(Finding("SEC-S2", f"{file}:{st.line}", f"repository not read: {st.shown()}",
                                            "write its address where the check can read it, or have a person accept it in a decision", st.shown()))
                continue
            named = re.search(r"""\bname\s*=?\s*["']([^"']+)["']""", code)
            filtered = bool(re.search(r"\bcontent\s*\{[^}]*\b(?:include|exclude)\w+", block.source.mask[st.start:st.start + len(code)]))
            for url in urls:
                key = word if word in BUILT_IN else (named.group(1) if named else re.sub(r"^\w+://([^/]+).*", r"\1", url))
                out.append(Repository(Source(key, url, f"{file}:{st.line}"), filtered, exclusive, scope, file))
        return out

    def _urls(self, st: Statement) -> list[str]:
        file = st.block.source.name
        if st.word in BUILT_IN:
            return [BUILT_IN[st.word]]
        if st.word == "flatDir":
            return ["flatDir: " + ", ".join(t for _, t in strings(st.text))]
        if st.word not in ("maven", "ivy"):
            return []
        code = re.sub(r"\buri\s*\(", "(", st.text)
        match = re.search(r"""\b(?:url|setUrl|maven)\s*=?\s*\(*\s*(?:url\s*=\s*\(*)?\s*(?:"([^"\n]+)"|'([^'\n]+)'|([A-Za-z_][\w.]*))""",
                          re.sub(r"^(?:maven|ivy)\s*\{", "", code))
        if not match:
            return []
        written = match.group(1) or match.group(2) or f"${{{match.group(3)}}}"
        urls = self.expand(written, file)
        return urls if all("$" not in u for u in urls) else []

    def _settings_for(self, file: str) -> str | None:
        return next((s for f in folders_up(folder_of(file)) for s in self.settings if folder_of(s) == f), None)

    def effective(self, file: str, scope: str) -> list[Repository]:
        """The repositories Gradle asks for the packages, or the plugins, of a build file, in order."""
        every, settings = self.repositories(), self._settings_for(file)
        if scope == "plugins":
            own = [r for r in every if r.scope == "plugins" and r.file in (settings, file)]
            portal = Source("gradlePluginPortal", BUILT_IN["gradlePluginPortal"], f"{settings or file}:1")
            return own or [Repository(portal, False, False, "plugins", settings or file)]
        if scope == "buildscript":
            return [r for r in every if r.scope == "buildscript" and r.file == file]
        central = [r for r in every if r.scope == "settings" and r.file == settings]
        mode = re.search(r"\b(?:FAIL_ON_PROJECT_REPOS|PREFER_SETTINGS)\b", self.script(settings).mask) if settings else None
        above = [r for r in every if r.scope == "all" and folder_of(r.file) in folders_up(folder_of(file))]
        own = above + [r for r in every if r.scope == "project" and r.file == file]
        return central if mode or not own else own

    def _scopes(self) -> list[tuple[str, str]]:
        """Each build file with what it takes from repositories: packages, plugins, packages of its build script."""
        self.dependencies()
        kinds = {"plugin": "plugins", "plugin-package": "buildscript"}
        used = {(file, kinds.get(d.kind, "project")) for d in self.dependencies() for file in self._uses.get(d.name, ())}
        return sorted(used)

    def sources(self) -> list[Source]:
        out = [r.source for r in self.repositories()]
        out += [r.source for file, scope in self._scopes() for r in self.effective(file, scope)]
        for name in self.wrappers:
            url = self.files.properties(name).get("distributionUrl", "")
            if url and not norm(url).startswith(DISTRIBUTIONS):
                out.append(Source("Gradle distribution", url, f"{name}:{self.files.line_of(name, 'distributionUrl')}"))
        return list(dict.fromkeys(out))

    def source_findings(self) -> list[Finding]:
        out = [Finding("SEC-S2", s.where, "mavenLocal() takes packages from the machine that builds", "remove it", LOCAL)
               for s in self.sources() if s.url == LOCAL]
        for name in self.builds:
            code = self.script(name).code
            for match in re.finditer(r"""\bfrom\s*[:=(]?\s*(?:uri\()?\s*["'](https?://[^"']+)["']""", code):
                out.append(Finding("SEC-S2", self.script(name).where(match.start()), f"the build runs a script from {match.group(1)}",
                                   "commit the script", match.group(1)))
        for file, scope in self._scopes():
            repositories = list({norm(r.source.url): r for r in self.effective(file, scope)}.values())
            if not repositories:
                out.append(Finding("SEC-S2", f"{file}:1", "no repository found for its packages in the files this check reads",
                                   "declare the repositories in dependencyResolutionManagement, in the settings file", file))
            shared = [r for r in repositories if not r.exclusive]
            open_ones = [r for r in shared[:-1] if not r.filtered]
            if len(repositories) > 1 and open_ones:
                names = ", ".join(r.source.key for r in repositories)
                out.append(Finding("SEC-S4", open_ones[0].source.where, f"{len(repositories)} repositories ({names}): "
                                   f"{', '.join(r.source.key for r in open_ones)} can serve any package before the next one is asked",
                                   "use one repository, or say with exclusiveContent or content filters which groups each one serves", names))
        return unique(out + [f for f in self.unread() if f.rule == "SEC-S2"])

    # ------------------------------------------------------------------------ SEC-S5 and licenses

    def toolchain(self, _tail: Tailoring) -> list[Finding]:
        return wrapper_findings(self.files, self.wrappers, self.builds, "Gradle", "gradlew", "gradle wrapper")

    def cache(self, given: str | None) -> Path:
        return Path(given or Path.home() / ".gradle" / "caches" / "modules-2" / "files-2.1")

    def license(self, dep: Dependency, cache: Path) -> str:
        if dep.form not in ("plain", "exact"):
            return "not read (version not in the project)" if dep.form == "managed" else "not read (version not fixed)"
        version = dep.version.split("!!", 1)[0].strip("[]")
        name = f"{dep.name}:{dep.name}.gradle.plugin" if dep.kind == "plugin" else dep.name
        group, artifact = name.split(":", 1)
        return pom_license(lambda g, a, v: next(iter(sorted(cache.joinpath(g, a, v).glob("*/*.pom"))), None), group, artifact, version)
