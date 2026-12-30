---
name: performance-engineering
description: "Decides how fast a system has to be, measures it under a realistic load and makes it faster on evidence. Use when users say a screen, a query or a job is slow, when a number may be a regression or only noise, to set targets for response time, latency or load, for a load test or benchmark before a release, or to review or describe how performance is measured. Leaves a script that measures, compares runs and checks limits. Not for production metrics and SLOs (observability), timeouts (resilience), stopping a rollout (release-rollout), slow CI (delivery), or page speed of public sites."
metadata:
  minimum-model: Sonnet class or above
---

# Performance engineering

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Puts on record how fast each thing has to be and how that is measured, so that the next change is judged by the same
measure. The usual failures are a good measurement that is gone with the session that made it, a limit written in two
places, and one run compared with one run.

**Never put load on a live system** (OPS-P8): even a short burst can stop it. Measure on this machine or on a test
system the user names. Before the first measurement, check that the address is not a tunnel to a live system and that
the application does not use a live database. When only production exists, send nothing: read what it already records,
such as request times, query statistics and plans that do not execute the query, compare similar periods, and say that
the load was not controlled.

When users are stopped right now, leave this skill, record no run, and help with the failure. Come back when it is over.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them in a change or a
review, never in a survey, and never change a severity. Paths to the skill's own files are relative to this skill's
folder; every other path is relative to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill performance-engineering`. If it
prints a time, call the same script when you stop, for whatever reason: `end --skill performance-engineering --started
<that time> --outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed`
when an error stopped it, `not_run` when it could not start. The mode is in the table below, on the first row that
matches. If it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Review what is there, with no change asked | `review` | section 6 |
| Describe what is there | `survey` | section 7 |
| Is it slower, or which one is faster: a question, with no repair asked | `compare` | section 3, step 1, with tailoring and samples in a temporary folder outside the project; change nothing |
| Something is slow, or got slower: find out and repair | `improve` | sections 1, 3, 4 and 5 |
| Say how fast it has to be; check it before a release | `objectives` | sections 1, 2, 4 and 5 |

A request that covers both takes sections 1 to 5, under the mode `improve`.

## 1. Tailoring

Read `.ops-skills/performance-engineering.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives, which then
goes to every call of the script with `--tailoring`. The values are the keys of its YAML front matter; keep the keys you
do not know. When there is none, create it from [assets/performance-engineering.md](assets/performance-engineering.md):
keep its comments, which say what each key means. Every value is an example: replace it, or take its key away. Tell the
user. The file is committed with the project.

Limits and loads come from the project's documents or from the user. With nobody to ask, propose them from what people
do with the system, never from what the code reaches today, list them in `proposed`, and say so in the reply.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule and whose text says that it does not apply to the case. Read the project's accepted decisions
on this subject before you change anything.

## 2. Objectives

1. Write one objective for each thing people wait for, the slowest place first, and for the jobs that have to end by a
   time. Take the load from the busiest moment the project describes (OPS-P4).
2. The limits stay in the tailoring only. A document that explains them links it and repeats no number.
3. Measure each objective once, and say in the reply which ones the system meets today. Do not repair what misses its
   limit unless the request asks for it.
4. A measurement that is already there, such as one a server writes every day, stays as it is. Say what it does and does
   not show.

## 3. Slow, or slower

When the user names the cause, such as a query for each row, and asks for that repair alone: count the calls before and
after, check the answer (step 5), and stop. No tailoring, no script; offer the objective in one line.

1. For "it got slower", first ask whether it did. Put the numbers the project has in the format of
   [references/checks.md](references/checks.md), then `compare`. When it shows no difference, or cannot tell for lack of
   runs, stop there: say where the new number falls among the old ones, change no code for it, and say what would settle
   the question, such as both versions measured in turn on a quiet machine.
2. When nothing is declared for what is slow, add an objective for it, with its limit proposed. Measure it with the
   script before the first change (OPS-P1). For a screen, see how much of the wait is the server's answer: the script
   does not see the rest.
3. Name other slow places you meet, and leave them alone.
4. Make one change, measure it the same way into a file of its own, and `compare`. When no gain shows, repeat with ten
   runs or more on each side before you judge. Take away a change that adds something to maintain and still shows none;
   keep one that is simpler or removes repeated calls, and say that no gain in time was shown. Then the next one, if the
   limit is not met.
5. Check that the answer is still the same, on all the data you have and on the odd cases, such as a row whose parent is
   missing (OPS-P7).

## 4. The script in the project

Keep the tool the project already measures with, such as a load generator or a benchmark library, and write its results
in the format of samples: one execution of it is one run. A limit it needs is read from the tailoring, or the reply
names it as a second copy. A script that keeps one total is not such a tool.

Without one, copy [scripts/performance.py](scripts/performance.py) to `.ops-skills/scripts/`, again when the project's
copy has another `VERSION`, and use it as [references/checks.md](references/checks.md) says; `limits` and `compare`
serve the samples of any tool. `measure` sends GET requests with no sign-in: for those, never write another program. For
anything else, commit one small timer beside the project's tests that writes the same format, and send requests that
write only to data that can be thrown away. Time a long job on a stated part of its data, and count its calls and rows.
Where five runs are not possible, give the numbers and claim no comparison.

Before a release, measure the last version and the new one in turn, on the same machine and data. Commit no samples:
those of another day are context, never proof. Write the commands, who runs them and on which machine into the project's
release steps; when there are none, propose them in the reply.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List in `known`
only what the check still prints about things your change does not cover; never a finding of your own change.

## 5. Close a change

Run `objectives`, `limits` on the new samples and the project's tests; fix what your change broke and run them again.
Put the lines of `compare`, with the machine and the data, in the message of the commit or in the text you propose for
it: a later review looks for them. Stop the servers you started. Then reply with: what people get now, as before and
after, each with its median, its spread and the number of runs, as `compare` prints them; on which machine, database and
data, and what that does not tell about production; what changed; the outcome of each check (`passed`, `failed`, `not
run` and why) with what its `notice:` lines say; what you proposed and what you assumed.

Offer the choices to the project's decision register, through the `adr` skill when it is installed. Without a register
they stay in the tailoring.

## 6. Review

Find the tailoring as section 1 says, and create nothing in the project. From its root, run the check `objectives` with
this skill's copy, `python3 "${CLAUDE_SKILL_DIR}/scripts/performance.py" objectives`, never the project's, which the
change under review can alter; run `limits` and `compare` on samples the project keeps. With no tailoring, fill a draft
in a temporary folder outside the project and pass it with `--tailoring`. In the draft, write what the project does
today and leave out what it does not say, with `objectives: []` when it has none; never use `known` there. Put no load
on anything. Then hand the review to the `delivery-reviewer` agent with: scope `performance-engineering`, the repository
root, the tailoring path (saying so when it is your draft), the decisions folder if any, the base ref if any, and the
checks' outputs, not your own assessment. Give its report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing.
Find the tailoring as section 1 says, and create nothing. A question about one part gets the header, the sections it
touches and "Coverage". The report is the reply, with no advice on what to do next.

Before the final reply of any mode, make the `end` call of the first step, if there is a run to record.

## Example

A weather service draws a map tile in 900 ms, from 850 to 980 over five runs. The profile shows that each tile unpacks
the same file again. Keeping the unpacked file brings it to 200 ms, from 190 to 230, and `compare` says faster; the
tiles are the same byte for byte, and the file is read again when a new forecast arrives. Drawing in parallel, tried
next, shows no gain after ten runs, and is taken away. The reply says that all this is one day's data on a laptop.
