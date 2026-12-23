"""NuGet: what .NET projects declare, from which package sources, and the SDK that builds them."""

from __future__ import annotations

import os
import posixpath
import re
from dataclasses import dataclass
from pathlib import Path

from sec_common import Finding, NotRun, Tailoring
from supply_model import (MACHINE, PINNED_FORMS, Dependency, Node, Project, Source, folder_of, folders_up, joined,
                          licenses_in, mapping, norm, not_fixed, parse_xml, unique, written)
from supply_msbuild import MSBUILD_SUFFIXES, PROJECT_SUFFIXES, MsBuild, expand, items, versions_of, walk

KINDS = {"PackageReference": "package", "GlobalPackageReference": "global-package", "PackageDownload": "package-download",
         "DotNetCliToolReference": "tool"}
LOCK_FILE = "packages.lock.json"
SOURCE_PROPERTIES = ("RestoreSources", "RestoreAdditionalProjectSources")
PROPERTY = r"[-/](?:p|property)[:\s=][^\s&|]*\bRestore(?:AdditionalProject)?Sources="
COMMAND = re.compile(
    r"\bdotnet\s+nuget\s+(?:add|update)\s+source\b"
    r"|\bnuget(?:\.exe)?\s+sources?\s+(?:add|update)\b"
    r"|\bdotnet\s+(?!nuget\b)[^;&|]*?\s--(?:add-|nuget-)?source[\s=:]"
    r"|\bdotnet\s+(?:restore|add|package)\b[^;&|]*\s-s[\s=:]"
    r"|\bnuget(?:\.exe)?\s+(?:restore|install|update)\b[^;&|]*?\s-(?:source|fallbacksource)\s"
    r"|\b(?:dotnet|nuget(?:\.exe)?)\s[^;&|]*?\s--?configfile[\s=:]+[\"']?(?P<file>[^\s\"']+)"
    rf"|\b(?:dotnet|msbuild(?:\.exe)?)\s(?:[^;&|]*?\s)?{PROPERTY}"
    r"|\b(?:dotnet|msbuild(?:\.exe)?)\s(?:[^;&|]*?\s)?[-/](?:p|property)[:\s=][^\s&|]*\bRestoreConfigFile=[\"']?(?P<config>[^\s\"';]+)", re.IGNORECASE)
ROLL_FORWARD = ("patch", "feature", "minor", "major", "latestPatch", "latestFeature", "latestMinor", "latestMajor", "disable")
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


@dataclass
class Config:
    """What one nuget.config says. Keys are in lower case: NuGet does not look at their case."""
    cleared: bool
    unmapped: bool                  # its mapping starts with <clear/>
    sources: list
    served: dict
    disabled: dict                  # key -> True or False; None is there when it starts with <clear/>
    anchor: str


class NuGet:
    name = "nuget"

    def __init__(self, project: Project):
        self.files = project
        self.build = MsBuild(project)
        self.projects, self.msbuild, self.skipped = self.build.projects, self.build.shared, self.build.skipped
        self.old_lists = project.matching(lambda n: n == "packages.config")
        self.configs = project.matching(lambda n: n == "nuget.config")
        self.tools = project.matching(lambda n: n == "dotnet-tools.json")
        self.global_json = next((n for n in project.matching(lambda n: n == "global.json") if "/" not in n), None)
        self._deps: list | None = None

    def present(self) -> bool:
        return bool(self.projects or self.old_lists)

    def values(self, name: str) -> dict[str, list[str]]:
        return self.build.values(name) if self.chain(name) else {}

    def chain(self, name: str) -> list[str]:
        return list(self.build.chain(name)) if name in self.projects + self.msbuild else []

    def not_followed(self) -> list[str]:
        """Imports whose file this reader could not work out."""
        self.build.load()
        return list(self.build.notes)

    # ------------------------------------------------------------------------ dependencies

    def dependencies(self) -> list[Dependency]:
        if self._deps is None:
            self.build.load()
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
        central = "true" in (v.lower() for v in props.get("managepackageversionscentrally", []))
        effective = self.effective(project)
        for node, _ in walk(self.build.xml(name)):
            if node.tag in ("Project", "Sdk", "Import"):
                out += self._sdk(node, name, props, effective)
            if node.tag not in KINDS:
                continue
            where, own = f"{name}:{node.line}", versions_of(node)
            for package in items(node, "Include", "Update"):
                pairs = [(v, where) for v in own]
                if not pairs and not node.attr("Include"):
                    continue                # metadata of a reference declared elsewhere
                if not pairs:
                    given = self.build.given(project, package, "PackageVersion", "Include", "Update") if central else []
                    given = given or self.build.given(project, package, node.tag, "Update")
                    pairs = [(v, f"{where} (version at {place})") for v, place in given] or [(None, where)]
                for version, place in pairs:
                    for one in expand(version, props):
                        for part in (one or "").split(";") if node.tag == "PackageDownload" else [one]:
                            form = version_form(part)
                            form = "exact" if form == "plain" and KINDS[node.tag] == "tool" else form
                            out.append(Dependency(KINDS[node.tag], package, part or None, form, place, sources_for(package, effective)))
        return out

    @staticmethod
    def _sdk(node: Node, name: str, props: dict, effective: Effective) -> list[Dependency]:
        if node.tag == "Project":
            named = [tuple(part.strip().split("/", 1)) for part in (node.attr("Sdk") or "").split(";") if "/" in part]
        else:
            package, _, version = (node.attr("Name" if node.tag == "Sdk" else "Sdk") or "").partition("/")
            named = [(package, node.attr("Version") or version)]
        out = []
        for package, written_version in named:
            for version in expand(written_version, props) if package and written_version else []:
                form = version_form(version)
                out.append(Dependency("msbuild-sdk", package, version, "exact" if form == "plain" else form,
                                      f"{name}:{node.line}", sources_for(package, effective)))
        return out

    def _old_list(self, name: str) -> list[Dependency]:
        effective = self.effective(name)
        return [Dependency("package", n.attr("id"), n.attr("version"), "exact" if n.attr("version") else "none", f"{name}:{n.line}",
                           sources_for(n.attr("id"), effective))
                for n in self.files.xml(name).iter() if n.tag == "package" and n.attr("id")]

    def _global_json(self) -> list[Dependency]:
        if not self.global_json:
            return []
        data, out = self.files.json(self.global_json), []
        sdk = written(mapping(data.get("sdk"), f"{self.global_json}: sdk").get("version"), f"{self.global_json}: sdk.version")
        if sdk:
            line = self.files.line_of(self.global_json, '"version"')
            out.append(Dependency("sdk", ".NET SDK", sdk, "exact", f"{self.global_json}:{line}", ["installed toolchain"],
                                  "not read (toolchain)"))
        effective = self.effective("")
        for name, version in mapping(data.get("msbuild-sdks"), f"{self.global_json}: msbuild-sdks").items():
            form = version_form(written(version, f"{self.global_json}: {name}"))
            out.append(Dependency("msbuild-sdk", name, version, "exact" if form == "plain" else form,
                                  f"{self.global_json}:{self.files.line_of(self.global_json, name)}", sources_for(name, effective)))
        return out

    def _local_tools(self) -> list[Dependency]:
        effective, out = self.effective(""), []
        for file in self.tools:
            for name, tool in mapping(self.files.json(file).get("tools"), f"{file}: tools").items():
                version = written(mapping(tool, f"{file}: {name}").get("version"), f"{file}: {name}")
                form = version_form(version)
                out.append(Dependency("tool", name, version, "exact" if form == "plain" else form,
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
            ready = self.files.has(lock) and all(props.get(p, [""])[-1].lower() == "true" for p in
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
        for target, packages in mapping(self.files.json(lock).get("dependencies"), f"{lock}: dependencies").items():
            for name, entry in mapping(packages, f"{lock}: {target}").items():
                fixed = isinstance(entry, dict) and bool(entry.get("resolved") and entry.get("contentHash"))
                held[name.lower()] = held.get(name.lower(), True) and fixed
        return held

    # ------------------------------------------------------------------------ SEC-S2 and SEC-S4

    def _config(self, name: str) -> Config:
        cleared, unmapped, sources, served, disabled, anchor = False, False, [], {}, {}, f"{name}:1"
        for node in self.files.xml(name).iter():
            if node.tag == "packageSources":
                anchor = f"{name}:{node.line}"
                for child in node.children:
                    if child.tag == "clear":
                        cleared, sources = True, []
                    elif child.tag == "add" and child.attr("key"):
                        sources.append(Source(child.attr("key"), child.attr("value") or "", f"{name}:{child.line}"))
                    elif child.tag == "remove":
                        sources = [s for s in sources if s.key.lower() != (child.attr("key") or "").lower()]
            elif node.tag == "disabledPackageSources":
                for child in node.children:
                    if child.tag == "clear":
                        disabled = {None: True}
                    elif child.tag == "add" and child.attr("key"):
                        disabled[child.attr("key").lower()] = (child.attr("value") or "").lower() == "true"
            elif node.tag == "packageSourceMapping":
                for child in node.children:
                    if child.tag == "clear":
                        unmapped, served = True, {}
                    elif child.tag == "packageSource" and child.attr("key"):
                        served[child.attr("key").lower()] = [p.attr("pattern") for p in child.children if p.attr("pattern")]
        return Config(cleared, unmapped, sources, served, disabled, anchor)

    def effective(self, name: str) -> Effective:
        """The sources that apply to a project file, or to the root when the name is empty."""
        found: dict[str, Source] = {}
        cleared, served, disabled, anchor = False, {}, {}, None
        named = [c for c, _ in self._named_configs(name) if c in self.configs]
        for config in named or [c for folder in reversed(folders_up(folder_of(name))) for c in self.configs if folder_of(c) == folder]:
            read = self._config(config)
            anchor = read.anchor
            if read.cleared:
                found, cleared = {}, True
            found.update({s.key.lower(): s for s in read.sources})
            served = {**({} if read.unmapped else served), **read.served}
            disabled = {**({} if None in read.disabled else disabled), **read.disabled}
        active = {k: s for k, s in found.items() if not disabled.get(k)}
        eff = Effective(list(active.values()), cleared, {found[k].key if k in found else k: v for k, v in served.items()}, anchor)
        restored = False
        for tag, sources in self._in_msbuild(name):
            if tag == "RestoreSources":             # it replaces the others; every value a condition chooses counts
                eff.sources, eff.cleared, restored = (eff.sources if restored else []) + sources, True, True
            else:
                eff.sources = eff.sources + sources
        return eff

    def _in_msbuild(self, name: str) -> list[tuple[str, list[Source]]]:
        """RestoreSources first, because it replaces the others, wherever each is written."""
        props, out = self.values(name), []
        for file in self.chain(name):
            for node, _ in walk(self.build.xml(file)):
                if node.tag in SOURCE_PROPERTIES and node.text.strip():
                    text = re.sub(rf"\$\({node.tag}\);?", "", node.text.strip(), flags=re.IGNORECASE)
                    urls = [u.strip() for one in expand(text, props) for u in one.split(";") if u.strip()]
                    out.append((node.tag, [Source(u, u, f"{file}:{node.line}") for u in dict.fromkeys(urls)]))
        return sorted(out, key=lambda pair: SOURCE_PROPERTIES.index(pair[0]))

    def _named_configs(self, name: str) -> list[tuple[str, str]]:
        """The configuration files RestoreConfigFile names, in place of those of the folders, each with where."""
        out, props = [], {k: v[-1] for k, v in self.values(name).items()} if self.chain(name) else {}
        for file in self.chain(name):
            for node, _ in walk(self.build.xml(file)):
                if node.tag == "RestoreConfigFile" and node.text.strip():
                    out.append((self.build.path(node.text, file, name, props) or node.text.strip(), f"{file}:{node.line}"))
        return out

    def sources(self) -> list[Source]:
        out = [s for config in self.configs for s in self._config(config).sources]
        out += [s for name in self.projects for _, sources in self._in_msbuild(name) for s in sources]
        return list(dict.fromkeys(out))

    def source_findings(self) -> list[Finding]:
        out, names = [], self.projects + self.old_lists
        top = min(names, key=lambda n: (n.count("/"), n))
        for name in names:
            out += [Finding("SEC-S2", where, f"restore reads its sources from {config}, which this check does not read",
                            "use a nuget.config of the repository", config) for config, where in self._named_configs(name) if config not in self.configs]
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
        expected = roll_forward(tail)
        if not expected:
            raise NotRun("sdk_roll_forward: not recorded in the tailoring")
        name, subject = self.global_json, ".NET SDK"
        if not name:
            return [Finding("SEC-S5", tail.at("sdk_roll_forward"), "no global.json at the repository root: the SDK is whatever is installed",
                            f"add global.json with sdk.version and rollForward {expected}", subject)]
        sdk = mapping(self.files.json(name).get("sdk"), f"{name}: sdk")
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


def roll_forward(tail: Tailoring) -> str | None:
    value = tail.text("sdk_roll_forward")
    if value and value not in ROLL_FORWARD:
        raise NotRun(f"{tail.at('sdk_roll_forward')}: sdk_roll_forward is {value} (use {', '.join(ROLL_FORWARD)})")
    return value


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
