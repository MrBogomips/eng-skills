---
name: environments
description: "Decides and checks where a system runs: environments, configuration and secrets, hosting, infrastructure as code, deployment units, broker, gateway, monthly cost. Use when choosing where to deploy or host, adding an environment, adding or moving a setting or a secret, comparing what staging and production are given, estimating running costs, or reviewing or describing how a system is configured or deployed. On first use it creates a tailoring file, `.ops-skills/environments.md`. Not for CI/CD pipelines (delivery), logs and metrics (observability), or writing a vendor's templates and manifests."
metadata:
  minimum-model: Sonnet class or above
---

# Environments

Keeps two things from drifting: what each environment gives to the services, and the platform choices with their cost.
The usual failures are a setting that production never got, a trial environment that writes to production's data, and
a choice nobody noticed was left open.

Rules have identifiers and fixed severities in [references/rules.md](references/rules.md): cite them, and never
change a severity. Paths to the skill's own files are relative to this skill's folder; every other path is relative
to the target project's root.

First, run `python3 "${CLAUDE_SKILL_DIR}/../../scripts/record_run.py" start --skill environments`. If it prints a
time, call the same script when you stop, for whatever reason: `end --skill environments --started <that time>
--outcome <outcome> --mode <mode>`. The outcome is `ok` when the work was done, findings or not, `failed` when an
error stopped it, `not_run` when it could not start. The mode is one word: `choices`, `settings`, `review` or
`survey`, the first row below that matches. If it prints nothing, there is no run to record.

| The request | Do |
|---|---|
| Decide where or how the system runs, or what it costs | sections 1, 2 and 5 |
| Add, move or remove a setting, a secret or an environment | sections 1, 3, 4 and 5 |
| Review what is there | section 6 |
| Describe what is there | section 7 |

Never print or copy the value of a secret, in a file or in a reply: give the name and the place.

## 1. Tailoring

Read `.ops-skills/environments.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The values are the
keys of its YAML front matter; keep the keys you do not know. When there is none, create it from
[assets/environments.md](assets/environments.md), whose comments say what each key means and whose values are
examples: write only what the repository shows, leave the other keys out, and tell the user.

The tailoring chooses variants; it never waives a rule. A waiver is an accepted decision of the project whose
`realizes` names the rule. Read the project's accepted decisions on these choices before you propose any.

## 2. Choices and cost

1. Collect the facts that bound the choices, each with its source: load at rest and at the peak, budget, who operates
   the system and when, where data may live, what the team has run before, dates that cannot move. Ask once, in one
   question, for the ones the repository lacks. With nobody to ask, assume, and list the assumptions with what
   changes if each is wrong.
2. Settle all seven choices of `choices`, even the ones the request does not name:
   [references/choices.md](references/choices.md) has the question behind each. One you cannot settle is `option: open`, with what would settle it.
3. For each choice write the reason, what was discarded and why, and `reopen_when`: an event someone will notice, with
   a number where there is one.
4. Fill `costs`, one line per item, every environment included. Read prices where you can, with source and date;
   otherwise the basis is `estimate`. Never present a price from memory as checked. When a price is a range, write the
   higher end.
5. For what is specific to a product, use the vendor's official skill or documentation when it is available, and name
   it in the reply instead of repeating it.
6. Run the `choices` check and fix what it finds.

The reasons are decisions: offer each one to the project's decision register, through the `adr` skill when it is
installed, and put the identifier in `decision`. Without a register, one document in the place the project uses for
documents, in the form of [assets/choices.md](assets/choices.md). Do not repeat the front matter's figures in it. The
choices stay proposed until a person accepts them.

Dangers you saw in what runs today, such as a leaked secret, come first in the reply, apart from the plan.

## 3. Settings and secrets

A setting is finished when every environment gives it on purpose:

- Name it once, in the form the stack uses, and read it in one place.
- Give it in a file or a store the operators see. No default in the code stands in for it (OPS-E5).
- Stop the service at start when it is missing or out of range, with a message that names it, and test that.
- When the value is the same everywhere, put it in the service's common settings file. When it differs, every
  environment gives it, and `files` or `store` of the tailoring says where.
- A secret goes in the project's store and by name in `secrets`; its name goes in the `store` of each environment.
- What differs between environments is a setting, never a test on the name of the environment (OPS-E4).

For a new environment, add its entry first and let the `settings` check list what it lacks. Name in `isolated` the
settings that lead to data, queues and accounts it must not share.

## 4. Checks in the project

Copy [scripts/environments.py](scripts/environments.py) to `.ops-skills/scripts/environments.py` and add the checks to
CI as [references/checks.md](references/checks.md) says. Findings that were there before the change are reported, not
fixed on the way, unless the user asks. While they stay, the check fails on every run: leave it out of CI and say in
the reply which findings to close first.

## 5. Close a change

Run every check that can run; fix what your change broke and run it again. Then reply with: what changed, the outcome
of each check (`passed`, `failed`, `not run` and why), what an operator has to do by hand in each environment, the
open choices, and the decisions to record.

## 6. Review

Run the checks that can run, from this skill's copy when the project has none. With no tailoring, fill a draft in a
temporary folder outside the project and pass it with `--tailoring`: a review writes nothing in the project. Then
hand the review to the `delivery-reviewer` agent with: scope `environments`, the repository root, the tailoring path
(saying so when it is your draft), the decisions folder if any, the base ref if any, and the checks' outputs, not
your own assessment. Give its report as it is, table and closing block included.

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
environment. The trial gets the setting and a second database, whose password goes in the store under the
same name. The check passes, and the reply tells the operator which secret to create.
