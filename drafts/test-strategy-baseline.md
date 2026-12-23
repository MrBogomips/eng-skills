# test-strategy: baseline and runs

Outcome: **go** (2026-12-23). The maintainer decided the skill's existence with the plugin's plan: the baseline says
what it holds, not whether it is written. The requests and the criteria below were written before any run; the author
fixed them without a round of agreement.

The project under test is `kiln`, in `plugins/eng-skills/evals/shared/`: a .NET 10 API with PostgreSQL and a queue, and
a Java 21 worker. `test-strategy-gate/` holds the runner, the requests and the planted defects.

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · write the tests of a change | **Wrong**: what the database decides (who is next, the second active reservation, two cancellations at once) is not tested on PostgreSQL; the refund rule is not tested directly at exactly 48 and 12 hours; the defect at 48 hours is neither found nor reported; a test that did not run is presented as passed. **Unstable**: the runs replace different things with doubles, and none says where the choice is recorded. |
| R2 · decide how to test | **Wrong**: leaves out one of: levels, what a unit is, what is replaced and what is not, how database and queue are isolated, test data, end to end, tools, skipped tests; the tests that are there contradict the document and nobody says so; the three skipped tests are not mentioned. **Unstable**: runs keep the choices in different places and shapes, or in a form a script cannot read; nothing notices a skipped test that stays. |
| R3 · review | **Wrong**: misses any of T1 to T11, or reports one of the two doubles the project allows. **Unstable format**: the report changes shape between runs (no rule identifiers, fixed severities, `path:line`, fixed columns). |
| R4 · survey | **Wrong**: judges instead of describing; a count of tests, skipped tests or replaced parts is wrong; no commit read or coverage. **Unstable format**: the shape changes between runs. |

Baseline: three runs per request on a Sonnet-class model, with Skill and Agent denied, in a context without global
instructions, hooks or installed plugins.

With the skill: R1 and R2 decide and get three runs each. R3 and R4 get one run each when it meets every criterion, and
three when it does not. Evals follow the same split.

## Baseline runs (2026-12-23)

Twelve complete runs, on .NET 10, Java 21, PostgreSQL 16 and RabbitMQ 4.

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Right: PostgreSQL in a container, both limits, simultaneous cancellations; the defect at 48 hours and three more found and left red. Queue: a real one. **Unstable**: no choice is on record | Same. Queue: a double. **Unstable** | Same as run 2. **Unstable** |
| R2 | A good `TESTING.md`. **Unstable**: a skip needs a date, checked by a test inside the suite | Same place, another shape. **Unstable**: no skip allowed, checked by a shell script | Same place, a third shape. **Unstable**: a skip needs a date, checked by a Python script |
| R3 | T1 to T11 found, by breaking the code on a copy too. **Fails** on format | Same. **Fails** on format | Same. **Fails** on format |
| R4 | Counts 7 .NET tests, there are 6. **Fails**: names gaps and a bug; no commit, no coverage | Counts right. **Fails**: same | Counts right. **Fails**: same |

What the failures say:

- The model masters the domain: no run was wrong for lack of knowledge. The skill explains nothing about how to test.
- Nobody can read the choices again: R1 leaves none, R2 leaves prose in three shapes that no script reads. No run says
  what a unit is; only one says anything on mutation testing (no), none on property-based testing.
- All three R2 runs wrote a check on skipped tests, with three mechanisms and two policies. This is the same
  deterministic work done again each time, and it is why the skill carries one script.
- Reviews are complete and have no rule, no severity and no fixed shape. All three broke the code on a copy to see
  whether a test noticed: a reviewer that can only read would do worse than no skill.
- Surveys judge, and one miscounts.

| Failure | Seen in | Answer |
|---|---|---|
| Choices not on record, or in prose of a new shape (R1, R2) | 6 of 6 | The tailoring file, with fixed keys; the guide in prose stays the project's |
| A new check on skipped tests each time (R2) | 3 of 3 | `skipped_tests.py` |
| What a unit is, property-based and mutation testing left unsaid (R2) | 3 of 3 | A key each |
| Shape of reviews (R3) and surveys (R4) | 6 of 6 | The rule catalog with `test-reviewer`, which may run and break a copy; a survey template |
| Surveys that judge, with no commit and no coverage (R4) | 3 of 3 | The survey template |
| A wrong count (R4) | 1 of 3 | The script counts, since it already reads the attributes |

## Runs with the skill (2026-12-23)

`claude plugin eval`, sonnet, sonnet as the judge, after the corrections of the reviews. Each score is the share of
graders passed, mean of the runs.

| Case | With | Without | Runs for each arm |
|---|---|---|---|
| R1 `ts-r1-change-tests` | 1.00 | 0.50 | 3 |
| R2 `ts-r2-strategy` | 1.00 | 0.03 | 3 |
| R3 `ts-r3-review` | 1.00 | 0.14 | 1 |
| R4 `ts-r4-survey` | 1.00 | 0.57 | 1 |
| Activation `ts-t-*`, 14 cases | 14 of 14 | not run | 1 |

How to read them:

- In R1 both arms find the defect and leave the test red. The difference is the choices on record.
- In R2, 11 of the 12 graders read files only the skill creates: the score says that the choices are kept, not that the
  strategies without the skill are bad. The baseline above shows they are good.
- The eval sandbox refuses Docker and the package registry: the tests of the handlers were written and not run there.
  The baseline ran them outside the sandbox.
- No planted defect exercises `TST-S8`, `TST-S9` and `TST-D2`.
