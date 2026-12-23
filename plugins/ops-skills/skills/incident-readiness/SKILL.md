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

**This skill does not handle an incident in progress.** When something is failing now, say so, name the runbook that
fits, and leave the section steps for later: the person who leads the response needs answers, not documents.

**Never page anyone, restart a service or run a runbook's commands on a running system.** Prepare the trial and leave it
to a person: a page wakes somebody, and an untried command can make things worse.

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

## 1. Tailoring

Read `.ops-skills/incident-readiness.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives, which then goes to
every check with `--tailoring`. The values are the keys of its YAML front matter; keep the keys you do not know. When
there is none, create it from [assets/incident-readiness.md](assets/incident-readiness.md): keep its comments, which say
what each key means. Every value is an example: replace it, or take its key away. Tell the user.

What the owner decides, such as the severity scale and who is told, comes from the project's documents or from the user.
With nobody to ask, propose it, list its key in `proposed`, and say so in the reply. Never propose a fact, such as the
date of a trial.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule and whose text says that it does not apply to the case. Read the project's accepted decisions
on this subject before you change anything.

## 2. Readiness

1. List every alarm that wakes a person, from the alert rules and their routes. For each one: can it wait until the
   morning (OPS-I6), does it go off when what feeds it stops (OPS-I5), and does the page arrive (OPS-I4)? Look for the
   answers in the records of past incidents too.
2. Give each one a runbook with the shape of [assets/runbook.md](assets/runbook.md), or the shape the project's own
   runbooks share. Repair an existing one in place, because the alarm names its path. Check every command, service, file
   and address against the repository (OPS-I1); one the repository cannot confirm is named in the reply.
3. The date of the last trial is one a person gives or a record shows. A runbook you write or change has never been
   tried: say `never`. The check `due` then fails on OPS-I2, and that failure is the right outcome: propose who tries it
   and when.
4. Changing an alert rule or a route changes who is woken: do it when the request covers it, otherwise propose it.
5. Fill `severities` with the scale the project uses. When there is none, propose one of two or three levels, each with
   an example from this project, who is told and how soon.

## 3. Analysis of an incident

1. Collect the sources: logs, chat, alarms, commits, earlier analyses. Bring every time to one zone, name it, and check
   the offset of each source on that day.
2. Write the analysis with [assets/analysis.md](assets/analysis.md), in the folder of `actions.files`. Each event has
   its source. Keep apart what the sources show, what you derive from them, and what nobody knows yet.
3. Look for causes in what the system allowed, never in a person (OPS-I8). Ask for each stage: why it happened, why
   nobody was told, why it took so long to repair.
4. Every action has an owner, a date and a way to tell that it worked. An owner or a date nobody gave is proposed: write
   `(proposed)` beside it in the table, and name them in the reply.
5. Look at the actions of earlier incidents: one that was still open and would have helped is part of this analysis.
6. A text for people outside the team is a document of its own: what they lost, what was done, what will change, what
   they need to do. Leave out names of colleagues and internal terms, and mark what must be confirmed before it is sent.
   Follow the `technical-writing` skill when it is installed.

Lessons on how a project is run, such as its planning, belong to the project's own registers, not here.

## 4. Checks in the project

Copy [scripts/incidents.py](scripts/incidents.py) to `.ops-skills/scripts/`, again when the project's copy has another
`VERSION`, and add the checks to CI as [references/checks.md](references/checks.md) says. Never write another script
that compares alarms with runbooks.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List in `known`
only what the check still prints about things your change does not cover; never a finding of your own change.

## 5. Close a change

Run the checks of your mode, `runbooks` and `due` for `readiness`, `actions` for `analysis`; fix what your change broke
and run them again. Then reply with: first, whatever means that nobody would be woken tonight; what changed; the outcome
of each check (`passed`, `failed`, `not run` and why) with what its `notice:` lines say, as not verified; what a person
has to do by hand, such as a trial or a test page, with the role and the date you propose; what you proposed and what
you assumed.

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
Find the tailoring as section 1 says, and create nothing. A question about one part gets the header, that section and
"Coverage". The report is the reply. If a page may not reach anyone right now, add after the report, below a horizontal
line, one sentence that says where and offers a review, with no advice on what to do about it.

Before the final reply of any mode, make the `end` call of the first step, if there is a run to record.

## Example

A water company asks for a runbook for the alarm of its pumps, before the summer rota. The alarm links none, and a
second one names a page deleted in spring. Both get a runbook; the valve command comes from the pump's own script, and
the number of the night guard, which no file gives, is asked for in the reply. `runbooks` passes. `due` fails twice:
nobody has tried the two runbooks, and the reply proposes that the shift lead does it with the spare pump on Tuesday
morning.
