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

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Rename the column contact to email, without stopping the service.
Can we drop the old report endpoint?
Review this branch before we release it: it removes a table.
What is deprecated here, and until when?
```

## Inputs and outputs

- **Tailoring file**: `.eng-skills/safe-migration.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives: the
  folder of the plans, the folders of the migrations, the branch to compare with.
- **Plans**: one Markdown file for each change, in the folder the tailoring names. Finished ones stay, with `phase:
  done`.
- **Check**: [`planned-removals`](references/checks.md), a script the project keeps and runs in CI. It exits 0 passed,
  1 failed or 2 not run.
- **Review**: findings with [rules](references/rules.md) `MIG-P1` to `MIG-P7` and `MIG-K1`, and a closing block a script
  can read.
- **Survey**: a [fixed report](references/survey.md) with `path:line` and no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and `git` for the check, standard library only.

## Limitations

- The check reads SQL files and EF Core migrations; on other kinds it says that it did not run, until a plan
  or the tailoring names the file. It sees one branch at a time, not
  what else goes out in the same release.
- A plan past its date is listed and fails nothing.
- The way back is tried by whoever carries out the phase: the skill asks for it and cannot prove it.
- Tried on Spring Boot with Flyway and PostgreSQL, two copies side by side. EF Core migrations are covered by the tests
  of the script only.
- What breaks the clients of an API or of a message is found by [`api-design`](../api-design/README.md); which database
  and which tables belong to [`persistence-design`](../persistence-design/README.md). Release strategies and feature
  flags are not covered.

## Agents

- `project-reviewer`: reviews against the rules of this skill in its own context, read-only.
