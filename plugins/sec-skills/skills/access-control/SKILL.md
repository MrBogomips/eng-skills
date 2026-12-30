---
name: access-control
description: "Decides, checks and reviews who may call each operation of a service: a permission declared on every operation, a generated inventory of operations, permissions and roles, a refusal test per permission, one layer for data rules. Use to set up or review authentication or authorization, add an endpoint only some users may call, make CI fail on endpoints without a permission, choose roles or permissions, list who can call what. Reads ASP.NET Core and Spring. A setup writes settings, check scripts and the inventory. Not for vulnerability scans, secrets, personal data or threat models."
metadata:
  minimum-model: Sonnet class or above
---

# Access control

Needs a model of Sonnet class or above. On a less capable model, tell the person before going on.

Paths to the skill's own files are relative to this skill's folder; every other path is relative to the project's root.
The script does the reading: run it and deliver what it prints, do not redo its work by hand.

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/access_control.py" skill-run    # first call of a run: prints a stamp
python3 "${CLAUDE_SKILL_DIR}/scripts/access_control.py" survey       # describe, no judgement
python3 "${CLAUDE_SKILL_DIR}/scripts/access_control.py" config       # validate the tailoring
python3 .sec-skills/scripts/access_control.py inventory --write          # rewrite the inventory from the code
python3 .sec-skills/scripts/access_control.py check <check-id>           # one check, see references/checks.md
python3 "${CLAUDE_SKILL_DIR}/scripts/access_control.py" skill-run --since <stamp> --outcome ok|failed|not_run   # last call
```

Open every run of this skill with `skill-run` and close it with the last line, also when the work stops halfway: `ok`
when you delivered what was asked, findings included, `failed` when you stopped halfway, `not_run` when you could not
start. It records the run where `HARNESS_TRACE_DIR` points (names, times and outcome only). When the first call says
there is no trace folder, skip the last one.

Which section applies: "who can call what" is a survey (5); "review" is a review (4); anything that adds or changes
access is a setup (2); running the checks, or reading one that failed, is 3; choosing a protocol, an identity provider
or a permission model is 6.

## 1. Tailoring

Read `.sec-skills/access-control.md`, or the path the project's `AGENTS.md` or `CLAUDE.md` gives: then pass it to every
command but `skill-run` with `--tailoring`. The values are the keys of its YAML front matter; keep the keys you do not
know. If the file is missing, a survey and a review go on without it, and the review offers it at the end; a setup
proposes it from [assets/access-control.md](assets/access-control.md) with what the code shows, and asks the person, in
one message with a recommendation for each, only for what it does not show. The file is committed with the project. A
choice nobody can make yet is `null`, and you list it as open. Then run `config`: it fails on a value the checks cannot
use.

The tailoring chooses variants; it never waives a rule. An exception is a decision a person accepted, listed under
`exceptions`: one whose decision is missing or not accepted waives nothing, and the check of its rule fails on it.

## 2. Set up or change access

Read [references/rules.md](references/rules.md) and, for each pattern the work touches, its card in
[references/patterns/](references/patterns/README.md). When the project has a reference for that pattern in
`patterns_dir`, follow it, and say so if the file it cites changed since the commit it records (`git log <commit>.. --
<path>`).

Show the new files and the CI change as a diff before writing them, unless the person asked for them outright.

1. Run the survey. It shows the operations with nothing declared, those that accept any signed-in user and those open to
   anyone `through` a group or a path pattern. When it finds no stack it reads, say so: steps 2 to 5 still hold, by
   reading the code; copy no script and add no check, because every one would be `not run`.
2. For each of them, propose a permission and the roles that hold it, from what the product's documents say. Who may do
   what is the person's choice: ask. When nobody can answer, take the narrowest role the documents support and list each
   choice in your reply. Never open an operation to more callers than it has today on your own; one that is open today
   and is called without an identity, such as a health probe, is marked public and listed to confirm.
3. Declare the permission on the operation (SEC-A1) and grant it where the project keeps roles (SEC-A5).
4. For each permission write the refusal test (SEC-A4), in the project's test style, and run the tests.
5. For data rules (which records a caller may see or change), apply the rule in the layer `data_rules_layer` names and
   take the owner from the caller's identity (SEC-A3, SEC-A7). Record each rule under `data_rules`.
6. If `.sec-skills/scripts/sec_common.py` exists with another `SCRIPT_VERSION` than this skill's, propose updating the
   scripts of every sec-skills skill the project uses, and copy nothing until the person agrees: they share that folder,
   and scripts of different releases stop. Otherwise copy the `.py` files of [scripts/](scripts/) into
   `.sec-skills/scripts/`. Write the inventory and run the four checks; fix what fails and run them again.
7. Propose one CI step per check, on every pull request and on the integration branch, through the project's own CI
   conventions or skill when it has one. The checks take seconds and need no build: run them all each time.
8. Offer the test over the framework's own endpoint list, as the `operation-permission` card shapes it: it sees what
   reading the source cannot, such as endpoints a library adds. When the project has one, keep it.
9. When the work leaves code others should follow, propose the project's reference for that pattern from
   [assets/pattern-reference.md](assets/pattern-reference.md).

## 3. Checks

Run each check of [references/checks.md](references/checks.md) with its own command and report the outcome in the words
the script prints: `failed`, `no findings on the rules verified` or `not run: <reason>`. Never write "passed", "secure"
or that access control as a whole is fine: the checks measure only their own rules. Never count a check that did not run
as clean. A changed `permission` or `roles` in the inventory is a change of who may do what: say which operations
changed and for whom, before writing it.

## 4. Review

1. Run the survey and the four checks from this skill's folder with `--root <project>`, without writing anything in the
   project. Keep every output, `not run` included: the survey lists the operations, the checks only their findings.
2. Hand the review to the `security-design-reviewer` agent with: skill `access-control`, the commit (`git rev-parse
   --short HEAD`, with "uncommitted changes" when `git status --porcelain` prints any), today's date, the language of
   the person's request, the scope, the project's threat model when it has one, the tailoring's path, the decisions
   folder, the outputs of step 1 and the absolute path of this skill's folder. For a branch, add `git diff
   <base>...HEAD`: the agent cannot run git. Do not add your own assessment.
3. Give the person the agent's report as it is, in the reply, headings and closing block included.
4. If the agent cannot start or stops halfway, start it once more. If it fails again, read
   [../../agents/security-design-reviewer.md](../../agents/security-design-reviewer.md) and carry out the review
   yourself, with its steps and its report in the same shape, and say under "Not covered" that the review was not
   independent.

## 5. Survey

Run the survey and deliver the report as printed, its "Not covered" section first. A survey describes: add no findings,
severities or advice, even when a row looks wrong. In one closing sentence, say that a review is what judges it. When
the script finds no stack it reads, list the operations by reading, in the same columns, and say in "Not covered" that
no script read them.

## 6. Decisions

Choosing or changing the protocol, the identity provider, the permission model or the data rules layer, and every
exception, is a decision. Offer to record it as proposed in the decision register of an installed plugin that keeps one
(for example with an ADR skill); without one, propose a file in `decisions_dir` with the fields that
[references/checks.md](references/checks.md) lists. Write the proposal with `status: proposed`: a person accepts it,
never this skill.
Once they have said so, record `accepted`.
