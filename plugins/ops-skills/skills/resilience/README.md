---
summary: Records what a system does without each thing it depends on and how its data is copied, restored and deleted, and checks the record for gaps and for a last restore that is too old.
---

# resilience

Repairs and prevents outages, settles backups, restores and how long data is kept, and changes stored data in steps that
can be taken back. A script with two checks compares the project with what was decided. It can also review what is there
against fixed rules, or describe it without judging.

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
  been restored, and again when that restore gets old. Deletion that cannot be undone is delivered switched off, with a
  dry run, until a person starts it.

### Change stored data

- **Context:** a migration changes data that the running version uses.
- **Action:** ask to change or migrate the data.
- **Result:** a change that adds first and removes in a later release, so that it can be stopped halfway and taken back.

### See what happens when something stops

- **Context:** a system is inherited, and nobody knows how it fails.
- **Action:** ask what happens when each dependency stops answering.
- **Result:** a report in a fixed shape, with `path:line`, that describes and does not judge.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
The payment service was down and our site stopped: make sure it doesn't happen again.
Decide our backups, how we restore and how long we keep data.
We have to convert the amounts already stored: make sure we can stop halfway and go back.
Review how this system copes with failures.
What happens when each of our dependencies stops answering?
```

When something changes, the skill copies its script into the project. Run it from the project's root, with
`--tailoring <path>` if the settings file is not in the default place:

```sh
python3 .ops-skills/scripts/resilience.py dependencies
python3 .ops-skills/scripts/resilience.py data
```

## Configuration

The keys are in the YAML front matter of `.ops-skills/resilience.md`, or of the path the project's `AGENTS.md` /
`CLAUDE.md` gives. The skill creates the file when it works on dependencies or on data, and writes only that part. A
review or a description does not create it. The file is committed with the project.

| Key | What it sets |
|---|---|
| `services` | each service, its folder and stack |
| `mechanism` | where time limits and retries are applied: libraries, a service mesh or nowhere |
| `dependencies` | for each thing a service waits for: the code that calls it, time limit, retries, what users get without it, the test |
| `data` | for each kind of data: the loss and the time accepted, what copies it, how long it is kept, what deletes it and since when |
| `restore_steps`, `restores` | the written steps, and the restores of a real copy with what was measured |
| `restore_every_days` | the age at which a restore is too old; 90 when missing |
| `known` | findings that were there already: printed, but only new ones fail; a missing or old restore, and an open entry past its date, need an accepted decision too |

An entry that is not decided is `open`, until its `decide_by` date: the check passes with a notice, and that part is not
verified. Figures nobody confirmed are listed in the entry's `proposed`.

With the environment variable `HARNESS_TRACE_DIR` set to the absolute path of a folder, each run of the skill and of its
script adds a line to `ops-skills.jsonl` there. Without it, nothing is written.

## Inputs and outputs

- **Settings file**: `.ops-skills/resilience.md`, written by the skill, see [Configuration](#configuration).
- **Changes**: the code that calls dependencies, with its tests; the scripts that copy, restore and delete data;
  migrations.
- **Steps to restore**: a document where the project keeps its documents, or beside the scripts, named in
  `restore_steps`.
- **Check script**: `.ops-skills/scripts/resilience.py`, copied by the skill. CI gets the checks of what you asked for,
  `dependencies` or `data`; when the project has `.ops-skills/delivery.md`, the job of `dependencies` is declared there,
  among its `gates`. Run `data` once a week, never as a condition to merge.
- **[Checks](references/checks.md)**: exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `dependencies` | a file calls out and no entry covers it; an entry lacks its time limit, what makes a retry harmless, the effect on users or a test; an open entry is past its date |
  | `data` | copies are rarer than the loss accepted, or stay beside the original; nobody hears when one fails; no real copy was restored recently, in time; nothing deletes the data in its time, or it stays longer in the copies |

- **Decisions**: offered to the project's register; without one they stay in the settings file.
- **Review**: findings with [rules](references/rules.md) `OPS-R1` to `OPS-R12`, fixed severities, and
  a closing block a script can read. It writes nothing in the project.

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
- It does not say which data is personal, nor whether a time meets a law: that comes from the project's data
  classification, or from the census of [`data-protection`](../../../sec-skills/skills/data-protection/README.md), when
  it has one.

## Related skills

- **Pairs with**: [`release-rollout`](../release-rollout/README.md): takes a version to users in steps, and leaves changes to stored data to the rule of this skill.
- **Pairs with**: [`incident-readiness`](../incident-readiness/README.md): writes the runbooks, which link the steps to restore.
- **Pairs with**: [`observability`](../observability/README.md): defines logs, how long they are kept, and alarms.
- **Pairs with**: [`environments`](../environments/README.md): decides where the system runs.
- **Pairs with**: [`performance-engineering`](../performance-engineering/README.md): sets how fast things have to be; time limits on calls are set here.
- **Pairs with**: [`delivery`](../delivery/README.md): decides which changes run the checks and which jobs block a merge.
- **Alternative**: [`safe-migration`](../../../eng-skills/skills/safe-migration/README.md): when others still use the column, the table or the operation you change. It plans the phases, with an owner and a date for the removal. Here a change to stored data is made so that it can be stopped halfway and taken back.
- **Pairs with**: [`adr`](../../../eng-skills/skills/adr/README.md): records the choices as decisions, when `eng-skills` is installed.
- **Pairs with**: [`data-protection`](../../../sec-skills/skills/data-protection/README.md), of `sec-skills`: its census says which data is personal and how long it may be kept.
- **Pairs with**: [`integration-design`](../../../eng-skills/skills/integration-design/README.md), of `eng-skills`: decides how data moves between the parts; the time limits and retries of a call are set here.
- **Reviewer**: [`delivery-reviewer`](../../agents/delivery-reviewer.md): reviews failures, copies, restores and deletion, read-only.
