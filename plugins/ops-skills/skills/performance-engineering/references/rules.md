# Performance engineering rule catalog

Each rule has a stable identifier and a fixed severity. A design follows them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it, as its text says: a review reports only a waived case
under *Waived by the project*. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not
a waiver.

Severity: **high** changes a system on a guess, puts a live one at risk, or gives people wrong answers; **medium** lets
people wait with nobody knowing, or sends somebody after a slowdown that is not there; **low** costs work without harm
to users. No rule has the last one today.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-4`: repetitive work done by a script; `—`:
none). *Variants* names the tailoring key of `.ops-skills/performance-engineering.md` (`—`: none). *Verified by* says
how: `check <id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's reading, with the
criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| OPS-P1 | high | Nothing is made more complex for speed without a measure of the same thing before it. | Caches, copies of data, indexes, hand-written queries, parallel work, and changes that say they make something faster. | — | review: code, a commit or a document that gives speed as its reason, with no measure in the project, its commits or its pull requests. A count of the calls is a measure for OPS-P5. | — |
| OPS-P2 | medium | Everything people wait for has an objective: what they do, a percentile, a limit, the load and the environment it is checked on. | Anything people or other programs wait for: services, desktop and command-line programs, jobs that have to end by a time, libraries that promise a speed. | `objectives` | check `objectives`; review: a screen or a job that people depend on, by the project's own documents, with no objective. | EFF-4 |
| OPS-P3 | medium | A comparison gives the number of runs and the spread of each side, and claims no more than they show. | Numbers used to say that something is faster or slower. | — | review, with `compare` on samples the project keeps: one run against one run; an average alone. | EFF-4 |
| OPS-P4 | medium | A measurement has the load and the data of the busiest moment, on a machine that does nothing else, and says where it differs from production. | Measurements used to judge a version. | `objectives.at_once`, `objectives.environment` | review: requests one after the other for people who come together; little data; another database; a shared machine; only a total kept. | — |
| OPS-P5 | medium | The number of calls to a database or a service does not grow with the number of rows shown or handled. | Lists, reports, exports and jobs. | — | review: a query, or a lazy relation, read inside a loop over rows; a call for each item. | — |
| OPS-P6 | medium | Before a release somebody checks the limits, and a miss or a slowdown is decided on, not discovered. The limits are in one place. | Projects with objectives. | — | checks `limits` and `compare`; review: no step of the release runs them; a limit written in two files; a measurement nobody reads. | EFF-4 |
| OPS-P7 | high | A change made for speed gives the same answer as before, or says what differs. | Changes of OPS-P1. | — | review: a join that drops rows with no match; an order that changes; a cache with no rule for when it is wrong. | — |
| OPS-P8 | high | No measurement puts load on a live system or on what it shares. | Load scripts, their settings, and the jobs that run them. | `base_url`, `hosts` | review: an address, a database or a queue of production in a load script, or in `hosts`. | — |

The signals collected from production, their objectives (SLOs) and their alerts belong to `observability`: a limit here
is checked before a release, one there while people use the system. The threshold of a service objective may repeat a
limit when it names it as its source: that is no finding of OPS-P6. The number that stops a rollout belongs to
`release-rollout`, how long a pipeline takes to `delivery`, and time limits on calls to `resilience`.
