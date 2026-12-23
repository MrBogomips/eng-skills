"""NuGet: what .NET projects declare, from which package sources, and the SDK that builds them."""

from __future__ import annotations

import os
import posixpath
import re
from dataclasses import dataclass
from pathlib import Path

from sec_common import Finding, NotRun, Tailoring
from supply_model import (MACHINE, PINNED_FORMS, Dependency, Node, Project, Source, folder_of, folders_up, joined,
                          licenses_in, norm, not_fixed, parse_xml, unique)

PROJECT_SUFFIXES = (".csproj", ".fsproj", ".vbproj")
MSBUILD_SUFFIXES = (".props", ".targets")
LOCK_FILE = "packages.lock.json"
SOURCE_PROPERTIES = ("RestoreSources", "RestoreAdditionalProjectSources")
COMMAND = re.compile(
    r"dotnet\s+nuget\s+(?:add|update)\s+source"
    r"|dotnet\s+(?:restore|build|publish|run|add|package|tool|new)\b[^;&|]*\s--(?:add-)?source\b"
    r"|dotnet\s+(?:restore|add|package)\b[^;&|]*\s-s\s"
    r"|(?:dotnet|msbuild)\b[^;&|]*[-/]p(?:roperty)?:Restore(?:AdditionalProject)?Sources=", re.IGNORECASE)
COMMAND_FINDING = ("a command adds a package source outside nuget.config", "declare the source in nuget.config and the tailoring")


def is_project(name: str) -> bool:
    return name.endswith(PROJECT_SUFFIXES) or name == "packages.config"


def reads(check: str, name: str, _path: str = "") -> bool:
    """Whether a check reads the files with this lower-case base name."""
    if check == "toolchain":
        return name == "global.json"
    return (name.endswith(PROJECT_SUFFIXES + MSBUILD_SUFFIXES) or name in ("packages.config", "nuget.config", "global.json", "dotnet-tools.json")
            or (check == "pinned-versions" and name == LOCK_FILE))


def version_form(version: str | None) -> str:
    """How a NuGet version is written: none, property, floating, range, exact or plain."""
    if not version:
        return "none"
    if "$(" in version:
        return "property"
    if "*" in version:
        return "floating"
    if version.startswith(("[", "(")):
        inner = version.strip("[]()")
        return "exact" if version.startswith("[") and version.endswith("]") and "," not in inner else "range"
    return "plain"


@dataclass
class Effective:
    sources: list
    cleared: bool
    mapping: dict                   # source key -> patterns
    anchor: str | None = None       # path:line of the nearest <packageSources>, for findings


class NuGet:
    name = "nuget"

    def __init__(self, project: Project):
        self.files = project
        self.projects = project.matching(lambda n: n.endswith(PROJECT_SUFFIXES))
        self.skipped: list[str] = []            # they end like MSBuild files and are something else
        self.msbuild = [n for n in project.matching(lambda n: n.endswith(MSBUILD_SUFFIXES)) if self._is_msbuild(n)] if self.projects else []
        self._chains: dict[str, list[str]] = {}
        self.old_lists = project.matching(lambda n: n == "packages.config")
        self.configs = project.matching(lambda n: n == "nuget.config")
        self.tools = project.matching(lambda n: n == "dotnet-tools.json")
        self.global_json = next((n for n in project.matching(lambda n: n == "global.json") if "/" not in n), None)
        self._deps: list | None = None

    def present(self) -> bool:
        return bool(self.projects or self.old_lists)

    # ------------------------------------------------------------------------ MSBuild

    def _is_msbuild(self, name: str) -> bool:
        try:
            if self.files.xml(name).tag == "Project":
                return True
        except NotRun:
            if posixpath.basename(name).lower().startswith("directory."):
                raise
        self.skipped.append(name)
        return False

    def chain(self, name: str) -> list[str]:
        """The files that set the properties of a project, in the order MSBuild reads them."""
        if name not in self._chains:
            self._chains[name] = self._chain(name)
        return self._chains[name]

    def _chain(self, name: str) -> list[str]:
        before, after = [], []
        for base, out in (("directory.build.props", before), ("directory.packages.props", before),
                          ("directory.build.targets", after)):
            nearest: list[str] = []
            for folder in folders_up(folder_of(name)):
                hit = next((m for m in self.msbuild if folder_of(m) == folder and posixpath.basename(m).lower() == base), None)
                if hit and hit != name:
                    nearest.insert(0, hit)
                if hit and not self._imports_above(hit, base):
                    break
            out += nearest
        out = []
        for file in [*before, name, *after]:
            out += [i for i in self._imported(file, set()) if i not in out]
        return out

    def _imports_above(self, name: str, base: str) -> bool:
        return any(n.tag == "Import" and base in (n.attr("Project") or "").lower() for n in self.files.xml(name).iter())

    def _imported(self, name: str, seen: set) -> list[str]:
        """The files of the project this one imports by a path that can be read, then the file itself."""
        seen.add(name)
        out = []
        for node in self.files.xml(name).iter():
            if node.tag == "Import" and node.attr("Project"):
                path = re.sub(r"\$\(MSBuild(?:ThisFile|Project)Directory\)[\\/]?", "", node.attr("Project"))
                target = joined(folder_of(name), path)
                if target in self.skipped:
                    raise NotRun(f"{name}:{node.line} imports {target}, which is not an MSBuild file this check can read")
                if target in self.msbuild and target not in seen:
                    out += self._imported(target, seen)
        return out + [name]

    def values(self, name: str) -> dict:
        props = {}
        for file in self.chain(name):
            for node in self.files.xml(file).iter():
                if node.tag == "PropertyGroup":
                    props.update({c.tag.lower(): c.text.strip() for c in node.children})
        return props

    @staticmethod
    def expand(value: str | None, props: dict) -> str | None:
        for _ in range(5):
            if value is None or "$(" not in value:
                break
            value = re.sub(r"\$\((\w+)\)", lambda m: props.get(m.group(1).lower(), m.group(0)), value)
        return value

    # ------------------------------------------------------------------------ dependencies

    def dependencies(self) -> list[Dependency]:
        if self._deps is None:
            self._deps = [d for name in self.projects for d in self._declared(name, name)]
            self._deps += [d for name in self.msbuild for d in self._shared(name)]
            self._deps += [d for name in self.old_lists for d in self._old_list(name)]
            self._deps += self._global_json() + self._local_tools()
        return self._deps

    def _shared(self, name: str) -> list[Dependency]:
        """What a shared file declares, once for every version it takes in the projects that read it."""
        found: dict[tuple, Dependency] = {}
        for project in [p for p in self.projects if name in self.chain(p)] or [name]:
            for dep in self._declared(name, project):
                same = found.setdefault((dep.kind, dep.name, dep.version, dep.where), dep)
                same.sources += [s for s in dep.sources if s not in same.sources]
        return list(found.values())

    def _declared(self, name: str, project: str) -> list[Dependency]:
        """The packages a file declares, with the properties and the sources of the project that reads it."""
        props, out = self.values(project), []
        central = str(props.get("managepackageversionscentrally", "")).lower() == "true"
        effective = self.effective(project)
        for node in self.files.xml(name).iter():
            if node.tag in ("Project", "Sdk"):
                out += self._sdk(node, name, props, effective)
            package = node.attr("Include") or node.attr("Update")
            if node.tag not in ("PackageReference", "GlobalPackageReference") or not package:
                continue
            version = next((v for v in (node.attr("VersionOverride"), node.attr("Version"), node.value("VersionOverride"),
                                        node.value("Version")) if v), None)
            if not version and node.attr("Update"):
                continue            # metadata of a reference declared elsewhere
            where = f"{name}:{node.line}"
            if not version and central:
                version, place = self._central(project, package)
                where = f"{where} (version at {place})" if place else where
            version = self.expand(version, props)
            kind = "global-package" if node.tag == "GlobalPackageReference" else "package"
            out.append(Dependency(kind, package, version, version_form(version), where, sources_for(package, effective)))
        return out

    @staticmethod
    def _sdk(node: Node, name: str, props: dict, effective: Effective) -> list[Dependency]:
        named = [(node.attr("Name"), node.attr("Version"))] if node.tag == "Sdk" else \
            [tuple(part.strip().split("/", 1)) for part in (node.attr("Sdk") or "").split(";") if "/" in part]
        out = []
        for package, version in named:
            if package and version:
                version = NuGet.expand(version, props)
                form = version_form(version)
                out.append(Dependency("msbuild-sdk", package, version, "exact" if form == "plain" else form,
                                      f"{name}:{node.line}", sources_for(package, effective)))
        return out

    def _central(self, name: str, package: str) -> tuple[str | None, str | None]:
        found = (None, None)
        for file in self.chain(name):
            for node in self.files.xml(file).iter():
                if node.tag == "PackageVersion" and (node.attr("Include") or node.attr("Update") or "").lower() == package.lower():
                    found = (node.attr("Version") or node.value("Version") or found[0], f"{file}:{node.line}")
        return found

    def _old_list(self, name: str) -> list[Dependency]:
        effective = self.effective(name)
        return [Dependency("package", n.attr("id"), n.attr("version"), "exact" if n.attr("version") else "none", f"{name}:{n.line}",
                           sources_for(n.attr("id"), effective))
                for n in self.files.xml(name).iter() if n.tag == "package" and n.attr("id")]

    def _global_json(self) -> list[Dependency]:
        if not self.global_json:
            return []
        data, out = self.files.json(self.global_json), []
        sdk = (data.get("sdk") or {}).get("version")
        if sdk:
            line = self.files.line_of(self.global_json, '"version"')
            out.append(Dependency("sdk", ".NET SDK", sdk, "exact", f"{self.global_json}:{line}", ["installed toolchain"],
                                  "not read (toolchain)"))
        effective = self.effective("")
        for name, version in (data.get("msbuild-sdks") or {}).items():
            form = version_form(version)
            out.append(Dependency("msbuild-sdk", name, version, "exact" if form == "plain" else form,
                                  f"{self.global_json}:{self.files.line_of(self.global_json, name)}", sources_for(name, effective)))
        return out

    def _local_tools(self) -> list[Dependency]:
        effective, out = self.effective(""), []
        for file in self.tools:
            for name, tool in (self.files.json(file).get("tools") or {}).items():
                form = version_form(tool.get("version"))
                out.append(Dependency("tool", name, tool.get("version"), "exact" if form == "plain" else form,
                                      f"{file}:{self.files.line_of(file, name)}", sources_for(name, effective)))
        return out

    # ------------------------------------------------------------------------ SEC-S1

    def pinned(self, variant: str) -> list[Finding]:
        """Tools, MSBuild SDKs and packages.config restore the version they name, so a bare one is exact there."""
        fix = "write one exact version, e.g. [1.2.3]" if variant == "bracketed" else "write one exact version, e.g. 1.2.3"
        out = []
        for dep in self.dependencies():
            if variant == "lock-file" and dep.kind in ("package", "global-package") and not self._from_old_list(dep):
                continue
            if dep.form == "plain" and variant == "bracketed":
                out.append(Finding("SEC-S1", dep.where, f"{dep.name}: bare version {dep.version} is a minimum in NuGet", fix, dep.name))
            elif dep.form not in PINNED_FORMS:
                out.append(not_fixed(dep, fix))
        return out + (self._locked() if variant == "lock-file" else [])

    def _from_old_list(self, dep: Dependency) -> bool:
        return dep.where.rsplit(":", 1)[0] in self.old_lists

    def _locked(self) -> list[Finding]:
        out = []
        for project in self.projects:
            props, chain = self.values(project), self.chain(project)
            lock = joined(folder_of(project), LOCK_FILE)
            deps = [d for d in self.dependencies() if d.kind in ("package", "global-package")
                    and re.sub(r":\d+( .*)?$", "", d.where) in chain]
            ready = self.files.has(lock) and all(str(props.get(p, "")).lower() == "true" for p in
                                                 ("restorepackageswithlockfile", "restorelockedmode"))
            held = self._held(lock) if ready else {}
            for dep in deps:
                if not ready:
                    out.append(Finding("SEC-S1", dep.where, f"{dep.name}: the project has no lock file restored in locked mode",
                                       "set RestorePackagesWithLockFile and RestoreLockedMode to true and commit packages.lock.json",
                                       dep.name))
                elif not held.get(dep.name.lower()):
                    out.append(Finding("SEC-S1", dep.where, f"{dep.name}: {lock} holds no resolved version and hash for it",
                                       "restore with --force-evaluate and commit the lock file", dep.name))
        read = {file for project in self.projects for file in self.chain(project)}
        out += [Finding("SEC-S1", d.where, f"{d.name}: no project is seen to import this file, so no lock file is known to hold it",
                        "import the file by a path relative to the project, or remove it", d.name)
                for d in self.dependencies() if d.kind in ("package", "global-package") and not self._from_old_list(d)
                and re.sub(r":\d+( .*)?$", "", d.where) not in read]
        return unique(out)

    def _held(self, lock: str) -> dict:
        """The packages of a lock file, with whether every target framework has a version and a hash."""
        held: dict = {}
        for packages in (self.files.json(lock).get("dependencies") or {}).values():
            for name, entry in packages.items():
                fixed = isinstance(entry, dict) and bool(entry.get("resolved") and entry.get("contentHash"))
                held[name.lower()] = held.get(name.lower(), True) and fixed
        return held

    # ------------------------------------------------------------------------ SEC-S2 and SEC-S4

    def _config(self, name: str) -> tuple[bool, list[Source], dict, str]:
        cleared, sources, mapping, anchor = False, [], {}, f"{name}:1"
        for node in self.files.xml(name).iter():
            if node.tag == "packageSources":
                anchor = f"{name}:{node.line}"
                for child in node.children:
                    if child.tag == "clear":
                        cleared, sources = True, []
                    elif child.tag == "add" and child.attr("key"):
                        sources.append(Source(child.attr("key"), child.attr("value") or "", f"{name}:{child.line}"))
                    elif child.tag == "remove":
                        sources = [s for s in sources if s.key != child.attr("key")]
            elif node.tag == "packageSourceMapping":
                mapping.update({c.attr("key"): [p.attr("pattern") for p in c.children if p.attr("pattern")]
                                for c in node.children if c.tag == "packageSource" and c.attr("key")})
        return cleared, sources, mapping, anchor

    def effective(self, name: str) -> Effective:
        """The sources that apply to a project file, or to the root when the name is empty."""
        found: dict = {}
        cleared, mapping, anchor = False, {}, None
        for folder in reversed(folders_up(folder_of(name))):
            for config in (c for c in self.configs if folder_of(c) == folder):
                clear, sources, mapped, anchor = self._config(config)
                if clear:
                    found, cleared = {}, True
                found.update({s.key: s for s in sources})
                mapping.update(mapped)
        eff = Effective(list(found.values()), cleared, mapping, anchor)
        for tag, sources in self._in_msbuild(name):
            if tag == "RestoreSources":
                eff.sources, eff.cleared = list(sources), True
            else:
                eff.sources = eff.sources + sources
        return eff

    def _in_msbuild(self, name: str) -> list[tuple[str, list[Source]]]:
        """RestoreSources first, because it replaces the others, wherever each is written."""
        if not name or posixpath.basename(name).lower() == "packages.config":
            return []
        props, out = self.values(name), []
        for file in self.chain(name):
            for node in self.files.xml(file).iter():
                if node.tag in SOURCE_PROPERTIES and node.text.strip():
                    text = re.sub(rf"\$\({node.tag}\);?", "", node.text.strip(), flags=re.IGNORECASE)
                    urls = [u.strip() for u in (self.expand(text, props) or "").split(";") if u.strip()]
                    out.append((node.tag, [Source(u, u, f"{file}:{node.line}") for u in urls]))
        return sorted(out, key=lambda pair: SOURCE_PROPERTIES.index(pair[0]))

    def sources(self) -> list[Source]:
        out = [s for config in self.configs for s in self._config(config)[1]]
        out += [s for name in self.projects for _, sources in self._in_msbuild(name) for s in sources]
        return list(dict.fromkeys(out))

    def source_findings(self) -> list[Finding]:
        out, names = [], self.projects + self.old_lists
        top = min(names, key=lambda n: (n.count("/"), n))
        for name in names:
            eff = self.effective(name)
            label = eff.anchor or f"{top}:1"
            if not eff.cleared:
                out.append(Finding("SEC-S2", label, "restore also uses machine-level sources: no <clear/> in the nuget.config files that apply",
                                   "add <clear/> as the first entry of <packageSources> in the root nuget.config", "machine-level sources"))
            missing = sorted({s.key for s in eff.sources} - set(eff.mapping))
            if len({norm(s.url) for s in eff.sources}) > 1 and missing:
                out.append(Finding("SEC-S4", label, f"{len(eff.sources)} sources and no package source mapping for {', '.join(missing)}",
                                   "add <packageSourceMapping> to the root nuget.config", ", ".join(missing)))
            keys = {s.key: norm(s.url) for s in eff.sources}
            for pattern in sorted({p.lower() for k in keys for p in eff.mapping.get(k, [])}):
                both = [k for k in keys if pattern in (p.lower() for p in eff.mapping.get(k, []))]
                if len({keys[k] for k in both}) > 1:
                    out.append(Finding("SEC-S4", label, f"{', '.join(both)} all serve {pattern}: a package it covers can come from any of them",
                                       "give each pattern to one source", f"{', '.join(both)}: {pattern}"))
        return unique(out)

    # ------------------------------------------------------------------------ SEC-S5

    def toolchain(self, tail: Tailoring) -> list[Finding]:
        expected = tail.text("sdk_roll_forward")
        if not expected:
            raise NotRun("sdk_roll_forward: not recorded in the tailoring")
        name, subject = self.global_json, ".NET SDK"
        if not name:
            return [Finding("SEC-S5", tail.at("sdk_roll_forward"), "no global.json at the repository root: the SDK is whatever is installed",
                            f"add global.json with sdk.version and rollForward {expected}", subject)]
        sdk = self.files.json(name).get("sdk") or {}
        if not sdk.get("version"):
            return [Finding("SEC-S5", f"{name}:1", "global.json does not fix sdk.version", "add sdk.version", subject)]
        actual = sdk.get("rollForward") or "patch"
        if actual == expected:
            return []
        return [Finding("SEC-S5", f"{name}:{self.files.line_of(name, 'rollForward')}", f"rollForward is {actual}, the tailoring records {expected}",
                        f"set rollForward to {expected}, or change the tailoring with a decision", subject)]

    # ------------------------------------------------------------------------ licenses

    def cache(self, given: str | None) -> Path:
        return Path(given or os.environ.get("NUGET_PACKAGES") or Path.home() / ".nuget" / "packages")

    def license(self, dep: Dependency, cache: Path) -> str:
        if dep.kind == "sdk":
            return dep.license
        if dep.form not in ("plain", "exact"):
            return "not read (version not fixed)"
        name = dep.name.lower()
        path = cache / name / dep.version.strip("[]").lower() / f"{name}.nuspec"
        if not path.is_file():
            return "not read (not in the local package cache)"
        try:
            return licenses_in(parse_xml(path.read_bytes(), path.name)) or "none declared"
        except NotRun:
            return "not read (nuspec not readable)"


def sources_for(package: str, eff: Effective) -> list[str]:
    if eff.mapping:
        exact = [k for k, patterns in eff.mapping.items() if package.lower() in (p.lower() for p in patterns)]
        if exact:
            return exact
        prefixes = [(len(p), key) for key, patterns in eff.mapping.items() for p in patterns
                    if p.endswith("*") and package.lower().startswith(p[:-1].lower())]
        best = max((size for size, _ in prefixes), default=0)
        return [key for size, key in prefixes if size == best] or ["(no mapping: restore fails)"]
    return [s.key for s in eff.sources] + ([] if eff.cleared else [MACHINE])
