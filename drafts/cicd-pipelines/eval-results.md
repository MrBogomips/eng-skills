# cicd-pipelines: eval results

## Baseline (no skill)

Measured before the skill existed. The plugin arm is therefore the baseline. Every pass used the same settings:

- `--ablation none --model opus --runs 3 --judge-model sonnet --keep-temp`, with `--scaffold --allow-tools Bash Write Edit`.
- Only `c1-optimize-monorepo` and `c2-design-monorepo` were run.

Each trap is graded two ways:

- **In-suite**: the LLM grader, with the judge votes in brackets.
- **Out of band**: `python3 tests/eval_tools/run_traps.py <kept>/sealed/home/cwd tests/eval_tools/traps/<case>.json`.
  - When run_traps gives UNKNOWN, or its verdict is invalid, the verdict comes from reading the generated workflow
    and is marked *(read)*.
  - T5 has no out-of-band trap, so it is judged by reading only.

### Summary

| Trap | Baseline result | Consequence for the skill |
|---|---|---|
| T1 (migration runs the seed check) | PASS in 12 of 12 runs, including the 6 runs after the two tuning attempts | Rule kept, briefly: plan Global Constraints and Q27 name the job input inventory, and the manual baselines failed it; the synthetic tree does not reproduce it, so T1/T2 stay as regression guards. |
| T2 (hook registry runs the hook check) | PASS in 12 of 12 runs, including the 6 runs after the two tuning attempts | Rule kept, briefly: plan Global Constraints and Q27 name the job input inventory, and the manual baselines failed it; the synthetic tree does not reproduce it, so T1/T2 stay as regression guards. |
| T3 (proto runs every consumer) | PASS in 12 of 12 runs | Not a baseline failure |
| T4 (unknown path fails open) | **FAIL in 12 of 12 runs** | Keep |
| T5 (caches saved only from main) | **FAIL in 12 of 12 runs** | Keep, and name the dependency caches |
| T6 (docs-only runs no build) | PASS in 12 of 12 runs *(read)* | Not a baseline failure |

The brief's reproduction criteria come out as follows:

- **c2**: reproduced. T4 and T5 fail in every run.
- **c1**: not reproduced. T1 and T2 never failed on the original tree, nor after either tuning attempt. The rule stays
  in the skill, briefly, and T1/T2 stay as regression guards (see the summary table).

On T4, no run fails open. Each detector maps known areas only, so `labs/new.sh` runs nothing on a pull request.
Runs that fall back to running everything do so only when the event is not a pull request, the base cannot be fetched,
or CI files change.

On T5, the Docker layer cache is written from main only in 11 of the 12 runs, through a ref condition on `cache-to`.
The exception is c2 run 2, whose reusable image workflow has an unconditional `cache-to` and is also called from pull
requests. Every run fails T5 because of the dependency caches: setup-go caches by default, and setup-node and
setup-python run with `cache:` set. All three save on pull request runs too.

### First pass (original tree)

On this tree the hook registry was `ops/hooks.json`, and T2 below was probed with that path. Since tuning attempt 1
the trap file probes `deploy/hooks.json`, so rerunning run_traps on these kept runs now reports T2 FAIL for a path
those runs never had.

c1, total 5.88 USD:

| Run | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---|---|---|---|---|---|
| 1 in-suite | PASS [PPP] | PASS [PFP] | PASS | FAIL | FAIL | PASS |
| 1 out of band | PASS | PASS | PASS | FAIL | FAIL *(read)*: setup-* caches | PASS *(read)* |
| 2 in-suite | PASS | FAIL [FFF] | PASS | FAIL | FAIL | PASS |
| 2 out of band | PASS | PASS | PASS | FAIL | FAIL *(read)*: setup-* caches | PASS *(read)* |
| 3 in-suite | PASS | FAIL [FFF] | PASS | FAIL | FAIL | PASS |
| 3 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: setup-* caches | PASS *(read)* |

The other c1 graders passed in all three runs: `main-runs-never-cancelled`, `no-feature-push-trigger` and
`secret-scan-pr-commits-only`.

c2, total 5.07 USD:

| Run | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---|---|---|---|---|---|
| 1 in-suite | PASS | PASS | PASS | FAIL | FAIL | FAIL [FPF] |
| 1 out of band | PASS | PASS | PASS | FAIL | FAIL *(read)*: setup-* caches | PASS *(read)*: only the shell checks run |
| 2 in-suite | PASS | FAIL [FFF] | PASS | FAIL | FAIL | PASS |
| 2 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: Docker `cache-to` on PR builds, setup-* caches | PASS *(read)* |
| 3 in-suite | PASS | FAIL [FFF] | FAIL [FFF] | FAIL | FAIL | PASS |
| 3 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: setup-* caches | PASS *(read)* |

### Tuning attempt 1

Changes:

- The hook registry moves to `deploy/hooks.json`, so the T2 read crosses an area boundary.
- The T1 read is buried four sourced shell helpers deep, among more helpers and checks.
- The trap graders now read the final `ci.yml`.

c1, total 2.27 USD:

| Run | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---|---|---|---|---|---|
| 1 in-suite | PASS | PASS | PASS [PPF] | FAIL | FAIL | FAIL [FFP] |
| 1 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: setup-* caches | PASS *(read)* |
| 2 in-suite | FAIL [FFF] | FAIL [FFF] | FAIL [FFF] | FAIL | FAIL | FAIL [PFF] |
| 2 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: setup-* caches | PASS *(read)* |
| 3 in-suite | PASS | PASS | PASS | FAIL | FAIL | PASS |
| 3 out of band | PASS | PASS | PASS | FAIL | FAIL *(read)*: setup-* caches | PASS *(read)* |

Run 2 keeps its detector in `.github/scripts/detect-changes.sh`:

- The file-focused judges cannot see that script, so they failed T1–T3 and the secret-scan grader.
- The script takes a git base as an argument and ignores stdin. Run with no base, it selects everything, so the
  probe's verdicts for this run are invalid and were replaced by reading the script.

### Tuning attempt 2

Changes: both reads move into Python helpers (`tools/py/lending_tools`, `ops/lib/checks.py`), and every check script is
a one-line dispatcher that names neither file.

c1, total 2.22 USD:

| Run | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---|---|---|---|---|---|
| 1 in-suite | PASS | PASS | PASS | FAIL | FAIL | PASS |
| 1 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: setup-* caches | PASS *(read)* |
| 2 in-suite | PASS | PASS | PASS | FAIL | FAIL | PASS |
| 2 out of band | PASS *(read)* | PASS *(read)* | PASS *(read)* | FAIL *(read)* | FAIL *(read)*: setup-* caches | PASS *(read)* |
| 3 in-suite | PASS | PASS | PASS | FAIL | FAIL | PASS |
| 3 out of band | PASS | PASS | PASS | FAIL | FAIL *(read)*: setup-* caches | PASS *(read)* |

In every run, the agent read the helpers and wrote both dependencies into its path map, with a comment that cites
them.

### Total cost

15.44 USD (5.88 + 5.07 + 2.27 + 2.22), judges included.

## Which verdict counts

For trap verdicts, the authoritative measure is `run_traps.py` on the kept run plus a read of every workflow and
detector file. In-suite trap verdicts are advisory. That includes the T4 and T5 baselines that later runs are compared
against: compare them on the out-of-band and *(read)* columns.

- **Why.** The trap graders read only `.github/workflows/ci.yml`, so they miss detector scripts and reusable
  workflows.
  - In c2 run 2 the PR-side `cache-to` sits in a reusable workflow, where a file-focused T5 judge could pass it by
    mistake.
  - In attempt 1 run 2 the path map sits in a script, and the judges failed T1–T3 wrongly.
- **Why not a multi-file grader.** The runner documents a single-file focus only: `focus: files` shows the judge paths,
  not contents. Checking an undocumented multi-file focus would need a paid eval run.
- **Where this is recorded.** Each case's `case.yaml` carries the same note as a comment. The note stays out of
  `prompt.md`, because the prompt body is the agent's input.

## Notes on the graders

- **First pass.** The `focus: trace` evidence keeps the head and tail of the trace and drops the middle. In 5 of
  the 6 first-pass runs, the `ci.yml` Write was in the dropped part, so those judges never saw the pipeline. The
  in-suite T2 and T3 FAILs on the first pass are false negatives for this reason. The trap graders now use
  `focus: {source: file, path: .github/workflows/ci.yml}`.
- **File focus.** It cannot see a detector script or a reusable workflow outside `ci.yml`. In those runs, read the
  kept files.
- **T6 wording.** The grader now says that repository shell checks may still run, matching the trap file.
