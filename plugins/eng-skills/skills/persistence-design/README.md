---
summary: Decides how a system stores its data, keeps database, mapping, customers and reports on record with what makes each promise true, and reviews them against fixed rules.
---

# persistence-design

Settles how a system stores its data and keeps the answer in one file: which database and who approves a change of its
schema, how the code reaches it, what keeps each promise true, how the data of several customers stays apart, and where
the reports read.

## Why

A design for new tables is usually sound, and usually written in a new document with a new structure. Who approves a
migration, which promises the database does not keep, and what proves that one customer never reads another's rows tend
to be left out. This skill asks the same questions every time, so that the next session, a person or an agent, finds the
answers in one place, and two reviews can be compared.

## Use cases

### Bring in more customers, or a report

- **Context:** a service built for one customer is to serve forty, and the head office wants figures over five years.
- **Action:** ask to decide how the data is stored.
- **Result:** the storage on record, with the figures behind each choice, a short document for people, and the list of
  what the code does not do yet. Migrations are written only when you ask for them.

### Review before it grows

- **Context:** the schema was made for a few rows and one customer.
- **Action:** ask to review how the data is stored.
- **Result:** a report by a separate agent, with rules, fixed severities and `path:line`. Nothing is changed.

### Describe what is there

- **Context:** you take over a system and want to know its tables and what guards them.
- **Action:** ask how the data is stored.
- **Result:** tables, keys, constraints, readers and promises, each with its place in the code, and no judgment.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Decide how we store the data of forty customers.
Should we use EF Core or Dapper here?
Review our database schema before the launch.
How does this service store its data?
```

## Inputs and outputs

- **Tailoring file**: `.eng-skills/persistence-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  database, migrations and their approval, access and mapping, `tenancy`, `promises`, `readers`, `growth`, `reports` and
  `totals`. What is not built yet is marked `planned`, what nobody confirmed is listed in `proposed`. Written by a
  design, never by a review or a survey.
- **Guide**: one document for people, the project's own when there is one.
- **Review**: findings with [rules](references/rules.md) `PER-D1` to `PER-D6`, `PER-O1` to `PER-O3`, `PER-T1` to
  `PER-T3`, `PER-R1`, `PER-R2` and `PER-K1`, and a closing block a script can read.
- **Survey**: a [fixed report](references/survey.md) with `path:line` and no findings.
- **Decisions**: offered to the project's register; without one the values stay in the tailoring file and the reasons in
  the guide.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later for the optional record of runs, standard library only.

## Limitations

- No automatic check: the review reads the code and the migrations, it connects to no database and measures nothing.
- Tried on ASP.NET Core with EF Core and on Spring Boot with JPA and Flyway, both on PostgreSQL. Document stores have
  not been tried.
- It decides the target; the steps that take a running system there belong to
  [`safe-migration`](../safe-migration/README.md).
- Aggregates, repositories and versions belong to [`ddd-architect`](../ddd-architect/README.md), data that leaves for
  another system to [`integration-design`](../integration-design/README.md). Backups, how long data is kept, permissions
  and the tuning of one query are not covered.

## Agents

- `project-reviewer`: reviews against the rules of this skill in its own context, read-only.
