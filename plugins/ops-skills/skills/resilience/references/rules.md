# Resilience rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted
decision whose `realizes` lists a rule adopts, specializes or waives it: a review then reports the case under
*Waived by the project*. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not a
waiver.

Severity: **high** stops the service, repeats or loses an effect, or loses data; **medium** leaves a failure without
an answer, a page down that could stay up, or data without an end; **low** adds a part nobody needs.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-4`: repetitive work done by a script; `—`:
none). *Variants* names the tailoring key of `.ops-skills/resilience.md` (`—`: none). *Verified by* says how:
`check <id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-R1 | medium | Everything a service waits for has an answer on record: what users get without it, and a test that makes it slow or failing. | Services outside the process, databases and brokers included. | `dependencies`, `mechanism` | check `dependencies`; review: an entry that says something else than the code, a test that never makes the dependency fail. | EFF-4 |
| OPS-R2 | high | Every wait has a time limit somebody chose, shorter than the patience of whoever waits, repeats included. | Calls to other services, connections, queries, messages published. Not to a consumer the broker calls. | `dependencies.time_limit` | check `dependencies`; review: a limit left to a library's default, a total over all the attempts that nobody would wait for, a limit that does not cover the connection. | EFF-4 |
| OPS-R3 | high | What is repeated can be repeated without harm: a key or a state makes the effect happen once, attempts are limited and spaced, and what still fails is set aside where someone sees it. | Retries in code, messages a broker delivers again, users who press the button twice. | `dependencies.retry` | check `dependencies`; review: a key that changes at each attempt, a repeat on an error that will not go away, redelivery with no wait or no limit. | EFF-4 |
| OPS-R4 | high | Nothing scarce is held while waiting for something outside: no open transaction, row lock or pooled connection, and no more callers waiting than the service can bear. | Code that calls out. | — | review: a call to another service between the start and the commit of a transaction; waits long and many enough to take every thread or connection. | — |
| OPS-R5 | medium | What does not depend on the failed part goes on: optional information is left out or shown from a copy, and says so. | Pages and operations that join more than one source. | `dependencies.when_down` | review: a page or an operation that fails with a source it could do without. | — |
| OPS-R6 | high | An effect outside and the record of it cannot part for good: the intent is saved before, the outcome after, and something settles what was left halfway. | Payments, messages and calls that go with a change in the database. | — | review: a message sent before the commit or lost after it; an effect that leaves no trace when the next step fails. | — |
| OPS-R7 | high | Data that cannot be made again has copies often enough for the loss the owner accepts, away from the machine and the account that hold the original. A copy never overwrites the last good one. | Databases, files, queues and the state kept by scripts. Not to data whose entry says why it needs no copy. | `data.lose_at_most_minutes`, `data.copy`, `data.copy.none` | check `data`; review: data the entries leave out, a copy the original's credentials can delete, the only copy replaced each time. | EFF-4 |
| OPS-R8 | high | A copy that fails, or does not start, reaches a person. A ticket or a message is enough: it need not wake anyone. | Every copy of OPS-R7. | `data.copy.alert` | check `data`; review: an error hidden by the script, an alert that only the failing machine can send. | EFF-4 |
| OPS-R9 | high | A real copy was restored recently, within the time and the loss the owner accepts, by following the written steps. | Every copy of OPS-R7. | `restore_every_days`, `restore_steps`, `restores`, `data.back_within_minutes` | check `data`; review: evidence that does not show it, steps that need the lost machine, keys kept only there. | EFF-4 |
| OPS-R10 | medium | Every kind of data has a time after which something running deletes it, or a stated reason to keep it forever. Copies do not keep it longer without a stated reason. | Data stored by the system, copies, exports and files included. | `data.keep_days`, `data.why`, `data.enforced_by`, `data.deletes_since`, `data.due_from`, `data.copy.kept_days`, `data.copy.outlives` | check `data`; review: code that does not delete what the entry says, a table that only grows, a store with a deadline of its own. | EFF-4 |
| OPS-R11 | high | A change to stored data can be stopped halfway and taken back: what the running version uses is removed only after no version uses it, and a failed step stops the release. | Migrations and scripts that change or delete data. | — | review: a migration that drops or renames what the version in production reads, a failed migration recorded as applied, no copy taken before one that cannot be undone. | — |
| OPS-R12 | low | A circuit breaker, a queue in between or a second copy of a service answers a failure the project had or can name. | Projects that have one, or propose one. | `mechanism` | review: a part that no entry of the tailoring needs. | — |

Idempotency of an API the project offers, the outbox and the pipeline of handlers have their own design rules, in the
skills for APIs, domain models and application code when they are installed: here only what happens at a failure
counts. How long logs are kept belongs to `observability`.
