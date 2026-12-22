"""The services of a repository: which sources belong to each, so that one never lends another its declarations.

A unit is a project that starts a service, with the projects it references. Sources of projects no service references
form units of their own: they are read all the same.
"""

from __future__ import annotations

import posixpath
import re
from pathlib import Path

import sec_common as common
from sec_source import Source

STARTS = {".cs": re.compile(r"\bWebApplication\s*\.\s*Create|\bHost\s*\.\s*Create\w*Builder\b|\bWebHost\w*\b|\bUseStartup\b"),
          ".java": re.compile(r"@\s*SpringBootApplication\b|\bSpringApplication\b")}
BUILD_FILES = {".cs": (".csproj",), ".java": ("pom.xml", "build.gradle", "build.gradle.kts")}


def units(root: Path, sources: list[Source], suffix: str) -> list[tuple[str, list[Source]]]:
    """(label, sources) of each unit; one unit without a label when the repository has a single project."""
    projects = {posixpath.dirname(rel): (rel, common.read_source(path)) for rel, path in common.walk(root, BUILD_FILES[suffix])}
    owned: dict[str | None, list[Source]] = {}
    for source in sources:
        owned.setdefault(_owner(source.rel, projects), []).append(source)
    if len(owned) <= 1:
        return [("", sources)] if sources else []
    folders = [f for f in owned if f is not None]
    starting = [f for f in folders if any(STARTS[suffix].search(s.code) for s in owned[f])]
    # a service that names another one, such as an orchestration host, runs beside it: it is not made of its code
    needs = {f: _references(f, *projects[f], projects) - set(starting) for f in projects}
    out, reached = [], set()
    for folder in sorted(starting):
        closure = _closure(folder, needs)
        reached |= closure
        out.append((folder, closure))
    left = [f for f in folders if f not in reached]
    for folder in sorted(f for f in left if not any(f in needs[o] for o in left if o != f)) or sorted(left):
        out.append((folder, _closure(folder, needs)))
    read = [(folder or ".", [s for f in sorted(closure) for s in owned.get(f, [])]) for folder, closure in out]
    return read + ([("no project", owned[None])] if None in owned else [])


def _owner(rel: str, projects: dict) -> str | None:
    folder = posixpath.dirname(rel)
    while folder not in projects:
        if not folder:
            return None
        folder = posixpath.dirname(folder)
    return folder


def _closure(folder: str, needs: dict) -> set:
    out, queue = set(), [folder]
    while queue:
        current = queue.pop()
        if current not in out:
            out.add(current)
            queue += needs.get(current, [])
    return out


def _references(folder: str, rel: str, text: str, projects: dict) -> set:
    """Folders of the projects of the repository that the build file names."""
    if rel.endswith(".csproj"):
        paths = [m.replace("\\", "/") for m in re.findall(r"<ProjectReference\s[^>]*Include\s*=\s*[\"']([^\"']+)", text)]
        return {posixpath.dirname(posixpath.normpath(posixpath.join(folder, p))) for p in paths} & set(projects)
    if rel.endswith("pom.xml"):
        wanted = {a for d in re.findall(r"<dependency>(.*?)</dependency>", text, re.DOTALL)
                  for a in re.findall(r"<artifactId>\s*([^<\s]+)", d)}
        return {f for f, (r, t) in projects.items() if r.endswith("pom.xml") and _artifact(t) in wanted}
    named = {p.strip(":").replace(":", "/") for p in re.findall(r"\bproject\s*\(\s*(?:path\s*[:=]\s*)?[\"'](:[^\"']+)", text)}
    named |= {re.sub(r"(?<!^)(?=[A-Z])", "-", p).lower().replace(".", "/") for p in re.findall(r"\(\s*projects\.([\w.]+)\s*\)", text)}
    return {f for f in projects if any(f == n or f.endswith("/" + n) for n in named)}


def _artifact(pom: str) -> str | None:
    own = re.sub(r"<(parent|dependencies|dependencyManagement|build|profiles)>.*?</\1>", "", pom, flags=re.DOTALL)
    match = re.search(r"<artifactId>\s*([^<\s]+)", own)
    return match.group(1) if match else None
