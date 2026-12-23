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

## How

- **You approve the sources.** At setup only the public home of each ecosystem is written down. Any other repository in
  the build stays a finding until you allow it.
- **The vulnerability tool is yours.** Any program that writes a SARIF report works. An empty report counts only after
  that command was seen to find a vulnerable package planted in a copy of your project. The check runs the command
  written in the project's settings: read it first when the project, or the branch, is somebody else's. A newly
  published advisory turns it red with no change of yours, so you may prefer it on a schedule only.
- **Gradle files are read, not run.** A declaration the script cannot make out is a finding with its line, not a gap.
- **Exceptions need a decision** that a person accepted, with an end date when you want one.

## Usage

Ask in Claude Code. The first request gives a table and changes nothing; the second writes settings, scripts and CI
steps in the project; the third runs the checks and gives a table of findings:

```text
list what this project depends on: version, where each comes from, license
make CI fail when a version is not fixed or a package comes from a repository we did not approve
are our dependencies under control?
```

After a setup, run a check from the project root (`--help` lists the options):

```sh
python3 .sec-skills/scripts/supply_chain.py check declared-sources
```

## Inputs and outputs

- **Settings**: `.sec-skills/supply-chain.md` (see Configuration).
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

## Configuration

`.sec-skills/supply-chain.md`, created on first use; a line in the project's `AGENTS.md` can move it, and every
command then needs `--tailoring <file>`. `sources`, and `sdk_roll_forward` for .NET, are required: without them their
check is `not run`.

| Key | At setup | Meaning |
|---|---|---|
| `sources` | the public home of each ecosystem | the repositories packages may come from |
| `pinning` | `exact-version` | or `bracketed` (NuGet), or `lock-file` (NuGet and Gradle); one for all, or one for each ecosystem |
| `sdk_roll_forward` | the value in `global.json` | .NET only |
| `vulnerability_command` | none | how to run the vulnerability tool, with `{report}` where it writes; no pipes or variables |
| `vulnerability_proof` | empty | for each ecosystem, the command that was seen to report a planted package |
| `decisions_dir` | none | where the project's decisions are |
| `exceptions` | empty | accepted decisions that waive a rule for one package, source or advisory |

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
