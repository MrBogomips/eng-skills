---
name: environments
description: "Decides and checks where a system runs: environments, configuration and secrets, hosting, infrastructure as code, deployment units, broker, gateway, monthly cost. Use when choosing where to deploy or host, adding an environment, making a value configurable, adding or moving a setting or secret, comparing what staging and production are given, estimating running costs, or reviewing or describing how a system is configured. Reads C# and Java. Adds a tailoring file and scripts in `.ops-skills/`. Not for CI/CD pipelines (delivery), logs and metrics (observability), or a vendor's template syntax."
metadata:
  minimum-model: Sonnet class or above
---

# Environments

Needs a model of Sonnet class or above. On a less capable model, tell the user before going on.

Keeps two things from drifting: what each environment gives to the services, and the platform choices with their cost.
The usual failures are a setting that production never got, a trial environment that writes to production's data, and
a choice nobody noticed was left open.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them, and never
change a severity. Paths to the skill's own files are relative to this skill's folder; every other path is relative
to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill environments`. If it prints a
time, call the same script when you stop, for whatever reason: `end --skill environments --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. The mode is in the table below, on the first row that matches. If
it prints nothing, there is no run to record.

| The request | Mode | Do |
|---|---|---|
| Decide where or how the system runs | `choices` | sections 1, 2 and 5 |
| Only what it costs, or one of the seven choices | `choices` | sections 1, 2 and 5 for that part; the other choices stay `open` |
| Add, move or remove a setting, a secret or an environment | `settings` | sections 1, 3, 4 and 5 |
| Write infrastructure code for an environment | `settings` | sections 1, 3 and 5: settle the resources, their names and their settings, then write with the vendor's skill or documentation |
| Compare what the environments are given | `settings` | the `settings` check and the `table` command, as section 6 runs them; answer the question asked |
| Review what is there | `review` | section 6 |
| Describe what is there | `survey` | section 7 |

Never print or copy the value of a secret, in a file, in a reply or in the output of a command: give the name and the
place. Read settings files, `.tf` and `.tfvars` files with the values of secrets masked.

## 1. Tailoring

Read `.ops-skills/environments.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the
keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/environments.md](assets/environments.md), whose comments say what each key means and whose values are
examples: write only what the repository shows, leave the other keys out, and tell the user. The file is committed with
the project. Four things are always written, to be confirmed by the user, because the `settings` check rests on them:
`production: true` on the environment users are on; `isolated`, with the settings that lead to data, queues and
accounts; `secrets`; and `reads` for a service the check cannot read. Write a value in `known` only as section 4 says.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule. Read the project's accepted decisions on these choices before you propose any.

## 2. Choices and cost

1. Collect the facts that bound the choices, each with its source: load at rest and at the peak, budget, who operates
   the system and when, where data may live, what the team has run before, dates that cannot move. Ask once, in one
   question, for the ones the repository lacks. With nobody to ask, assume, and list the assumptions with what changes
   if each is wrong.
2. Settle all seven choices of `choices`, even the ones the request does not name:
   [references/choices.md](references/choices.md) has the question behind each. One you cannot settle is `open`, with
   what would settle it.
3. For each choice write the reason, what was discarded and why, and `reopen_when`: an event someone will notice, with
   a number where there is one.
4. Fill `costs`, one line per item, every environment included. Read prices where you can, with source and date;
   otherwise the basis is `estimate`. Never present a price from memory as checked. When a price is a range, write the
   higher end. When cost decides between two options, write what the discarded one would cost in `discarded`.
5. For what is specific to a product, use the vendor's official skill or documentation, and name it in `reference`
   instead of repeating it.
6. Run `python3 "${CLAUDE_SKILL_DIR}/scripts/environments.py" choices` and fix what it finds.

The reasons are decisions: offer them to the project's decision register, one record for the set unless they were
settled apart, through the `adr` skill when it is installed. `decision` stays `null` until a person accepts it, then
holds its identifier, and the reasons may leave the tailoring. Without a register, one document in the place the
project uses for documents, or `.ops-skills/environments-plan.md` when it has none, in the form of
[assets/choices.md](assets/choices.md). Do not repeat the front matter's figures in it.

Dangers you saw in what runs today, such as a leaked secret, come first in the reply, apart from the plan.

## 3. Settings and secrets

A setting is finished when every environment gives it on purpose:

- Name it once, in the form the stack uses, and read it in one place.
- Give it in a file or a store the operators see. No default in the code stands in for it (OPS-E5), unless the service
  works as well without it: then name it in `optional`.
- Stop the service at start when it is missing or out of range, with a message that names it, and test that.
- When the value is the same everywhere, put it in the service's common settings file. When it differs, every
  environment gives it, and `files` or `store` of the tailoring says where.
- A secret goes in the project's store and by name in `secrets`; its name goes in the `store` of each environment.
- What differs between environments is a setting, never a test on the name of the environment (OPS-E4).

For a new environment, add its entry first and let the `settings` check list what it lacks. Add its lines to `costs`
when the tailoring has them.

## 4. Checks in the project

Copy [scripts/environments.py](scripts/environments.py) and [scripts/settings_sources.py](scripts/settings_sources.py)
to `.ops-skills/scripts/environments.py` and `.ops-skills/scripts/settings_sources.py`, again when the project's copy
has another `VERSION`, and add the checks to CI as [references/checks.md](references/checks.md) says.

Findings that were there before the change are reported, not fixed on the way, unless the user asks. List them in
`known`: the check still prints them and fails only on new ones. Never add there a finding of your own change. One that
an accepted decision waives has that decision in its entry.

## 5. Close a change

Run every check that can run; fix what your change broke and run it again. Then reply with: what changed, the outcome
of each check (`passed`, `failed`, `not run` and why) with the findings listed in `known`, what its `notice:` lines say
was not read or compared, as not verified, what an operator has to do by hand in each environment, the open choices,
and the decisions to record.

## 6. Review

From the project's root, run the checks that can run with this skill's copy, `python3
"${CLAUDE_SKILL_DIR}/scripts/environments.py" <check>`, never the project's, which the change under review can alter.
With no tailoring, fill a draft in a temporary folder outside the project and pass it with `--tailoring`: a review
writes nothing in the project. Then hand the review to the `delivery-reviewer` agent with: scope `environments`, the
repository root, the tailoring path (saying so when it is your draft), the decisions folder if any, the base ref if
any, and the checks' outputs, not your own assessment. Give its report as it is, table and closing block included.

## 7. Survey

Fill the report of [references/survey.md](references/survey.md): it describes, with `path:line`, and judges nothing.
Take the settings table from the script's `table` command, with a draft tailoring outside the project when there is
none. A shared database or a missing value is a row or a cell like any other. If you saw a secret's value or a
production resource that another environment uses, add after the report, below a horizontal line, one sentence that
says where it is and offers a review, with no advice on what to do about it.

## Example

A car park has a gate service and a billing service. A trial environment is added. Its entry goes in `environments`
with `files: [deploy/trial.env]`, and `isolated` lists `ConnectionStrings:Gate`. The `settings` check fails twice:
`Barrier:OpenSeconds` has no value in the trial, and `ConnectionStrings:Gate` leads to the same database as the live
environment. The trial gets the setting and a second database, whose connection string goes in the store. The check
passes, with a notice that the two databases can no longer be compared. The reply says so, and tells the operator
which secret to create and that it must name the second database.
