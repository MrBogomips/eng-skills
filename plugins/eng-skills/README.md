---
summary: Claude Code skills and agents for engineering work - technical writing, documentation impact checks, architecture decision records, API design, integration design, testing strategy, design simplification, CI/CD pipelines, domain-driven design, domain knowledge and clean architecture.
---

# eng-skills

A Claude Code plugin with skills and agents for engineering work: technical writing, documentation impact checks,
architecture decision records, API design, integration design, testing strategy, design simplification, CI/CD pipelines,
domain-driven design, domain knowledge and clean architecture, with independent reviewer agents. Each skill carries a
method and reads the project's own settings, so the same plugin fits projects with different conventions.

## Why

Models write documentation, design notes and pipelines readily, but not to a project's conventions:
published text leaks internal IDs, documentation goes stale after a code change, decision records lose
track of what is still in force, pipelines grow slower and costlier with no measure of where the time goes,
domain models drift from one design to the next.
These skills add the method and the checks that a plain request does not bring, and the reviewer agents
check written documentation, ADR registers and domain models in a separate context, independent of whoever
wrote them.

## Use cases

### Record a decision before it is forgotten

**Context:** The team is about to choose an event store, and the reasons are only in a discussion.

**Action:** Ask for an ADR.

**Result:** A proposed ADR in the project's register, and its row in the index. It is accepted only when you say who accepted it and when.

### Stop a change that breaks clients

**Context:** Other systems call a service, and nobody notices a breaking change before they do.

**Action:** Ask to set up the API contract and its checks.

**Result:** A contract generated from the code, and a check in CI that fails on a breaking change without a new version.

### Keep the documentation true

**Context:** A branch renames a flag that the user guide explains.

**Action:** Ask which documentation the branch affects.

**Result:** A report of the sections to change and what each needs. A separate agent makes the changes if you accept.

## How

Each skill reads the project's own choices first, and asks only for what the repository does not show. Most reviews go to an
agent that starts from the files, not from the author's opinion, and answers in a fixed report. The checks that `api-design`,
`safe-migration` and `test-strategy` add are copied into the project and run in its CI without the plugin. A decision stays
proposed until a person accepts it.

## Included components

- [`technical-writing`](skills/technical-writing/README.md): documentation for the audience each text reaches, without leaking project IDs.
- [`docs-impact`](skills/docs-impact/README.md): which documentation sections a branch's code changes affect.
- [`adr`](skills/adr/README.md): architecture decision records, their archive and a generated index.
- [`cicd-pipelines`](skills/cicd-pipelines/README.md): CI/CD pipelines designed or optimized for pull request feedback time and billed minutes, measured on the repository's own runs when it has history. It is moving to [`delivery`](../ops-skills/skills/delivery/README.md), in the `ops-skills` plugin.
- [`api-design`](skills/api-design/README.md): a service's HTTP API and its OpenAPI contract generated from the code, guarded in CI against drift, breaking changes and error bodies outside the one format, and reviewed in a fixed report.
- [`integration-design`](skills/integration-design/README.md): how the parts of a system exchange data, every exchange and job on record with what happens when it is late, lost or repeated.
- [`persistence-design`](skills/persistence-design/README.md): how a system stores its data, on record with what keeps each promise true, how customers stay apart and where reports read.
- [`safe-migration`](skills/safe-migration/README.md): what others use changed or removed in phases, one plan for each change with who removes the old form and when, and a check in CI on unplanned removals.
- [`codebase-conventions`](skills/codebase-conventions/README.md): the conventions of a codebase in one guide, each with the place to copy from and what keeps it, a tool or a reader; one repository or several, and the folder of each part.
- [`legacy-modernization`](skills/legacy-modernization/README.md): code without tests changed in steps that can be checked: what it does today, then the structure, then the behavior; the plan for a service and the review of a move.
- [`test-strategy`](skills/test-strategy/README.md): how a project tests, on record in one file; tests written and reviewed against it, and a check on skipped tests.
- [`design-simplifier`](skills/design-simplifier/README.md): a design challenged before it is built, showing requirement by requirement what still meets it after the cuts.
- [`domain-kb-write`](skills/domain-kb-write/README.md): what the business means, one file for each term, rule, process, actor or choice, and where the code says otherwise.
- [`domain-kb-read`](skills/domain-kb-read/README.md): questions on the business answered from that base, and the base compared with the code.
- [`ddd-architect`](skills/ddd-architect/README.md): domain-driven design, from bounded contexts to aggregates, and reviews against a DDD rule catalogue.
- [`clean-architecture`](skills/clean-architecture/README.md): application architecture reviews (dependency rule, application layer, SOLID) and new code steered away from the house anti-patterns.

## Agents

- [`documentation-writer`](agents/documentation-writer.md): takes a scoped documentation pass in its own context.
- [`documentation-reviewer`](agents/documentation-reviewer.md): reviews written or changed documentation independently, read-only.
- [`adr-reviewer`](agents/adr-reviewer.md): reviews a whole ADR register independently, read-only, in a fixed report.
- [`api-reviewer`](agents/api-reviewer.md): reviews or surveys a service's HTTP API and its contract independently, read-only, in a fixed report.
- [`project-reviewer`](agents/project-reviewer.md): reviews a project against the rules of the skill that sends it (`integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`) independently, read-only, in a fixed report.
- [`test-reviewer`](agents/test-reviewer.md): reviews the tests of a change against the project's strategy independently, on a copy, in a fixed report.
- [`simplicity-reviewer`](agents/simplicity-reviewer.md): looks for what a design can do without, independently, read-only, in a fixed report.
- [`ddd-reviewer`](agents/ddd-reviewer.md): reviews a codebase or module against DDD rules independently, read-only, in a fixed report.
- [`clean-architecture-reviewer`](agents/clean-architecture-reviewer.md): reviews a codebase or module against clean architecture and SOLID rules independently, read-only, in a fixed report with mentoring notes.

They run on the model your session uses, or on the one you set for subagents with `CLAUDE_CODE_SUBAGENT_MODEL`. In Claude
Code the color of an agent says what it can do: blue only reads files, yellow also runs commands, green also writes
files.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Install the whole plugin: `adr` hands register reviews to the `adr-reviewer` agent, `api-design` hands reviews and
surveys to `api-reviewer`, `ddd-architect` hands reviews to `ddd-reviewer` and decisions to `adr`,
`clean-architecture` hands reviews to `clean-architecture-reviewer` and offers
`ddd-reviewer` on code with a domain model, `test-strategy` hands reviews to `test-reviewer`, `design-simplifier` to
`simplicity-reviewer`, `integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions` and
`legacy-modernization` to `project-reviewer`. `docs-impact` offers `documentation-writer` and `documentation-reviewer`,
which rely on `technical-writing`. To try the plugin from a checkout instead, see [Development](#development).

## Quick start

```text
write an ADR for the decision to use PostgreSQL as our event store
```

You get a proposed ADR in the project's register (`docs/adr/` unless the project keeps ADRs elsewhere),
its row in the register's index, and `.eng-skills/adr.md`, which records the register's conventions. If
the repository does not show them, the skill asks first.

## Requirements

The bundled scripts use the standard library of Python only. "To record runs" means that Python is needed only for the
optional [record of runs](#configuration).

| Skill | Model | Python | Other tools |
|---|---|---|---|
| `technical-writing` | any | 3.9 or later | git, to scan the changes of a branch |
| `docs-impact` | any | 3.9 or later | git 2.28 or later |
| `adr` | Opus class or above | 3.9 or later | none |
| `cicd-pipelines` | any | 3.9 or later | the GitHub CLI `gh`, signed in, to measure runs |
| `api-design` | Sonnet class or above | 3.10 or later, in the project and its CI | git; `oasdiff`, for the check on breaking changes |
| `integration-design` | Sonnet class or above | 3.9 or later, to record runs | git, to review a branch |
| `persistence-design` | Sonnet class or above | 3.9 or later, to record runs | git, to review a branch |
| `safe-migration` | Sonnet class or above | 3.9 or later | git |
| `codebase-conventions` | Sonnet class or above | 3.9 or later, to record runs | git, to review a branch |
| `legacy-modernization` | Sonnet class or above | 3.9 or later, to record runs | git |
| `test-strategy` | Sonnet class or above | 3.9 or later | the project's toolchain, to run the tests; Docker, when they start containers |
| `design-simplifier` | Sonnet class or above | not needed | none |
| `domain-kb-write` | Sonnet class or above | not needed | none |
| `domain-kb-read` | Sonnet class or above | not needed | none |
| `ddd-architect` | Sonnet class or above | not needed | git, to see whether a pattern reference changed |
| `clean-architecture` | Sonnet class or above | not needed | git, to see whether a pattern reference changed |

"Any" means that the skill declares no minimum.

## Configuration

Each skill keeps its settings in `.eng-skills/<skill>.md` at the project root, as keys of the file's YAML front matter. A
project can give another path in its `AGENTS.md` / `CLAUDE.md`. The file is committed with the project. What creates the
file depends on the skill:

| Skill | The settings file is created |
|---|---|
| `adr`, `api-design`, `integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`, `test-strategy` | when the skill sets up, designs or writes; never by a review |
| `clean-architecture`, `ddd-architect` | when the skill designs or writes; before a review it is only offered |
| `cicd-pipelines` | whenever it is missing, also in a review |
| `domain-kb-write` | on first use; `domain-kb-read` reads the same file and never creates it |
| `technical-writing` | when the skill writes documentation; not for a review, an email or a chat message |
| `docs-impact` | when you give a setting, or the defaults do not fit the project |
| `design-simplifier` | only when you ask to keep the settings |

Files from an earlier version:

- **Settings in the body of the file**: rewritten as front matter the next time the skill writes, with every value kept. A
  review only offers it.
- **A `## Documentation` section in `AGENTS.md` or `CLAUDE.md`**, read by `technical-writing` and `docs-impact` up to 0.14:
  each skill copies its values into its own file and leaves the section as it is. Remove the section once both files exist,
  or as soon as `technical-writing` has its own when no line in it is for `docs-impact`.

When the environment variable `HARNESS_TRACE_DIR` names an absolute folder, the bundled scripts append one line
per run to `eng-skills.jsonl` in it: the plugin and its version, the skill, the script, the start time, the duration and
the outcome, nothing from the project. Every skill with a line about `record_run.py` in its instructions also records
its own run, with the mode, when it has modes, in place of the script: all of them but `ddd-architect`,
`clean-architecture`, `design-simplifier`, `domain-kb-write` and `domain-kb-read`. Without the variable nothing is
written.

## Limitations

- The reviewers judge by reading and do not run the project. Only `test-reviewer` runs its tests, on a copy.
- `api-design` covers REST with OpenAPI in JSON, and messages in JSON. `cicd-pipelines` measures runs on GitHub only.
- The code shapes of `api-design`, `clean-architecture` and `ddd-architect` are for .NET; on other stacks the skills follow
  the contract of each pattern.

Each skill's README lists its own limits.

## Development

```sh
claude --plugin-dir plugins/eng-skills   # try the plugin from a checkout, at the repository root
```

## License

MIT
