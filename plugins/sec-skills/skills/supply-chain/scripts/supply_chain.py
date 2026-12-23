#!/usr/bin/env python3
"""Supply chain survey and checks for NuGet, Maven and Gradle projects.

Part of the sec-skills plugin, skill supply-chain. The skill copies the files of this folder into the project at
.sec-skills/scripts/, so that the checks run in CI without the plugin installed. Standard library only, Python 3.9 or
later. Besides git, only known-vulnerabilities starts another program: the tool the tailoring names.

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
import re
import subprocess
import sys
import traceback
from pathlib import Path
from typing import Callable, Iterator

import sec_common as common

common.require_version("0.5.0")       # before the names below, which an older copy may not have

import supply_gradle
import supply_maven
import supply_nuget
import supply_scan
from sec_common import EXIT_CLEAN, EXIT_NOT_RUN, Finding, NotRun, Tailoring, cell, one_line, yaml_text
from supply_model import Dependency, Project, norm, unique, without_secrets
from supply_text import short

SKILL, SCRIPT = "supply-chain", "skills/supply-chain/scripts/supply_chain.py"
TAILORING = ".sec-skills/supply-chain.md"
PINNING_VARIANTS = ("exact-version", "bracketed", "lock-file")
READERS = (supply_nuget, supply_maven, supply_gradle)
SCRIPT_SUFFIXES = (".sh", ".ps1", ".cmd", ".bat", ".yml", ".yaml", ".rsp")
SCRIPT_NAMES = ("dockerfile", "containerfile", "makefile", "jenkinsfile", "justfile")
SCANNER_IGNORES = (".trivyignore", ".trivyignore.yaml", "osv-scanner.toml", ".grype.yaml", ".snyk")
NOT_SCANNED_SUFFIXES = (".md", ".adoc", ".java", ".cs", ".fs", ".vb", ".kt", ".groovy", ".scala", ".ts", ".tsx", ".js", ".jsx", ".css", ".scss",
                        ".html", ".cshtml", ".razor", ".sql", ".svg", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf")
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
    "versions given on a command line (`-Dname=value`, `-Pname=value`)",
    "license obligations: licenses are reported as the package declares them, without judgement",
]
NOT_SCANNED = "known vulnerabilities: only the check `known-vulnerabilities` asks a tool about them"
OF_READER = {
    "nuget": ["packages a C# file declares by itself, with `#:package`"],
    "maven": ["repositories that the POM of a package adds for its own dependencies, unless Maven runs with `-itr` or behind one mirror",
              "the settings.xml of the machine that builds, which can add repositories and mirrors",
              "plugins Maven adds by itself, whose version comes with the Maven release",
              "what the wrapper's own scripts and jar do: only where they come from is read"],
    "gradle": ["the init scripts and the Gradle home of the machine that builds",
               "packages that code adds, a plugin's or the project's own in buildSrc: the build files are read, not run"],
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
        out += [f"`{n}`: not an MSBuild file, not read" for r in self.readers if r.name == "nuget" for n in r.skipped]
        return [line for r in self.readers for line in OF_READER[r.name]] + out + [common.files_note(self.files.root)]


# ---------------------------------------------------------------------------- checks

def pinning(tail: Tailoring) -> dict[str, str]:
    """The variant of each ecosystem: one for all of them, or one each."""
    value = tail.values.get("pinning", PINNING_VARIANTS[0])
    if not isinstance(value, dict):
        value = {name: tail.choice("pinning", PINNING_VARIANTS) if "pinning" in tail.values else value for name in OF_READER}
    wrong = [f"{k}: {v}" for k, v in value.items() if k not in OF_READER or v not in PINNING_VARIANTS]
    if wrong:
        raise NotRun(f"{tail.at('pinning')}: pinning has {', '.join(wrong)} (use {', '.join(OF_READER)}, each with {', '.join(PINNING_VARIANTS)})")
    return {name: value.get(name, PINNING_VARIANTS[0]) for name in OF_READER}


def check_pinned(repo: Repo, tail: Tailoring) -> list[Finding]:
    variants = pinning(tail)
    return [f for r in repo.readers for f in r.pinned(variants[r.name])]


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


def _is_script(name: str) -> bool:
    return name.endswith(SCRIPT_SUFFIXES) or name.startswith(SCRIPT_NAMES)


def _held(repo: Repo, module, named: dict) -> bool:
    """Whether the file a command names is one of the project that the check reads."""
    given = posixpath.normpath(named.get("file") or named.get("config") or "/")
    return repo.files.has(given) and module.reads("declared-sources", posixpath.basename(given).lower(), given)


def _not_held(line: str, pattern: re.Pattern, held: Callable[[dict], bool]) -> Iterator[int]:
    """Where a command starts that gives a source the project does not hold. A held file hides no other option of its command."""
    at = 0
    while match := pattern.search(line, at):
        if not held(match.groupdict()):
            yield match.start()
            at = match.end()
            continue
        start = next(match.start(name) for name, value in match.groupdict().items() if value)
        option = re.search(r"\s[-/]\S*?[\s=:]*[\"']?$", line[:start])
        start = option.start() if option else start
        line = line[:start] + " " * (match.end() - start) + line[match.end():]


def _in_commands(repo: Repo) -> list[Finding]:
    """Scripts and CI workflows that give the build a source on the command line."""
    out, present = [], {r.name for r in repo.readers}
    for name in repo.files.matching(_is_script):
        for number, line in _commands(repo.files.text(name)):
            line = f"msbuild {line}" if name.lower().endswith(".rsp") else line
            for module, reader in ((supply_nuget, "nuget"), (supply_maven, "maven"), (supply_gradle, "gradle")):
                if reader not in present:
                    continue
                starts = list(_not_held(line, module.COMMAND, lambda named: _held(repo, module, named)))
                if module is supply_maven:
                    maven = next(r for r in repo.readers if r.name == "maven")
                    starts += _not_held(line, module.POM_COMMAND, lambda named: maven.builds(named["file"]))
                text, fix = module.COMMAND_FINDING
                for start in starts:                # the whole command: another file or address is another exception
                    command = re.split(r"[;&|]", line[start:])[0]
                    out.append(Finding("SEC-S2", f"{name}:{number}", text, fix, f"{name}: {short(command, True)}"))
    return out


def _commands(text: str) -> list[tuple[int, str]]:
    """The lines of a script, each joined with those that continue it, with the number of the first. No comments."""
    out: list[tuple[int, str]] = []
    going_on, folded = False, -1
    for number, line in enumerate(text.splitlines(), start=1):
        if re.match(r"\s*(?:#|//|::|rem\s)", line, re.IGNORECASE):
            continue
        indent = len(line) - len(line.lstrip())
        folded = folded if not line.strip() or indent > folded else -1
        ended = re.sub(r"\s*[\\`^]\s*$", " ", line)
        if going_on or folded >= 0:
            out[-1] = (out[-1][0], f"{out[-1][1]} {ended.strip()} ")
        else:
            out.append((number, ended))
        going_on = ended != line
        if folded < 0 and re.search(r":\s*>[-+\d]*\s*$", line):          # a YAML text folded on one line
            folded = indent
    return out


def check_toolchain(repo: Repo, tail: Tailoring) -> list[Finding]:
    return [f for r in repo.readers for f in r.toolchain(tail)]


CHECKS = {"pinned-versions": check_pinned, "declared-sources": check_sources, "toolchain": check_toolchain,
          "known-vulnerabilities": None}       # answered by the project's tool, not by a reader


def _exceptions_well_formed(tail: Tailoring) -> None:
    """An expiry date written here would do nothing: it belongs to the decision."""
    for index, entry in enumerate(tail.items("exceptions")):
        extra = sorted(set(entry) - {"rule", "subject", "decision"}) if isinstance(entry, dict) else []
        if extra:
            raise NotRun(f"{tail.at(('exceptions', index))}: an exception has rule, subject and decision, not {', '.join(extra)} "
                         "(`until` goes in the decision's front matter)")


def _stopped(exc: Exception) -> str:
    return f"the script stopped on a file it cannot handle ({type(exc).__name__}: {str(exc)[:120]})"


def _show(exc: Exception) -> None:
    """The traceback, for who corrects the script, as harmless as a report: it can hold names the project chose."""
    lines = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__)).splitlines()
    sys.stderr.write("".join(f"{one_line(without_secrets(line))}\n" for line in lines))


def _check(name: str, root: Path, label: str) -> int:
    findings, reason, coverage, uncovered = None, "", [], list(NOT_COVERED)
    try:
        repo = Repo(root)
        uncovered += ([] if name == "known-vulnerabilities" else [NOT_SCANNED]) + repo.not_covered()
        tail = common.load_tailoring(root, label)
        if not repo.readers:
            raise NotRun("no NuGet, Maven or Gradle project found")
        _exceptions_well_formed(tail)
        if name == "known-vulnerabilities":
            findings, coverage = supply_scan.reported(root, tail, [r.name for r in repo.readers])
            coverage += [f"{n} can hide advisories from the report: read it, because nothing here says who accepted them"
                         for n in repo.files.matching(lambda n: n in SCANNER_IGNORES)]
        else:
            findings = CHECKS[name](repo, tail)
        if name == "pinned-versions":
            coverage = [line for r in repo.readers if r.name == "maven" for line in r.unsure()]
        coverage += [line for r in repo.readers if r.name == "nuget" for line in r.not_followed()] if name in ("pinned-versions", "declared-sources") else []
        subjects = {(f.rule, f.subject) for f in findings}
        coverage += [f"exception {e['rule']}, {e['subject']}: no finding has this subject, so it waives nothing" for e in tail.items("exceptions")
                     if isinstance(e, dict) and e.get("subject") and e.get("rule") in CHECK_RULES[name] and (e["rule"], e["subject"]) not in subjects]
        findings = common.apply_exceptions(root, tail, findings, CHECK_RULES[name])
    except NotRun as exc:
        findings, reason = None, str(exc)
    except Exception as exc:                        # a traceback would exit with 1, which says findings
        _show(exc)
        findings, reason = None, _stopped(exc)
    elsewhere = {r: f"see the check `{c}`" for c, rs in CHECK_RULES.items() if c != name for r in rs}
    head = common.header(f"Supply chain check: {name}", root, label if (root / label).is_file() else "none", "supply_chain.py")
    sys.stdout.write(without_secrets(common.check_report(name, head, uncovered, RULES, CHECK_RULES[name], elsewhere, findings, reason, coverage)))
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
            if reader.name == "gradle" else reader.not_followed()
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
    return without_secrets("\n".join(out + ["```", ""]))


# ---------------------------------------------------------------------------- check selection

def _reads(check: str, rel: str) -> bool:
    """Whether a check reads this path: the checks read nothing else, so other paths cannot change their outcome."""
    name = posixpath.basename(rel).lower()
    if check == "known-vulnerabilities":            # nobody knows here what the tool reads, its own settings included
        return not name.endswith(NOT_SCANNED_SUFFIXES) or any(m.reads("declared-sources", name, rel) for m in READERS)
    return any(m.reads(check, name, rel) for m in READERS) or (check == "declared-sources" and _is_script(name))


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
    """Which checks the change since a ref needs. Anything uncertain selects every check."""
    changed = changed_files(root, since)
    if changed is None:
        return {**{c: True for c in CHECKS}, "reason": f"diff not computed against {one_line(since)}: every check runs"}
    decisions = tail.values.get("decisions_dir") if tail else None
    folder = posixpath.normpath(decisions) if isinstance(decisions, str) and decisions else ".sec-skills"
    if folder == "." or any(f.startswith((".sec-skills/", f"{folder}/")) or f == posixpath.normpath(tailoring) for f in changed):
        return {**{c: True for c in CHECKS}, "reason": "tailoring, decisions or script copy changed: every check runs"}
    chosen = {c: any(_reads(c, f) for f in changed) for c in CHECKS}
    read = sum(1 for f in changed if any(_reads(c, f) for c in CHECKS))
    return {**chosen, "reason": f"{len(changed)} files changed since {one_line(since)}, {read} read by the checks"}


# ---------------------------------------------------------------------------- command line

def config(root: Path, tail: Tailoring) -> str:
    """Every value, after the validation the checks make of them, then what nobody chose yet."""
    readers = [r.name for r in Repo(root).readers]
    pinning(tail)
    open_sources = [f"{where}: source {e['key']} {problem}\n" for e, where in declared(tail) if e["origin"] == "added"
                    for problem in [_undecided(root, tail, e)] if problem]
    supply_nuget.roll_forward(tail)
    if tail.values.get("vulnerability_command"):
        supply_scan.command_of(tail)
    supply_scan.proven(tail, "")
    _exceptions_well_formed(tail)
    ineffective = common.exceptions_without_effect(root, tail, list(RULES))
    needed = ("pinning", "vulnerability_command", *(["sdk_roll_forward"] if "nuget" in readers else []))
    missing = [k for k in needed if not tail.values.get(k)]
    missing += ["vulnerability_proof"] if tail.values.get("vulnerability_command") and not tail.values.get("vulnerability_proof") else []
    out = json.dumps({k: v for k, v in tail.values.items()}, indent=2, ensure_ascii=False) + "\n"
    return common.harmless(out) + ineffective + "".join(open_sources) + (f"not chosen yet: {', '.join(missing)}\n" if missing else "")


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
        p.add_argument("--tailoring", default=TAILORING, help=f"tailoring file, absolute or relative to the root (default: {TAILORING})")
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
        print(f"{args.command} not run: {one_line(without_secrets(str(exc)))}", file=sys.stderr)
        return EXIT_NOT_RUN
    except Exception as exc:
        _show(exc)
        print(f"{args.command} not run: {one_line(without_secrets(_stopped(exc)))}", file=sys.stderr)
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
