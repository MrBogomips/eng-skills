---
summary: Decides how the parts of a system and the systems around it exchange data, keeps every exchange and job on record with the same questions answered, and reviews them against fixed rules.
---

# integration-design

Settles how data moves between the parts of a system and to the systems around it, and keeps the answer in one file:
for every exchange and every scheduled job, how late it may be, what happens when something is lost, repeated or not
run, and who notices.

## Why

A design for a new exchange is usually sound, and usually written in a new document with a new structure. How late the
other side may be, and what happens to a job on the night it does not run, tend to be left out. This skill asks the same
questions of every exchange and job, so that the next session, a person or an agent, finds the answers in one place, and
two reviews can be compared.

## Use cases

### Add an exchange or a job

- **Context:** members should get a reminder, and another team wants your data in its system.
- **Action:** ask to decide how the parts talk.
- **Result:** an entry for each exchange and job in the record, a short document for people, and the list of what the
  code does not do yet. Code is written only when you ask for it.

### Review before relying on it

- **Context:** payments are about to depend on messages that so far carried notices.
- **Action:** ask to review how the parts exchange data.
- **Result:** a report by a separate agent, with rules, fixed severities and `path:line`. Nothing is changed.

### Describe what is there

- **Context:** you take over a system and want to know who talks to whom.
- **Action:** ask how the parts communicate and what runs on a schedule.
- **Result:** exchanges, jobs, transactions and broker settings, each with its place in the code, and no judgment.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Decide how the accounting office gets our closed firings.
Do we need a broker for this?
Review how the parts of this system exchange data.
What runs on a schedule here?
```

## Configuration

The settings file is `.eng-skills/integration-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The
first design creates it, with every exchange and job the code has; a review, a survey or a question does not. The file
is committed with the project. Its keys are in the YAML front matter: style, consistency, delivery guarantee, broker,
scheduler, the facts that must be true together, `exchanges` and `jobs`. What is not built yet is marked `planned`;
values nobody confirmed yet are listed in `proposed`.

## Inputs and outputs

- **Settings file**: `.eng-skills/integration-design.md`, the record of exchanges and jobs, see
  [Configuration](#configuration).
- **Guide**: one document for people, the project's own when there is one, at the path in the key `guide`.
- **Review**: findings with [rules](references/rules.md) `INT-E1` to `INT-E7`, `INT-J1`, `INT-J2` and `INT-R1`, and a
  closing block a script can read.
- **Survey**: a [fixed report](references/survey.md) with `path:line` and no findings.
- **Decisions**: offered to the project's register; without one the values stay in the settings file
  and the reasons in the guide.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later for the optional record of runs, standard library only.

## Limitations

- No automatic check: the review reads the code, it does not run it.
- Tried on ASP.NET Core with RabbitMQ and on Spring Boot with Spring Modulith. The rules do not depend on the stack, but
  others have not been tried.
- Time limits and retries of a call, and the choice of the product that hosts a broker, are not covered: the first
  two belong to [`resilience`](../../../ops-skills/skills/resilience/README.md), of `ops-skills`.

## Related skills

- **Pairs with**: [`api-design`](../api-design/README.md): the fields of a message and the contract of an API.
- **Pairs with**: [`persistence-design`](../persistence-design/README.md): records who reads a table; whether they should read
  a table, a view or a copy is decided here.
- **Pairs with**: [`clean-architecture`](../clean-architecture/README.md): how to build an idempotent consumer or a process with
  compensation.
- **Pairs with**: [`ddd-architect`](../ddd-architect/README.md): events between aggregates.
- **Before this one**: [`design-simplifier`](../design-simplifier/README.md): decides what the design can do
  without, a component too big for its load included; how an exchange works is decided here.
- **Pairs with**: [`safe-migration`](../safe-migration/README.md): reads `exchanges` to find who uses what is about to go.
- **Pairs with**: [`adr`](../adr/README.md): when it is installed, records the choices that are hard to take back.
- **Reviewer**: [`project-reviewer`](../../agents/project-reviewer.md): reviews against the rules of this skill in its own
  context, read-only.
