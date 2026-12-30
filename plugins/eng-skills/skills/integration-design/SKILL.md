---
name: integration-design
description: "Decides how the parts of a system and the systems around it exchange data, and keeps it on record: call, message, event or file, what must be true at once and what may lag, what a lost or repeated message does, order, scheduled jobs. Use when adding or changing an exchange, a webhook, a queue or a background job, when deciding whether a broker is needed, or when reviewing or describing how services talk. Adds a tailoring file, `.eng-skills/integration-design.md`. Not for HTTP API contracts (api-design), aggregates (ddd-architect), timeouts and retries, or installing a broker."
metadata:
  minimum-model: Sonnet class or above
---

# Integration design

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

You already know outboxes, webhooks and schedulers. What goes missing is the record: each session writes the exchanges
in another document and another shape, and leaves out how late a receiver may be and what happens to a job that did not
run. This skill fixes the questions every exchange and every job answers, and where the answers are.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): follow them in a design, cite
them in a review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this
skill's folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill integration-design`. If it prints a
time, call the same script before the final reply, for whatever reason: `end --skill integration-design --started <that
time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review how the parts exchange data | `review` | section 3 |
| Describe how they do | `survey` | section 4 |
| Decide, add or change an exchange or a job | `design` | sections 1 and 2 |

## 1. The record

Read `.eng-skills/integration-design.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the
keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/tailoring.md](assets/tailoring.md), whose values are all examples, and tell the user. The file is
committed with the project. The first time, it lists every exchange and job the code has, not only the new ones:
each as the code behaves today, `state: built`, defects included. One that this work decides to change gets the
target and `state: planned`. The list of what to look for is in [references/survey.md](references/survey.md);
the reply says what was not read.

Take what is already decided from the project's documents, its accepted decisions and its code. Ask the user, in one
message, for what only a person knows: how late a receiver may be before somebody is harmed, what another team can
receive. When nobody can answer, choose, name the entry in `proposed` until somebody confirms it, and say so.

A question, such as whether a broker is needed, is answered first, from the code and the load; the record is then
offered, not written.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision whose `realizes` names the rule
and whose text allows what the rule forbids.

## 2. Design

1. List the facts that must be true at the same moment, in `together`. They are changed by one owner, in one
   transaction; with a domain model, one aggregate. Everything else may lag: say how long.
2. Give every exchange and every job an entry with all its keys. `lost`, `repeat`, `fails` and `missed` say what happens
   in this system, naming the table, the key or the query that makes it so; "the broker guarantees it" is no answer.
3. Prefer what is already running. A broker, a scheduler or a workflow engine that is not there yet needs an exchange
   that the ones in place cannot serve.
4. Keep the reasons and the flow for people in one document, `guide`, the project's own when there is one. It sends to
   the record for the values and does not repeat them.
5. An entry whose code does not do yet what it says has `state: planned`, and the reply lists the difference. Write code
   only when the user asked for it; then the entry becomes `built` in the same change.
6. Hand over what belongs to others: the fields of a message and its examples, or of an API, to `api-design`, the time
   limits and retries of a call to `resilience`, of `ops-skills`, when it is installed, the alerts and the product that
   hosts the broker to whoever decides operations. Offer the choices that are hard to take back to the project's
   decision register, through the `adr` skill when it is installed.
7. Read the record again: valid YAML, no example left, every rule held, or named in the reply when it is not. A
   defect of the code you met is reported and, unless the user asked, not fixed; the reply opens with it.

## 3. Review

Read the tailoring at the path section 1 gives, and never create it here. With no scope named, take the whole project;
take the branch, against its merge base with the default branch, when the user speaks of a branch or a change.

Hand the review to the `project-reviewer` agent with: the absolute path of this skill's folder, the repository root, the
commit and the date, the scope (paths, or the base of a branch and the output of its diff, since the agent has no
shell), the tailoring's path or "none", the decisions folder if any. Do not add your own assessment. Give its report as
it is, table and closing block included; your own remarks, if any, go after it, below a horizontal line. A review writes
nothing in the project.

## 4. Survey

With the tailoring found as in section 3, and the whole project unless the user names paths, fill the report of
[references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing. The report is the
reply, and nothing is written in the project. A defect met on the way goes in no section: add, below a
horizontal line, one sentence that says where there is something to look at, and offers a review.

## Example

A bookshop gets a file of prices from its publishers every night, and wants the website to show what is in stock. The
record gets two exchanges and a job. The job loads any file it has no row for, so a night when it is off costs nothing,
and it inserts the file's number, in a unique column, in the transaction that loads the prices, so two copies do not
load it twice and a run stopped halfway leaves nothing behind. The website
asks for the titles that changed since its last number and may be ten minutes behind, `proposed` until the shop
confirms. That a copy is sold once is in `together`. No broker is added: nothing here needs one.
