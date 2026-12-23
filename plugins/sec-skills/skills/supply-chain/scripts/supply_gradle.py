"""Gradle: what the build files and the version catalogs declare, from which repositories, and the Gradle that builds them.

The build files are read, not run. A declaration that cannot be read is reported as such by the checks.
"""

from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, replace
from pathlib import Path

from sec_common import Finding, NotRun, Tailoring
from supply_maven import pom_license, wrapper_findings
from supply_model import (PINNED_FORMS, Dependency, Project, Source, folder_of, folders_up, joined, norm, not_fixed, unique,
                          without_secrets)
from supply_text import Block, Script, Statement, Toml, arguments, closing, short, strings, without_strings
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
OUTSIDE = re.compile(r"\b(?:(force|useModule|useTarget|mavenBom)|(useVersion)"
                     r"|(?:dependencies|getDependencies\(\))\.(add|create|\w*(?:mplementation|pi|nly|lasspath|rocessor)))\b\s*(?=[(\"'\w])")
REPOSITORY = re.compile(r"(?<![\w.])((?:\w+\.)*)(?:repositories|getRepositories\(\))\.(maven|ivy|flatDir|exclusiveContent|add(?:First|Last|All)?|mavenCentral|google"
                        r"|gradlePluginPortal|jcenter|mavenLocal)\b")
APPLY = re.compile(r"\bapply\s*(?:\(\s*|\{[^{}]*?)?\bfrom\b\s*[:=(]?\s*")
APPLY_MORE = re.compile(r"""\bapply\s*\(\s*mapOf\s*\([^\n]*?["']from["']\s*to\s*|\bapply\s*\(?\s*(?!from\b)\w+\s*[:=][^\n{}]*?[,(]\s*from\s*[:=]\s*""")
UPLOADS = {"publishing", "uploadArchives", "publications"}
FIX = "write one exact version, e.g. 1.2.3"
FIX_UNREAD = ("write the package and one version where the check can read them: a string, a property, the version catalog, "
              "or have a person accept it in a decision")
COMMAND = re.compile(r"\bgradlew?\b[^;&|]*\s(?:-I|--init-script)[\s=]+[\"']?(?P<file>[^\s\"']+)")
COMMAND_FINDING = ("a command runs Gradle with a script the project does not hold, which can add repositories",
                   "commit the script, or declare the repository in the settings file and the tailoring")


ASSIGNED_CALL = re.compile(r"""[A-Za-z_][\w.]*(?=\s*[({"'])|["'](?=\s*\()""")            # a name, or a string, that is called
ADDING = re.compile(r"\b(?:\w*(?:mplementation|[aA]pi|Only|lasspath|rocessor)|add)\b[ \t]*[(\"']")
READ_CALLS = {"platform", "enforcedPlatform", "testFixtures", "project", "files", "fileTree", "kotlin", "get", "property", "findProperty",
              "hasProperty", "getProperty", "gradleProperty", "environmentVariable", "systemProperty", "getOrElse", "getOrNull", "orElse",
              "listOf", "setOf", "mapOf", "arrayOf", "arrayListOf", "mutableListOf", "to", "if", "else", "when", "toString", "trim", "toBoolean",
              "toInteger", "toInt", "equals", "contains", "startsWith", "endsWith", "split", "replace", "extra", "getenv", "of", "file"}
BUILD_FILE = re.compile(r"\b(?:buildFileName\s*=(?!=)|setBuildFileName\b\s*\(?|buildFile\s*=(?!=))\s*")


def _of_the_build(name: str) -> bool:
    """Code that belongs to the build: it may hold the versions, and add packages and repositories."""
    return name.endswith((".kt", ".java", ".groovy")) and any(f"/{folder}/" in f"/{name}" for folder in ("buildSrc", "build-logic"))


def _is_block_of(block: Block, word: str) -> bool:
    """`dependencies { }`, and the same block as `dependencies.with { }` or `with(dependencies) { }`."""
    getter = rf"(?:\b{word}|\bget{word.capitalize()}\(\))"
    return block.name.rsplit(".", 1)[-1] == word or bool(re.search(
        rf"{getter}\s*\.\s*(?:with|apply|run|also|let|tap|configure)\s*$|\b(?:with|run|apply|configure)\s*\(\s*(?:\w+\.)*{getter}\s*\)\s*$", block.header))


def _words(block: Block) -> list[str]:
    return [word for name in block.path() for word in name.split(".")]


def _innermost(script: Script, offset: int) -> Block:
    return next(b for b in reversed(list(script.top.iter())) if b.start <= offset < b.end or b is script.top)


def reads(check: str, name: str, path: str = "") -> bool:
    if check == "toolchain":
        return name in (WRAPPER, "gradlew", "gradlew.bat") or name.endswith(BUILD_SUFFIXES)
    return (name.endswith(BUILD_SUFFIXES + (CATALOG_SUFFIX,)) or _of_the_build(path) or name in ("gradle.properties", WRAPPER)
            or (check == "pinned-versions" and name == LOCK_FILE))


def version_form(version: str | None) -> str:
    """How a Gradle version is written. A bare one can only move when another package of the build asks for more."""
    if not version:
        return "none"
    if "$" in version or "\\" in version:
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
        self._downloaded: list = []
        self._coded: dict | None = None         # the catalogs the settings files make
        self._coded_rows: list = []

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
        made = [self._in_settings().get((f, accessor), (None, None))[0] for f in folders_up(folder_of(file))]
        if any(made):
            return next(m for m in made if m)
        hits = [c for c in self.catalogs if posixpath.basename(c)[:-len(CATALOG_SUFFIX)] == accessor]
        near = [c for f in folders_up(folder_of(file)) for c in hits if folder_of(c) in (f, joined(f, "gradle"))]
        return next(iter(near + hits), None)

    def _in_settings(self) -> dict[tuple[str, str], tuple[str | None, set[str]]]:
        """The catalogs the settings file makes: (folder, accessor) -> its file, and the names it gives by itself."""
        if self._coded is None:
            self._coded, self._coded_rows = {}, []
            for name in self.settings:
                for block in self.script(name).top.iter():
                    if block.parent is not None and block.parent.name.endswith("versionCatalogs"):
                        quoted = re.search(r"""["'](\w+)["']""", block.header)
                        held: list = [None, set()]
                        for st in block.statements():
                            self._catalog_line(st, name, held)
                        self._coded[(folder_of(name), quoted.group(1) if quoted else block.name)] = (held[0], held[1])
        return self._coded

    def _catalog_line(self, st: Statement, file: str, held: list) -> None:
        """`from(files(...))`, or a version, library, plugin or bundle written in the settings file."""
        call = re.match(r"(from|version|library|alias|plugin|bundle)\s*\(", st.text)
        parts = arguments(st.text[call.end():closing(st.text, call.end() - 1) - 1]) if call else []
        texts = [self._texts(p, st)[0] for p in parts if p[0] in "\"'"]
        word = call.group(1) if call else ""
        after = re.search(r"""\.version\s*\(\s*(["'][^"']*["'])""", st.text)
        if word == "from" and parts and "files" in parts[0]:
            inside = next((t for _, t in strings(parts[0])), "")
            path = self._target(file, self.expand(inside, file)[0], self.catalogs)
            held[0] = path
            if path:
                return
        elif word == "from" and texts and COORDINATES.fullmatch(texts[0]):
            self._coded_rows.append(self._coordinates(texts[0], None, "catalog", st, parts[0]))
            return
        elif word == "bundle" and texts:
            held[1].add(self._dotted(f"bundles.{texts[0]}"))
            return
        elif texts:
            version = self._texts(after.group(1), st)[0] if after else self._rich(st)
            kind = "plugin" if word == "plugin" else "package"
            held[1].add(self._dotted(f"plugins.{texts[0]}" if word == "plugin" else texts[0]))
            row = None
            if word == "version" and (len(texts) > 1 or version):
                row = self._package("catalog-version", texts[0], version or texts[1], st)
            elif word == "library" and len(texts) == 2:
                row = self._coordinates(texts[1], version, kind, st, parts[1])
            elif word in ("library", "plugin") and len(texts) == (3 if word == "library" else 2):
                row = self._package(kind, ":".join(texts[1:]), version, st)
            if row:
                self._coded_rows.append(row)
                return
        self._cannot_read(st, "catalog entry", st.text)

    @staticmethod
    def _dotted(alias: str) -> str:
        return re.sub(r"[-_]", ".", alias).lower()

    def _entry(self, catalog: str, table: str, accessor: str) -> tuple[str, object] | None:
        entries = self.toml(catalog).tables.get(table, {})
        return next(((k, v) for k, v in entries.items() if self._dotted(k) == self._dotted(accessor)), None)

    def _from_catalog(self, catalog: str, table: str, alias: str, entry) -> Dependency:
        toml = self.toml(catalog)
        where = f"{catalog}:{toml.lines.get((table, alias), 1)}"
        if not isinstance(entry, (str, dict)):
            raise NotRun(f"{where}: {alias} is not a string or a table")
        if isinstance(entry, str):
            name, _, version = entry.rpartition(":") if table == "plugins" or entry.count(":") > 1 else (entry, "", None)
        else:
            name = entry.get("id") or entry.get("module") or f"{entry.get('group')}:{entry.get('name')}"
            version = entry.get("version")
        if isinstance(version, (bool, list)):
            raise NotRun(f"{where}: the version of {alias} is not a string or a table")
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
        first, _, rest = re.sub(r"^(?:project|rootProject)\.", "", accessor).partition(".")
        catalog = self._catalog_for(first, file)
        rest = re.sub(r"(?:\.(?:get|asProvider|asLibraryDependency)(?:\(\))?)+$", "", rest)
        if any(self._dotted(rest) in self._in_settings().get((f, first), (None, set()))[1] for f in folders_up(folder_of(file))):
            return []                       # the settings file declares it, and it is read there
        if not catalog or not rest:
            return None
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
                    if (_is_block_of(block, "dependencies") or _is_block_of(block, "constraints")) and not (UPLOADS | {"layered"}) & set(_words(block)):
                        read_in.append((block.start, block.end))
                        found += self._in_dependencies(block, "plugin-package" if "buildscript" in block.path() else "package")
                    elif block.name == "plugins" and block.path()[:-1] in ([], ["pluginManagement"]):
                        read_in.append((block.start, block.end))
                        found += self._in_plugins(block)
                found += self._elsewhere(name, read_in)
            self._in_settings()
            found += self._coded_rows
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
            if any(ADDING.search(block.source.mask, inner.start, inner.end) for inner in st.inners()):
                out += self._cannot_read(st, "declaration", st.text) or []      # a package added while configuring another one
                continue
            named = re.match(r"(?:val|var|def|import)\b[^=]*(?:=(?!=)\s*|$)|[\w.]+\s*=(?!=)\s*", st.text)
            if named:                       # its value is read where it is used, unless giving it adds a package
                value = st.text[named.end():]
                calls = ASSIGNED_CALL.findall(without_strings(value)) if not st.text.startswith("import") else []
                if any(c.rsplit(".", 1)[-1] not in READ_CALLS for c in calls):
                    whole = re.match(r"[\w.]+\s*(?:\((?s:.*)\)|[\"'].*)$", value) and st.inner() is None
                    out += self._declared(st, value, kind, target) if whole else self._cannot_read(st, "declaration", st.text) or []
                continue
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
        shown = short(code)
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
            moving = "latest.changing" if named.get("changing", "").strip() == "true" else self._rich(st)
            versions = [moving] if moving else self._texts(named["version"], st) if "version" in named else [None]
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
        for st in (s for s in block.statements() if not re.match(r"(?:val|var|def)\b(?!.*\b(?:id|kotlin|alias)\b\s*[(\"'])", s.text)):
            accessor = re.search(r"\balias\s*\(?\s*([\w.]+)", st.text)
            named = re.search(r"""\b(id|kotlin)\s*\(?\s*["']([\w.-]+)["']\s*\)?(?:\s*\.?version\s*\(?\s*(?:["']([^"']+)["']|([\w.]+(?:\(\))?)))?""", st.text)
            if accessor:
                found = self._used(accessor.group(1), file)
                override = re.search(r"""\)?\s*\.?\bversion\s*\(?\s*(["'][^"']+["']|[\w.]+(?:\(\))?)""", st.text[accessor.end():])
                if found and override:
                    found = [self._package("plugin", d.name, v, st) for d in found for v in self._texts(override.group(1), st)]
            elif re.match(r"id\s*\(?\s*[\w.]+(?:\(\))?\.pluginId\s*\)?$", st.text):
                found = []                  # its version comes with the class path of the build script, which is read there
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
            block = _innermost(script, match.start())
            at = match.end()
            end = closing(script.code, at) if script.code[at] == "(" else (script.code.find("\n", at) + 1 or len(script.code) + 1) - 1
            code = script.code[match.start():end].rstrip(" ;}").replace("getDependencies()", "dependencies", 1)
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
        self.dependencies(), self.repositories(), self.applied()
        return unique(self._unread + self._other_build_files())

    def _other_build_files(self) -> list[Finding]:
        """Build files the settings give another name, which this reader does not take for one."""
        out = []
        for name in self.builds:
            script = self.script(name)
            for match in BUILD_FILE.finditer(script.mask):
                given = script.code[match.end():].split("\n")[0].split(";")[0]
                if not re.fullmatch(r"([\"'])[^\"']*\.gradle(?:\.kts)?\1\s*\)*\s*\}*\s*", given):
                    shown = short(script.code[match.start():match.end()] + given)
                    out += [Finding(rule, script.where(match.start()), f"build file not read: {shown}",
                                    "give the build file a name that ends in .gradle or .gradle.kts", shown) for rule in ("SEC-S1", "SEC-S2")]
        return out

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
        for catalog in self.catalogs:               # code can use an entry no build file names
            for table in ("libraries", "plugins") if variant != "lock-file" else ("plugins",):
                rows = [self._from_catalog(catalog, table, *e) for e in self.toml(catalog).tables.get(table, {}).items()]
                out += [not_fixed(d, FIX) for d in rows if d.form not in PINNED_FORMS]
        return unique(out + [f for f in self.unread() if f.rule == "SEC-S1"])

    def _lock_problems(self) -> dict[str, str]:
        """The packages without a line in the lock file of a module that uses them."""
        self.dependencies()
        out = {}
        for kind, name, used_in in sorted(self._uses):
            for file in self._roots(used_in) if kind == "package" else []:
                lock = joined(folder_of(file), LOCK_FILE)
                if not self._locks(file):
                    out[name] = f"nothing turns on dependency locking for {file}"
                elif ":" in name and name not in self._held(lock):
                    out[name] = f"{lock} holds no fixed version for it"
        return out

    def _locks(self, file: str) -> bool:
        """Whether a build file, a script it applies, or one above it that speaks for every module, turns locking on."""
        up, mine = folders_up(folder_of(file)), self._with_applied(file)
        for_all = {s for script, by, how in self.applied() if how == "all" and folder_of(by) in up for s in self._with_applied(script)}
        for name in self.builds:
            script = self.script(name)
            for match in re.finditer(r"\b(?:lockAllConfigurations|activateDependencyLocking)\s*\(", script.mask):
                block = _innermost(script, match.start())
                if name in for_all or self._file_of(block) in mine or (self._scope(block) == "all" and folder_of(name) in up):
                    return True
        return False

    def _held(self, lock: str) -> set[str]:
        """The packages a lock file fixes. A snapshot is not one: its content changes under the same version."""
        if not self.files.has(lock):
            return set()
        rows = [line.split("=")[0].split(":") for line in self.files.text(lock).splitlines() if "=" in line and not line.startswith(("#", "empty="))]
        return {":".join(row[:2]) for row in rows if len(row) == 3 and not row[2].upper().endswith("-SNAPSHOT")}

    # ------------------------------------------------------------------------ repositories

    def repositories(self) -> list[Repository]:
        if self._repositories is None:
            self._repositories = []
            for name in self.builds:
                for block in self.script(name).top.iter():
                    if _is_block_of(block, "repositories") and not UPLOADS & set(_words(block)):
                        self._repositories += self._in_repositories(block, self._scope(block), False)
                self._repositories += self._one_by_one(self.script(name))
        return self._repositories

    def _one_by_one(self, script: Script) -> list[Repository]:
        """`repositories.maven { }`, outside a block of repositories."""
        out = []
        for match in REPOSITORY.finditer(script.mask):
            block, end = _innermost(script, match.start()), match.end()
            for opening in "({":
                found = re.compile(rf"[ \t]*\{opening}").match(script.mask, end)
                end = closing(script.code, found.end() - 1) if found else end
            before = match.group(1).rstrip(".").split(".")
            if not UPLOADS & {*_words(block), *before}:
                st = Statement(block, match.start(2), script.code[match.start(2):end])
                out += self._repository(st, self._scope(block, before), False)
        return out

    @staticmethod
    def _scope(block: Block, more: list[str] | None = None) -> str:
        path = _words(block) + (more or [])
        for name, scope in (("pluginManagement", "plugins"), ("buildscript", "buildscript"), ("dependencyResolutionManagement", "settings"),
                            ("allprojects", "all"), ("subprojects", "all"), ("configure", "all"), ("beforeProject", "all"),
                            ("afterProject", "all")):
            if name in path:
                return scope
        return "project"

    def _in_repositories(self, block: Block, scope: str, exclusive: bool) -> list[Repository]:
        return [r for st in block.statements() for r in self._repository(st, scope, exclusive)]

    def _repository(self, st: Statement, scope: str, exclusive: bool) -> list[Repository]:
        out, file, word, inner = [], st.block.source.name, st.word, st.inner()
        if word == "exclusiveContent" and inner is not None:
            for child in inner.children:
                if child.name in ("forRepository", "forRepositories"):
                    out += self._in_repositories(child, scope, True)
            return out
        if word in ("if", "else") and inner is not None:
            return [r for branch in st.inners() for r in self._in_repositories(branch, scope, exclusive)]
        urls = self._urls(st)
        if not urls:
            shown = short(st.text)
            self._unread.append(Finding("SEC-S2", f"{file}:{st.line}", f"repository not read: {shown}",
                                        "write its address where the check can read it, or have a person accept it in a decision", shown))
            return []
        named = re.search(r"""\bname\s*=?\s*["']([^"']+)["']""", st.text)
        filtered = bool(re.search(r"\b(?:content|mavenContent)\s*\{[^}]*\binclude\w+", without_strings(st.text)))
        for url in urls:
            key = word if url == BUILT_IN.get(word) else (named.group(1) if named else re.sub(r"^\w+://([^/]+).*", r"\1", without_secrets(url)))
            out.append(Repository(Source(key, url, f"{file}:{st.line}"), filtered, exclusive, scope, self._file_of(st.block)))
        return out

    def _urls(self, st: Statement) -> list[str]:
        """Every address of a repository; none when one of them cannot be read."""
        if st.word == "flatDir":
            return ["flatDir: " + ", ".join(t for _, t in strings(st.text))]
        if st.word not in ("maven", "ivy", *BUILT_IN):
            return []
        code = re.sub(r"\buri\s*\(", "(", st.text)
        mask, urls = without_strings(code), []
        first = re.match(r"(?:maven|ivy)\s*\(+\s*(?!url\b)(?=[\"'\w])", mask)
        for match in ([first] if first else []) + list(re.finditer(r"\b(?:url|setUrl)\b\s*[=:]?\s*\(*\s*(?=[\"'\w])", mask)):
            rest = code[match.end():]
            name = re.match(r"[A-Za-z_][\w.]*(?:\([^()\n]*\))?", rest)
            urls += self._texts(rest if rest[0] in "\"'" else name.group(0) if name else "?", st)
        for match in re.finditer(r"\b(?:artifactUrls?|setArtifactUrls|artifactPatterns?|ivyPatterns?)\b([^\n}]*)", mask):
            found = [t for _, t in strings(code[match.start(1):match.end(1)])]
            urls += [re.sub(r"/?\[.*", "", v) for t in found or ["${?}"] for v in self.expand(t, st.block.source.name)]
        urls = urls or ([BUILT_IN[st.word]] if st.word in BUILT_IN else [])
        return list(dict.fromkeys(urls)) if all("$" not in u for u in urls) else []

    # ------------------------------------------------------------------------ scripts that others apply

    def applied(self) -> list[tuple[str, str, str]]:
        """(script, the build file that applies it, `project` or `all`): `apply from:` and the convention plugins of the build."""
        if self._applied is None:
            self._applied = []
            for name in self.builds:
                script = self.script(name)
                for match in [*APPLY.finditer(script.mask), *APPLY_MORE.finditer(script.code)]:
                    line = script.code[match.end():].split("\n")[0]
                    block, quote = _innermost(script, match.start()), re.search(r"[\"']", line)
                    text = next(strings(line[quote.start():]), (0, "${?}"))[1] if quote else f"${{{line.strip(' )}')}}}"
                    for path in self.expand(text, name):
                        target = self._target(name, path, self.builds)
                        if target:
                            self._applied.append((target, self._file_of(block), "all" if self._scope(block) == "all" else "project"))
                        elif re.match(r"https?://", path):
                            self._downloaded.append(Finding("SEC-S2", script.where(match.start()), f"the build runs a script from {without_secrets(path)}",
                                                            "commit the script", without_secrets(path)))
                        else:
                            shown = short(script.code[match.start():match.end()] + line)
                            self._unread += [Finding(rule, script.where(match.start()), f"script not read: {shown}",
                                                     "commit the script with a name that ends in .gradle or .gradle.kts, and apply it by its path",
                                                     shown) for rule in ("SEC-S1", "SEC-S2")]
            for plugin in (b for b in self.builds if "/src/main/" in f"/{b}"):
                named = re.escape(posixpath.basename(plugin).split(".gradle")[0])
                used = re.compile(rf"""(?:\bid\b|\bplugin\b)\s*[:=(]*\s*["'](?:[\w.-]+\.)?{named}["']|`{named}`""")
                self._applied += [(plugin, b, "project") for b in self.builds if b != plugin and used.search(self.script(b).code)]
        return self._applied

    @staticmethod
    def _target(file: str, written: str, among: list[str]) -> str | None:
        path = re.sub(r"^\$\{?[\w.]*\b(?:rootDir|projectDir|settingsDir|rootDirectory|projectDirectory)[\w.]*\}?/*", "", written)
        return None if "$" in path or "://" in path else next(
            (c for folder in folders_up(folder_of(file)) for c in [joined(folder, path)] if c in among), None)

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
        for name in self.settings:
            script = self.script(name)
            for match in re.finditer(r"\bgitRepository\s*\(", script.mask):
                given = next((t for _, t in strings(script.code[match.end():closing(script.code, match.end() - 1)])), "address not read")
                out.append(Source("sourceControl", given, script.where(match.start())))
        return list(dict.fromkeys(out))

    def source_findings(self) -> list[Finding]:
        out = [Finding("SEC-S2", s.where, "mavenLocal() takes packages from the machine that builds", "remove it", LOCAL)
               for s in self.sources() if s.url == LOCAL]
        self.applied()
        out += self._downloaded + self._in_build_code()
        unread = any(f.rule == "SEC-S2" for f in self.unread())
        for file, scope in self._scopes():
            by_url: dict[str, Repository] = {}
            for r in self.effective(file, scope):           # one address written twice is as open as its most open entry
                same = by_url.get(norm(r.source.url), r)
                by_url[norm(r.source.url)] = replace(same, filtered=same.filtered and r.filtered, exclusive=same.exclusive and r.exclusive)
            repositories = list(by_url.values())
            if not repositories and not unread:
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
