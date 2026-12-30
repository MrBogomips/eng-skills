---
summary: Reviews the application architecture of a codebase - dependency rule, application layer, SOLID - and steers new code away from the house anti-patterns around it, as a mentor.
---

# clean-architecture

Reviews the architecture around a domain or a CRUD codebase against rules with fixed severities: dependency
rule, ports and adapters, application layer, SOLID. It also steers new use cases in an existing codebase away
from the anti-patterns of the code next to them, and tells you which ones it met.

## Why

Models know clean architecture and SOLID, and on plain CRUD code they find SOLID problems unaided. They miss the
application-layer ones: in tests without the skill, no review flagged application code depending on database
error codes or a domain decision taken in a service that queries the store, and every report had a different
shape and severity scale. Asked to implement a feature next to handlers that open their own transactions, check
permissions inline and switch on a type, every run copied them and said nothing. With the skill, every review
found all twelve planted defects in one report shape, and implementation runs avoided the anti-patterns and
listed each one with the improvement to make.

## Use cases

### Review a repository

- **Context:** handlers have grown, and changes in one place break another.
- **Action:** ask to review the architecture.
- **Result:** a report by a separate agent, with rules, fixed severities, a mentoring note for each finding and the
  strengths to keep.

### Add a feature to existing code

- **Context:** a new use case goes next to handlers that open their own transactions.
- **Action:** ask to implement it.
- **Result:** code that does not copy those patterns, and a table of the ones met, each with the improvement to make.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
review the architecture of this repository and suggest how to improve it
implement the "renew a loan" use case described in docs/renewals.md
check the Lending module for layering and SOLID problems
```

Reviews run in the `clean-architecture-reviewer` agent, independent of whoever
wrote the code; on code with a domain model the `ddd-reviewer` review is offered too, and a general architecture
review runs both.

## Configuration

The settings file is `.eng-skills/clean-architecture.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives: stack,
layout, modules, whether the code has a domain model, and the forms the project chose for its pipeline, unit of work and
ports. Waivers live in ADRs, not here. A design or an implementation creates it when it is missing, and offers a line for
`AGENTS.md` that keeps the skill in reach for implementation work. Before a review the skill only offers to create it: if
you decline, the review runs on inferred values and says so. The file is committed with the project.

The values are the keys of its YAML front matter. A file from an earlier version is rewritten into that form, with every
value kept, the next time the skill designs or writes.

## Inputs and outputs

- **Settings file**: `.eng-skills/clean-architecture.md`, see [Configuration](#configuration).
- **Review report**: a findings table with severity, rule ID, `path:line` and fix; a mentoring note per
  finding (why it matters here, the next step); the strengths to keep; the cases an accepted ADR waives through `realizes`; the decisions needed; what was read.
- **Implementation**: the code, and a closing *House patterns met* table: each anti-pattern met, what the new
  code did instead, and the improvement suggested for the existing code.
- **Pattern reference files**: one per adopted pattern in `docs/patterns` by default, with its `path:line` and commit,
  written on your yes.
  New code follows them; the skill warns when a referenced file changed.
- **ADRs**: decisions and waivers, written with the `adr` skill as proposed.

## Requirements

A model of Sonnet class or above.

## Limitations

- Not for the domain model itself (aggregates, bounded contexts, events between aggregates): `ddd-architect`.
- It does not write ADRs itself (the `adr` skill does), hunt for bugs, or review style.
- Pattern contracts give .NET shapes only; other stacks follow the contracts.
- When the codebase has no pipeline or unit of work, it does not build one unasked: it keeps the new code clean
  where it can and reports the gap.

## Related skills

- **Pairs with**: [`ddd-architect`](../ddd-architect/README.md): owns the rules of the domain model; its review is offered on
  code that has one.
- **Pairs with**: [`adr`](../adr/README.md): records the decisions and waivers.
- **Pairs with**: [`api-design`](../api-design/README.md), [`integration-design`](../integration-design/README.md),
  [`codebase-conventions`](../codebase-conventions/README.md),
  [`legacy-modernization`](../legacy-modernization/README.md) and [`test-strategy`](../test-strategy/README.md): leave the
  application layer and its architecture tests to this skill.
- **Pairs with**: [`access-control`](../../../sec-skills/skills/access-control/README.md): leaves to rule `CA-A2` of this
  skill where the application checks a permission.
- **Reviewer**: [`clean-architecture-reviewer`](../../agents/clean-architecture-reviewer.md): reviews the code, read-only.
