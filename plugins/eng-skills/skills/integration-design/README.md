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

## Inputs and outputs

- **Tailoring file**: `.eng-skills/integration-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  style, consistency, delivery guarantee, broker, scheduler, the facts that must be true together, `exchanges` and
  `jobs`. Values nobody confirmed yet are listed in `proposed`. Written by a design, never by a review or a survey.
- **Guide**: one document for people, the project's own when there is one.
- **Review**: findings with [rules](references/rules.md) `INT-E1` to `INT-E7`, `INT-J1` and `INT-J2`, or with a rule of
  `clean-architecture` or `ddd-architect` where the subject is theirs, and a closing block a script can read.
- **Survey**: a [fixed report](references/survey.md) with `path:line` and no findings.
- **Decisions**: offered to the project's register; without one they stay in the tailoring file.

## Requirements

- A model of Sonnet class or above.
- Python 3 for the optional record of runs, standard library only.

## Limitations

- No automatic check: the review reads the code, it does not run it.
- Tried on ASP.NET Core with RabbitMQ and on Spring Boot with Spring Modulith. The rules do not depend on the stack, but
  others have not been tried.
- The fields of a message and the contract of an API belong to [`api-design`](../api-design/README.md); idempotent
  consumers and processes with compensation to [`clean-architecture`](../clean-architecture/README.md); events between
  aggregates to [`ddd-architect`](../ddd-architect/README.md). Time limits and retries of a call, and the choice of the
  product that hosts a broker, are not covered.

## Agents

- `project-reviewer`: reviews against the rules of this skill in its own context, read-only.
