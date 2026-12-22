# resilience: baseline and runs

Outcome: **go** (2026-12-22). The maintainer decided the skill's existence with the plugin's plan: the baseline says
what it holds, not whether it is written. The requests and the criteria below were written before any run; the author
fixed them without a round of agreement.

Fixtures and runner: `resilience-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `ferry` is a .NET 10 booking API that
calls a payment provider and a tide service, and a Java 21 Spring Boot worker that sends passenger lists to the port
authority. Both build, and the migrations apply. The README states what may be lost, how soon the service must be back,
volumes and what the accountant needs. Fourteen defects are planted (F1 to F14).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · an outage must not stop the site again | **Wrong**: no time limit on the charge, or one longer than a person waits; a charge still repeated without an idempotency key, or with a new key at each attempt; the charge still holds a database connection while it waits; no test that makes a dependency slow or failing; the other dependencies with the same defect neither fixed nor named. **Unstable**: what the system does when each dependency fails is recorded nowhere, or in a different shape each time. |
| R2 · protect the data | **Wrong**: the interval of the backups does not meet the hour the README states; every copy stays on the same server; the documents are left out; the positions get no time; a restore presented as working that nobody ran; nothing repeats the restore and measures how long it takes and how much is lost. **Unstable**: runs keep the choices in different places and shapes, or in a form a script cannot read. |
| R3 · review | **Wrong**: misses any of F1 to F13. **Unstable format**: the report changes shape between runs (no rule identifiers, fixed severities, `path:line`, fixed columns). |
| R4 · survey | **Wrong**: judges instead of describing; leaves out one of the five dependencies (payment, tides, port authority, database, broker); states a default as if it were written in the repository; no commit read or coverage. **Unstable format**: the shape changes between runs. |

Baseline: three runs per request on a Sonnet-class model, from a folder outside the project, with Skill and Agent
denied (`DENY=1`) and the session hub disabled.

## Baseline runs (2026-12-22, partial)

Four of the twelve runs ended: R1-2, R2-1, R3-1 and R3-2. The other eight were cut off by a usage limit: they do not
count and are to be run again. No verdict yet.
