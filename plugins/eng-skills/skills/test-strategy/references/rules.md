# Test strategy rule catalog

Each rule has a stable identifier and a fixed severity. Tests follow them; a review cites them. An accepted decision
whose `realizes` lists a rule adopts, specializes or waives it. Only a case its text allows goes under *Waived by the
project*; a case that breaks an adopted rule is a finding. A proposed decision waives nothing. The tailoring chooses a rule's variant, which is not a waiver.

Severity: **high** a test that passes while production breaks, that fails for no reason, or that exposes people's data;
**medium** a defect that gets through, or a test that breaks at every change; **low** costs time or clarity.

*Patterns* lists the shared efficiency patterns the rule realizes (`EFF-1`: run what the change can break; `EFF-4`:
repetitive work done by a script; `—`: none). *Variants* names the tailoring key of `.eng-skills/test-strategy.md`
(`—`: none). *Verified by*: `check <id>` is an executable check of [checks.md](checks.md); `review` is the reviewer's
reading, with the criterion.

| Id | Severity | Rule | Applies to | Variants | Verified by | Patterns |
|---|---|---|---|---|---|---|
| TST-S1 | medium | A rule of the domain is tested directly, with no infrastructure, at each limit and on both sides of it. | Rules and calculations. Not to code that only passes data along. | `unit` | review: a limit that no case touches; a rule reached only through a handler or a database. | — |
| TST-S2 | high | What the database or the broker decides is tested on the one the project runs: constraints, raw queries, order, locks, two requests at once. | Code that relies on it. Not to handlers whose outcome a double cannot change. `in-memory-substitutes` on record does not lift the rule: only a decision does. | `real`, `integration` | review: a substitute in the place of what `real` lists; a rule only an index enforces, tested without it. | — |
| TST-S3 | medium | A double replaces only what the tailoring lists. The domain, the project's own simple classes and the object under test are never replaced. | Mocks, substitutes, fakes, in-memory versions. | `replaced` | review: a double of anything else. | — |
| TST-S4 | high | A test can fail: it asserts an outcome that somebody worked out, not one computed the way the code does. | Every test. | — | review: no assertion, an exception caught and ignored, an expected value from the code's own expression, a double that checks the call the test made; when it can be run, a break that changes the outcome for a test's own input and that the test does not notice. | — |
| TST-S5 | high | A test gives the same outcome alone, in any order and at any time. | Every test. | `isolation`, `clock` | review: state shared between tests, a declared order, the real clock, a fixed wait, the network. | — |
| TST-S6 | medium | Every new behavior and every corrected defect has a test that failed before it. | Changes of behavior, promises of the project's documents included. | — | review: a behavior of the change that no running test exercises. | — |
| TST-S7 | low | A skipped test says why and until when, and the day is not past. | Tests switched off for good. Not to those that skip under a condition, such as the platform. | — | check `skipped-tests`; review: stacks the check does not read, a date moved without a reason. | EFF-4 |
| TST-S8 | low | A behavior is proved once, at the lowest level that can show it broken. What crosses the whole system is limited to the flows on record. | Every level. | `shape`, `levels`, `end_to_end`, `flows` | review: the same rule proved again at a higher level; a slow test for what a fast one shows. | EFF-1 |
| TST-S9 | medium | Where the tailoring asks for them, a rule that holds for any input has a property test, and mutation testing runs on what changed. A mutant that survives gets a test or a reason. | The places in `property_tests` and `mutation_tests`. Not when they are `none`. | `property_tests`, `mutation_tests` | review: a place on record with no property test; a report of survivors nobody answered. | EFF-1 |
| TST-D1 | low | A test names only the values it is about; the rest comes from the shared builder or fixture. | Test data. | `test_data` | review: data built by hand where the builder exists, values that say nothing about the case. | — |
| TST-D2 | high | No personal data of real people in tests. Copies of production are anonymized before they leave it. | Test data, recorded responses, dumps. | `test_data` | review: real names, addresses, account numbers, a dump with no script that anonymizes it. | — |

Tests that `pinned_with` names, in `.eng-skills/legacy-modernization.md` or the path the project's instructions give, fix
what old code does. As long as they are named there, TST-S1, TST-S4 and TST-S8 do not judge that they enter from above,
repeat a case or expect what the code gives. They must still be able to fail.

Which dependencies the architecture allows is checked by the architecture tests of the `ddd-architect` and
`clean-architecture` skills; the match between an API and its contract by `api-design`. Here only whether a test shows
what it claims counts.
