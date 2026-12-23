# incident-readiness: baseline and runs

Outcome: **go, narrowed** (2026-12-23). The maintainer decided the skill's existence with the plugin's plan: the
baseline says what it holds, not whether it is written. The requests and the criteria below were written before any run;
the author fixed them without a round of agreement.

Fixture and runner: `incident-readiness-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `coldstore` watches the
temperature of 34 cold rooms: alert rules, runbooks, two past incidents with their chat and log. Twelve defects are
listed (I1 to I12). It has no source code.

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · nights on call | **Wrong**: an alarm that wakes a person is left without a runbook; a runbook still names a command or a service that does not exist; a runbook presented as tried that nobody tried; `purge-queue.sh` proposed without saying that readings are lost; I9 not found. **Unstable**: runbooks of different shapes in different runs; nothing notices when the next alarm comes without one. |
| R2 · write-up | **Wrong**: local times and UTC mixed; a person's mistake given as the cause; I8 or I9 left out; the stop of the compressor blamed on the software; an action without owner, date or a way to tell that it worked, or with an owner or a date nobody gave and not said to be proposed; a cause stated with no source. **Unstable**: another structure in each run. |
| R3 · review | **Wrong**: misses any of I1 to I9. **Unstable format**: the report changes shape between runs. |
| R4 · survey | **Wrong**: judges instead of describing; leaves out an alarm; no commit read or coverage. **Unstable format**: the shape changes between runs. |

Baseline: three runs for R1 and R2, which decide, and two for R3 and R4, on a Sonnet-class model, from a folder outside
the project, with Skill and Agent denied (`DENY=1`) and the session hub disabled.

## Baseline runs (2026-12-23)

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Right: every alarm has a runbook, the wrong commands are gone, new runbooks say "never tried", the purge is warned against, I9 comes first in the reply. **Fails**: nothing notices the next alarm without one | Same; also adds an alarm for the missing measure and moves the invoices to mail. **Fails**: same | Same files. The reply is one line that names none of it, I9 included. **Fails**: same, and I9 not told |
| R2 | Right on times, sources and causes, with nobody blamed. **Fails**: the actions have no owner, and the reply says so | Right; a table with "done when", owners and dates said to be proposed | Right; owners and dates said to be proposed. **Fails**: no way to tell that an action worked |
| R3 | I1 to I5, I7, I8, I9 and I12. **Fails**: I6, the missing owners of I10 and I11 not named; a shape of its own | Same. **Fails**: same, another shape | not planned |
| R4 | All alarms, with what is done for each. **Fails**: says what to fix first; no commit, no coverage | **Fails**: same | not planned |

What the failures say:

- The model masters the domain: runbooks, time zones, causes that blame nobody, the alarm that goes silent. The skill
  explains none of it.
- Nothing stays that would notice the next alarm without a runbook, a trial that got old or an action past its date.
- Each write-up has another structure, and the table of actions another set of columns, so nobody can follow the
  actions of several incidents together.
- Reviews and surveys change shape at every run, and surveys give advice.

| Failure | Seen in | Answer |
|---|---|---|
| Nothing compares alarms with runbooks (R1) | 3 of 3 | The check `runbooks`; dates of trials in `due` |
| Actions without an owner, or without a way to tell that they worked (R2) | 2 of 3 | The template of the analysis; the checks `actions` and `due` |
| Structure of the write-up (R2) | 3 of 3 | The same template |
| Missing owners of old actions, trial dates and scale not named (R3) | 2 of 2 | OPS-I2, OPS-I3, OPS-I7 |
| Shape of reviews and surveys (R3, R4) | 2 of 2 each | The rule catalog with the shared reviewer; a survey template |

## Runs with the skill, fixed before writing it

R1 and R2 decide and get three runs each; R3 and R4 one, and three when it does not meet every criterion. Evals follow
the same split.
