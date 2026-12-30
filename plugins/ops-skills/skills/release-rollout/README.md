---
summary: Decides how a new version reaches its users, what stops it and how it is taken back, keeps feature flags in order, and leaves checks that notice a flag nobody declared or a rollback nobody tried.
---

# release-rollout

Decides who gets a new version first, what stops it and how it is taken back, and keeps the feature flags in order. It
leaves a script with three checks: one compares the flags with the code, two notice what time makes stale. It can also
review what is there against fixed rules, or describe it without judging. It prepares releases and never runs one.

## Why

After a bad release, the next one is planned with care: one server first, a number to watch, a repaired rollback. The
release after that finds none of it. The rollback was never tried, and a flag that was to last a month is still in the
code two years later, with nobody sure what happens when it goes. This skill writes the choices, such as a canary
or a blue-green switch and the number that stops it, in a file. A script
notices a flag the code reads and nobody declared, one that is past its date, and a rollback last tried a year ago.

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
  for their owners, and a check for CI.

### See how a release reaches users

- **Context:** a system is inherited, or a busy season is coming.
- **Action:** ask how a new version gets out and what stops it, or ask for a review.
- **Result:** a description that does not judge, or a review with fixed severities, both with `path:line`.

## How

A release goes out in the way the project chose, and each way has its own steps. In all of them a number stops the release,
except in `direct`, and somebody has tried the way back.

```mermaid
flowchart LR
  accTitle: How a version goes out, and how it comes back
  accDescr: A new version reaches users in one of four ways. Direct gives it to everyone at once. Gradual goes server by server or group by group. Canary gives it to a small part and compares. Blue-green prepares a second set of servers and switches. When a signal passes the number that stops the release, the previous version comes back.
  v[new version] --> d[direct: everyone at once]
  v --> g[gradual: server by server, or group by group]
  v --> c[canary: a small part, compared with the rest]
  v --> b[blue-green: a second set of servers, then the switch]
  d --> all[every user]
  g --> all
  c --> all
  b --> all
  g -->|a signal passes its number| back[previous version]
  c -->|a signal passes its number| back
  b -->|a signal passes its number| back
%% ink1: all
%% ink3: back
```

## Usage

Ask in your own words; Claude Code picks the skill:

```text
On Tuesday we release 4.0 and the last bad version stopped everyone: decide how we get it out.
Clean up our feature flags and make sure they don't pile up again.
Review how our releases reach users.
How does a new version reach our users today, and what stops it?
```

When it decides something, the skill copies its script into the project. Run it from the project's root, with
`--tailoring <path>` if the settings file is not in the default place:

```sh
python3 .ops-skills/scripts/rollout.py flags
python3 .ops-skills/scripts/rollout.py expired
python3 .ops-skills/scripts/rollout.py release
```

The skill adds to CI the checks of what you asked for: `flags` and `expired` for flags, `release` for a release, all
three for both. The first `release` fails until a person has tried the rollback for real: that is its purpose. Run
`flags` on every change, the other two once a week, never as a condition to merge.

## Configuration

The keys are in the YAML front matter of `.ops-skills/release-rollout.md`, or of the path the project's `AGENTS.md` /
`CLAUDE.md` gives. The skill creates the file when it decides a release or changes flags, and writes only that part. A
review or a description does not create it. The project commits it.

| Key | What it sets |
|---|---|
| `strategy`, `steps` | how a version reaches users: `direct`, `gradual`, `canary` or `blue-green`; who gets it in order, and how long each step holds |
| `decides`, `stop` | the role that stops a release, and each signal with the number that stops it |
| `way_back` | the script that puts the previous version back, why the data allows it, and when it was last tried |
| `try_every_days` | the age at which that trial is too old; 180 when missing |
| `flags` | the register of the flags, the names of its fields, the folders of the code and the functions that read a flag; `none` when there are no flags |
| `proposed` | the keys whose values nobody confirmed |
| `known` | findings that were there already: printed, but only new ones fail; an expired flag and the high rules need an accepted decision too |

With the environment variable `HARNESS_TRACE_DIR` set to the absolute path of a folder, each run of the skill and of its
script adds a line to `ops-skills.jsonl` there. Without it, nothing is written.

## Inputs and outputs

- **Settings file**: `.ops-skills/release-rollout.md`, written by the skill, see [Configuration](#configuration).
- **Changes**: release scripts, migrations not yet released, code that reads flags, their register, CI.
- **Check script**: `.ops-skills/scripts/rollout.py`, copied by the skill. When the project has
  `.ops-skills/delivery.md`, the job of `flags` is declared there, among its `gates`.
- **[Checks](references/checks.md)**. Exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `flags` | the code reads a flag nobody declared; nothing reads a declared one; a flag has no owner or known kind, or a temporary one no date |
  | `expired` | a temporary flag is past its date |
  | `release` | no strategy is declared; a release in steps has no steps, no person who stops it, or a signal without its number; the rollback is missing, never tried, or tried too long ago (180 days, unless you say otherwise) |

- **Plan of a version**: written where the project keeps its operations documents.
- **Decisions**: offered to the project's register; without one they stay in the settings file.
- **Review**: findings with [rules](references/rules.md) `OPS-L1` to `OPS-L9`, fixed severities, and a closing block a
  script can read. It writes nothing in the project.
- **Survey**: a report in a fixed shape, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.
- For `flags`, a register the script can read: a YAML or JSON file, or the settings file itself.

## Limitations

- It releases nothing and touches no server: the release, the trial of the rollback and a change of a live flag are a
  person's work.
- `release` compares what the file declares. Whether the scripts do it is for the review and for the trial.
- `flags` reads the usual source files of sixteen languages, tests left out, and names written as text or as constants,
  in the first argument of the functions you name. Any other call is a notice to follow by hand. It does not query a
  flag service, and does not say whether a flag's value is right.

## Related skills

- **Pairs with**: [`delivery`](../delivery/README.md): builds, approves and promotes the version that this skill puts in front of users.
- **Pairs with**: [`observability`](../observability/README.md): defines the objectives and alerts from which a stop number is taken.
- **Pairs with**: [`resilience`](../resilience/README.md): changes stored data in steps, so that the previous version still works.
- **Pairs with**: [`incident-readiness`](../incident-readiness/README.md): writes the runbooks, which link the rollback steps prepared here.
- **Pairs with**: [`performance-engineering`](../performance-engineering/README.md): checks the limits of a version before it goes out.
- **Pairs with**: [`adr`](../../../eng-skills/skills/adr/README.md): records the choices as decisions, when `eng-skills` is installed.
- **Reviewer**: [`delivery-reviewer`](../../agents/delivery-reviewer.md): reviews how releases reach users, the way back and the flags, read-only.
