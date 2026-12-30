---
name: persistence-design
description: "Decides how a system stores its data, and keeps it on record: database, migrations and who approves them, ORM or SQL and its mapping, what keeps a rule true in the database, one customer or many, reports on live data or on a copy. Use when choosing a database or an ORM, when adding tables, a tenant or a report, when a schema is to be reviewed, or when asked how the data is stored. Adds a tailoring file, `.eng-skills/persistence-design.md`. Not for aggregates and repositories (ddd-architect), exchanges between systems (integration-design), backups, or a single slow query."
metadata:
  minimum-model: Sonnet class or above
---

# Persistence design

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already know keys, indexes, row security and totals. What goes missing is the record: each session writes the
storage of the system in another document and another shape, and leaves out who approves a change of the schema, which
promises the database does not keep, and what proves that one customer never reads another's rows. This skill fixes the
questions and where the answers are.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): follow them in a design, cite
them in a review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this
skill's folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill persistence-design`. If it prints a
time, call the same script before the final reply, for whatever reason: `end --skill persistence-design --started <that
time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review how the data is stored | `review` | section 3 |
| Describe how it is | `survey` | section 4 |
| Decide or change how it is stored | `design` | sections 1 and 2 |

## 1. The record

Read `.eng-skills/persistence-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the
keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/tailoring.md](assets/tailoring.md), whose values are all examples, and tell the user. The file is
committed with the project. The first time it describes the storage as the code has it today, defects included.
What this work decides to change gets the target: an entry with `state` says `planned`, a key without one is
named in the list `planned`, and a promise keeps in `kept_by` what holds today, with the target in its own
`planned`. What to look for is in [references/survey.md](references/survey.md); the reply says what was not
read.

Take what is already decided from the project's documents, its accepted decisions and its code. Ask the user, in one
message, for what only a person knows: who approves a change of the schema, how many rows to expect, who else connects
to the database and with which login. When nobody can answer, choose, name the key or the entry in `proposed` until
somebody confirms it, and say so.

A question, such as which ORM to take, is answered first, from the code and the load; the record is then offered, not
written.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision whose `realizes` names the rule
and whose text allows what the rule forbids.

## 2. Design

1. List in `promises` what the project's documents say is always true of the stored data, and for each what keeps it
   today: the constraint, the lock or the version, by name. A promise that only the code checks has `kept_by: nothing`,
   also when the request is about something else; what will keep it goes in its `planned`.
2. Put the figures before the choice: rows today and in the years the request speaks of, in `growth`. A second
   database, a replica, a partition or a warehouse needs a figure that the one in place cannot serve.
3. With more than one customer in the same database, say in `tenancy` what keeps their rows apart when a query forgets
   the filter, which test with two customers proves it, and who sets the customer where there is no request: jobs,
   listeners, reports, other systems that connect.
4. A total or a counter stored beside its source has an entry in `totals`: what rebuilds it and what compares the two.
5. A table that somebody else reads goes in `readers`, with the login and how often they release. Its columns are a
   promise to them. The entry records the reading, it does not approve it: whether they should read a table, a view or a
   copy is for `integration-design` (INT-E7).
6. Keep the reasons and the tables for people in one document, `guide`, the project's own when there is one. It sends
   to the record for the values and does not repeat them.
7. The reply lists what is planned and not built. Write code and migrations only when the user asked for them; then, in
   the same change, `state` becomes `built`, the key leaves the list `planned`, and the `planned` of a promise moves to
   `kept_by`.
8. Hand over what belongs to others: aggregates, repositories and the version of an aggregate to `ddd-architect`, data
   that leaves for another system to `integration-design`; backups, how long data is kept and who may read what to
   whoever decides them. The steps that take a running system from the old schema to the new one are a plan of
   `safe-migration`, not part of the record. Offer the choices that are hard to take back to the project's decision register, through the `adr` skill when
   it is installed.
9. Read the record again: valid YAML, no example left, every rule held, or named in the reply when it is not. A defect
   of the code you met is reported and, unless the user asked, not fixed; the reply opens with it.

## 3. Review

Read the tailoring at the path section 1 gives, and never create it here. With no scope named, take the whole project;
take the branch, against its merge base with the default branch, when the user speaks of a branch or a change.

Hand the review to the `project-reviewer` agent with: the absolute path of this skill's folder, the repository root, the
commit and the date, the scope (paths, or the base of a branch and the output of its diff, since the agent has no
shell), the tailoring's path or "none", the decisions folder if any, and what the user says is coming, such as more
customers or more rows. Do not add your own assessment. Give its report as it is, table and closing block included; your
own remarks, if any, go after it, below a horizontal line. A review writes nothing in the project.

## 4. Survey

With the tailoring found as in section 3, and the whole project unless the user names paths, fill the report of
[references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing. The report is the
reply, and nothing is written in the project. A defect met on the way goes in no section: add, below a horizontal line,
one sentence that says where there is something to look at, and offers a review.

## Example

A program for one veterinary practice is to serve twenty. The record gets `model: shared-schema`: twenty small practices
do not pay for twenty databases. A policy in the database keeps a connection to the practice set in its transaction, the
migrations run with another login, and a test with two practices reads one from the other and finds nothing. The job
that sends the vaccination notices sets one practice at a time. "A vet has one appointment at a time" was checked by
reading first: it is on record with `kept_by: nothing` and, in `planned`, the exclusion constraint that will keep it.
The owner's yearly figures are counted on the live tables: 90,000 rows, and nobody waits for them. That the vets' lead
approves the migrations is `proposed`.
