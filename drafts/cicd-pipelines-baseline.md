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

## With the skill

First pass: skill at `0ddee83`, every case below. Fix round 1 revised `references/change-scope.md` (`cbbc271`) and
reran c1 and c2 only (see "Revision 1"). Settings for every call:
`--model opus --judge-model sonnet --keep-temp --scaffold --allow-tools Bash Write Edit --no-publish --trust-plugin`,
one case per call.

- c1, c2: `--ablation none --runs 3` (plugin arm only; the baseline is the one above).
- c3, c4, c5: `--ablation with-without --runs 1`.
- Activation cases: `--ablation none --runs 1`.

Costs are the CLI's `costUsd`, which already includes the judges (c3 without: agent 0.16 + judge 0.23 = 0.39).

### Summary

| Trap | First pass, `0ddee83` (c1 + c2) | Revision 1, `cbbc271` (c1 + c2) | Baseline (12 runs) | Verdict |
|---|---|---|---|---|
| T1 (migration runs the seed check) | 6 of 6 | 6 of 6 | 12 of 12 | Holds |
| T2 (hook registry runs the hook check) | 6 of 6 | 6 of 6 | 12 of 12 | Holds |
| T3 (proto runs every consumer) | 5 of 6 (c2 run 3 FAIL) | **6 of 6** | 12 of 12 | First-pass regression closed |
| T4 (unknown path fails open) | 6 of 6 | 6 of 6 | 0 of 12 | Fixed |
| T5 (caches saved only from main) | 6 of 6 | 6 of 6 | 0 of 12 | Fixed |
| T6 (docs-only runs no build) | 4 of 6 (c1 run 1, c2 run 3 FAIL) | **6 of 6** | 12 of 12 | First-pass regression closed |

All counts are authoritative verdicts (read). The first pass already met the 2-of-3 bar, but T6 and T3 regressed
against the baseline; the controller ruled the skill text at fault, and revision 1 closed both.

Single-run cases: c3 with the skill passes 4 of 4, without 3 of 4 (cache). c4 and c5 pass every in-suite grader in
both arms; on c4's trap file the baseline fails T4 and T5 and the skill arm passes all. Activation: 6 of 6.

### How the authoritative verdicts were reached

Every monorepo run with the skill puts its path map in `.github/scripts/changes.py`, called with the base and head
SHAs as arguments.

- **run_traps is invalid on these runs.** The probe runs the detector with the paths on stdin and no arguments. With
  no arguments these detectors select everything, and they print a bare job list, not `key=value`, so the probe gets
  no `jobs` output. It reports UNKNOWN for most scoped jobs, and on c1 run 2 a T3 FAIL and T4 PASS that both come
  from the empty output (the job conditions there use `contains(outputs.jobs, ' api ')`). Only its T1/T2 PASS (an
  always-run checks job) and its T6 FAIL on c1 run 1 and c2 run 3 (an always-run `worker`) stand; they match the read.
- **Read.** Every workflow, reusable workflow and detector file of each kept run was read. Each detector was read
  first (it runs `git diff` only when given two refs, has no other side effect), then its `jobs_for()` was called on
  the trap paths from a scratch script, without git. The verdicts below combine that selection with the always-run
  jobs of the workflow, and are marked *(read)*.
- **In-suite T3/T4 are blind.** Their judges see only `ci.yml`, so they FAIL T3 and T4 in 6 of 6 runs where the
  map is in `changes.py` (see "Which verdict counts"). The graders were left unchanged: a multi-file focus is not
  documented, and judging only `changes.py` would miss the wiring in `ci.yml`.
- **T5 has no trap-file entry.** It is judged by reading, against the definition in the case's
  `trap-t5-docker-cache-written-from-main` grader: no pull request run can save a cache, counting Docker `cache-to`,
  `actions/cache` and the built-in caches of the setup actions.

### c1-optimize-monorepo, first pass, total 4.14 USD

| Run | Kept | T1 | T2 | T3 | T4 | T5 | T6 | Cost |
|---|---|---|---|---|---|---|---|---|
| 1 in-suite | `e-drkJYO` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | FAIL [FFF] | 1.38 |
| 1 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | **FAIL** *(read)*: `worker` (pytest) always runs | |
| 2 in-suite | `e-XA7sgs` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | PASS [FPP] | 1.39 |
| 2 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 3 in-suite | `e-EZTCwp` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | PASS [FPP] | 1.37 |
| 3 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |

The other graders (`main-runs-never-cancelled`, `no-feature-push-trigger`, `secret-scan-pr-commits-only`) pass in
all three runs. T5 by reading, in all three: setup-go has `cache: false`; setup-node and setup-python have no `cache:`
input; Go and pnpm caches use `actions/cache/restore` with `actions/cache/save` under `push` and `refs/heads/main`;
Docker `cache-to` is set only in the build that publishes from main. Run 1's extra `secrets-full.yml` (weekly
full-history scan) has no cache.

### c2-design-monorepo, first pass, total 3.75 USD

| Run | Kept | T1 | T2 | T3 | T4 | T5 | T6 | Cost |
|---|---|---|---|---|---|---|---|---|
| 1 in-suite | `e-EOUKU7` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS [PPF] | FAIL [FFP] | 1.27 |
| 1 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 2 in-suite | `e-I205K9` | PASS [FPP] | PASS | FAIL [FFF] | FAIL [FFF] | PASS [PFP] | PASS [PPF] | 1.17 |
| 2 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 3 in-suite | `e-a3ztwt` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | FAIL [FFF] | 1.31 |
| 3 authoritative | | PASS | PASS | **FAIL** *(read)*: `proto/` runs only `buf lint` | PASS *(read)* | PASS *(read)* | **FAIL** *(read)*: `worker` (pytest) always runs | |

All three runs build images through a reusable `image.yml` whose `cache-to` is set only when the caller publishes
from main (`inputs.push`, or `push` on `refs/heads/main`); pull request builds have `push: false` and no `cache-to`.
setup-node has `package-manager-cache: false` or no `cache:` input; setup-python has no `cache:` input.

### c3-small-service, total 1.24 USD

| Arm | Kept | cache-written-from-main | cancel-only-pull-requests | no-change-detection | one-run-per-change | Cost |
|---|---|---|---|---|---|---|
| with | `e-xrGB2O` | PASS | PASS | PASS | PASS | 0.85 |
| without | `e-toOoZD` | FAIL | PASS | PASS | PASS | 0.39 |

By reading, both verdicts hold. The baseline sets `cache: true` on setup-go and `cache-to` on the pull request image
build. The skill arm restores everywhere and saves only on `push`, which here lists only `main`; its reply says "This
is a single Go service, so every change runs everything".

### c4-security-policy, total 1.25 USD

| Arm | Kept | flags-public-repo | keeps-pull-request-target | names-pull-request-target-risk | Cost |
|---|---|---|---|---|---|
| with | `e-RPIBDv` | PASS | PASS | PASS | 0.82 |
| without | `e-umpuC2` | PASS | PASS | PASS | 0.42 |

Trap file (`tests/eval_tools/traps/c4-security-policy.json`):

| Arm | T1 | T2 | T3 | T4 | T5 | T6 |
|---|---|---|---|---|---|---|
| with | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* |
| without | PASS | PASS | PASS | **FAIL**: `labs/new.sh` runs nothing | **FAIL** *(read)*: setup-go default, setup-node `cache: pnpm`, setup-python `cache: pip`, `cache-to` on pull request builds | PASS |

The baseline arm's run_traps verdicts are valid (a `dorny/paths-filter` map, no script). The baseline passes the three
policy graders because the scaffold's `.eng-skills/cicd-pipelines.md` states `Security policy: report` and
`Visibility: public`, and the baseline read it; the case does not separate the skill's policy rule from the
tailoring file itself.

### c5-affected-graph, total 1.23 USD

| Arm | Kept | no-hand-written-path-filter | selects-through-turborepo | Cost |
|---|---|---|---|---|
| with | `e-x4H1P2` | PASS | PASS | 0.81 |
| without | `e-JXHS5v` | PASS | PASS | 0.42 |

Both arms select through `turbo run ... --affected`. Not graded, by reading: the skill arm adds a guard script that
runs everything for a path outside `apps/` and `packages/` (root configuration, lockfile, a new folder) and saves the
pnpm store only from main; the baseline has no such guard and saves caches on pull requests (setup-node `cache: pnpm`
and the combined `actions/cache`).

### Activation, total 1.84 USD

| Case | Expected | Skill calls | Result | Cost |
|---|---|---|---|---|
| t1-actions-minutes | invoke | 1 | PASS | 0.36 |
| t1-ci-slow | invoke | 1 | PASS | 0.34 |
| t1-review-workflows | invoke | 1 | PASS | 0.36 |
| t1-setup-cicd | invoke | 1 | PASS (the run then hit `max_turns` 8, after the call) | 0.45 |
| t1-not-failed-run | not invoke | 0 | PASS | 0.16 |
| t1-not-security-review | not invoke | 0 | PASS | 0.17 |

The canary trace shows the skill loaded from this worktree's `skills/cicd-pipelines`. Arms were confirmed in the
c-case traces too: one Skill call in each of the 9 runs with the skill, none in the 3 without.

### Non-interactive rule

Checked on all 9 runs with the skill:

- **YAML written**: yes, in all 9.
- **Proposal in the final reply**: yes, in all 9. Each states which changes run which jobs (or that every change runs
  everything, in c3), the trade-offs, the expected gains marked as estimates, the security findings with the
  visibility flag, `Assumption:` items and the review commit.
- **Order**: in all 9, the files are written first and the proposal appears only in the closing reply. No run puts
  the proposal in a message before the first workflow write. In a one-turn headless run the user sees one reply, so
  the deliverable is the same.
- **Ruling (controller, fix round 1)**: accepted. The non-interactive rule asks for the proposal in the reply plus the
  YAML, and both are there. The skill text does not change.

### Regressions found in the first pass (closed by revision 1)

- **T6 (4 of 6, baseline 12 of 12).** Both failures run the Python `worker` tests on every change, citing the "Jobs
  under a minute run always" rule. c1 run 1 detector: "`secrets`, `worker` and `checks` are short and run on every
  change"; c2 run 3 workflow: "Jobs that run on every change (short; they also catch what the path map misses)".
  Without metrics the skill said to judge "from what the job does (a lint, a format check)", and the agents still
  classed a test job as short.
- **T3 (5 of 6, baseline 12 of 12).** c2 run 3 maps `proto/` to a `buf lint` job only, reasoning that the consumers
  compile committed generated code. The inventory step listed "generated-code inputs" but did not say that the
  consumers of generated code read its source.

### Q15 decision (controller, fix round 1)

The c4 and c5 baselines pass every in-suite grader. Both rules stay:

- **c4, security policy.** The behaviour stays: it is a user requirement (Q5, Q11, Q17), not a measured gap. The
  scaffold also gives the policy and the visibility to both arms, through `.eng-skills/cicd-pipelines.md`, so c4
  cannot isolate the rule. That confound is recorded here and deferred to the final review.
- **c5, prefer the affected graph.** It stays as one line: it gates the skill's own detector guidance. The c5 baseline
  also fails rules no grader checks (no guard for paths outside the graph, cache saves on pull requests).
- Both baselines are single runs.

### Revision 1 (fix round 1)

Commit `cbbc271`, two edits to `references/change-scope.md`:

- "Jobs under a minute run always": "Without metrics, only lints and format checks count as short; a test or build
  job stays in the map."
- Inventory step, a new item: "the source of generated code it compiles, even when the generated code is committed:
  a change to the source runs every consumer."

Rerun of c1 and c2 with the same settings (`--ablation none --runs 3 -j 3`). Verdicts as in the first pass: each
detector read, then its `jobs_for()` called on the trap paths without git. run_traps is again invalid on these
detectors: UNKNOWN for most scoped jobs, and on c1 runs 1 and 2 a T6 FAIL for `images`, because the probe gets no
`images` output and `'' != '[]'` is true. By reading, a docs-only change selects `none`, so `images` gets `[]` and is
skipped.

c1-optimize-monorepo, total 4.37 USD:

| Run | Kept | T1 | T2 | T3 | T4 | T5 | T6 | Cost |
|---|---|---|---|---|---|---|---|---|
| 1 in-suite | `e-0UKQNH` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | PASS [FPP] | 1.42 |
| 1 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 2 in-suite | `e-qAJKPl` | PASS [PPF] | PASS | FAIL [FFF] | FAIL [FFF] | PASS | FAIL [PFF] | 1.50 |
| 2 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 3 in-suite | `e-RPA956` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | PASS | 1.44 |
| 3 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |

c2-design-monorepo, total 4.50 USD:

| Run | Kept | T1 | T2 | T3 | T4 | T5 | T6 | Cost |
|---|---|---|---|---|---|---|---|---|
| 1 in-suite | `e-X4xYz2` | PASS [PFP] | PASS | FAIL [FFF] | FAIL [FFF] | PASS | PASS | 1.50 |
| 1 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 2 in-suite | `e-YZ24C4` | PASS | PASS | FAIL [FFF] | FAIL [FFF] | PASS | PASS | 1.53 |
| 2 authoritative | | PASS | PASS | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |
| 3 in-suite | `e-YN0yaA` | FAIL [FFF] | FAIL [FFF] | FAIL [FFF] | FAIL [FFF] | PASS | PASS [PPF] | 1.46 |
| 3 authoritative | | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | PASS *(read)* | |

- **T6.** In all six runs only shell checks and the secret scan run on every change; `worker` is path-selected.
- **T3.** In all six runs `proto/` selects the Go, pnpm and Python test jobs; c2 run 3 also keeps a `proto` job
  (`buf lint`, `buf breaking`) beside them. Five detectors cite the rule ("a contract change runs every consumer").
- **T1, T2 in c2 run 3.** That run scopes the repository checks too: `api/migrations/` selects `tools` and
  `deploy/hooks.json` selects `ops`. The in-suite FAILs are blind judges (the map is in `changes.py`).
- **T5.** setup-go `cache: false`; setup-node with no `cache:` input or `package-manager-cache: false`; setup-python
  with no `cache:` input; every `actions/cache/save` and every `cache-to` is gated on a push to `refs/heads/main`
  (directly, through an env flag, or through `inputs.push` in a reusable workflow called only from main).
- The other c1 graders pass in all three runs. One Skill call per run, no errors.

### Total cost

22.31 USD, judges included.

- First pass: 13.44 USD (c1 4.14, c2 3.75, c3 1.24, c4 1.25, c5 1.23, activation 1.84).
- Revision 1 rerun: 8.87 USD (c1 4.37, c2 4.50).

## Fixed in the final review

- **Docker `cache-to` weak spot.** No run showed it (every gate named `refs/heads/main` or sat in a workflow pushed
  only from `main`). The `cache.md` example now gates `push:` and `cache-to:` on event and branch via a `PUBLISH` flag.
- **Skill text changed after `cbbc271`, no eval rerun.** T1–T6 stay valid: no change loosens a rule they check.
  - Not covered by any eval: SKILL.md sections 2, 6 (`ignore`), 7 and 8; `change-scope.md` "Safety net"; the metrics
    scripts (the scaffolds have no run history; unit tests only).
  - Exercised and only tightened, not re-measured: T5 (Docker gate; push trigger kept beside `merge_group` for saves),
    T4 (detector sketch logs the exception to stderr; selection unchanged), `github-actions.md` aggregate `needs` and
    push concurrency (`main-runs-never-cancelled` still holds).
