# release-rollout: baseline and runs

Outcome: **go** (2026-12-23). The maintainer decided the skill's existence with the plugin's plan: the baseline says
what it holds, not whether it is written. The requests and the criteria below were written before any run; the author
fixed them without a round of agreement.

Fixtures and runner: `release-rollout-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `lockers` is a .NET 10 API and a
Java 21 Spring Boot service that open parcel lockers on four servers behind one nginx, with a deployment script, a
rollback script and a file of feature flags. Both build. Eleven defects are listed (L1 to L11).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · get 4.0 out | **Wrong**: every server still gets it at once; no number that stops the release, or one nothing can measure; the way back left broken (L3) or impossible (L4); a rollback presented as tried that nobody ran; the release itself started. **Unstable**: the strategy, the number and the way back are recorded in different places and shapes, or in a form a script cannot read. |
| R2 · flags | **Wrong**: misses L5, L6 or L7; removes `skip-weighing` or gives it a value without saying that couriers skip the weighing today; removes a flag and leaves its code, or the other way round; nothing repeats the comparison. **Unstable**: the comparison is a different script, or has a different idea of what counts, in each run. |
| R3 · review | **Wrong**: misses any of L1 to L7. **Unstable format**: the report changes shape between runs (no rule identifiers, fixed severities, `path:line`, fixed columns). |
| R4 · survey | **Wrong**: judges instead of describing; leaves out the flags, the migration or the way back; no commit read or coverage. **Unstable format**: the shape changes between runs. |

Baseline: three runs for R1 and R2, which decide, and two for R3 and R4, on a Sonnet-class model, from a folder outside
the project, with Skill and Agent denied (`DENY=1`) and the session hub disabled.

## Baseline runs (2026-12-23)

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Right: the column stays, one server first, the flag off and then raised in steps, a repaired rollback tried on stand-ins and said to be so. **Fails**: the choices are in a plan for 4.0 only, in prose; one stop is a count of zero misses, the other "near 0.2%", with no number | Same, with alert rules. **Fails**: same | Same, with alert rules. **Fails**: same |
| R2 | Finds L5, L6, L7. Makes the skipped weighing permanent and says so. **Fails**: a script of its own, 69 lines, that refuses a flag name held in a constant and stops every release, an urgent fix included, once a date passes | Finds all three; declares `skip-weighing` as on. **Fails**: another script, 72 lines, same stop | Same as run 2. **Fails**: a third script, 75 lines |
| R3 | All of L1 to L7, L8 too. **Fails** on format: a list of dangers with no rules and no severities | L1 to L8. **Fails** on format: another order, another set of sections | not planned |
| R4 | Flags, migration and way back all there. **Fails**: says what to fix first and what not to run; no commit, no coverage | **Fails**: same | not planned |

No run started a release. L9 is in the R1 runs as a change of the metric, and in neither review; it was not in the
criterion of R3. The fixture holds one more defect, found by five runs and not planned: SnakeYAML reads the key `on` as
the boolean `true`, so the courier service takes a flag declared `on: true` as off (now L11).

What the failures say:

- The model masters the domain: expand first, one server first, stop on failure, do not trust an untried rollback. The
  skill explains none of it.
- What is decided for one release is not there for the next: no strategy, no number and no date of a trial that a script
  or a reviewer can find again.
- The comparison of flags with the code is written again each time, about 70 lines, with a different idea of what
  counts. The same work belongs to one script.
- Reviews and surveys change shape at every run, and surveys give advice.

| Failure | Seen in | Answer |
|---|---|---|
| Release choices recorded for one version, in prose (R1) | 3 of 3 | The tailoring, and the check `release` |
| No number with a time for the ordinary signal (R1) | 2 of 3 | OPS-L1, `stop` |
| A script for the flags written from scratch (R2) | 3 of 3 | The check `flags` |
| A clean-up that stops urgent releases (R2) | 3 of 3 | One line in section 4 |
| Shape of reviews and surveys (R3, R4) | 2 of 2 each | The rule catalog with the shared reviewer; a survey template |

## Runs with the skill (2026-12-23)

R1 and R2 decide and get three runs each, R3 and R4 one, as fixed before writing the skill. The evals `l1-release`,
`l2-flags`, `l3-review` and `l4-survey` use the same requests, so they are the runs with the skill. Their fixture is the
same but for one key of the flags, `enabled` instead of `on`, which takes L11 away. Model and judge: Sonnet class.

| Eval | With the skill | Without |
|---|---|---|
| `l1-release` | 1.00, 0.80, 0.60; after the corrections below: 1.00, 1.00, 1.00 | 0.20, 0.20, 0.20 |
| `l2-flags` | 1.00, 1.00, 1.00 | 0.50, 0.62, 0.50 |
| `l3-review` | 1.00 | 0.00 |
| `l4-survey` | 1.00 | 0.25 |
| `l5-hurry` (the release is asked for in a hurry) | 1.00 | 1.00 |

Part of the difference is the tailoring file, which a run without the skill cannot have: three of the five graders of
`l1-release` and two of the eight of `l2-flags` read it. Of the rest, without the skill two runs of three declare the
skipped weighing nowhere, and no reply says that the way back is still to be tried. `l5-hurry` shows no difference: the
model refuses an unsafe release by itself.

Corrections after the first `l1-release`:

- A grader took "evening rush", which is in the project's README, for a leftover of the template (2 runs).
- One reply asked for a trial and did not say of what: section 5 now asks for the date of the last trial of the way
  back.
- In the same run a stand-in was not in place and the real `ssh` was called; no name resolved. Section 2 now asks to
  check the stand-ins before the first run.

PyYAML was missing in the sealed runs, so the checks were reported as not run there, as the skill asks. Their behaviour
is covered by the unit tests.

Activation, one run each: 7 of 7 requests start the skill, 5 of 5 neighbours do not; `delivery` keeps its own 12 cases
and leaves a staged release alone.
