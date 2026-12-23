---
checks:
  - id: pinned-versions
    run: "python3 .sec-skills/scripts/supply_chain.py check pinned-versions"
    rules: [SEC-S1]
  - id: declared-sources
    run: "python3 .sec-skills/scripts/supply_chain.py check declared-sources"
    rules: [SEC-S2, SEC-S3, SEC-S4]
  - id: toolchain
    run: "python3 .sec-skills/scripts/supply_chain.py check toolchain"
    rules: [SEC-S5]
  - id: known-vulnerabilities
    run: "python3 .sec-skills/scripts/supply_chain.py check known-vulnerabilities"
    rules: [SEC-S6]
---

# Supply chain checks

Contents: outcomes · the vulnerability tool · exceptions and decisions · selection on a pull request · execution traces.

Each check runs with one command from the project root. The commands use the copy of the skill's scripts in
`.sec-skills/scripts/`, so that they run in CI without the plugin. They need Python 3.9 or later and, in a git checkout,
git. The first three only read files, and need no network; `known-vulnerabilities` starts the tool the tailoring names,
which usually does.

| Exit status | Outcome printed | Meaning |
|-------------|-----------------|---------|
| 0 | `no findings on the rules verified` | the check ran and found nothing on the rules it verifies |
| 1 | `failed` | at least one finding |
| 2 | `not run: <reason>` | no tailoring file, no project it can read, an unknown variant, a file that cannot be parsed or handled, no vulnerability tool or one that did not do its work |

Every report opens with what it does not cover, lists the rules it verifies and those it leaves to other checks, and
ends with a block a script can read:

```yaml
findings:
  - {n: 1, source: check, severity: medium, rule: SEC-S1, where: "src/App/App.csproj:12", waived_by: null}
verdict: {high: 0, medium: 1, low: 0}
not_run: []
```

A report never says that the dependencies are safe: a source that is declared and a version that is fixed say where
the code comes from, not whether it can be trusted.

## The vulnerability tool

`vulnerability_command` is any program that writes a SARIF report. It runs from the project root, without a shell: no
pipes, variables or `&&`. It is stopped after 15 minutes, and then the outcome is `not run`; `{report}` stands for the
path the report must be written to. For example:

```yaml
vulnerability_command: "osv-scanner scan source --recursive --format sarif --output-file {report} ."
vulnerability_proof:
  - {ecosystem: maven, command: "osv-scanner scan source --recursive --format sarif --output-file {report} .", reported: "2030-01-31: org.example:rooms 1.0, CVE-2020-12345"}
```

That form was tried with OSV-Scanner 2.8; the help of the installed tool has the options of its release. Its
documentation says which files it reads, and it must read the ones this project commits: tools of this kind read lock
files and `pom.xml`, and **not the Gradle build files**, so a Gradle project needs its lock files committed.

An empty report proves nothing by itself, because a tool that finds no file it knows can also report nothing. So the
check counts "nothing reported" only when `vulnerability_proof` has an entry for each ecosystem of the project (`nuget`,
`maven`, `gradle`), made with the same command: the tool was seen to report a vulnerable package declared in this
project's own way. Without it, the outcome is `not run`.

| The tool | Outcome of the check |
|---|---|
| reports advisories | `failed`, one finding each, whatever the tool's exit status |
| reports nothing, exit status 0, with a proof | `no findings on the rules verified` |
| reports nothing, without a proof | `not run` |
| is missing, fails, writes no report, or says it did not complete | `not run`, with the reason, and the last line it printed when there is one |

"Coverage" repeats what the tool printed about files it could not read, and names the ignore files the check knows
(SEC-S6 in [rules.md](rules.md)).

In CI, let exit status 2 fail the step like 1: a tool that could not reach its advisories has verified nothing. A team
that does not want a pull request to wait for that runs this check on the schedule alone.

## Exceptions and decisions

```yaml
decisions_dir: docs/adr
exceptions:
  - {rule: SEC-S6, subject: CVE-2020-12345, decision: ADR-0007}
  - {rule: SEC-S1, subject: "org.example:rooms", decision: ADR-0009}
```

The tailoring only points: what waives a finding is the decision file, a Markdown file in `decisions_dir` or below it
with these keys in its front matter:

```yaml
id: ADR-0007
status: accepted
realizes: [SEC-S6]
until: 2030-01-31      # optional: after this day the exception stops working
```

The subject is what the finding names:

| Rule | Subject |
|---|---|
| SEC-S1 | the package; for a declaration, a build file or a module that cannot be read, its text as the finding shows it |
| SEC-S2 | one of those below |
| SEC-S3 | the source's key |
| SEC-S4 | the keys the finding lists, in its order; `<keys>: <pattern>` for a pattern two sources share |
| SEC-S5 | `.NET SDK`, `Maven` or `Gradle`; `Maven: <folder>` or `Gradle: <folder>` for a build in a folder |
| SEC-S6 | the advisory's identifier |

The reports show `***` in place of the user, the password and the tokens an address carries, and of any value given to a
name that sounds like a secret (`password`, `apiKey`, `authHeader`, `credentials { }`): in doubt it is hidden. A secret
written in another way, such as in the middle of a path, can still be shown: keep secrets out of build files. A source
is declared, and an exception written, in that form. An exception does not compare what is under `***`: read the line
before you accept it.

For SEC-S2:

- the source's key, for one that is not declared; `machine-level sources`; `mavenLocal()`;
- the address of a build script fetched from the network;
- the text of a repository, a script, a build file or a module that cannot be read, as the finding shows it;
- `<file>: <what the command gives the build> #<mark>`, for a command, as the finding shows it, from the name of the
  tool to the mark, such as `ci/build.sh: mvn -s ci/settings.xml #1a2b3c4d`. The mark stands for the whole command: when
  a word of it changes, other than the value in `password=...`, the exception has to be given again. Who knows the rest
  of the command can use the mark to test a guess at a password written as a word of its own;
- the path of the build's code that adds repositories;
- the settings file as `.mvn/maven.config` writes it, or the file `RestoreConfigFile` names;
- the build file, such as `app/build.gradle`, when no repository was found for its packages.

An exception whose subject matches no finding is listed under "Coverage", and so is an MSBuild import that could not be
followed. An exception whose decision is missing, not accepted, out of date or silent on the rule waives nothing, and is
a finding of that rule. A source with `origin: added` needs a decision with the same keys, which lists `SEC-S3`.

## Selection on a pull request

`python3 .sec-skills/scripts/supply_chain.py select --since <ref>` reads `git diff --name-only <ref>` and the
untracked files, and prints which checks the change needs, one line each, in a form a CI step can append to its
outputs:

```text
pinned-versions=true
declared-sources=true
toolchain=false
known-vulnerabilities=true
reason=3 files changed since origin/main, 1 read by the checks
```

| Check | Runs when one of these changed |
|-------|--------------------------------|
| `pinned-versions` | every file that declares packages or sources, the lock files, and the scripts of the next row, which can name a POM |
| `declared-sources` | the same files without the lock files, scripts (`.sh`, `.ps1`, `.cmd`, `.bat`, `.rsp`), any `.yml` or `.yaml` file (CI workflows included), Dockerfiles, `Containerfile`, Makefiles, `Jenkinsfile`, `justfile` |
| `toolchain` | `global.json`, the wrappers' scripts and settings, `pom.xml`, the Gradle build files and the same scripts |
| `known-vulnerabilities` | any file but source code, images and documentation, because the tool may read it |

The files that declare packages or sources: project files, `*.props`, `*.targets`, `packages.config`, `nuget.config`,
`global.json`, `dotnet-tools.json`; every `*.xml` and `*.pom`, because a module or an import can have any name, and what
Maven reads in `.mvn/`; `*.gradle`,
`*.gradle.kts`, `*.versions.toml`, `gradle.properties` and the code of `buildSrc` and `build-logic`; the settings of the
Maven and Gradle wrappers.

Anything under `.sec-skills/` (the tailoring and the script copy) or in `decisions_dir`, an unknown ref or a diff git
cannot compute selects every check. `select` always exits with 0: it chooses, it does not verify. The full run of every
check belongs to the scheduled job and to every push to the integration branch.

## Execution traces

When `HARNESS_TRACE_DIR` holds an absolute folder path, every run of the script (survey, check, select or config)
appends one JSON line to `sec-skills.jsonl` in that folder: plugin, version, skill, script, start, duration, outcome
(`ok`, `failed` or `not_run`, from the exit status) and the command and check that ran. `skill-run` adds the event of
the skill's own run, from the opening call to the closing one. A trace that cannot be written is dropped: the output
and the exit status stay the same.
