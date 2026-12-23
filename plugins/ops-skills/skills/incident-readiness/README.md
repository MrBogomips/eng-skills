---
summary: Prepares whoever is on call and learns from past incidents - a tried runbook for every alarm that wakes someone, blameless write-ups with owned actions, and checks that notice what is missing or late.
---

# incident-readiness

Prepares the people an alarm wakes, and turns an incident that is over into actions somebody owns. It leaves three
checks: one finds alarms without a runbook, one finds actions without an owner or a date, one finds what is late. It can
also review what is there against fixed rules, or describe it without judging. It does not handle an incident in
progress.

## Why

After a bad night a team writes good runbooks for the alarms it has. The next alarm comes without one, the runbook
nobody tried names a service that has changed its name, and half of the actions promised after the incident have no
owner. Worst of all, the message that should wake someone may have stopped arriving weeks ago. This skill writes in a
file which alarms wake a person, when each runbook and the paging itself were last tried, and who promised what by when,
and leaves a script that says what is missing.

## Use cases

### Go on call

- **Context:** from next month someone is on call at night, and the alarms were written over the years.
- **Action:** ask to make sure that whoever is woken knows what to do.
- **Result:** a runbook for each alarm that wakes someone, checked against the repository, a list of what only a person
  can try, and a check that fails until it is tried.

### Write up an incident

- **Context:** the incident is over; what is left is a chat, some logs and a promise to do better.
- **Action:** ask for the write-up, for the team and, if needed, for the people who were affected.
- **Result:** a timeline with the source of each event, causes that blame nobody, and a table of actions with owner,
  date and a way to tell that each one worked. What nobody confirmed is marked as proposed.

### See how ready you are

- **Context:** a busy season is coming, or a system is inherited.
- **Action:** ask what wakes whom and what they do then, or ask for a review.
- **Result:** a description that does not judge, or a review with fixed severities, both with `path:line`.

## Usage

Ask in your own words; Claude Code picks the skill:

```text
Our pumps get a night rota in spring: does every alarm have instructions?
Write up Tuesday's outage, for the team and for the residents.
Review our runbooks and how a page reaches us.
What happens today when an alarm goes off at night?
```

When it changes something, the skill copies its script into the project. Run it from the project's root, with
`--tailoring <path>` if the tailoring file is not in the default place:

```sh
python3 .ops-skills/scripts/incidents.py runbooks
python3 .ops-skills/scripts/incidents.py actions
python3 .ops-skills/scripts/incidents.py due
```

The first `due` fails until a person has tried the runbooks and sent a test page: that is its purpose. Run the first two
on every change, `due` once a week, never as a condition to merge.

## Inputs and outputs

- **Tailoring file**: the project's choices, in `.ops-skills/incident-readiness.md` or the path its `AGENTS.md` /
  `CLAUDE.md` gives. Values nobody confirmed are listed in `proposed`. Findings that were there already go in `known`
  and do not fail; an alarm without a runbook, and whatever is late, need an accepted decision too.
- **Changes**: runbooks, analyses of incidents, CI, and alert rules when you ask for it.
- **[Checks](references/checks.md)**, copied into the project. Exit 0 passed, 1 failed, 2 not run.

  | Check | Fails when |
  |---|---|
  | `runbooks` | an alarm that wakes a person names no runbook, or one that does not exist |
  | `actions` | an action of an analysis has no owner or no date |
  | `due` | a runbook kept in the project was never tried, or not in the last 180 days; no test page in the last 31; an open action is past its date. You can set other figures |

- **Decisions**: offered to the project's register; without one they stay in the tailoring file.
- **Review**: findings with [rules](references/rules.md) `OPS-I1` to `OPS-I10`, fixed severities, and a closing block a
  script can read. It writes nothing in the project.
- **Survey**: a report in a fixed shape, with no findings.

## Requirements

- A model of Sonnet class or above.
- Python 3.9 or later and PyYAML for the checks.
- Alert rules in the format of Prometheus. Alarms of another product are listed by hand in the tailoring file, and
  nothing notices a new one.

## Limitations

- It pages nobody, restarts nothing and runs no runbook on a running system: trials and test pages are a person's work.
- `runbooks` checks that a runbook is there. Whether its commands exist and still work is for the review and the trial.
  A runbook at a web address is named, not read.
- `actions` reads the actions written in a table. A file without one is named, not read.
- It does not say which alarms to have, nor on which objectives.

## Related skills

It follows `technical-writing` and offers decisions to `adr`, both of the `eng-skills` plugin, when they are installed.

- **Pairs with**: [`observability`](../observability/README.md): defines the objectives and the alerts whose runbooks this skill writes.
- **Pairs with**: [`resilience`](../resilience/README.md): restores data, and decides what happens when a dependency stops.
- **Pairs with**: [`release-rollout`](../release-rollout/README.md): takes a bad version back, which is often what a runbook calls for.
