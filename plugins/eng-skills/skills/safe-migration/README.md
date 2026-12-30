---
summary: Plans how a column, a table, an operation or anything others use is changed or removed while the system runs, with an owner and a date for the end, and checks in CI that no removal goes out unplanned.
---

# safe-migration

Changes what others use without stopping them: one plan for each change says who uses the old form, what each phase
brings, how to go back, and who removes the old form by when. A check in CI refuses a migration that removes something
no plan speaks of.

## Why

Adding the new form beside the old one is the part that usually goes well. The end does not: the removal is left to a
note with no date and no owner, so the old form stays for years, or somebody drops it while another team still reads it.
This skill writes the end down on the first day, and lets a script look after it.

## Use cases

### Change something in use

- **Context:** a column has the wrong name, two copies of the service run side by side, and another team's app reads the
  table.
- **Action:** ask for the rename.
- **Result:** the first phase in code and migrations, and a plan with users, phases, the way back, the owner and the
  date of the removal. The removal itself waits for its own branch.

### Review a branch that removes or renames

- **Context:** a branch renames a column and goes out on Friday.
- **Action:** ask to review it before the release.
- **Result:** a report by a separate agent, with rules, fixed severities and `path:line`. Nothing is changed.

### Find what is half done

- **Context:** old and new live side by side in several places and nobody remembers why.
- **Action:** ask what is half migrated.
- **Result:** each change with its old and new form, its date and owner when they are written, and the places left.

## How

A change goes out in phases, and each one waits for something a person can look up. When nothing else uses the old form,
one step is enough, and the plan says how you know.

```mermaid
stateDiagram-v2
  accTitle: The phases of a safe migration
  accDescr: In the phase add, the new form lives beside the old one. In the phase move, the other users leave the old form, then the code does, once the condition of the plan is seen. In the phase remove, the old form goes, once no older copy runs. Then the plan is done.
  direction LR
  [*] --> add
  add --> move: it works
  move --> remove: nobody uses it
  remove --> done
%% ink1: remove
%% ink2: move
%% hot: move>remove
```

In `add` both forms live. In `move` the other users leave the old form first; when the condition of the plan is seen, the
code stops using it too. `remove` holds only the removal. Every phase says how to go back, or that it cannot and what is lost. The removal is a branch of its own.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Rename the column contact to email, without stopping the service.
Can we drop the old report endpoint?
Review this branch before we release it: it removes a table.
What is deprecated here, and until when?
```

## Configuration

The settings file is `.eng-skills/safe-migration.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives. The first
change you ask for creates it; a review, a survey or a question does not. The file is committed with the project. Its
keys are in the YAML front matter:

- `plans`: the folder of the plans;
- `migrations`: the folder or folders of the migrations, or `none`;
- `base_ref`: what a branch is compared with;
- `read_by_hand`: migrations the check cannot read, and that somebody has read and found to remove nothing.

## Inputs and outputs

- **Input**: the code, the migrations and the documents and, when the project has them, `readers` in
  `.eng-skills/persistence-design.md` and `exchanges` in `.eng-skills/integration-design.md`.
- **Settings file**: `.eng-skills/safe-migration.md`, see [Configuration](#configuration).
- **Plans**: one Markdown file for each change, in the folder the settings file names, by default `docs/changes`.
  Finished ones stay, with `phase: done`.
- **Check**: [`planned-removals`](references/checks.md), a script copied to `.eng-skills/safe-migration/change_plans.py`.
  The step that runs it in CI is shown as a diff and added on your yes. It exits 0 passed, 1 failed or 2 not run.
- **Review**: findings with [rules](references/rules.md) `MIG-P1` to `MIG-P7` and `MIG-K1`, and a closing block a script
  can read.
- **Survey**: a [fixed report](references/survey.md) with `path:line` and no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and `git` for the check, standard library only.

## Limitations

- The check reads SQL files and EF Core migrations; on other kinds it says that it did not run, until a plan
  or the settings file names the file. It sees one branch at a time, not
  what else goes out in the same release.
- A plan past its date is listed and fails nothing.
- The way back is tried by whoever carries out the phase: the skill asks for it and cannot prove it.
- Tried on Spring Boot with Flyway and PostgreSQL, two copies side by side. EF Core migrations are covered by the tests
  of the script only.
- For stored data, it plans the end of a table or a column that others use: who uses it, the phases, the owner and the
  date of the removal. Backups, restores and how long data is kept are for
  [`resilience`](../../../ops-skills/skills/resilience/README.md), in the plugin `ops-skills`, which also asks for a copy
  before a change that cannot be undone, and for a release that stops when a migration fails halfway.
- Release strategies and feature flags are not covered.

## Related skills

- **Before this one**: [`persistence-design`](../persistence-design/README.md): which database and which tables; its record says
  who else reads them.
- **Pairs with**: [`integration-design`](../integration-design/README.md): its record says which systems exchange the data.
- **Pairs with**: [`api-design`](../api-design/README.md): finds what breaks the clients of an API or of a message.
- **Pairs with**: [`legacy-modernization`](../legacy-modernization/README.md): old and new code whose users are all released
  together with the change.
- **Pairs with**: [`resilience`](../../../ops-skills/skills/resilience/README.md), of `ops-skills`: how the copy that
  lets you go back is made and restored.
- **Reviewer**: [`project-reviewer`](../../agents/project-reviewer.md): reviews against the rules of this skill in its own
  context, read-only.
