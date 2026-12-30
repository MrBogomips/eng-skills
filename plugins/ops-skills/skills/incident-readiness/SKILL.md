---
name: incident-readiness
description: "Prepares a team for incidents and learns from past ones: a runbook for every alarm that wakes someone, with the date of its last trial, a severity scale, a tested way for the page to arrive, and blameless write-ups (postmortems) whose actions have owner and date. Use before going on call, to write or fix runbooks, when an alarm has no instructions or reached nobody, to write up an incident that is over, or to review or describe readiness. Adds CI checks. Not for an incident in progress, for defining alerts and objectives (observability), or for the lessons learned of a project."
metadata:
  minimum-model: Sonnet class or above
---

# Incident readiness

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Puts on record, where a script can compare them, which alarms wake a person, the runbook of each one, when it was last
tried, and what was promised after an incident. The usual failures are good runbooks that the next alarm does not have,
and actions that nobody owns.

**This skill does not handle an incident in progress.** When something is failing now, stop this skill: record no run,
name the runbook that fits or say that there is none, and go on helping with the failure as you would without the skill.
Offer the analysis for when it is over.

**Never page anyone, send or publish a text, restart a service or run a runbook's commands on a running system.**
Prepare it and leave it to a person: a page wakes somebody, and an untried command can make things worse.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them in a change or a
review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this skill's
folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill incident-readiness`. If it prints a
time, call the same script when you stop, for whatever reason: `end --skill incident-readiness --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error
stopped it, `not_run` when it could not start. The mode is in the table below, on the first row that matches. If it
prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review what is there, with no change asked | `review` | section 6 |
| Describe what is there | `survey` | section 7 |
| Write up an incident that is over | `analysis` | sections 1, 3, 4 and 5 |
| Prepare who is on call; write or repair runbooks, the severity scale or the way a page arrives | `readiness` | sections 1, 2, 4 and 5 |

A request that covers both a write-up and readiness takes sections 1 to 5 and all the checks, under the mode
`readiness`.

## 1. Tailoring

Read `.ops-skills/incident-readiness.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives, which then goes to
every check with `--tailoring`. The values are the keys of its YAML front matter; keep the keys you do not know. When
there is none, create it from [assets/incident-readiness.md](assets/incident-readiness.md): keep its comments, which say
what each key means. Every value is an example: replace it, or take its key away. Write the part your mode works on and
leave the other keys out; `actions` waits until the folder of the analyses exists. Tell the user. The file is committed
with the project.

What the owner decides, such as the severity scale and who is told, comes from the project's documents or from the user.
With nobody to ask, propose it, list its key in `proposed`, and say so in the reply. Never propose a fact, such as the
date of a trial.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule and whose text says that it does not apply to the case. Read the project's accepted decisions
on this subject before you change anything.

## 2. Readiness

A request about one alarm or one runbook covers that one: report the others.

1. List every alarm that wakes a person, from the alert rules and their routes. For each one: can it wait until the
   morning (OPS-I6), does it go off when what feeds it stops (OPS-I5), and does the page arrive (OPS-I4)? Look for the
   answers in the records of past incidents too. Where the project has service objectives, an alarm on a cause may
   belong in a ticket (OPS-O9): propose it before you write its runbook. When the rules or the routes live in a product,
   ask for an export or the list, and fill `alarms.others`. With nobody to ask, list only the alarms that the documents
   or past incidents name, and say first in the reply that the list may be incomplete.
2. Give each one a runbook with the shape of [assets/runbook.md](assets/runbook.md), or the shape the project's own
   runbooks share. Repair an existing one in place, because the alarm names its path, and keep a link that can be opened
   from a phone: never replace it with a path to satisfy the check. Link the project's restore and rollback steps
   instead of copying them. Check every command, service, file and address against the repository (OPS-I1); one the
   repository cannot confirm is named in the reply.
3. The date of the last trial is one a person gives or a record shows: `Last tried: YYYY-MM-DD, by {role}, on {what}`. A
   runbook you write, or whose steps you change, has not been tried: write `never`. A change that touches no step keeps
   its date. The check `due` then fails on OPS-I2, and that failure is the right outcome: propose in the reply who tries
   it, when and on what. A trial is a person following the steps on a spare or a copy; a real use counts too. Steps that
   restart, delete or send something, where there is no copy, are read through with someone who knows the system, and
   the line says so. Never propose a trial that runs such a step on the live system.
4. Changing an alert rule or a route changes who is woken: do it when the request covers it, otherwise propose it.
5. Fill `severities` with the scale the project uses. When there is none, propose one of two or three levels, each with
   an example from this project, who is told and how soon.

## 3. Analysis of an incident

1. Collect the sources, earlier analyses included, and follow OPS-I8.
2. Write the analysis with the project's own template when it has one, adding only what OPS-I8 and the table of actions
   need, and put the names of its columns in `actions`. Otherwise use [assets/analysis.md](assets/analysis.md). It goes
   in the folder of `actions.files`. Write roles, not names, except for the owner of an action, and never copy a secret
   or a customer's data: give the place in the source.
3. Every action has an owner, a date and a way to tell that it worked. An owner or a date nobody gave is proposed: write
   `(proposed)` beside it in the table, and name them in the reply.
4. Look at the actions of earlier incidents: one that was still open and would have helped is part of this analysis.
5. A text for people outside the team is a document of its own: what they lost, what was done, what will change, what
   they need to do. Leave out names of colleagues and internal terms, and mark what must be confirmed before it is sent.

The shape of these documents is this skill's; the wording follows `technical-writing` when it is installed.

Lessons on how a project is run, such as its planning, belong to the project's own registers, not here.

## 4. Checks in the project

Copy [scripts/incidents.py](scripts/incidents.py) to `.ops-skills/scripts/`, again when the project's copy has another
`VERSION`, and add the checks to CI as [references/checks.md](references/checks.md) says: only those whose input exists,
naming in the reply the ones left out and what brings them in. While `runbooks` still fails on alarms the request does
not cover, run it on the schedule, with `due`. Never write another script that compares alarms with runbooks.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List in `known`
only what the check still prints about things your change does not cover; never a finding of your own change.

## 5. Close a change

Run the checks of your mode, `runbooks` and `due` for `readiness`, `actions` for `analysis`; fix what your change broke
and run them again. Then reply with: first, whatever means that nobody would be woken tonight; what changed; the outcome
of each check (`passed`, `failed`, `not run` and why) with what its `notice:` lines say, as not verified; what a person
has to do by hand, such as a trial or a test page, with the role and the date you propose, a test page in working hours
and announced first; what you proposed and what you assumed.

Offer the choices to the project's decision register, through the `adr` skill when it is installed. Without a register
they stay in the tailoring.

## 6. Review

Find the tailoring as section 1 says, and create nothing in the project. From its root, run the three checks with this
skill's copy, `python3 "${CLAUDE_SKILL_DIR}/scripts/incidents.py" <check>`, never the project's, which the change under
review can alter. With no tailoring, fill a draft in a temporary folder outside the project and pass it with
`--tailoring`. In the draft, write what the project does today and leave out what it does not say; never use `known`
there. Then hand the review to the `delivery-reviewer` agent with: scope `incident-readiness`, the repository root, the
tailoring path (saying so when it is your draft), the decisions folder if any, the base ref if any, and the checks'
outputs, not your own assessment. Give its report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing.
Find the tailoring as section 1 says, and create nothing. A question about one part gets the header, the sections it
touches and "Coverage". The report is the reply. If a page may not reach anyone right now, add after the report, below a
horizontal line, one sentence that says where and offers a review, with no advice on what to do about it.

Before the final reply of any mode, make the `end` call of the first step, if there is a run to record.

## Example

A water company asks for runbooks for the two alarms of its pumps, before the summer rota. One alarm links none, and the
other names a page deleted in spring. Both get a runbook; the valve command comes from the pump's own script, and the
number of the night guard, which no file gives, is asked for in the reply. `runbooks` passes. `due` fails twice: nobody
has tried the two runbooks, and the reply proposes that the shift lead does it with the spare pump on Tuesday morning.
