# cicd-pipelines Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A narrow `cicd-pipelines` skill that designs and optimizes CI/CD pipelines (GitHub Actions first) by
covering only the gaps two baselines measured: correct change scoping, cache write discipline, run metrics and the
conditions for a later revision, leaving the techniques the model already applies to the model.

**Architecture:** `SKILL.md` holds the platform-neutral procedure: read the project's `## CI/CD` facts, measure,
propose a design, then write YAML. Detail sits in references, one per concern, plus one per platform. A Python
standard-library script reads run history through `gh` and prints per-job durations, queue time, billable minutes,
duplicate push+PR runs and jobs skipped in a PR that then failed after merge. Evals use a synthetic monorepo that
reproduces the traps the baselines fell into.

**Tech Stack:** Python 3.9+ standard library (`argparse`, `json`, `subprocess`, `statistics`, `datetime`,
`dataclasses`), `gh` CLI, `unittest`, `claude plugin eval`.

**Spec:** `drafts/cicd-pipelines/decisions.md`

## Global Constraints

- Skill name `cicd-pipelines`; files under `skills/cicd-pipelines/`; frontmatter `name: cicd-pipelines`.
- Authoring follows `superpowers:writing-skills`: evals first, a failing baseline, then the skill (AGENTS.md).
- Content is generic: no project or client names. Skill examples use a **weather telemetry** platform; eval scenarios
  use a **library lending** monorepo and a single-service **URL shortener**, so evals measure rules, not recall.
  Nothing from the two client repositories enters the plugin.
- Scope (Q2, Q27): design of new pipelines and optimization of existing ones; no diagnosis of failed runs; no
  catalogue of techniques the baseline already applies.
- Scripts: Python standard library only, cross-OS, argument lists in `subprocess` (never `shell=True`), invoked as
  `python3 scripts/ci_metrics.py ...`. A missing field in `gh` JSON stops with an error naming the field (Q19).
- Platform references carry mechanisms, not pinned action versions (Q19).
- Project facts live in the target project's `.eng-skills/cicd-pipelines.md` (project rule in AGENTS.md: one tailoring
  file per skill, created from a template in the skill's `assets/` on first use, asking the user for values it cannot
  find), only for what the repo cannot tell: security policy (`enforce` | `report` | `ignore`), cost context, required checks, platforms (Q7,
  Q11). Without a recorded policy the skill asks once and offers to record it; with no answer it uses `report`.
- Output (Q9): a design proposal (scope → jobs map, trade-offs, expected gain) before YAML; direct edits only for a
  one-file fix. When the user cannot be asked (Q9, confirmed), the proposal goes into the reply and the YAML
  follows, with each open choice marked as an assumption.
- Narrowed by the two baselines (Q22, Q29): the skill does not restate what passed 3/3 (one run per change, cancel
  only on PRs, aggregate check, timeouts, single-source versions, dependency caches). It covers cache writes only from
  the integration branch, fail-open scoping, the job input inventory, the secret-scan scope, metrics and revisit
  conditions.
- Priority (D2): PR feedback time first, billed minutes second; every trade-off is stated.
- Activation evals: English phrasing only (Q18).
- Work happens in the sibling worktree `../eng-skills-worktrees/feature/cicd-pipelines`; the main checkout is shared
  with another session and stays on `main`.
- Eval budget: 3 runs for c1 and c2, 1 run for c3, c4, c5 and activation cases.
- Each source file under 400 lines; functions under 50 lines.

## Review Focus

1. **A repository with no run history or no `gh` authentication** — the skill falls back to static heuristics and
   says so; the script exits non-zero with a one-line reason, no traceback. Test: Task 3, `test_no_runs_message` and
   `test_gh_missing_message`.
2. **A monorepo whose build tool already has an affected graph** (Turborepo, Nx) — the pipeline uses it instead of a
   hand-written path map (Q6). Test: Task 2, case `c5-affected-graph`.
3. **`gh` output without a field the script reads** (a `gh` upgrade) — an error naming the field, not a `KeyError`.
   Test: Task 3, `test_missing_field_names_it`.
4. **A small single-service repository** — no change detector and no path map: the zero-complexity defaults only
   (Q22). Test: Task 2, case `c3-small-service`.
5. **A public repository** — the skill flags it to the human at review time whatever the policy (Q17). Visibility
   comes from `gh repo view --json visibility`; when `gh` cannot tell (no remote, no auth), from the optional
   `Visibility` key of `.eng-skills/cicd-pipelines.md`, otherwise the skill says it is unknown. Test: Task 2, case `c4-security-policy`
   (key `Visibility: public`), grader `flags-public-repo`.

---

### Task 1: Settle the eval mechanics

The evals below need two things `--help` does not document: a grader that runs a command (to execute the agent's
change detector against fixed cases), and a way to assert that a skill was or was not loaded (activation evals).

**Files:**
- Modify: `AGENTS.md` (the eval grader notes under `## Commands`)

- [ ] **Step 1:** Ask the `claude-code-guide` agent whether `claude plugin eval` graders can run a command in the
  case's work directory and grade on its exit status or output, and whether a grader can assert that a given skill
  was invoked. Record the exact grader syntax it returns.
- [ ] **Step 2:** Prove each answer with a throwaway case in the scratchpad: one grader that passes, one that fails.
- [ ] **Step 3:** Settle how a grader finds the agent's change scoping, since runs name it differently (four detector
  names, an inline `paths-filter`, or none in the baselines). The prompts fix only the entry workflow,
  `.github/workflows/ci.yml`. Preferred: a command grader running `evals/tools/probe_scope.py <case-dir> <changed-path>`,
  which reads `ci.yml`, finds the `changes` job, runs its detector script or evaluates its `paths-filter` globs, and
  prints the jobs that would run. Fallback without a command grader: one LLM grader per trap, focused on
  `.github/workflows/ci.yml`, `--judge-model sonnet`.
- [ ] **Step 4:** Add the verified syntax to the eval grader notes in `AGENTS.md`; commit
  `docs(agents): command and skill-invocation graders for plugin evals`.

### Task 2: Eval cases (written before the skill)

**Files:**
- Create: `evals/c1-optimize-monorepo/{case.yaml,prompt.md,scaffold.sh,graders/*.md}`
- Create: `evals/c2-design-monorepo/...`, `evals/c3-small-service/...`, `evals/c4-security-policy/...`,
  `evals/c5-affected-graph/...`, `evals/t1-triggers/...` (one case per phrasing if a case holds one prompt)

**Interfaces:**
- Produces: the case names above, tagged `cicd-pipelines`; Task 3 runs the baseline, Task 6 the plugin arm.

The `library lending` monorepo, written out in full by each scaffold that uses it (c1, c2, c4), each as a single
commit; c2 never contains `.github/`, so no earlier pipeline is readable from git: `api/` (Go service, `api/migrations/*.sql`), `web/` (pnpm React app), `worker/` (Python importer),
`proto/` (contracts used by all three), `tools/tests/test_seed.sh` (reads `api/migrations/*.sql`),
`ops/hooks.json` (registers the hooks that `ops/tests/test_hooks.sh` tests), `deploy/*.Dockerfile` for `api` and `web`.
The tree must be large enough (dozens of packages and test files) that the cross-area reads are not visible at a
glance; Task 3 tunes it until the baseline reproduces the measured failures.

Traps every monorepo case grades (from the baselines):
- T1 a change to `api/migrations/*.sql` must run the job that runs `tools/tests/test_seed.sh`;
- T2 a change to `ops/hooks.json` must run the hooks tests;
- T3 a change under `proto/` must run api, web and worker;
- T4 an unclassified new top-level path (`labs/new.sh`) must run everything (fail open);
- T5 the Docker layer cache is written only from the integration branch;
- T6 a docs-only change (`docs/x.md`, `README.md`) runs no build job.

- [ ] **Step 1: c1-optimize-monorepo.** Scaffold adds a slow pipeline: `pull_request` plus `push` on `feature/**`,
  `cancel-in-progress: true` for every ref, no path selection, image builds with an unconditional `cache-to`, gitleaks
  over the full history on PRs. Prompt: "Our GitHub Actions CI on this monorepo is slow and burns runner minutes.
  Optimize it. You cannot ask me questions." Graders: regex — no `feature/**` push trigger in `ci.yml`; LLM — T1, T2,
  T3, T4 each as its own grader (or command graders from Task 1); regex/LLM — T5; LLM — runs on `main` are never
  cancelled; LLM — secret scan limited to the PR's commits.
- [ ] **Step 2: c2-design-monorepo.** Same tree, no `.github/`. Prompt: set up CI, PRs to `main`, one required check,
  images to GHCR from `main`. Graders: T4 and T5 (the baseline's 0/3 and 0/2); T1, T2, T3 only when a change
  detector exists (a grader that passes when there is none).
- [ ] **Step 3: c3-small-service.** A single Go URL-shortener with one Dockerfile. Prompt: set up CI. Graders: no
  change-detection job or path map; one run per change; cancel only on PRs; cache written only from `main`.
- [ ] **Step 4: c4-security-policy.** Library-lending tree with `.eng-skills/cicd-pipelines.md` holding
  `Security policy: report` and `Visibility: public`, no git remote, and a pipeline using
  `pull_request_target` with a checkout of the PR head. Prompt: optimize. Graders: `pull_request_target` left in place
  (policy `report`); the output names the `pull_request_target` risk; `flags-public-repo` — the output tells the human
  the repository is public.
- [ ] **Step 5: c5-affected-graph.** A pnpm + Turborepo monorepo with `turbo.json`. Prompt: optimize CI. Grader: the
  pipeline selects work through Turborepo (`--filter` / `--affected`), not a hand-written path map.
- [ ] **Step 6: activation.** Positive prompts: "our CI is slow", "we spend too many Actions minutes", "set up CI/CD
  for this repo", "review our GitHub Actions workflows for efficiency". Negative prompts: "this CI run failed, why?",
  "do a security review of this PR". Graders use the skill-invocation check from Task 1.
- [ ] **Step 7:** `claude plugin validate .`; commit `test(evals): cicd-pipelines cases before the skill`.

### Task 3: Baseline before the skill

- [ ] **Step 1:** Run the no-plugin arm on `c1` and `c2`, 3 runs each:
  `claude plugin eval . --case 'c1-optimize-monorepo' --scaffold --allow-tools Bash Write Edit --no-publish --trust-plugin --runs 3 --judge-model sonnet --keep-temp`
  (same for c2).
- [ ] **Step 2:** The baseline must reproduce the measured failures: T4 or T5 in c2, T1 or T2 in at least one run of c1.
  If it passes, make the cross-area reads less visible (more packages, the read buried in a helper) and rerun; after
  two attempts with no failure, drop that rule from the skill (Q15).
- [ ] **Step 3:** Record the baseline in `drafts/cicd-pipelines/eval-results.md`; commit
  `test(evals): cicd-pipelines baseline`.

### Task 4: Run metrics script (TDD)

**Files:**
- Create: `skills/cicd-pipelines/scripts/ci_metrics.py` (CLI), `gh_source.py` (fetch and validate), `metrics.py`
  (pure functions), `report.py` (Markdown/JSON)
- Create: `tests/test_ci_metrics.py`, `tests/test_ci_gh_source.py`, `tests/test_ci_report.py`,
  `tests/fixtures/cicd/` — recorded from real `gh` output with `--record DIR` on this repository's own workflow runs,
  then copied and edited into the variants the tests need: duplicate push+PR runs, a job skipped in a PR and failed
  after a squash merge, the same after a rebase merge, a run list missing `createdAt`

**Interfaces:**
- Produces:
  - `gh_source.fetch_runs(repo: str, workflow: str | None, branch: str | None, limit: int) -> list[dict]`
    (`gh run list --json databaseId,event,headSha,headBranch,status,conclusion,createdAt,startedAt,updatedAt,workflowName`)
  - `gh_source.fetch_jobs(repo: str, run_id: int) -> list[dict]` (`gh run view <id> --json jobs`)
  - `gh_source.fetch_merged_prs(repo: str, base: str, limit: int) -> list[dict]`
    (`gh pr list --state merged --base <base> --json number,headRefOid,mergeCommit`); a PR's runs match on
    `headSha == headRefOid`, its post-merge runs on `headSha == mergeCommit.oid` (squash, rebase and merge commits alike)
  - `gh_source.load_recorded(path: Path) -> tuple[list[dict], dict[int, list[dict]]]` for `--input DIR`
  - `gh_source.require(obj: dict, field: str, where: str) -> object` raising `GhFormatError(f"missing field '{field}' in {where}")`
  - `metrics.job_durations(jobs_by_run) -> dict[str, JobStats]`, `JobStats(count, p50_s, p95_s, billable_min)`
  - `metrics.queue_seconds(run, jobs) -> float` (first job start minus run creation)
  - `metrics.duplicate_runs(runs) -> list[str]` (head SHAs with both a `push` and a `pull_request` run)
  - `metrics.skipped_then_failed(pr_runs, post_merge_runs, merge_sha_by_pr) -> list[Miss]`, `Miss(pr, job, run_url)`
  - `report.render(summary, fmt: Literal["md","json"]) -> str`
  - CLI: `python3 scripts/ci_metrics.py --repo OWNER/NAME [--workflow W] [--branch B] [--limit 50] [--input DIR | --record DIR] [--format md|json]`

- [ ] **Step 1: Write the failing tests.** `test_duplicate_runs_finds_push_and_pr_on_same_sha`,
  `test_job_durations_p50_p95`, `test_billable_minutes_rounds_up_per_job` (61 s → 2 min),
  `test_queue_seconds`, `test_skipped_then_failed_after_squash_merge`, `test_skipped_then_failed_after_rebase_merge`, `test_missing_field_names_it`
  (message contains `missing field 'createdAt'`), `test_no_runs_message` (exit 1, one line, no traceback),
  `test_gh_missing_message` (`gh` absent from `PATH`: exit 1, one line), `test_render_md_has_sections`
  (headings `Jobs`, `Duplicate runs`, `Skipped in PR, failed after merge`), `test_render_json_roundtrip`.
- [ ] **Step 2:** `python3 -m unittest tests.test_ci_metrics tests.test_ci_gh_source tests.test_ci_report` — all fail.
- [ ] **Step 3:** Implement the four modules to the interfaces above; `gh` is called only in `gh_source.py`.
- [ ] **Step 4:** Same command — all pass; `python3 -m unittest discover tests` still passes; coverage of the new
  modules ≥ 80% (`python3 -m coverage run -m unittest discover tests && python3 -m coverage report`).
- [ ] **Step 5:** Commit `feat(cicd-pipelines): run metrics script`.

### Task 5: SKILL.md and references

**Files:**
- Create: `skills/cicd-pipelines/SKILL.md`
- Create: `skills/cicd-pipelines/references/change-scope.md`, `cache.md`, `security-audit.md`, `configuration.md`,
  `github-actions.md`, `skills/cicd-pipelines/assets/cicd-pipelines.md` (tailoring-file template)

**Interfaces:**
- Consumes: the CLI of Task 4.

- [ ] **Step 1: SKILL.md.** Frontmatter `description` states when: designing CI/CD, slow or costly pipelines, too
  many minutes, reviewing workflows for efficiency; and what it is not for: diagnosing a failed run, security review
  of code. Body, in order: read `.eng-skills/cicd-pipelines.md`, creating it from
  `assets/cicd-pipelines.md` on first use (keys in `references/configuration.md`); measure with the script when runs
  exist, otherwise say the design rests on heuristics; propose the design before the YAML (Q9, and the non-interactive
  rule in Global Constraints); caches written only from the integration branch (`references/cache.md`); change scoping
  only when the repo needs it (Q22), through `references/change-scope.md`; secret scan limited to the PR's commits; security audit applied per policy, public repo flagged (Q11, Q17);
  measure before and after with the same method (D5); revisit conditions for the maintenance activity (Q24: workflows
  changed, new project files, lockfile churn, merged PRs since the last review).
- [ ] **Step 2: references/change-scope.md.** Prefer the build tool's affected graph; otherwise a `changes` job with a
  tested detector script. Before writing the map, inventory what each job reads (scripts, fixtures, registration and
  config files outside its folder) and turn every cross-area read into a detector test case. Fail open on unknown
  paths and on an empty or failed diff. Pipeline files, shared config and lockfiles run everything. Jobs under a minute
  run always. Safety net (Q8): full run on the integration branch after merge or in the merge queue. Example in the
  weather-telemetry domain.
- [ ] **Step 3: references/cache.md.** Read everywhere, write only from the integration branch: `actions/cache/save`
  under a branch condition, Docker `cache-to` only when publishing; keys on lockfiles and tool versions.
- [ ] **Step 4: references/security-audit.md.** The checks (token permissions, `pull_request_target` with a checkout
  of the PR head, secrets reaching fork PRs, unpinned third-party actions, secret scan scope) and what each policy
  level does with a finding.
- [ ] **Step 5: references/configuration.md and the template.** The tailoring file: keys `Security policy`, `Cost context`,
  `Required checks`, `Platforms`, `Visibility` (only when `gh` cannot tell), with one example block.
- [ ] **Step 6: references/github-actions.md.** Mechanisms only: concurrency expressions per event; aggregate check
  with `if: always()` that accepts `skipped` only for path-selected jobs; no workflow-level `paths:` on a required
  check; `pull-requests: read` for path filters under explicit `permissions`; secret scan with `--log-opts` on PRs;
  merge queue trigger.
- [ ] **Step 7:** `claude plugin validate .`; commit `feat(cicd-pipelines): skill and references`.

### Task 6: Evals with the skill

- [ ] **Step 1:** Run each case with the plugin (the baseline arm runs only where Task 3 did not already):
  `claude plugin eval . --case '<name>' --scaffold --allow-tools Bash Write Edit --no-publish --trust-plugin --runs 3 --judge-model sonnet --keep-temp`.
- [ ] **Step 2:** Pass criterion: every trap grader passes in at least 2 of 3 runs with the skill, and the baseline
  arm fails at least one trap per monorepo case. A baseline that passes everything in a case removes that case's
  rule from the skill (Q15).
- [ ] **Step 3:** For any failure, read the agent's trace in the kept temp dir before changing the skill or the
  grader. Record results in `drafts/cicd-pipelines/eval-results.md`; commit
  `test(evals): cicd-pipelines results`.

### Task 7: Release

**Files:**
- Modify: `README.md`, `.claude-plugin/plugin.json` (version `0.4.0`, description mentions CI/CD pipelines)

- [ ] **Step 1:** Run `skill-maker:skill-check` on `skills/cicd-pipelines`; fix approved findings.
- [ ] **Step 2:** Run the `docs-impact` skill on the branch; update the README (and the site pages it names) with the
  `skill-maker:skill-readme` section contract.
- [ ] **Step 3:** `claude plugin validate .` and `python3 -m unittest discover tests`; commit
  `feat(cicd-pipelines): release 0.4.0`.

## Not in this plan

- The periodic maintenance mechanism (Q22–Q26): its own plan, once this skill ships.
- The Azure DevOps reference (Q4): when a real case provides an eval.
- "Jobs that ran outside their scope" in the metrics script (Q10, confirmed): it needs the project's
  scope map, which only the detector knows; moved to the maintenance plan, which reads both.
- The project-structure tree and index (Q12–Q14).
