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

## Included components

- [`technical-writing`](skills/technical-writing/README.md): documentation for the audience each text reaches, without leaking project IDs.
- [`docs-impact`](skills/docs-impact/README.md): which documentation sections a branch's code changes affect.
- [`adr`](skills/adr/README.md): architecture decision records, their archive and a generated index.
- [`cicd-pipelines`](skills/cicd-pipelines/README.md): CI/CD pipelines designed or optimized for pull request feedback time and billed minutes, measured on the repository's own runs when it has history.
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

- `documentation-writer`: takes a scoped documentation pass in its own context.
- `documentation-reviewer`: reviews written or changed documentation independently, read-only.
- `adr-reviewer`: reviews a whole ADR register independently, read-only, in a fixed report.
- `api-reviewer`: reviews or surveys a service's HTTP API and its contract independently, read-only, in a fixed report.
- `project-reviewer`: reviews a project against the rules of the skill that sends it (`integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`) independently, read-only, in a fixed report.
- `test-reviewer`: reviews the tests of a change against the project's strategy independently, on a copy, in a fixed report.
- `simplicity-reviewer`: looks for what a design can do without, independently, read-only, in a fixed report.
- `ddd-reviewer`: reviews a codebase or module against DDD rules independently, read-only, in a fixed report.
- `clean-architecture-reviewer`: reviews a codebase or module against clean architecture and SOLID rules independently, read-only, in a fixed report with mentoring notes.

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Install the whole plugin: `adr` hands register reviews to the `adr-reviewer` agent, `ddd-architect` hands reviews to
`ddd-reviewer` and decisions to `adr`, `clean-architecture` hands reviews to `clean-architecture-reviewer` and offers
`ddd-reviewer` on code with a domain model, `test-strategy` hands reviews to `test-reviewer`, `design-simplifier` to
`simplicity-reviewer`, `integration-design`, `persistence-design`, `safe-migration`, `codebase-conventions` and
`legacy-modernization` to `project-reviewer`, and the
documentation agents rely on `technical-writing`. To try the plugin from a checkout instead, see [Development](#development).

## Quick start

```text
write an ADR for the decision to use PostgreSQL as our event store
```

You get a proposed ADR in the project's register (`docs/adr/` unless the project keeps ADRs elsewhere),
its row in the register's index, and `.eng-skills/adr.md`, which records the register's conventions. If
the repository does not show them, the skill asks first.

## Requirements

Python 3 for the bundled scripts (standard library only).

## Configuration

`adr`, `api-design`, `cicd-pipelines`, `ddd-architect`, `clean-architecture`, `integration-design`,
`persistence-design`, `safe-migration`, `codebase-conventions`, `legacy-modernization`, `test-strategy` and `domain-kb-write` keep their settings in `.eng-skills/<skill>.md` at the project root, created when the skill first designs or writes, never by
a review. `design-simplifier` reads a file of the same kind, written only when you ask to keep the settings.
`domain-kb-read` reads the file of `domain-kb-write`. The settings are the keys of the file's YAML front matter; a file
from an earlier version, with the settings in the body, is rewritten in this form the next time the skill writes, with
every value kept; a review only offers it. `technical-writing` and `docs-impact` have a file of
the same kind: the values of the `## Documentation` section they read up to 0.14 are copied into it the first time
they write. Remove the section once both files exist, or as soon as `technical-writing` has its own when no line in it is for
`docs-impact`.

When the environment variable `HARNESS_TRACE_DIR` names an absolute folder, the bundled scripts append one line
per run to `eng-skills.jsonl` in it: the skill, the script, the start time, the duration and the outcome, nothing
from the project. Every skill with a line about `record_run.py` in its instructions also records its own run, with the
mode, when it has modes, in place of the script: all of them but `ddd-architect`, `clean-architecture`,
`design-simplifier`, `domain-kb-write` and `domain-kb-read`. Without the
variable nothing is written.

## Development

```sh
claude --plugin-dir plugins/eng-skills   # try the plugin from a checkout, at the repository root
```

## License

MIT
