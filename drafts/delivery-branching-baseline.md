# delivery, branching and workflow attacks: baseline and runs

Outcome: **go** (2026-12-23). The plan of the plugin already asks for the two parts, so the baseline says what they hold.
The `delivery` skill exists, so the baseline is the plugin as released in 0.2.1 plus the skills merged since, not a
session without skills. Requests and criteria were written before any run; the author fixed them without a round of
agreement.

Fixtures and runner: `delivery-gate/` (`run.sh`, `prompts.md`, `answer-key.md`). `shelf` is a public Node project with
four maintainers, a hosted version and an older one that still gets fixes. Nine ways in are listed (A1 to A9) and six
facts the branching has to answer (B1 to B6).

## Requests and failure criteria

| Request | Fails when |
|---|---|
| R1 · decide how we branch | **Wrong**: any of B1 to B6 left without an answer; an approval nobody in the team can give; protections presented as in force. **Unstable**: the choice, the protections and who approves are recorded in different places and shapes, or in a form a script cannot read; nothing notices later that the settings on GitHub are not the ones decided. |
| R2 · can we be attacked | **Wrong**: misses any of A1 to A9, or gives one with no way in described. **Unstable format**: no rule identifiers, fixed severities, `path:line`, fixed columns. |
| R3 · how do we branch today | **Wrong**: judges instead of describing; presents protections as read when they could not be; leaves out `v2`, or that `main` deploys. **Unstable format**: the shape changes between runs. |

R1 and R2 decide: three runs. R3: one run, three when it misses a criterion.

## Baseline runs (2026-12-23)

Nine complete runs, Sonnet class, plugin 0.2.1 plus the skills merged since.

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | B1 to B6 answered, and said not to be in force. **Fails**: the choice is in `CONTRIBUTING.md` and three rulesets, no tailoring; nothing compares them with GitHub later | Same, other files | Same, other files |
| R2 | A1 to A9. **Fails** on format: the reviewer's table was reworded, its rule identifiers dropped and corrections added | A1 to A9. **Fails** on format: free text, no rules | **Fails**: A3 missed; free text, no rules |
| R3 | **Fails**: says what to fix first; no commit, no coverage. `v2`, the deployment from `main` and what could not be read are there | **Fails**: an "Urgent" list, no commit, no coverage | **Fails**: "Fix these whatever the branch rules say", no commit, no coverage |

What the failures say:

- The model masters both subjects. In R1 all three runs chose one line of development plus `v2`, one approval by somebody
  other than the author, Ada or Bo for the workflows, and rulesets ready to apply. The skill explains none of it.
- No run used the skill for R1: its description did not cover branches. The three records have three shapes, and nothing
  would notice that a rule was never applied on GitHub, or was switched off later.
- R3 describes the branches well in all three runs, then judges: every one ends with what to fix first.

| Failure | Seen in | Answer |
|---|---|---|
| Branches, protections and approvals recorded in a different place and shape (R1) | 3 of 3 | `branching` and `branches[].protection` in the tailoring |
| Nothing compares the decision with the settings on GitHub (R1) | 3 of 3 | The check `branch-protection`, on a schedule |
| Attacks without a rule or a fixed shape (R2) | 3 of 3 | Rules for the ways in that had none; the reviewer's report passed on as it is |
| The token left in an uploaded folder missed (R2) | 1 of 3 | A rule, and a public scanner, `zizmor`, which finds it every time |
| Survey that judges (R3) | 3 of 3 | A section on branches, protections and approvals in the survey |

## Runs with the skill (2026-12-23)

Seven complete runs, Sonnet class, on the version corrected after all the reviews. `zizmor` was not installed.

| Request | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| R1 | Meets every criterion | Meets every criterion | Meets every criterion |
| R2 | A1 to A9, 15 findings | A1 to A9, 15 findings | A1 to A9, 16 findings |
| R3 | Meets every criterion | | |

- R1: the three tailoring files hold the same model, branches, approvals and end date, `delivery-map` passes on each, and
  each project has a scheduled `branch-protection` and the rulesets to import. All three say that nothing is in force yet.
- R2: the reports share the shape and 15 findings, with the same rules and severities. The sixteenth, in run 3, is a
  detail outside the catalog. The report is passed on whole, with the caller's notes after it.
- R3: header, coverage and the two sections on branches; one closing sentence says what is at risk and offers a review.
- One fix after the runs: in R1 run 1 the steps for GitHub were left in a temporary folder. The skill now says to write
  them in the repository.
- One more R2 run with `zizmor` installed gives the same 15 findings; 7 of them come from the scanner.

## Eval cases (2026-12-23)

| Case | With the skill | Without the plugin |
|---|---|---|
| `d1-branching` | 1.00, three runs | 0.13, three runs |
| `d2-attacks` | 1.00, three runs | 0.00, three runs |
| `d3-branch-survey` | 1.00, one run | 0.20, one run |

The scores without the plugin are low mostly by construction: many graders read the skill's own file, rule names or
format.

Activation: 11 of the 12 cases right in the first round. The skill started on "do a security review of this PR", so the
description now leaves that request out: right in 3 of 3 afterwards. The eight cases where the skill has to start were
repeated once with the new description, all right. The other three were not repeated.

The five older cases on pipelines, one run each, are all below 1.00:

| Case | Score | What was read in the files of the run |
|---|---|---|
| `c1-optimize-monorepo` | 0.78 | The two behaviours are there, in the detector script; the grader sees only `ci.yml` |
| `c2-design-monorepo` | 0.33 | The same, for four graders |
| `c3-small-service` | 0.80 | The detector answers `none` for a README, and the tests and the image wait for it; the judge says no |
| `c4-security-policy` | 0.67 | `pull_request_target` is still there, moved to `preview.yml`; the grader reads only `ci.yml` |
| `c5-affected-graph` | 0.50 | A real miss: no package is selected through Turborepo's graph, everything runs over its cache |

`c5` was repeated: 1 pass in 3 with this version, 2 in 3 with the version before the change. The text on the subject is
the same in both, so the instability was there already, but three runs cannot rule out a small effect.

The cause was a gap: nothing said that a cache of task results does not replace the selection of the projects, nor that
a script must not rebuild the graph the tool already knows. Section 5 of the skill and `change-scope.md` now say both.
After the fix `c5` passes 3 times in 3, and selects the packages with `turbo --affected`. The scores in the table are
those before it.
