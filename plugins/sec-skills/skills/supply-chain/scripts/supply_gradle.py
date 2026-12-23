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
from supply_text import Block, Script, Statement, Toml, arguments, closing, strings
from supply_values import Values

WRAPPER = "gradle-wrapper.properties"
BUILD_SUFFIXES = (".gradle", ".gradle.kts")
SETTINGS = ("settings.gradle", "settings.gradle.kts")
CATALOG_SUFFIX = ".versions.toml"
LOCK_FILE = "gradle.lockfile"
LOCAL = "mavenLocal()"
SCOPES = {"plugin": "plugins", "plugin-package": "buildscript"}
BUILT_IN = {"mavenCentral": "https://repo.maven.apache.org/maven2", "google": "https://dl.google.com/dl/android/maven2",
            "gradlePluginPortal": "https://plugins.gradle.org/m2", "jcenter": "https://jcenter.bintray.com", "mavenLocal": LOCAL}
DISTRIBUTIONS = "https://services.gradle.org/distributions"
COORDINATES = re.compile(r"([A-Za-z][\w.-]*):([\w.-]+)(?::([^:@\s]*))?(?::[\w.-]*)?(?:@\w+)?")
LOCAL_CALLS = {"project", "files", "fileTree", "gradleApi", "gradleTestKit", "gradleKotlinDsl", "localGroovy", "embeddedKotlin"}
WRAPPERS = {"platform", "enforcedPlatform", "testFixtures", "variantOf", "create", "listOf", "setOf", "arrayOf", "module", "constraint"}
OUTSIDE = re.compile(r"\b(?:(force|useModule|useTarget|mavenBom)|(useVersion)|dependencies\.(add|\w*(?:mplementation|pi|nly|lasspath|rocessor)))\b\s*(?=[(\"'\w])")
UPLOADS = {"publishing", "uploadArchives", "publications"}
FIX = "write one exact version, e.g. 1.2.3"
FIX_UNREAD = ("write the package and one version where the check can read them: a string, a property, the version catalog, "
              "or have a person accept it in a decision")
COMMAND = re.compile(r"\bgradlew?\b[^;&|]*\s(?:-I|--init-script)[\s=]+[\"']?(?P<file>[^\s\"']+)")
COMMAND_FINDING = ("a command runs Gradle with a script the project does not hold, which can add repositories",
                   "commit the script, or declare the repository in the settings file and the tailoring")


def _of_the_build(name: str) -> bool:
    """Code that belongs to the build: it may hold the versions, and add packages and repositories."""
    return name.endswith((".kt", ".java", ".groovy")) and any(f"/{folder}/" in f"/{name}" for folder in ("buildSrc", "build-logic"))


def reads(check: str, name: str, path: str = "") -> bool:
    if check == "toolchain":
        return name in (WRAPPER, "gradlew", "gradlew.bat") or name.endswith(BUILD_SUFFIXES)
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
        self.code = [n for n in project.matching(lambda n: n.endswith((".kt", ".java", ".groovy"))) if _of_the_build(n)] if self.builds else []
        self._scripts: dict = {}
        self._tomls: dict = {}
        self._values: Values | None = None
        self._deps: list | None = None
        self._repositories: list | None = None
        self._unread: list = []
        self._uses: set = set()                 # (kind, package, build file that uses it)
        self._applied: list | None = None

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

    def values(self) -> Values:
        if self._values is None:
            self._values = Values()
            for name in self.values_files:
                self._values.read_properties(name, self.files.properties(name))
            for name in self.builds + self.code:
                self._values.read_script(self.script(name))
        return self._values

    def lookup(self, expression: str, file: str) -> list[str]:
        """The values of a name, or of a version of a catalog: `libs.versions.core.get()`."""
        accessor = re.fullmatch(r"(\w+)\.versions\.([\w.]+?)(?:\.(?:get|asProvider)(?:\(\))?)*", expression.strip())
        catalog = self._catalog_for(accessor.group(1), file) if accessor else None
        hit = self._entry(catalog, "versions", accessor.group(2)) if catalog else None
        if hit is not None:
            return [self._written(hit[1]) or "${?}"]
        return self.values().lookup(expression, file)

    def expand(self, text: str, file: str, depth: int = 0) -> list[str]:
        """A string with its names replaced, once for every value they can have. A name without a value stays, as `${name}`."""
        match = re.search(r"\$\{([^}]*)\}|\$([\w.]*\w)", text)
        if not match:
            return [text.replace("\0", "$").replace("\1", "$")]
        expression = match.group(1) if match.group(1) is not None else match.group(2)
        values = self.lookup(expression, file) if depth < 6 else []
        if match.group(2) and not values and "." in expression:         # Kotlin's "$v.x" is v, then ".x"
            first, _, rest = expression.partition(".")
            values = [f"{v}.{rest}" for v in self.lookup(first, file)]
        if not values:
            values = ["\1{" + (re.sub(r"[^\w.]", "", expression) or "?") + "}"]
        return list(dict.fromkeys(v for value in values
                                  for v in self.expand(text[:match.start()] + value + text[match.end():], file, depth + (match.group(0) in value or 1))))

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
        version = self._written(version)
        form = version_form(version)
        return Dependency("plugin" if table == "plugins" else "package", str(name), version, "managed" if form == "none" else form, where)

    @staticmethod
    def _written(version) -> str | None:
        """The version a rich version asks for."""
        return next((version[k] for k in ("strictly", "require", "prefer") if version.get(k)), None) if isinstance(version, dict) else version

    def _used(self, accessor: str, file: str) -> list[Dependency] | None:
        """The declarations behind `libs.x`, `libs.bundles.x` or `libs.plugins.x`; None when it is not one of them."""
        first, _, rest = accessor.partition(".")
        catalog = self._catalog_for(first, file)
        if not catalog or not rest:
            return None
        rest = re.sub(r"(?:\.(?:get|asProvider|asLibraryDependency)(?:\(\))?)+$", "", rest)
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
        self._uses.add((dep.kind, dep.name, file))
        scope = SCOPES.get(dep.kind, "project")
        dep.sources = [r.source.key for r in self.effective(self._roots(file)[0] if scope == "project" else file, scope)]
        return dep

    def _file_of(self, block: Block) -> str:
        """The build file a block speaks for: `project(':a') { }` speaks for the module, wherever it is written."""
        file = block.source.name
        while block is not None:
            named = re.match(r"""project\s*\(\s*["']:?([\w:.-]+)["']""", block.header)
            if named:
                folder = joined(folder_of(file), named.group(1).replace(":", "/"))
                return next((b for b in self.builds if folder_of(b) == folder and posixpath.basename(b).startswith("build.gradle")),
                            joined(folder, "build.gradle"))
            block = block.parent
        return file

    def _in_dependencies(self, block: Block, kind: str) -> list[Dependency]:
        out, file, target = [], block.source.name, self._file_of(block)
        for st in block.statements():
            if st.word in ("constraints", "modules", "components", "attributesSchema", "artifactTypes", "registerTransform"):
                continue                    # constraints is read as a block of its own, the others add no package
            if st.word in ("if", "else"):
                for inner in st.inners():
                    out += self._in_dependencies(inner, kind)
                if not st.inners():
                    out += self._declared(st, re.sub(r"^(?:if\s*\([^\n]*?\)|else)\s*", "", st.head), kind, target)
                continue
            if re.match(r"(?:val|var|def|import)\b", st.text) or re.match(r"[\w.]+\s*=(?!=)", st.text):
                continue                    # its value is read where it is used
            out += self._declared(st, st.head, kind, target)
        return out

    def _declared(self, st: Statement, code: str, kind: str, target: str) -> list[Dependency]:
        """The packages of `configuration arguments`. An argument that cannot be read is a finding."""
        call = re.match(r"""(?:[A-Za-z_][\w.]*|["'][\w-]+["'])(?:<\w+>)?\s*(\(?)""", code)
        if not call:
            return self._cannot_read(st, "declaration", code) or []
        given = code[call.end():closing(code, call.end() - 1) - 1] if call.group(1) else code[call.end():]
        parts = arguments(given)
        if st.word.rsplit(".", 1)[-1] == "add" or (parts and re.match(r"""add\s*\(""", code)):
            parts = parts[1:]
        found = self._packages(parts, st, kind)
        if found is None or not parts:
            return self._cannot_read(st, "declaration", code) or []
        return [self._note(d, target) for d in found]

    def _cannot_read(self, st: Statement, what: str, code: str) -> None:
        shown = " ".join(code.split())[:80]
        self._unread.append(Finding("SEC-S1", f"{st.block.source.name}:{st.line}", f"{what} not read: {shown}", FIX_UNREAD, shown))

    def _packages(self, parts: list[str], st: Statement, kind: str) -> list[Dependency] | None:
        """The packages of some arguments, or None when one of them is something this reader cannot make out."""
        named, out = {}, []
        for part in parts:
            pair = re.match(r"(\w+)\s*(?::|=(?!=))\s*(.+)$", part, re.DOTALL)
            if pair:
                named[pair.group(1)] = pair.group(2)
                continue
            found = self._package_in(part, st, kind)
            if found is None:
                return None
            out += found
        if "group" in named or "name" in named:
            if not {"group", "name"} <= set(named):
                return None
            names = [f"{g}:{n}" for g in self._texts(named["group"], st) for n in self._texts(named["name"], st)]
            versions = [self._rich(st)] if self._rich(st) else self._texts(named["version"], st) if "version" in named else [None]
            out += [self._package(kind, name, v, st) for name in names for v in versions]
        return out

    def _texts(self, expression: str, st: Statement) -> list[str]:
        """The values of a string or of a name."""
        first = next(strings(expression), None) if expression[:1] in "\"'" else None
        return self.expand(first[1] if first else f"${{{expression}}}", st.block.source.name)

    def _package_in(self, part: str, st: Statement, kind: str) -> list[Dependency] | None:
        file, rich = st.block.source.name, self._rich(st)
        if part[0] in "\"'":
            found = [self._coordinates(v, rich, kind, st, part) for v in self._texts(part, st)]
            return None if None in found else found
        if part[0] == "[":
            return self._packages(arguments(part[1:-1]), st, kind)
        call = re.match(r"([A-Za-z_][\w.]*)\s*\(", part)
        name = call.group(1).rsplit(".", 1)[-1] if call else ""
        given = part[call.end():closing(part, call.end() - 1) - 1] if call else ""
        if name in LOCAL_CALLS or part.startswith("projects."):
            return []
        if name in WRAPPERS and given:
            return self._packages(arguments(given), st, kind)
        if name == "kotlin" and given:
            words = [self._texts(a.split("=", 1)[-1].strip(), st)[0] for a in arguments(given)]
            return [self._package(kind, f"org.jetbrains.kotlin:kotlin-{words[0]}", rich or (words[1] if len(words) > 1 else None), st)]
        used = self._used(part, file)
        if used is not None:
            return [self._package(kind, d.name, rich, st) for d in used] if rich else used
        if re.fullmatch(r"[A-Za-z_][\w.]*(?:\[[^\]]*\])?(?:\(\))?", part):
            values = [v for raw in self.lookup(part, file) for v in self.expand(raw, file)]
            found = [self._coordinates(v, rich, kind, st, part) for v in values]
            return found if found and None not in found else None
        return None

    def _coordinates(self, value: str, rich: str | None, kind: str, st: Statement, part: str) -> Dependency | None:
        match = COORDINATES.fullmatch(value)
        if not match:
            return None
        line = st.line + max(st.text.count("\n", 0, st.text.find(part)), 0)
        return self._package(kind, f"{match.group(1)}:{match.group(2)}", rich or ("${?}" if match.group(3) == "" else match.group(3)), st, line)

    @staticmethod
    def _package(kind: str, name: str, version: str | None, st: Statement, line: int = 0) -> Dependency:
        """Without a version a platform or a constraint gives it: Gradle refuses the build otherwise."""
        form = version_form(version)
        return Dependency(kind, name, version or None, "managed" if form == "none" else form, f"{st.block.source.name}:{line or st.line}")

    def _rich(self, st: Statement) -> str | None:
        """The version a block gives: `version { strictly("1.2") }`, or a package marked as changing."""
        inner = st.inner()
        if inner is None:
            return None
        code = st.block.source.code[inner.start:inner.end]
        if re.search(r"\b(?:isChanging|changing)\s*=\s*true", code):
            return "latest.changing"
        for word in ("strictly", "require", "prefer"):
            match = re.search(rf"\b{word}\b\s*(\(?)", code)
            if match:
                given = code[match.end():closing(code, match.end() - 1) - 1] if match.group(1) else code[match.end():].split("\n")[0]
                return self._texts(given.strip(" ;}"), st)[0]
        return None

    def _in_plugins(self, block: Block) -> list[Dependency]:
        out, file = [], block.source.name
        for st in block.statements():
            accessor = re.search(r"\balias\s*\(?\s*([\w.]+)", st.text)
            named = re.search(r"""\b(id|kotlin)\s*\(?\s*["']([\w.-]+)["']\s*\)?(?:\s*\.?version\s*\(?\s*(?:["']([^"']+)["']|([\w.]+(?:\(\))?)))?""", st.text)
            if accessor:
                found = self._used(accessor.group(1), file)
            elif named:
                name = ("org.jetbrains.kotlin." if named.group(1) == "kotlin" else "") + named.group(2)
                written = named.group(3) or (f"${{{named.group(4)}}}" if named.group(4) else None)
                found = [self._package("plugin", name, v, st) for v in (self.expand(written, file) if written else [None])]
                found = [d for d in found if d.version or "." in d.name and not d.name.startswith("org.gradle.")]
            elif re.fullmatch(r"`?[\w-]+`?(?:\s*\(\s*\))?", st.text):
                found = []                  # a plugin of Gradle itself
            else:
                found = None
            if found is None:
                self._cannot_read(st, "plugin", st.head)
            out += [self._note(d, file) for d in found or []]
        return out

    def _elsewhere(self, name: str, read_in: list[tuple[int, int]]) -> list[Dependency]:
        """Packages and versions given outside those blocks: `force`, `useVersion`, `mavenBom`, `dependencies.add`."""
        script, out = self.script(name), []
        for match in OUTSIDE.finditer(script.mask):
            if any(start <= match.start() < end for start, end in read_in):
                continue
            block = next(b for b in reversed(list(script.top.iter())) if b.start <= match.start() < b.end)
            at = match.end()
            end = closing(script.code, at) if script.code[at] == "(" else (script.code.find("\n", at) + 1 or len(script.code) + 1) - 1
            code = script.code[match.start():end].rstrip(" ;}")
            st = Statement(block, match.start(), code)
            if match.group(2):
                versions = self._texts(code[len("useVersion"):].strip(" ()"), st)
                out += [self._note(self._package("package", "(a version set by useVersion)", v, st), name) for v in versions]
            else:
                out += self._declared(st, code, "package", self._file_of(block))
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
        for kind, name, file in sorted(self._uses):
            if kind == "package" and not on:
                out[name] = "no build file turns on dependency locking"
            elif kind == "package":
                lock = joined(folder_of(file), LOCK_FILE)
                if posixpath.basename(file).startswith("build.gradle") and ":" in name and name not in self._held(lock):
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
                for branch in st.inners():
                    out += self._in_repositories(branch, scope, exclusive)
                continue
            urls = self._urls(st)
            if not urls:
                self._unread.append(Finding("SEC-S2", f"{file}:{st.line}", f"repository not read: {st.shown()}",
                                            "write its address where the check can read it, or have a person accept it in a decision", st.shown()))
                continue
            named = re.search(r"""\bname\s*=?\s*["']([^"']+)["']""", code)
            filtered = bool(re.search(r"\bcontent\s*\{[^}]*\binclude\w+", block.source.mask[st.start:st.start + len(code)]))
            for url in urls:
                key = word if word in BUILT_IN else (named.group(1) if named else re.sub(r"^\w+://([^/]+).*", r"\1", url))
                out.append(Repository(Source(key, url, f"{file}:{st.line}"), filtered, exclusive, scope, self._file_of(block)))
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

    # ------------------------------------------------------------------------ scripts that others apply

    def applied(self) -> list[tuple[str, str, str]]:
        """(script, the build file that applies it, `project` or `all`): `apply from:` and the convention plugins of the build."""
        if self._applied is None:
            self._applied = []
            for name in self.builds:
                script = self.script(name)
                for match in re.finditer(r"""\bfrom\s*[:=(]?\s*(?:[\w.]*\(\s*)*["']([^"']+\.gradle(?:\.kts)?)["']""", script.code):
                    target = self._target(name, match.group(1))
                    block = next(b for b in reversed(list(script.top.iter())) if b.start <= match.start() < b.end)
                    if target:
                        self._applied.append((target, self._file_of(block), "all" if self._scope(block) == "all" else "project"))
            for plugin in (b for b in self.builds if "/src/main/" in f"/{b}"):
                named = re.escape(posixpath.basename(plugin).split(".gradle")[0])
                used = re.compile(rf"""(?:\bid\b|\bplugin\b)\s*[:=(]*\s*["'](?:[\w.-]+\.)?{named}["']|`{named}`""")
                self._applied += [(plugin, b, "project") for b in self.builds if b != plugin and used.search(self.script(b).code)]
        return self._applied

    def _target(self, file: str, written: str) -> str | None:
        path = re.sub(r"^\$(?:\{[^}]*\}|\w+(?:\.\w+)*)/?", "", written)
        return None if "$" in path or "://" in path else next(
            (c for folder in folders_up(folder_of(file)) for c in [joined(folder, path)] if c in self.builds), None)

    def _roots(self, file: str) -> list[str]:
        """The build files a script speaks for: those that apply it, or itself."""
        seen, todo, out = {file}, [file], []
        while todo:
            one = todo.pop()
            above = [by for script, by, _ in self.applied() if script == one]
            out += [] if above else [one]
            todo += [a for a in above if a not in seen]
            seen.update(above)
        return sorted(set(out)) or [file]

    def _with_applied(self, file: str) -> set[str]:
        """A build file and the scripts it applies, one through the other."""
        out, todo = {file}, [file]
        while todo:
            one = todo.pop()
            more = [script for script, by, scope in self.applied() if by == one and scope == "project" and script not in out]
            out.update(more)
            todo += more
        return out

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
        up, mine = folders_up(folder_of(file)), self._with_applied(file)
        for_all = {s for script, by, how in self.applied() if how == "all" and folder_of(by) in up for s in self._with_applied(script)}
        above = [r for r in every if (r.scope == "all" and folder_of(r.file) in up) or (r.scope == "project" and r.file in for_all)]
        own = above + [r for r in every if r.scope in ("project", "all") and r.file in mine and r not in above]
        return central if mode or not own else own

    def _scopes(self) -> list[tuple[str, str]]:
        """Each build file with what it takes from repositories: packages, plugins, packages of its build script."""
        self.dependencies()
        return sorted({(root, SCOPES.get(kind, "project")) for kind, _, file in self._uses
                       for root in (self._roots(file) if kind not in SCOPES else [file])})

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
        out += self._in_build_code()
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

    def _in_build_code(self) -> list[Finding]:
        """Code of the build that adds repositories: it is not a build file, and this reader does not follow it."""
        out = []
        for name in self.code:
            script = self.script(name)
            used = re.search(r"\b(?:repositories|getRepositories)\b", script.mask)
            if used and re.search(r"\bmaven\s*[({]|\bivy\s*[({]|\bmavenLocal\b|\bflatDir\b", script.mask):
                out.append(Finding("SEC-S2", script.where(used.start()), "code of the build adds repositories, which this check does not read",
                                   "declare them in the settings file, with FAIL_ON_PROJECT_REPOS, or have a person accept it in a decision", name))
        return out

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
