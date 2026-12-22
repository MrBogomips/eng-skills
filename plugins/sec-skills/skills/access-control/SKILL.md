---
name: access-control
description: "Decides, checks and reviews who may call each operation of a service: a permission declared on every operation, a generated inventory of operations, permissions and roles, a refusal test per permission, one layer for data rules. Use to set up or review authentication and authorization, make CI fail on endpoints without a permission, choose roles, permissions or an identity provider, list who can call what. Reads ASP.NET Core and Spring. On first use it creates `.sec-skills/access-control.md`. Not for general vulnerability reviews, secrets, personal data (data-protection) or threat models."
metadata:
  minimum-model: Sonnet class or above
---

# Access control

Needs a model of Sonnet class or above. On a less capable model, tell the person before going on.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the project's
root. The script does the reading: run it and deliver what it prints, do not redo its work by hand.

```sh
S="${CLAUDE_SKILL_DIR}/scripts/access_control.py"
python3 "$S" skill-run                                                  # first call of a run: prints a stamp
python3 "$S" survey                                                     # describe, no judgement
python3 .sec-skills/scripts/access_control.py inventory --write         # rewrite the inventory from the code
python3 .sec-skills/scripts/access_control.py check <check-id>          # one check, see references/checks.md
python3 "$S" skill-run --since <stamp> --outcome ok|failed|not_run      # last call of a run
```

Open every run of this skill with `skill-run` and close it with the last line, also when the work stops halfway: it
records the run where `HARNESS_TRACE_DIR` points (names, times and outcome only). When the first call says there is
no trace folder, skip the last one.

Which section applies: "who can call what" is a survey (5); "review" is a review (4); anything that adds or changes
access is a setup (2).

## 1. Tailoring

Read `.sec-skills/access-control.md`. The values are the keys of its YAML front matter; keep the keys you do not
know. If the file is missing, a survey and a review go on without it and offer it at the end; a setup proposes it
from [assets/access-control.md](assets/access-control.md) with what the code shows, and asks the person, in one
message with a recommendation for each, only for what it does not show. Then `config` prints the values and fails on
one the checks cannot use.

The tailoring chooses variants; it never waives a rule. An exception is a decision a person accepted, listed under
`exceptions`: the checks read the decision file and ignore an exception whose decision is not accepted.

## 2. Set up or change access

Read [references/rules.md](references/rules.md) and, for each pattern the work touches, its card in
[references/patterns/](references/patterns/README.md). When the project has a reference for that pattern in
`patterns_dir`, follow it, and say so if the file it cites changed since the commit it records
(`git log <commit>.. -- <path>`).

1. Run the survey. It shows the operations with nothing declared, those that accept any signed-in user and those
   public only through a group or a path pattern.
2. For each of them, propose a permission and the roles that hold it, from what the product's documents say. Who may
   do what is the person's choice: ask. When nobody can answer, take the narrowest role the documents support and
   list each choice in your reply. Never make an operation public, or open one to more roles, on your own.
3. Declare the permission on the operation (SEC-A1) and grant it where the project keeps roles (SEC-A5).
4. For each permission write the refusal test (SEC-A4), in the project's test style, and run the tests.
5. For data rules (which records a caller may see or change), apply the rule in the layer `data_rules_layer` names
   and take the owner from the caller's identity (SEC-A3, SEC-A7).
6. Copy the files of [scripts/](scripts/) into `.sec-skills/scripts/`, write the inventory, and run the four checks.
   Fix what fails and run them again.
7. Propose one CI step per check, on every pull request and on the integration branch. They read source text, take
   seconds and need no build, so none is selected by the change: a scope that saves nothing can only miss something.

Show the new files and the CI change as a diff before writing them, unless the person asked for them outright. If a copy of
the scripts exists and is of another release, propose the update; every sec-skills skill the project uses keeps its
scripts in that folder, and they move together.

## 3. Checks

Run each check of [references/checks.md](references/checks.md) with its own command and report the outcome in the
words the script prints: `failed`, `no findings on the rules verified` or `not run: <reason>`. Never write "passed",
"secure" or an overall verdict, and never count a check that did not run as clean. A changed line in the inventory is
a change of who may do what: say which operations changed and for whom, before writing it.

## 4. Review

1. Run the four checks from this skill's folder with `--root <project>`, without writing anything in the project.
   Keep every output, `not run` included. Without a tailoring, run the survey instead and pass its output.
2. Hand the review to the `security-design-reviewer` agent with: skill `access-control`, the commit
   (`git rev-parse --short HEAD`) and today's date, the scope, the tailoring's path, the decisions folder, the outputs of step
   1 and the absolute path of this skill's folder. For a branch, add `git diff <base>...HEAD`: the agent cannot run git. Do not
   add your own assessment.
3. Give the person the agent's report as it is, in the reply, headings and closing block included.

## 5. Survey

Run the survey and deliver the report as printed, its "Not covered" section first. A survey describes: add no
findings, severities or advice, even when a row looks wrong. In one closing sentence, say that a review is what
judges it. When the script finds no stack it reads, say so and stop: do not fill the gap by hand.

## 6. Decisions

Choosing or changing the protocol, the identity provider, the permission model or the data rules layer, and every
exception, is a decision. Offer to record it as proposed in the decision register of an installed plugin that keeps
one (for example with an ADR skill); without one, write it as an open choice in the tailoring's notes. A person
accepts it, never this skill.
