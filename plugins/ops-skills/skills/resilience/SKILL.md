---
name: resilience
description: "Decides and checks what a system does when something fails, and how its data survives. Use when an outage or a slow dependency stopped a service or repeated an effect, when adding or changing a call to an external service, a time limit, a retry, a circuit breaker or a fallback, when deciding backups, restores, how much data may be lost or how long business data is kept, or when reviewing or describing how a system copes with failures. Keeps a tailoring file and a script in `.ops-skills/`. Not for logs, how long they are kept, or alerts (observability), hosting (environments), or which data is personal."
metadata:
  minimum-model: Sonnet class or above
---

# Resilience

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Keeps on record, where a script can compare them, two things that otherwise live in someone's head: what the system
does without each thing it depends on, and what copies each kind of data, for how long, and when a copy was last
restored. The usual failures are fixing only the dependency that broke last time, and trusting a backup nobody ever
restored.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them, and never
change a severity. Paths to the skill's own files are relative to this skill's folder; every other path is relative
to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill resilience`. If it prints a time,
call the same script when you stop, for whatever reason: `end --skill resilience --started <that time> --outcome
<outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an error stopped
it, `not_run` when it could not start. The mode is in the table below, on the first row that matches. If it prints
nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review what is there | `review` | section 6 |
| Describe what is there, or what happens when something stops | `survey` | section 7 |
| Decide or change backups, restores, or how long data is kept | `data` | sections 1, 3, 4 and 5 |
| Repair or prevent an outage; add or change a call, a time limit, a retry, a fallback | `dependencies` | sections 1, 2, 4 and 5 |

A request that covers both data and dependencies takes both paths, with the mode of the larger part.

## 1. Tailoring

Read `.ops-skills/resilience.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the keys
of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/resilience.md](assets/resilience.md), whose comments say what each key means and whose values are examples:
none of them stays. Write the part your mode works on and leave the other part out. Tell the user.

An entry records what the code and the scripts do once your change is in, not what they ought to do. Figures the owner
decides, such as how much may be lost, come from the project's documents or from the user. With nobody to ask, propose
them and say so in the reply. Every other value you cannot find goes in `open`, with what is missing.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule. Read the project's accepted decisions on this subject before you change anything.

## 2. Dependencies

1. List everything the services wait for: other services, databases, brokers, mail, storage, also in the services the
   request does not name. Each one gets an entry.
2. Change the code for the dependencies the request covers, following OPS-R2 to OPS-R6. A request to prevent another
   outage covers every dependency that can stop the same users in the same way, not only the one that failed.
3. For the others, write the entry with `open`: what happens today and what is missing to decide. Change nothing in
   their code, and name each one in the reply.
4. Test what you changed with a dependency that does not answer, one that answers late, and one that did the work but
   whose answer is lost. Assert what the user gets and that the effect happened once.
5. When data may already be wrong because of the outage, such as effects repeated or lost, say first in the reply how
   to find it.

## 3. Data

1. One entry for each kind of data whose value or time differs, files on disk and queues included. Look for the ones
   the project's documents do not name: folders of uploads, tables that only grow, state kept by scripts.
2. For each, settle how much may be lost, how soon it must be back, what copies it and where to, who hears when the
   copy fails, how long it is kept and what deletes it. Copies are data too: what is deleted lives on in them (OPS-R10).
3. Write what makes the copies, what restores them and what deletes data past its time. Deletion that cannot be undone
   is delivered switched off, with a dry run, until a person starts it.
4. Try the restore as far as you can here, and say with what. `restores` lists only restores of a real copy of this
   project's data, with what was measured. A trial on made-up data goes in the reply, never in `restores`: until a real
   one is done the `data` check fails on OPS-R9. That failure is the right outcome: report it and leave it.
5. Give the operators the steps to restore onto an empty machine, in the place the project uses for documents or
   beside the scripts, with who can do them and where the keys of the copies are kept.

Which data is personal, and the time it may be kept, belong to the project's data classification, or to the
`sec-skills` plugin when it is installed: use its times, and check that the copies respect them.

## 4. Checks in the project

Copy [scripts/resilience.py](scripts/resilience.py) to `.ops-skills/scripts/`, again when the project's copy has
another `VERSION`, and add the checks of your mode to CI as [references/checks.md](references/checks.md) says.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List them in
`known`: the check still prints them and fails only on new ones. Never add there a finding of your own change, nor the
missing restore of step 3.4. One that an accepted decision waives has that decision in its entry.

## 5. Close a change

Run the checks of your mode and the tests; fix what your change broke and run them again. Then reply with: what
changed; the outcome of each check (`passed`, `failed`, `not run` and why) with the findings listed in `known`; what
its `notice:` lines say, as not verified; the entries left `open`; what a person has to do by hand, the first real
restore included, with who and by when; what you assumed.

Offer the choices to the project's decision register, through the `adr` skill when it is installed. Without a register
they stay in the tailoring.

## 6. Review

From the project's root, run the checks that can run with this skill's copy, `python3
"${CLAUDE_SKILL_DIR}/scripts/resilience.py" <check>`, never the project's, which the change under review can alter.
With no tailoring, fill a draft in a temporary folder outside the project and pass it with `--tailoring`: a review
writes nothing in the project. Leave out of the draft what the project does not say or do: the check reports it. Then
hand the review to the `delivery-reviewer` agent with: scope `resilience`, the repository root, the tailoring path
(saying so when it is your draft), the decisions folder if any, the base ref if any, and the checks' outputs, not your
own assessment. Give its report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing.
A call with no time limit or a backup never restored is a cell like any other. The report is the reply. If users or
data are at risk right now, add after it, below a horizontal line, one sentence that says where and offers a review,
with no advice on what to do about it.

## Example

A car park's gate waits for a card terminal and for a plate reader. The terminal hung, and the entry lane stopped. The
terminal gets a time limit of four seconds and one repeat with the same payment reference; when both fail the barrier
opens and the stay is billed later. A test makes the terminal hang and lose its answer. The plate reader is read
before the barrier opens, so the same outage can come from there: it gets a limit too, and a ticket without a plate.
The mail server only sends receipts: its entry is `open`, saying that receipts are lost while it is down. The
`dependencies` check passes with that notice, and the reply names it.
