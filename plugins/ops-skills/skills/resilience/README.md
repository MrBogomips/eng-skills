---
summary: Records what a system does without each thing it depends on and how its data is copied, restored and deleted, and checks the record for gaps and for a last restore that is too old.
---

# resilience

Repairs and prevents outages, settles backups, restores and how long data is kept, and leaves two checks that compare
the project with what was decided. It can also review what is there against fixed rules, or describe it without judging.

## Why

After an outage, the call that failed gets a time limit, and the one beside it, with the same defect, stays as it was.
The backup runs every night, and nobody knows whether it can be restored, or how long that takes. This skill writes
both down in a file: what each dependency does to users when it stops, and what copies each kind of data. A script
notices a new call in C# or Java code that no entry covers, and a restore that was last tried a year ago.

## Use cases

### Prevent the next outage

- **Context:** a service the system calls was down, and everything stopped with it.
- **Action:** ask to make sure it does not happen again.
- **Result:** the code repaired, with tests that make the dependency slow or failing, and an entry for every other
  dependency that says what happens when it stops.

### Decide how data is protected

- **Context:** a backup exists, and nobody ever used it.
- **Action:** ask to decide backups, restores and how long data is kept.
- **Result:** the scripts and the steps to restore, the figures in a file, and a check that fails until a real copy has
  been restored, and again when that restore gets old.

### See what happens when something stops

- **Context:** a system is inherited, and nobody knows how it fails.
- **Action:** ask what happens when each dependency stops answering.
- **Result:** a report in a fixed shape, with `path:line`, that describes and does not judge.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
The payment service was down and our site stopped: make sure it doesn't happen again.
Decide our backups, how we restore and how long we keep data.
Review how this system copes with failures.
What happens when each of our dependencies stops answering?
```

When something changes, the skill copies its script into the project. Run it from the project's root, with
`--tailoring <path>` if the tailoring file is not in the default place:

```sh
python3 .ops-skills/scripts/resilience.py dependencies
python3 .ops-skills/scripts/resilience.py data
```

## Inputs and outputs

- **Tailoring file**: `.ops-skills/resilience.md`, or the path the project's `AGENTS.md` / `CLAUDE.md` gives:
  services, dependencies, data, restores done. What is not decided is `open`, until a date: the check passes with a
  notice, and that part is not verified. Findings that were there already go in `known`: only new ones fail.
- **[Checks](references/checks.md)**, copied into the project. Exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `dependencies` | a file calls out and no entry covers it; an entry lacks its time limit, what makes a retry harmless, the effect on users or a test; an open entry is past its date |
  | `data` | copies are rarer than the loss accepted, or stay beside the original; nobody hears when one fails; no real copy was restored recently, in time; nothing deletes the data in its time, or it stays longer in the copies |

- **Decisions**: offered to the project's register; without one they stay in the tailoring file.
- **Review**: findings with [rules](references/rules.md) `OPS-R1` to `OPS-R12`, fixed severities, and
  a closing block a script can read. It writes nothing in the project.
- **Survey**: a report in a fixed shape, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.

## Limitations

- The checks compare what the file declares. Whether the code applies a time limit, or a copy is complete, is for the
  tests, the review and the restore itself.
- `dependencies` recognises common clients in C# and Java. Other stacks are listed by hand, and it does not notice a
  second service called from a file that an entry already covers.
- `data` does not find data that no entry names.
- It does not touch servers or cloud accounts: installing the scripts and the first real restore are a person's work.
- It does not say which data is personal, nor whether a time meets a law.
