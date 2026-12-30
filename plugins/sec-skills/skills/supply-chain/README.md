---
summary: Describes the direct dependencies of a NuGet, Maven or Gradle project, checks that versions and package sources are fixed and declared, and reports what the project's own vulnerability tool finds.
---

# supply-chain

Lists what a .NET, Maven or Gradle project depends on (version, source, license, where each is declared), and checks in
CI that versions are fixed and package sources are ones you declared. It also runs the vulnerability tool you chose and
repeats its findings, or says that it did not run.

## Why

A capable model finds an open version or an unexpected repository when asked. But each answer has its own shape and
scale, each setup writes its own checker, and a tool that found no file to read looks the same as one that found
nothing wrong. The skill gives fixed rules and severities, one script for the three ecosystems, and reports in which a
check that did not do its work never counts as clean. Next to lock files and a scanner, it adds who allowed each
repository, and which packages each one may serve.

## Use cases

### Fix versions and sources

- **Context:** versions float, and a build file can add a repository without anybody deciding it.
- **Action:** ask that CI fail when a version is not fixed or a package comes from a repository you did not approve.
- **Result:** the settings file and the scripts once you agree, one CI step proposed per check, and the findings that
  stay open.

### Accept a vulnerability for a while

- **Context:** the vulnerability tool reports an advisory that has no fix you can take today.
- **Action:** ask to accept it.
- **Result:** a proposed decision with an end date. Once a person accepts it, the check lists the finding as an exception
  and does not fail on it.

## How

- **You approve the sources.** At setup only the public home of each ecosystem is allowed for you. Any other repository in
  the build stays a finding until you allow it by name.
- **The vulnerability tool is yours.** Any program that writes a SARIF report works. An empty report counts only after
  that command was seen to find a vulnerable package planted in a copy of your project. The check runs the command
  written in the project's settings: read it first when the project, or the branch, is somebody else's. A newly
  published advisory turns it red with no change of yours, so you may prefer it on a schedule only.
- **Gradle files are read, not run.** A declaration the script cannot make out is a finding with its line, not a gap.
- **Exceptions need a decision** that a person accepted, with an end date when you want one.
- **No independent reviewer.** The plugin's `security-design-reviewer` agent does not cover this skill: the skill runs the
  checks and reports what they print.

## Usage

Ask in Claude Code. The first request gives a table and changes nothing. The second shows the settings file and the
scripts, writes them once you agree, and proposes the CI steps; when nobody can answer, it goes on and lists what it
chose. The third runs the checks and gives a table of findings, and writes nothing in the project:

```text
list what this project depends on: version, where each comes from, license
make CI fail when a version is not fixed or a package comes from a repository we did not approve
are our dependencies under control?
```

After a setup, run a check from the project root (`--help` lists the options):

```sh
python3 .sec-skills/scripts/supply_chain.py check declared-sources
```

## Configuration

`.sec-skills/supply-chain.md`, written by a setup once you agree. A survey or a run of the checks does not create it.
The file is committed with the project. A line in the project's `AGENTS.md` can move it, and every command then needs
`--tailoring <file>`. `sources`, and `sdk_roll_forward` for .NET, are required: without them their check is `not run`.

| Key | What a setup writes | Meaning |
|---|---|---|
| `sources` | the public home of each ecosystem, and any other repository you allow by name | the repositories packages may come from |
| `pinning` | `lock-file` where the project commits lock files, else `exact-version` | or `bracketed` (NuGet); `lock-file` is for NuGet and Gradle; one for all, or one for each ecosystem |
| `sdk_roll_forward` | the value in `global.json`, `patch` if it has none | .NET only |
| `vulnerability_command` | the tool the project or its CI already runs, or the one you choose; without an answer `null`, and the check is `not run` | how to run the vulnerability tool, with `{report}` where it writes; no pipes or variables |
| `vulnerability_proof` | an entry for each ecosystem in which the tool was seen to work; otherwise empty, and listed as an open step | the command that was seen to report a planted package |
| `decisions_dir` | the project's decision register, if it has one; else `null` | where the project's decisions are |
| `exceptions` | empty | accepted decisions that waive a rule for one package, source or advisory |

## Inputs and outputs

- **Settings file**: `.sec-skills/supply-chain.md` (see [Configuration](#configuration)).
- **Decisions**: read in the folder `decisions_dir` names. The skill can propose one there; a person accepts it.
- **Checks**, run in CI from the project's own copy of the scripts, `.sec-skills/scripts/`. Each exits with 0 (no
  findings), 1 (failed) or 2 (not run):
  - `pinned-versions`: every direct dependency, plugin and tool has one fixed version;
  - `declared-sources`: undeclared repositories, sources no accepted decision covers, and builds with several
    repositories that do not say what each one serves;
  - `toolchain`: the SDK in `global.json`, the Maven or Gradle wrapper with its checksum;
  - `known-vulnerabilities`: what your vulnerability tool reports.
- **Selection**: on a pull request, `select --since <base>` says which checks the change needs. Run them all on a
  schedule and on the integration branch.
- **Survey report**: the direct dependencies and the package sources, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and, in a git checkout, git: in CI too.
- For `known-vulnerabilities`, a tool that writes SARIF and reads your files; tried with OSV-Scanner 2.8. Such tools
  usually do not read Gradle build files: a Gradle project needs its lock files committed.
- Restore or build the project first to see licenses.

## Limitations

- It has no vulnerability data of its own. Asked about vulnerable packages with no tool chosen, the skill can look them
  up in a public advisory database: it says so first, and sends only names and versions of public packages.
- It produces no SBOM, judges no license and does not check CI actions or container images.
- Transitive dependencies are covered only by a lock file.
- It does not see what the building machine adds (Maven `settings.xml`, Gradle init scripts), nor the packages that
  the code of a Gradle plugin, or of your own `buildSrc`, adds.
- It does not look inside the wrapper's own scripts and jar.
- It does not verify who accepted a decision, or that CI calls the wrapper. Require owners' review on `.sec-skills/` and
  the decisions.

## Related skills

- **Pairs with**: [`threat-modeling`](../threat-modeling/README.md): the model of what comes in from outside while the service runs.
