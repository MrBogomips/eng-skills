---
summary: Records how a new version reaches its users, the number that stops it, when the way back was last tried and which feature flags exist, and checks the record against the code.
---

# release-rollout

Decides who gets a new version first, what stops it and how it is taken back, and keeps the feature flags in order. It
leaves two checks that compare the project with what was decided. It can also review what is there against fixed rules,
or describe it without judging. It prepares releases and never runs one.

## Why

After a bad release, the next one is planned with care: one server first, a number to watch, a repaired rollback. The
release after that finds none of it. The rollback was never tried, and a flag that was to last a month is still in the
code two years later, with nobody sure what happens when it goes. This skill writes the choices in a file. A script
notices a flag the code reads and nobody declared, one that is past its date, and a way back last tried a year ago.

## Use cases

### Put a risky version out

- **Context:** the next version changes something everyone uses, and a past release stopped the service.
- **Action:** ask to decide how it gets out and to prepare what is needed.
- **Result:** scripts that go in steps and stop on a failure, a plan with times, commands and conditions to go on, and a
  check that fails until a person has tried the way back.

### Clean up the feature flags

- **Context:** flags pile up, and nobody knows which ones are still needed.
- **Action:** ask to clean them up and keep them from piling up again.
- **Result:** expired flags removed with their code, undeclared ones declared with the value they have today, questions
  for their owners, and a check in CI.

### See how a release reaches users

- **Context:** a system is inherited, or a busy season is coming.
- **Action:** ask how a new version gets out and what stops it.
- **Result:** a report in a fixed shape, with `path:line`, that describes and does not judge.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
On Tuesday we release 4.0 and the last bad version stopped everyone: decide how we get it out.
Clean up our feature flags and make sure they don't pile up again.
Review how our releases reach users.
How does a new version reach our users today, and what stops it?
```

When something changes, the skill copies its script into the project. Run it from the project's root, with
`--tailoring <path>` if the tailoring file is not in the default place:

```sh
python3 .ops-skills/scripts/rollout.py flags
python3 .ops-skills/scripts/rollout.py release
```

## Inputs and outputs

- **Tailoring file**: `.ops-skills/release-rollout.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  strategy, steps, signals, way back, and where the flags are declared and read. Findings that were there already go in
  `known`: only new ones fail.
- **[Checks](references/checks.md)**, copied into the project. Exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `flags` | the code reads a flag nobody declared; nothing reads a declared one; a temporary flag is past its date, or a flag has no owner, date or known kind |
  | `release` | no strategy is declared; a release in steps has no steps, no person who stops it, or a signal without its number; the way back is missing, incomplete, never tried or tried too long ago |

- **Plan of a version**: written where the project keeps its operations documents.
- **Decisions**: offered to the project's register; without one they stay in the tailoring file.
- **Review**: findings with [rules](references/rules.md) `OPS-L1` to `OPS-L9`, fixed severities, and a closing block a
  script can read. It writes nothing in the project.
- **Survey**: a report in a fixed shape, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.
- For `flags`, a register the script can read: a YAML or JSON file, or the tailoring file itself.

## Limitations

- It releases nothing and touches no server: the release, the trial of the way back and a change of a live flag are a
  person's work.
- `release` compares what the file declares. Whether the scripts do it is for the review and for the trial.
- `flags` reads names written as text or as constants, in the first argument of the functions you name. Any other call
  is a notice to follow by hand. It does not query a flag service, and does not say whether a flag's value is right.
