---
summary: Designs domain-driven architectures, from bounded contexts to aggregates, and reviews code against a DDD rule catalogue in reports you can compare.
---

# ddd-architect

Designs domain-driven architectures, from the bounded contexts of a system to the aggregates of one module,
and reviews existing code against a catalogue of DDD rules with fixed severities. You get a strategic design
in one shape, tactical code that follows the project's own pattern choices, and review reports you can
compare from one run to the next.

## Why

Models know domain-driven design, but unaided designs leave out what matters most and change shape at every
run: context-map relationships with no pattern, aggregates without the invariants that fix their boundaries,
primitive ids, effects on other aggregates made by direct calls or in a shared transaction, and review
reports whose shape and severities differ each time. In tests without the skill, every tactical design used
primitive ids and changed another aggregate by a direct call; with it, every design and review run passed.
This skill guides the model to the same checks every time and follows the conventions each project chose,
without imposing a form.

## Use cases

### Design from requirements

- **Context:** there are requirements and a glossary, and no code yet.
- **Action:** ask for the bounded contexts and the context map.
- **Result:** one document with fixed sections: each relationship with its pattern, each aggregate with its invariants,
  and the decisions to record.

### Use the code as the reference

- **Context:** new code should follow the way the repository already implements aggregates and events.
- **Action:** ask how it implements DDD.
- **Result:** a report that describes each pattern with its place in the code and judges nothing. The files it proposes
  are written only on your yes.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
here are the PRD and the glossary of our ticketing platform: design the bounded contexts and the context map
design the aggregates for seat reservation and payment, with EF Core
review the Ordering module for DDD problems
show me how this repository implements DDD, as the reference for new code
```

The strategic design goes where the project keeps
working documents, or comes back in the reply with a question on where to save it. Reviews run in the
`ddd-reviewer` agent, independent of whoever wrote the code, and come back as they are. When you explicitly
ask for a design that breaks a rule, the skill builds it and records the waiver as a proposed ADR.

## Configuration

The settings file is `.eng-skills/ddd-architect.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives: stack,
topology, modules and pattern choices. A design or an implementation creates it when it is missing, from what the
repository shows, and asks for the rest. Before a review the skill only offers to create it, and an audit proposes it in
its report. The file is committed with the project.

The values are the keys of its YAML front matter. A file from an earlier version is rewritten into that form, with every
value kept, the next time the skill designs or writes.

## Inputs and outputs

- **Settings file**: `.eng-skills/ddd-architect.md`, see [Configuration](#configuration).
- **Strategic design**: one document with fixed sections, from subdomains and bounded contexts to the
  context map, the aggregates and the decisions to record.
- **Review report**: a table with severity, rule ID, `path:line` and fix, a mentoring note per finding (why it
  matters, the next step, the pattern), the strengths to keep, the cases an accepted ADR waives through `realizes`, the decisions needed and what the review read.
- **Audit report**: how the code implements each tactical pattern, described and not judged, with the
  pattern's ID, the commit, a `path:line` reference and the signature; it proposes pattern choices, a pointer
  in `AGENTS.md` and the pattern reference files, applied only on your yes.
- **Pattern reference files**: one per adopted pattern in `docs/patterns` by default, with its rules, `path:line` and
  commit. New code follows them; the skill warns when a referenced file changed.
- **ADRs**: the decisions a design or review takes, offered to the `adr` skill as proposed.

## Requirements

A model of Sonnet class or above.

## Limitations

- It does not write ADRs itself (the `adr` skill does) and is not for drawing diagrams alone.
- Not for general code review that is not about the domain model.
- Pattern templates are references, not binding implementations; stack-specific guidance covers .NET and
  EF Core only.
- Not for layering or folder scaffolding of CRUD code with no domain rules.

## Related skills

- **Pairs with**: [`clean-architecture`](../clean-architecture/README.md): layers, application code and SOLID around the
  domain model.
- **Pairs with**: [`adr`](../adr/README.md): records the decisions and waivers.
- **Pairs with**: [`integration-design`](../integration-design/README.md),
  [`persistence-design`](../persistence-design/README.md), [`codebase-conventions`](../codebase-conventions/README.md),
  [`legacy-modernization`](../legacy-modernization/README.md) and [`test-strategy`](../test-strategy/README.md): leave
  aggregates, modules or their architecture tests to this skill.
- **Alternative**: [`domain-kb-write`](../domain-kb-write/README.md) and [`domain-kb-read`](../domain-kb-read/README.md): for
  what the business means, not how it is modeled.
- **Reviewer**: [`ddd-reviewer`](../../agents/ddd-reviewer.md): reviews or audits the code, read-only.
