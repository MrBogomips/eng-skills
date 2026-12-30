---
name: resilience
description: "Decides and checks what a system does when something fails and how its data survives. Use when an outage or a slow dependency stopped a service or repeated an effect, when adding or changing a call to another service, a timeout, a retry or a fallback, when deciding backups, restores or how long business data is kept, when migrating stored data, or when reviewing or describing how a system copes with failures. Adds a tailoring file, a script and CI checks. Not for logs, how long they are kept, or alerts (observability), hosting (environments), or which data is personal."
metadata:
  minimum-model: Sonnet class or above
---

# Resilience

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Keeps on record, where a script can compare them, two things that otherwise live in someone's head: what the system
does without each thing it depends on, and what copies each kind of data, for how long, and when a copy was last
restored. The usual failures are fixing only the dependency that broke last time, and trusting a backup nobody ever
restored.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them in a change or a
review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this skill's
folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill resilience`. If it prints a time,
call the same script when you stop, for whatever reason: `end --skill resilience --started <that time> --outcome
<outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error stopped
it, `not_run` when it could not start. The mode is in the table below, on the first row that matches. If it prints
nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review what is there | `review` | section 6 |
| Describe what is there, or what happens when something stops | `survey` | section 7 |
| Decide or change backups, restores, or how long data is kept; change or migrate stored data | `data` | sections 1, 3, 4 and 5 |
| Repair or prevent an outage; add or change a call, a time limit, a retry, a fallback | `dependencies` | sections 1, 2, 4 and 5 |

A request that covers both data and dependencies takes both paths, under the mode `data`.

## 1. Tailoring

Read `.ops-skills/resilience.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the keys
of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/resilience.md](assets/resilience.md): keep its comments, which say what each key means, and replace every
value, which is an example. Write the part your mode works on and leave the other part out. Tell the user. The file is
committed with the project.

An entry records what the code and the scripts do once your change is in, not what they ought to do. Figures the owner
decides, such as how much may be lost, come from the project's documents or from the user. With nobody to ask, propose
them, name their keys in `proposed`, and say so in the reply. For another value you cannot find, leave its key out and
let the check report it. `open`, with `decide_by`, is for an entry this request does not settle.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule. Read the project's accepted decisions on this subject before you change anything.

## 2. Dependencies

1. List everything the services wait for: other services, databases, brokers, mail, storage, also in the services the
   request does not name. Each one gets an entry.
2. Change the code for the dependencies the request covers, following OPS-R2 to OPS-R6. A request to prevent another
   outage covers every dependency with the defect that caused it, such as a wait with no limit, wherever the same users
   wait for it, not only the one that failed.
3. For the others, write the entry with `open`: what happens today and what is missing to decide. Change nothing in
   their code, and name each one in the reply.
4. Test what you changed with a dependency that does not answer and one that answers late, and assert what the user
   gets. When the call has an effect, test also one that did the work but whose answer is lost, and assert that the
   effect happened once.

## 3. Data

1. One entry for each kind of data whose value or time differs, a column with a shorter time included. Look for the ones
   the project's documents do not name, in the code, the scripts and the folders on disk.
2. For each, settle how much may be lost, how soon it must be back, what copies it and where to (its backups), who
   hears when the copy fails, how long it is kept and what deletes it. Copies are data too: what is deleted lives on in
   them (OPS-R10).
3. Following OPS-R7 to OPS-R11, write what makes the copies, what restores them and what deletes data past its time.
   Deletion that cannot be undone is delivered switched off, with a dry run, until a person starts it: name it in
   `enforced_by` and leave `deletes_since` null, so that the check goes on saying it is off.
4. Try the restore as far as you can here, and say with what. `restores` lists only restores of a real copy of this
   project's data, with what was measured. A trial on made-up data goes in the reply, never in `restores`: until a real
   one is done the `data` check fails on OPS-R9. That failure is the right outcome: report it, and hide it neither in
   `known` nor in `open`.
5. Write the steps to restore onto an empty machine, in the place the project uses for documents or beside the
   scripts, and name them in `restore_steps`: who can do them, where the keys of the copies are kept, where a restore
   is tried, and that the restored data is deleted afterwards, because it is production data.
6. When you change stored data, follow OPS-R11: add first, remove in a later release. When others still use the old
   form, who leaves it and when it goes are planned with `safe-migration`, of the `eng-skills` plugin, if installed.

Which data is personal, and the time it may be kept, belong to the project's data classification, or to the
census of `data-protection`, of the `sec-skills` plugin, when the project has one: copy its times into `keep_days`, and
check that the copies respect them.

## 4. Checks in the project

Copy [scripts/resilience.py](scripts/resilience.py) to `.ops-skills/scripts/`, again when the project's copy has
another `VERSION`, and add the checks of your mode to CI as [references/checks.md](references/checks.md) says.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List in
`known` only what the check still prints about entries your change does not cover: it goes on printing them, and fails
only on new ones. Never add there a finding of your own change. One that an accepted decision waives has that decision
in its entry.

## 5. Close a change

Run the checks of your mode and the tests; fix what your change broke and run them again. Then reply with: first, when
data may already be wrong, such as effects repeated or lost in an outage, how to find it; what changed; the outcome of
each check (`passed`, `failed`, `not run` and why) with the findings listed in `known`; what its `notice:` lines say, as
not verified; the entries left `open`; what a person has to do by hand, with the role and the date you propose, the
first real restore and the deletion to switch on included when you worked on data; what you assumed.

Offer the choices to the project's decision register, through the `adr` skill when it is installed. Without a register
they stay in the tailoring.

## 6. Review

From the project's root, run the checks that can run with this skill's copy, `python3
"${CLAUDE_SKILL_DIR}/scripts/resilience.py" <check>`, never the project's, which the change under review can alter. With
no tailoring, fill a draft in a temporary folder outside the project and pass it with `--tailoring`: a review writes
nothing in the project. In the draft, list every service, dependency and kind of data you find, and leave out of an
entry what the project does not say or do: the check reports it. Never use `open` or `known` there: they hide what the
review looks for. Then hand the review to the `delivery-reviewer` agent with: scope `resilience`, the repository root,
the tailoring path (saying so when it is your draft), the decisions folder if any, the base ref if any, and the checks'
outputs, not your own assessment. Give its report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing. A
question about one dependency gets the header, its rows in "Dependencies", "When it stops" and "Who hears", and
"Coverage"; leave the other sections out. A call with no time limit or a backup never restored is a cell like any other.
The report is the reply. If users or data are at risk right now, add after it, below a horizontal line, one sentence
that says where and offers a review, with no advice on what to do about it.

Before the final reply of any mode, make the `end` call of the first step, if there is a run to record.

## Example

A greenhouse's watering service waits for a valve controller and for a label printer. The controller hung, and no bed
was watered. It gets a time limit of three seconds and three attempts: each order says until when the valve stays open,
so a second one changes nothing. When all fail, the valves keep their last program and the gardener on duty is called. A
test makes the controller hang, answer late, and lose its answer after opening the valve. The printer stops nobody: its
entry is `open` until March, saying that labels wait in the office. The `dependencies` check passes with that notice,
and the reply names it.
