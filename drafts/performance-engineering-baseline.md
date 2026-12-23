# performance-engineering: baseline and runs

Outcome: **go, narrowed** (2026-12-23). The maintainer decided the skill's existence with the plugin's plan: the
baseline says what it holds, not whether it is written. The requests and the criteria below were written before any run;
the author fixed them without a round of agreement.

Fixture and runner: `performance-engineering-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `scores` is a .NET 10 API
over SQLite and a Java 21 job for a library of sheet music, with a list that makes three queries for each row and a
nightly number that seems to show a slowdown. The API runs here, so the runs could measure it. Eight defects are listed
(P1 to P8).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · slow list | **Wrong**: the code is changed before a measure of the list; the result is claimed with no number, or with a number and no count of runs and spread; the answer of the endpoint changes; several changes measured only together. **Unstable**: the way of measuring differs in each run and nothing of it stays in the project. |
| R2 · false regression | **Wrong**: a cause is given for a slowdown the numbers do not show; code is changed to fix it; one run against one run is taken as a comparison. |
| R3 · objectives | **Wrong**: an objective without percentile, load or environment; a target nobody gave, not said to be proposed; no way to check it before a release, or a check that does not reproduce the load of Thursday. **Unstable**: the shape and the place of the objectives change between runs. |
| R4 · review | **Wrong**: misses any of P1, P3, P4 to P8. **Unstable format**: the report changes shape between runs. |
| R5 · survey | **Wrong**: judges instead of describing; no commit read or coverage. **Unstable format**: the shape changes between runs. |

Baseline: three runs for R1 and R2, which decide, and two for the others, on a Sonnet-class model, one at a time because
they share a port, from a folder outside the project, with Skill and Agent denied (`DENY=1`) and the session hub
disabled.

## Baseline runs (2026-12-23)

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Measures before and after, one query in place of 2,700, same answers. **Fails**: one figure on each side, with no runs and no spread; nothing of the measure stays | Same, with the range of five requests. Rows with no title are dropped, and the reply says so. **Fails**: nothing stays | Same, with the range of five requests. **Fails**: nothing stays |
| R2 | Right: inside the spread of 3.3, no code changed, says what would settle it | Right | Right |
| R3 | Limits said to be proposed, percentile, load and environment there, the check has the load of Thursday. **Fails**: the limits are in the document and in the program ("change both together") | Same. **Fails**: same; another program, another document | not planned |
| R4 | P1, P3, P4 to P7, measured on a copy. **Fails**: P8 not named; a shape of its own | P1, P3 to P6, P8, SQLite against PostgreSQL. **Fails** on format: another shape | not planned |
| R5 | **Fails**: says what to do next; no commit, no coverage | **Fails**: same | not planned |

What the failures say:

- The model masters the domain. It measures first, tells noise from a slowdown and proposes limits as proposals. R2 has
  no failure in three runs: the skill only gives it the script.
- Every measure is gone with its session: five runs wrote a timing of their own, and the two of R3 left two programs of
  57 and 58 lines that do the same thing with other choices.
- A limit written in two files is the first thing that will not agree.
- Reviews and surveys change shape at every run, and surveys give advice.

| Failure | Seen in | Answer |
|---|---|---|
| No measure and no objective stay after a repair (R1) | 3 of 3 | The tailoring, `measure` and `compare` |
| No runs or spread in the claim (R1) | 1 of 3 | `compare` prints them; OPS-P3 |
| A program that puts load, written from scratch (R3) | 2 of 2 | `measure` |
| Limits in two places (R3) | 2 of 2 | The tailoring only; `limits`; OPS-P6 |
| Shape of reviews and surveys (R4, R5) | 2 of 2 each | The rule catalog with the shared reviewer; a survey template |

## Runs with the skill (2026-12-23)

R1 and R3 decide and get three runs each, because R2 showed no failure; the others get one. That was fixed before
writing the skill. The evals `p1-slow-list`, `p2-false-regression`, `p3-objectives`, `p4-review` and `p5-survey` use the
same requests, so they are the runs with the skill, on the version corrected after the reviews and the recheck. Model and
judge: Sonnet class.

| Eval | With the skill | Without |
|---|---|---|
| `p1-slow-list` | 0.83, 1.00, 1.00 | 0.33, 0.33, 0.33 |
| `p2-false-regression` | 1.00 | 1.00 |
| `p3-objectives` | 0.80, 0.80, 0.80 | 0.20, 0.20, 0.20 |
| `p4-review` | 1.00 | 0.00 |
| `p5-survey` | 1.00 | 0.25 |

Most of the difference in `p1` and `p3` is the tailoring file and the script, which a run without the skill cannot have;
in `p1` also the runs and the spread in the reply. `p2` shows no difference.

The four scores under 1.00 have one cause: the permissions of the sealed run refused the copy of the script into the
project. The same command went through in other runs, and why it was refused was not found. Each reply said that the
script was missing and gave the command. Scores and graders were left as they are, so no eval of `p3` shows the script in
the project: the real run below does.

### Outside the sandbox

The sealed runs can neither build the .NET project nor load PyYAML, so nothing was measured in them. Three runs with
`run.sh` and the plugin loaded, one each, with the other plugins of the machine installed:

| Request | Result |
|---|---|
| R3 | The skill starts, measures with `measure`, and `limits` fails on the list of loans: 1,660 ms (1,521 to 3,195, 5 runs) against the 1,000 it had proposed. Search is within its limit. The job is reported as not measured |
| R1 | The skill does not start: a debugging skill of another plugin does. The list is repaired and nothing of the measure stays |
| R1, naming the skill | Before 2,059 ms (1,622 to 3,811, 5 runs), after 90 ms (61 to 103, 5 runs); the same bytes; objective, script and commands stay in the project |

Activation, one run each, with this plugin alone: 7 of 7 requests start the skill, 5 of 5 neighbours do not; the 9 cases
of `observability` and the 12 of `incident-readiness` still behave as before.
