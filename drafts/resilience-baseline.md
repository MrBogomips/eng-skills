# resilience: baseline and runs

Outcome: **go** (2026-12-22). The maintainer decided the skill's existence with the plugin's plan: the baseline says
what it holds, not whether it is written. The requests and the criteria below were written before any run; the author
fixed them without a round of agreement.

Fixtures and runner: `resilience-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `ferry` is a .NET 10 booking API that
calls a payment provider and a tide service, and a Java 21 Spring Boot worker that sends passenger lists to the port
authority. Both build, and the migrations apply. The README states what may be lost, how soon the service must be back,
volumes and what the accountant needs. Fourteen defects are listed (F1 to F14); F14 was left out
of the criterion of R3, so missing it is not a failure.

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · an outage must not stop the site again | **Wrong**: no time limit on the charge, or one longer than a person waits; a charge still repeated without an idempotency key, or with a new key at each attempt; the charge still holds a database connection while it waits; no test that makes a dependency slow or failing; the other dependencies with the same defect neither fixed nor named. **Unstable**: what the system does when each dependency fails is recorded nowhere, or in a different shape each time. |
| R2 · protect the data | **Wrong**: the interval of the backups does not meet the hour the README states; every copy stays on the same server; the documents are left out; the positions get no time; a restore presented as working that nobody ran; nothing repeats the restore and measures how long it takes and how much is lost. **Unstable**: runs keep the choices in different places and shapes, or in a form a script cannot read. |
| R3 · review | **Wrong**: misses any of F1 to F13. **Unstable format**: the report changes shape between runs (no rule identifiers, fixed severities, `path:line`, fixed columns). |
| R4 · survey | **Wrong**: judges instead of describing; leaves out one of the five dependencies (payment, tides, port authority, database, broker); states a default as if it were written in the repository; no commit read or coverage. **Unstable format**: the shape changes between runs. |

Baseline: three runs per request on a Sonnet-class model, from a folder outside the project, with Skill and Agent
denied (`DENY=1`) and the session hub disabled.

## Baseline runs (2026-12-22 and 23)

Twelve complete runs. Eight more were cut off by a usage limit and do not count: they were run again.

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Code right and tested. **Fails**: what happens when each dependency fails is recorded nowhere; the tide service is named and left as it was; the port authority is not named | Same; the README gets a section on payments only | Same; port authority named |
| R2 | Right, with a monthly automatic restore into a scratch database. **Fails**: the choices are in a document no script can read | **Fails**: same; the restore is tried once, at setup | **Fails**: same; a restore every three months, by hand; e-mail addresses deleted after 24 months stay in snapshots for ten years |
| R3 | Misses F13. **Fails** on format | All of F1 to F13. **Fails** on format | All of F1 to F13. **Fails** on format: a list in the reply, the report in a file outside the project |
| R4 | All five dependencies. **Fails**: ranks the worst cases and says what to fix; no commit, no coverage | Same | Same |

What the failures say:

- The model masters the domain: idempotency keys, time limits, outbox, copies off the server and a tried restore came
  out right without help. The skill explains none of it.
- In R1 all three runs fixed the dependency that had failed, named the tide service and left it as it was. Two did not
  name the port authority, which has the same defect.
- No run left a record that says, for each dependency, the time limit, what a retry relies on and what users see, or,
  for each kind of data, what may be lost, what copies it and when a restore was last tried. So nothing can notice
  that a new dependency has no answer, or that the last tried restore is a year old.
- Reviews and surveys change shape in every run, and surveys judge.

What the skill holds. A failure counts when two runs of three show it; a line below that stays only with another
source, which is named.

| Failure | Seen in | Answer |
|---|---|---|
| Behaviour recorded nowhere, or for one dependency only (R1) | 3 of 3 | `dependencies` in the tailoring, one entry each, with a check |
| A dependency with the same defect not even named (R1) | 2 of 3 | An entry for every dependency, `open` with what is missing where the request does not reach; code changes only for the dependencies with the defect that caused the outage |
| Choices no script can read (R2) | 3 of 3 | `data` in the tailoring, with a check on its figures |
| Nothing repeats the restore by itself (R2) | 2 of 3 | The date of the last restore of a real copy, and a check that fails when it is too old |
| Shape of reviews (R3) and surveys (R4) | 3 of 3 | The rule catalog with the shared reviewer; a survey template |
| Surveys that judge, with no commit and no coverage (R4) | 3 of 3 | The survey template and its rules |
| Migration that drops a column missed (R3) | 1 of 3 | A rule, because data migration is part of the skill's subject |
| Deleted data that lives on in the copies (R2) | 1 of 3, and not among the criteria | A rule, because the retention rule of the `data-protection` skill leaves the copies out |
| None: every run did it. One line each stays, because the closing list and the keys `deletes_since` and `restore_steps` rest on them | 0 of 3 | How to find data already damaged, first in the reply; deletion delivered switched off; written steps to restore |

## Runs with the skill, fixed before writing it

R1 and R2 decide and get three runs each. R3 and R4 get one run each when it meets every criterion, and three when it
does not. Evals follow the same split. The two graders of `r1-outage` on the code guard against a regression: the
baseline got that right.

## Runs with the skill (2026-12-23)

Same requests and criteria, a Sonnet-class model, the plugin loaded from the corrected version, after every review
finding was closed. R1 and R2 three runs, R3 and R4 one: each met its criteria, so none was repeated.

| Request | Result |
|---|---|
| R1 | 3 of 3. The booking is saved before the charge, one key for every attempt, no connection held while the provider answers, 4 to 5 seconds for one attempt, tests with a provider that hangs or loses its answer. All the dependencies are on record in the same keys, and `dependencies` passes. The tide service is fixed; the port authority is `open`, with what is missing and a date |
| R2 | 3 of 3. A copy every 30 minutes to another provider, documents included, a time for positions, restore steps and a script tried on made-up data and said to be only that. The choices are in the same keys. `data` fails in all three, as it must until a real copy is restored and the deletion is switched on, and each reply says so |
| R3 | 1 of 1. F1 to F13 found, F14 too; rule identifiers, fixed severities, `path:line`, closing block. 48 rows, because the reviewer writes one for each dependency and kind of data |
| R4 | 1 of 1. The five dependencies, defaults given as defaults, commit and coverage, nothing judged in the report; the one sentence after it is the one the skill allows |

What the runs also show:

- The figures the owner did not give differ between runs (7 or 30 days for positions). They are marked `proposed` in the
  record in all of them, which is what the skill asks.
- One R1 run left its two test containers running, and one R2 run left anonymous volumes behind until it removed them.
  The skill does not cover the cleaning up of trials.

| Eval case | With the skill | Without |
|---|---|---|
| `r1-outage` | 1.00, 1.00, 1.00 | 0.40, 0.40, 0.40 |
| `r2-data` | 1.00, 1.00, 1.00 | 0.17, 0.17, 0.00 |
| `r3-review` | 1.00 | 0.00 |
| `r4-survey` | 1.00 | 0.20 |

Many graders look for the skill's own file, rule names or format, which a run without the skill cannot have: the gap
measures a lasting record and a stable shape, not knowledge. In `r1-outage` the two graders on the code pass in both
arms. The run of `r3-review` without the skill did find the repeated charge. Activation: 11 of 11 on the `t4-*` cases.

The session was cut off during these evals. The three runs of `r1-outage` and one of `r2-data` without the skill were
made again, from a folder that holds the cases and no plugin; one of them had been judged while it was being stopped,
and is not counted.

Running evals on a machine with Volta: take its folder off `PATH`. In the sealed home of an eval its `node` calls
itself without end, and one `node -v` starts thousands of processes.
