---
summary: Writes architecture decision records and keeps the ADR register clean, with an archive for retired decisions and a generated one-line-per-ADR index.
---

# adr

Writes architecture decision records in the project's own template, or in a fixed structure when there is
none, and keeps the register clean: ADRs that are no longer in force go to an archive, and a script keeps a
one-line-per-ADR index that an agent can read instead of every ADR. Whole-register reviews go to the
[`adr-reviewer`](../../agents/adr-reviewer.md) agent.

## Why

An ADR register decays quietly: status set by whoever wrote the file, superseded decisions left among the
active ones, indexes that drift from the files, verification sections that name tests nobody wrote. Every
later reader, human or agent, then loads decisions that are no longer in force. This skill keeps the status
a people's decision, the active register limited to what holds today, and reviews comparable, with fixed
severities and one report shape. When the project has its own ADR template, it also says what the template
lacks.

## Use cases

### Record a decision

- **Context:** the team is choosing an event store, and the reasons are only in a discussion.
- **Action:** ask for an ADR.
- **Result:** a proposed ADR in the register, its row in the index, and what the project's template has no place for.

### Replace a decision

- **Context:** the decision in an accepted ADR changed.
- **Action:** say what changed, who decided it and when.
- **Result:** a new ADR that names the old one, the old one in the archive with its status changed, and the links to it
  rewritten. Without who and when, the new ADR stays proposed and nothing moves.

## How

A status is a decision of people: the skill writes it only when you say who took it and when.

```mermaid
stateDiagram-v2
  accTitle: The life of a decision record
  accDescr: A record is written as proposed. People accept it or reject it. An accepted record leaves the register when a newer accepted record supersedes it, or when it is deprecated with nothing in its place. Records out of force move to the archive.
  direction LR
  [*] --> proposed
  proposed --> accepted: who and when
  proposed --> rejected: who and when
  accepted --> superseded: a newer record is accepted
  accepted --> deprecated: nothing replaces it
  rejected --> archive
  superseded --> archive
  deprecated --> archive
%% ink1: accepted
%% ink2: proposed
%% ink3: rejected superseded deprecated
```

## Usage

Ask in your own words; Claude Code picks the skill:

```text
write an ADR for using PostgreSQL as the event store instead of EventStoreDB
improve my draft ADR in docs/adr/0012-partner-auth.md
the decision in ADR 0007 changed: we move from Redis to an in-process cache
ADR 0004 is deprecated, nothing replaces it
set up an ADR register for this monorepo
review the ADR register in docs/adr
```

A new ADR is written as *proposed* until you say who accepted it and when. A superseded ADR moves to the
archive only once its successor is accepted.

## Configuration

The settings file is `.eng-skills/adr.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The skill creates it
the first time it writes an ADR or sets up a register, from what the register shows: folders, template, language, field
names, status wording, index labels. It asks for the rest. A review never creates it.

The values are the keys of its YAML front matter. A file from an earlier version is rewritten into that form, with every
value kept, by `adr_index.py migrate` the next time the skill writes.

## Inputs and outputs

- **ADRs**: in the register folder, `docs/adr/` by default, named like the existing ones
  (`NNNN-title.md` in a new register). ADRs out of force move to `docs/adr/archive/`.
- **Settings file**: `.eng-skills/adr.md`, see [Configuration](#configuration).
- **Index**: a block that the script generates in `docs/adr/README.md` by default, one row per ADR
  with its rule sentence. The archive has its own, and in a monorepo each area gets `index-<area>.md`. The
  skill runs the script itself.
- **Register setup**: for a new register, what it covers (the product by default, not tooling or working
  practices, which go to `AGENTS.md`, settings or project skills), the areas of a monorepo, and a pointer in
  `AGENTS.md` so agents read the index, proposed as diffs.
- **Review report**: a fixed table with severity, criterion, `path:line` and fix, a mentoring note per finding,
  the strengths to keep and what the review read.

## Requirements

Python 3.9 or later for the bundled index script (standard library only). A model of Opus class or above.

## Limitations

- It does not design the decision: it records what was decided.
- A project's own ADR template is followed as it is; the skill reports what it lacks but never changes it.
- It writes rule sentences only for the ADRs it touches; the index check lists the ADRs still without one.

## Related skills

- **Before this one**: [`ddd-architect`](../ddd-architect/README.md), [`clean-architecture`](../clean-architecture/README.md)
  and [`api-design`](../api-design/README.md): end a design or a review with the decisions to record here.
- **Before this one**: [`integration-design`](../integration-design/README.md),
  [`persistence-design`](../persistence-design/README.md), [`test-strategy`](../test-strategy/README.md),
  [`codebase-conventions`](../codebase-conventions/README.md) and [`domain-kb-write`](../domain-kb-write/README.md): offer
  the technical choices they meet.
- **Before this one**: [`environments`](../../../ops-skills/skills/environments/README.md),
  [`observability`](../../../ops-skills/skills/observability/README.md),
  [`resilience`](../../../ops-skills/skills/resilience/README.md),
  [`release-rollout`](../../../ops-skills/skills/release-rollout/README.md),
  [`performance-engineering`](../../../ops-skills/skills/performance-engineering/README.md) and
  [`incident-readiness`](../../../ops-skills/skills/incident-readiness/README.md): from
  `ops-skills`, offer their choices when this skill is installed.
- **Before this one**: [`ui-setup`](../../../ui-skills/skills/ui-setup/README.md): from `ui-skills`, offers the choices that
  are hard to undo when this skill is installed.
- **Reviewer**: [`adr-reviewer`](../../agents/adr-reviewer.md): reviews the whole register, read-only.
