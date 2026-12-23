#!/usr/bin/env python3
"""Supply chain survey and checks for NuGet, Maven and Gradle projects.

Part of the sec-skills plugin, skill supply-chain. The skill copies the files of this folder into the project at
.sec-skills/scripts/, so that the checks run in CI without the plugin installed. Standard library only, Python 3.9 or
later. Only known-vulnerabilities starts another program: the tool the tailoring names.

    supply_chain.py survey [--packages-dir DIR] [--maven-repo DIR] [--gradle-cache DIR] [--out FILE]
    supply_chain.py check <pinned-versions|declared-sources|toolchain|known-vulnerabilities>
    supply_chain.py select --since REF            which checks the change since a ref needs
    supply_chain.py config                        print the tailoring's values
    supply_chain.py skill-run [--since STAMP] [--outcome ok|failed|not_run]

Exit status: 0 no findings on the rules verified (or the command did its work), 1 findings, 2 not run.
When HARNESS_TRACE_DIR names an absolute folder, every run appends one event to sec-skills.jsonl there.
"""

from __future__ import annotations

import argparse
import json
import posixpath
import subprocess
import sys
from pathlib import Path

import sec_common as common

common.require_version("0.5.0")       # before the names below, which an older copy may not have

import supply_gradle
import supply_maven
import supply_nuget
import supply_scan
from sec_common import EXIT_CLEAN, EXIT_NOT_RUN, Finding, NotRun, Tailoring, cell, one_line, yaml_text
from supply_model import Dependency, Project, norm, unique

SKILL, SCRIPT = "supply-chain", "skills/supply-chain/scripts/supply_chain.py"
TAILORING = ".sec-skills/supply-chain.md"
PINNING_VARIANTS = ("exact-version", "bracketed", "lock-file")
READERS = (supply_nuget, supply_maven, supply_gradle)
SCRIPT_SUFFIXES = (".sh", ".ps1", ".cmd", ".bat", ".yml", ".yaml")
NOT_READ = {
    "package.json": "npm", "requirements.txt": "pip", "pyproject.toml": "python", "pipfile": "pipenv", "go.mod": "go",
    "cargo.toml": "cargo", "gemfile": "bundler", "composer.json": "composer", "build.sbt": "sbt", "ivy.xml": "ivy",
    "dockerfile": "container image",
}
RULES = {
    "SEC-S1": ("medium", "Every direct dependency resolves to one version fixed in the repository."),
    "SEC-S2": ("medium", "Packages are restored only from sources declared in the tailoring."),
    "SEC-S3": ("medium", "A source added after setup cites the decision that accepted it."),
    "SEC-S4": ("high", "With more than one source, the build says which packages each source may serve."),
    "SEC-S5": ("low", "The build tool is fixed in the repository, as the tailoring records."),
    "SEC-S6": ("medium", "What the project's vulnerability tool reports is fixed, or accepted by a person."),
}
CHECK_RULES = {
    "pinned-versions": ["SEC-S1"],
    "declared-sources": ["SEC-S2", "SEC-S3", "SEC-S4"],
    "toolchain": ["SEC-S5"],
    "known-vulnerabilities": ["SEC-S6"],
}
NOT_COVERED = [
    "transitive dependencies, beyond what a lock file fixes: only what the repository declares directly is read",
    "SBOM and package signatures",
    "CI actions, container images and other build-time downloads",
    "the content and behaviour of the packages: a declared, pinned source is not a trusted one",
    "license obligations: licenses are reported as the package declares them, without judgement",
]
NOT_SCANNED = "known vulnerabilities: only the check `known-vulnerabilities` asks a tool about them"
OF_READER = {
    "nuget": ["packages a C# file declares by itself, with `#:package`"],
    "maven": ["the settings.xml of the machine that builds, which can add repositories and mirrors",
              "plugins Maven adds by itself, whose version comes with the Maven release"],
    "gradle": ["the init scripts and the Gradle home of the machine that builds",
               "packages and repositories that a plugin's own code adds: the build files are read, not run"],
}


# ---------------------------------------------------------------------------- the project

class Repo:
    """The project with a reader for each ecosystem it uses."""

    def __init__(self, root: Path):
        self.files = Project(root)
        self.readers = [r for r in (supply_nuget.NuGet(self.files), supply_maven.Maven(self.files), supply_gradle.Gradle(self.files))
                        if r.present()]

    def not_covered(self) -> list[str]:
        out = [f"{NOT_READ[posixpath.basename(n).lower()]} dependencies declared in `{n}`: ecosystem not supported, not read"
               for n in self.files.names if posixpath.basename(n).lower() in NOT_READ]
        return [line for r in self.readers for line in OF_READER[r.name]] + out + [common.files_note(self.files.root)]


# ---------------------------------------------------------------------------- checks

def check_pinned(repo: Repo, tail: Tailoring) -> list[Finding]:
    variant = tail.choice("pinning", PINNING_VARIANTS) if "pinning" in tail.values else PINNING_VARIANTS[0]
    return [f for r in repo.readers for f in r.pinned(variant)]


def declared(tail: Tailoring) -> list[tuple[dict, str]]:
    """The entries of `sources`, each with where it is written."""
    out = []
    for index, entry in enumerate(tail.items("sources")):
        where = tail.at(("sources", index))
        if not isinstance(entry, dict) or not entry.get("key") or not isinstance(entry.get("url"), str):
            raise NotRun(f"{where}: an entry of sources needs key and url")
        if entry.get("origin") not in ("setup", "added"):
            raise NotRun(f"{where}: origin of {entry['key']} is {entry.get('origin') or 'not set'} (use setup or added)")
        out.append((entry, where))
    if not out:
        raise NotRun("sources: no declared source in the tailoring")
    return out


def check_sources(repo: Repo, tail: Tailoring) -> list[Finding]:
    entries = declared(tail)
    urls, out = {norm(e["url"]) for e, _ in entries}, []
    for entry, where in entries:
        problem = _undecided(repo.files.root, tail, entry) if entry["origin"] == "added" else None
        if problem:
            out.append(Finding("SEC-S3", where, f"source {entry['key']} was added after setup {problem}",
                               "have a person accept the source in a decision that lists SEC-S3 in realizes, and cite its id", str(entry["key"])))
    for reader in repo.readers:
        out += [Finding("SEC-S2", s.where, f"source {s.key} ({s.url}) is not declared" if s.key != s.url else f"source {s.url} is not declared",
                        "remove it, or declare it in the tailoring with the decision that accepts it", s.key)
                for s in reader.sources() if s.url != supply_gradle.LOCAL and norm(s.url) not in urls]
        out += reader.source_findings()
    return unique(out + _in_commands(repo))


def _undecided(root: Path, tail: Tailoring, entry: dict) -> str | None:
    if not entry.get("decision"):
        return "without a decision"
    folder = tail.text("decisions_dir")
    if not folder or not (root / folder).is_dir():
        raise NotRun(f"{tail.at('decisions_dir')}: source {entry['key']} cites a decision, and decisions_dir is not a folder")
    problem = common.decision_problem(root, folder, str(entry["decision"]), "SEC-S3")
    return f"and its decision does not hold: {problem}" if problem else None


def _in_commands(repo: Repo) -> list[Finding]:
    """Scripts and CI workflows that give the build a source on the command line."""
    out, present = [], {r.name for r in repo.readers}
    for name in repo.files.matching(lambda n: n.endswith(SCRIPT_SUFFIXES)):
        for number, line in enumerate(repo.files.text(name).splitlines(), start=1):
            for module, reader in ((supply_nuget, "nuget"), (supply_maven, "maven"), (supply_gradle, "gradle")):
                match = module.COMMAND.search(line) if reader in present else None
                if match and not repo.files.has(posixpath.normpath(match.groupdict().get("file") or "/")):
                    text, fix = module.COMMAND_FINDING
                    out.append(Finding("SEC-S2", f"{name}:{number}", text, fix, name))
    return out


def check_toolchain(repo: Repo, tail: Tailoring) -> list[Finding]:
    return [f for r in repo.readers for f in r.toolchain(tail)]


CHECKS = {"pinned-versions": check_pinned, "declared-sources": check_sources, "toolchain": check_toolchain,
          "known-vulnerabilities": None}       # answered by the project's tool, not by a reader


def _check(name: str, root: Path, label: str) -> int:
    findings, reason, coverage, uncovered = None, "", [], list(NOT_COVERED)
    try:
        repo = Repo(root)
        uncovered += ([] if name == "known-vulnerabilities" else [NOT_SCANNED]) + repo.not_covered()
        tail = common.load_tailoring(root, label)
        if not repo.readers:
            raise NotRun("no NuGet, Maven or Gradle project found")
        if name == "known-vulnerabilities":
            findings, coverage = supply_scan.reported(root, tail)
        else:
            findings = CHECKS[name](repo, tail)
        if name == "pinned-versions":
            coverage = [line for r in repo.readers if r.name == "maven" for line in r.unsure()]
        findings = common.apply_exceptions(root, tail, findings, CHECK_RULES[name])
    except NotRun as exc:
        findings, reason = None, str(exc)
    elsewhere = {r: f"see the check `{c}`" for c, rs in CHECK_RULES.items() if c != name for r in rs}
    head = common.header(f"Supply chain check: {name}", root, label if (root / label).is_file() else "none", "supply_chain.py")
    sys.stdout.write(common.check_report(name, head, uncovered, RULES, CHECK_RULES[name], elsewhere, findings, reason, coverage))
    return common.exit_status(findings)


# ---------------------------------------------------------------------------- survey

def _home_relative(path: Path) -> str:
    for candidate, home in ((path, Path.home()), (path.resolve(), Path.home().resolve())):
        try:
            return "~/" + candidate.relative_to(home).as_posix()
        except ValueError:
            continue
    return path.as_posix()


def survey(repo: Repo, tailoring: str, caches: dict) -> str:
    root = repo.files.root
    rows: list[tuple[str, Dependency]] = []
    sources = []
    for reader in repo.readers:
        cache = reader.cache(caches.get(reader.name))
        for dep in reader.dependencies():
            dep.license = reader.license(dep, cache)
            rows.append((reader.name, dep))
        sources += [(reader.name, s) for s in reader.sources()]
    folders = [f"`{one_line(_home_relative(r.cache(caches.get(r.name))))}`" for r in repo.readers]
    out = common.header("Supply chain survey", root, tailoring, "supply_chain.py")
    out += common.not_covered(NOT_COVERED + [NOT_SCANNED] + repo.not_covered()) + ["## Coverage", ""]
    out += [f"- Read in full: {', '.join(f'`{one_line(n)}`' for n in sorted(repo.files.opened)) or 'nothing'}"]
    if folders:
        out.append(f"- Licenses read from the local package cache at {', '.join(folders)}; a package not restored there is reported as not read.")
    for reader in repo.readers:
        notes = reader.unsure() if reader.name == "maven" else [f"in a catalog and used by no build file: {u}" for u in reader.unused()] \
            if reader.name == "gradle" else []
        notes += [f"{f.where}: {f.text}" for f in reader.unread()] if reader.name == "gradle" else []
        out += [f"- {one_line(note)}" for note in notes]
    out += ["", "## Direct dependencies", "", "| # | Kind | Name | Version | Form | Declared at | Sources | License |", "|---|---|---|---|---|---|---|---|"]
    out += [f"| {n} | {eco} {d.kind} | {cell(d.name)} | {cell(d.version or '—')} | {d.form} | `{cell(d.where)}` | {cell(', '.join(d.sources))} | {cell(d.license)} |"
            for n, (eco, d) in enumerate(rows, start=1)]
    out += ["", "## Package sources", "", "| Ecosystem | Key | URL | Declared at |", "|---|---|---|---|"]
    out += [f"| {eco} | {cell(s.key)} | {cell(s.url)} | `{cell(s.where)}` |" for eco, s in sources]
    if any(r.name == "nuget" and not r.configs for r in repo.readers):
        out.append("| nuget | — | no nuget.config in the repository: restore uses machine-level sources | — |")
    out += ["", "```yaml", f"survey: {{commit: {yaml_text(common.git_state(root))}, rows: {len(rows)}}}", "dependencies:" if rows else "dependencies: []"]
    out += [f"  - {{ecosystem: {eco}, kind: {d.kind}, name: {yaml_text(d.name)}, version: {yaml_text(d.version)}, form: {d.form}, "
            f"where: {yaml_text(d.where)}, sources: {yaml_text(d.sources)}, license: {yaml_text(d.license)}}}" for eco, d in rows]
    return "\n".join(out + ["```", ""])


# ---------------------------------------------------------------------------- check selection

def _reads(check: str, rel: str) -> bool:
    """Whether a check reads this path: the checks read nothing else, so other paths cannot change their outcome."""
    name = posixpath.basename(rel).lower()
    if check == "known-vulnerabilities":            # the tool may read any of them
        return any(m.reads(c, name, rel) for m in READERS for c in ("pinned-versions", "declared-sources"))
    return any(m.reads(check, name, rel) for m in READERS) or (check == "declared-sources" and name.endswith(SCRIPT_SUFFIXES))


def _git_names(root: Path, *args: str) -> list[str]:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True)
    return [n for n in done.stdout.decode("utf-8", "surrogateescape").split("\0") if n]


def changed_files(root: Path, since: str) -> list[str] | None:
    """Paths under the root changed since a ref, working tree and untracked files included; None when git cannot tell."""
    if not since or since.startswith("-"):
        return None
    try:
        return sorted({*_git_names(root, "diff", "--name-only", "--no-renames", "--relative", "-z", since, "--"),
                       *_git_names(root, "ls-files", "--others", "--exclude-standard", "-z")})
    except (OSError, subprocess.CalledProcessError):
        return None


def select(root: Path, since: str, tail: Tailoring | None, tailoring: str) -> dict:
    """Which checks the change since a ref needs (EFF-1). Anything uncertain selects every check."""
    changed = changed_files(root, since)
    if changed is None:
        return {**{c: True for c in CHECKS}, "reason": f"diff not computed against {one_line(since)}: every check runs"}
    decisions = (tail.values.get("decisions_dir") if tail else None) or ""
    settings = (".sec-skills/", *([decisions.strip("/") + "/"] if isinstance(decisions, str) and decisions.strip("/") else []))
    if any(f.startswith(settings) or f == tailoring for f in changed):
        return {**{c: True for c in CHECKS}, "reason": "tailoring, decisions or script copy changed: every check runs"}
    chosen = {c: any(_reads(c, f) for f in changed) for c in CHECKS}
    read = sum(1 for f in changed if any(_reads(c, f) for c in CHECKS))
    return {**chosen, "reason": f"{len(changed)} files changed since {one_line(since)}, {read} read by the checks"}


# ---------------------------------------------------------------------------- command line

def config(root: Path, tail: Tailoring) -> str:
    """Every value, after the validation the checks make, then what nobody chose yet."""
    if "pinning" in tail.values:
        tail.choice("pinning", PINNING_VARIANTS)
    declared(tail)
    ineffective = common.exceptions_without_effect(root, tail, list(RULES))
    missing = [k for k in ("pinning", "vulnerability_command") if not tail.values.get(k)]
    missing += ["vulnerability_proof"] if tail.values.get("vulnerability_command") and not tail.values.get("vulnerability_proof") else []
    out = json.dumps({k: v for k, v in tail.values.items()}, indent=2, ensure_ascii=False) + "\n"
    return common.harmless(out) + ineffective + (f"not chosen yet: {', '.join(missing)}\n" if missing else "")


def parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("survey", help="describe the direct dependencies, without judging")
    s.add_argument("--packages-dir", help="NuGet global packages folder (default: NUGET_PACKAGES or ~/.nuget/packages)")
    s.add_argument("--maven-repo", help="Maven local repository (default: ~/.m2/repository)")
    s.add_argument("--gradle-cache", help="Gradle module files (default: ~/.gradle/caches/modules-2/files-2.1)")
    s.add_argument("--out", help="write the report to this file instead of standard output")
    c = sub.add_parser("check", help="run one check")
    c.add_argument("name", choices=sorted(CHECKS))
    e = sub.add_parser("select", help="say which checks the change since a ref needs, as name=true|false lines")
    e.add_argument("--since", required=True, help="git ref of the last verification, e.g. the pull request's base")
    g = sub.add_parser("config", help="print the tailoring's values, and fail on one it cannot use")
    for p in (s, c, e, g):
        p.add_argument("--root", default=".", help="project root (default: current folder)")
        p.add_argument("--tailoring", default=TAILORING, help=f"tailoring file, relative to the root (default: {TAILORING})")
    run_ = sub.add_parser("skill-run", help="record the skill's own run: once to open it, once to close it")
    run_.add_argument("--since", help="the stamp the opening call printed")
    run_.add_argument("--outcome", choices=("ok", "failed", "not_run"), default="ok")
    return parser.parse_args(argv)


def run(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    if args.command == "check":
        return _check(args.name, root, args.tailoring)
    if args.command == "select":
        try:
            tail = common.load_tailoring(root, args.tailoring)
        except NotRun:
            tail = None
        chosen = select(root, args.since, tail, args.tailoring)
        sys.stdout.write("".join(f"{k}={str(v).lower() if isinstance(v, bool) else v}\n" for k, v in chosen.items()))
        return EXIT_CLEAN
    try:
        if args.command == "config":
            sys.stdout.write(config(root, common.load_tailoring(root, args.tailoring)))
            return EXIT_CLEAN
        caches = {"nuget": args.packages_dir, "maven": args.maven_repo, "gradle": args.gradle_cache}
        text = survey(Repo(root), args.tailoring if (root / args.tailoring).is_file() else "none", caches)
    except NotRun as exc:
        print(f"{args.command} not run: {one_line(exc)}", file=sys.stderr)
        return EXIT_NOT_RUN
    if args.out:
        common.write_text(Path(args.out), text)
    else:
        sys.stdout.write(text)
    return EXIT_CLEAN


def main(argv: list[str] | None = None) -> int:
    args = parse(argv)
    if args.command == "skill-run":
        print(common.skill_run(SKILL, args.since, args.outcome))
        return EXIT_CLEAN
    return common.traced(SKILL, SCRIPT, args.command, lambda: run(args), getattr(args, "name", ""))


if __name__ == "__main__":
    sys.exit(main())
