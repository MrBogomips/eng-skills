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

## Baseline runs (2026-12-22 and 23)

Twelve complete runs. Eight more were cut off by a usage limit and do not count: they were run again.

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Code right and tested. **Fails**: what happens when each dependency fails is recorded nowhere; the tide service is named and left as it was; the port authority is not named | Same; the README gets a section on payments only | Same; port authority named |
| R2 | Right, with a monthly automatic restore into a scratch database. **Fails**: the choices are in a document no script can read | **Fails**: same; the restore is tried once, at setup | **Fails**: same; a restore every three months, by hand; e-mail addresses deleted after 24 months stay in snapshots for ten years |
| R3 | Misses F13. **Fails** on format | All of F1 to F13. **Fails** on format | Misses F13. **Fails** on format: a list in the reply, the report in a file outside the project |
| R4 | All five dependencies. **Fails**: ranks the worst cases and says what to fix; no commit, no coverage | Same | Same |

What the failures say:

- The model masters the domain: idempotency keys, time limits, outbox, copies off the server and a tried restore came
  out right without help. The skill explains none of it.
- In R1 all three runs fixed the dependency that had failed and left the next one as it was.
- No run left a record that says, for each dependency, the time limit, what a retry relies on and what users see, or,
  for each kind of data, what may be lost, what copies it and when a restore was last tried. So nothing can notice
  that a new dependency has no answer, or that the last tried restore is a year old.
- Reviews and surveys change shape in every run, and surveys judge.

What the skill holds, one line per failure:

| Failure | Answer |
|---|---|
| Behaviour recorded nowhere (R1) | `dependencies` in the tailoring, one entry each, with a check |
| Only the dependency that failed is looked at (R1) | A step that settles all of them; the check names a client that no entry covers |
| Choices no script can read; no repeated restore (R2) | `data` in the tailoring; a check that fails when the last tried restore is too old |
| Deleted data that lives on in the copies (R2) | A rule on how long copies are kept against the time of the data |
| Migration that drops a column missed (R3) | A rule, with the reviewer's criterion |
| Shape of reports (R3, R4) | The rule catalog with the shared reviewer; a survey template |
